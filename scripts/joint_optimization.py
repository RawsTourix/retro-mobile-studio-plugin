"""E13: bounded joint native-color and observation-model fitting.

Fit only on training pixels, rank on held-out observation pixels. Spatially
correlated degradation means this is not independent physical validation.
"""
import argparse
import hashlib
import itertools
import json
import math
from dataclasses import replace
from pathlib import Path

import numpy as np
from PIL import Image
from inverse_rendering import Model, opaque, render, raster_id, ints

MAX_OBS = 500_000
MAX_MODELS = 64
MAX_WORK = 10_000_000


def split_pixels(shape, seed=1301):
    rng = np.random.default_rng(seed)
    test = rng.random(shape) < .25
    return ~test, test


def rgb_array(im):
    return np.asarray(im, dtype=np.float64).reshape(-1, 3)


def to_image(a, size):
    return Image.fromarray(np.clip(np.rint(a), 0, 255).astype(np.uint8).reshape(size[1], size[0], 3))


def geometry(size, model):
    """Sparse nearest/bilinear mapping, in pre-crop coordinates."""
    w, h = size
    W, H = model.extent
    l, t, r, b = model.crop
    if W < w or H < h or model.resample not in ("nearest", "bilinear"):
        raise ValueError("Unsupported scale or filter")
    y, x = np.indices((H-t-b, W-l-r))
    x = x.ravel()+l
    y = y.ravel()+t
    u = (x+.5)*w/W
    v = (y+.5)*h/H
    if model.resample == "nearest":
        indices = [(np.minimum(v.astype(int), h-1)*w + np.minimum(u.astype(int), w-1))]
        weights = [np.ones_like(u)]
    else:
        u = np.clip(u-.5, 0, w-1)
        v = np.clip(v-.5, 0, h-1)
        a, c = u.astype(int), v.astype(int)
        du, dv = u-a, v-c
        indices, weights = [], []
        for dx, dy, weight in ((0, 0, (1-du)*(1-dv)), (1, 0, du*(1-dv)),
                               (0, 1, (1-du)*dv), (1, 1, du*dv)):
            indices.append(np.minimum(c+dy, h-1)*w+np.minimum(a+dx, w-1))
            weights.append(weight)
    px, py = model.lcd_pitch
    qx, qy = model.lcd_phase
    lines = ((x % px == qx) if px else np.zeros_like(x, dtype=bool)) | (
             (y % py == qy) if py else np.zeros_like(y, dtype=bool))
    gain = np.where(lines, model.lcd_gain, 1.)
    return indices, weights, gain, x, y


def fit(observation, size, model, train, iterations=3):
    """Weighted initialization + monotonic approximate residual backprojection.
    The true forward model is used for every objective evaluation. The
    backprojection approximates the adjoint when blur/JPEG are enabled.
    No spatial smoothing or palette/shape prior.
    """
    model.validate()
    o = rgb_array(observation)
    train = np.asarray(train, dtype=bool).ravel()
    if len(train) != len(o) or not train.any() or train.all():
        raise ValueError("Require separate train and held-out pixels")
    ids, weights, gain, _, _ = geometry(size, model)
    if len(gain) != len(o):
        raise ValueError("Observation extent mismatch")
    n = math.prod(size)
    ids = [i[train] for i in ids]
    weights = [a[train]*gain[train] for a in weights]
    mass = sum(np.bincount(i, weights=a, minlength=n) for i, a in zip(ids, weights))
    if np.any(mass <= 1e-8):
        return None
    denom = sum(np.bincount(i, weights=a*gain[train], minlength=n)
                for i, a in zip(ids, weights))

    def project(values):
        return np.column_stack([
            sum(np.bincount(i, weights=a*values[:, c], minlength=n)
                for i, a in zip(ids, weights)) for c in range(3)
        ])/denom[:, None]

    target = o[train]
    current = to_image(project(target), size)

    def objective(im):
        p = rgb_array(render(im, model))
        return float(np.abs(target-p[train]).mean()), p

    loss, pred = objective(current)
    history = [loss]
    for _ in range(iterations):
        update = project(target-pred[train])
        base = rgb_array(current)
        improved = False
        for step in (1., .5, .25):
            candidate = to_image(base+step*update, size)
            error, prediction = objective(candidate)
            if error < loss-1e-8:
                current, loss, pred = candidate, error, prediction
                history.append(loss)
                improved = True
                break
        if not improved:
            break
    return current, pred, history


def crop_models(obs_size, budget):
    for total in range(budget+1):
        for l, t, r, b in itertools.product(range(total+1), repeat=4):
            if l+t+r+b != total:
                continue
            extent = (obs_size[0]+l+r, obs_size[1]+t+b)
            for resample in ("nearest", "bilinear"):
                yield Model(extent, resample, (l, t, r, b))


def phase_proposal(observation, size, model, prediction, train):
    """Training-only phase evidence relative to plain fitted art.
    Fractional optical pitch is not inferred here.
    """
    if any(a % b or not 2 <= a//b <= 32 for a, b in zip(model.extent, size)):
        return None
    pitch = tuple(a//b for a, b in zip(model.extent, size))
    _, _, _, x, y = geometry(size, model)
    observed = rgb_array(observation).mean(axis=1)
    expected = prediction.mean(axis=1)
    valid = train.ravel() & (expected > 35)
    if valid.sum() < 32:
        return None
    ratio = observed[valid]/expected[valid]
    phase = []
    contrasts = []
    for axis, p in zip((x, y), pitch):
        k = axis[valid] % p
        count = np.bincount(k, minlength=p)
        if np.any(count < 4):
            return None
        avg = np.bincount(k, weights=ratio, minlength=p)/count
        phase.append(int(np.argmin(avg)))
        contrasts.append(float(np.median(avg)-np.min(avg)))
    if min(contrasts) < .035:
        return None
    return pitch, tuple(phase), contrasts


def residual_diagnostics(observation, prediction, test):
    residual = (rgb_array(observation)-prediction).reshape(observation.height, observation.width, 3)
    vals = residual[test]
    center = vals.mean(axis=0)
    med = np.median(vals, axis=0)
    mad = np.median(np.abs(vals-med), axis=0)
    correlations = []
    for a, b, mask in ((residual[:, :-1], residual[:, 1:], test[:, :-1] & test[:, 1:]),
                       (residual[:-1], residual[1:], test[:-1] & test[1:])):
        if mask.sum() < 20:
            correlations.append(None)
            continue
        u, v = (a[mask]-center).ravel(), (b[mask]-center).ravel()
        den = np.sqrt((u@u)*(v@v))
        correlations.append(float(u@v/den) if den > 0 else None)
    return dict(heldout_pixels=int(test.sum()), signed_bias_rgb=center.tolist(),
                mad_rgb=mad.tolist(), neighbor_correlation_xy=correlations,
                notice="Descriptive residuals only; no calibrated noise test or acceptance.")


def optimize(observation, size, *, crop_budget=0, iterations=3, margin=.5, seed=1301):
    obs = opaque(observation)
    size = tuple(size)
    if not ints(size, 2, 1, 128) or not 0 <= crop_budget <= 2 or type(crop_budget) is not int:
        raise ValueError("Invalid canvas/crop budget")
    if type(iterations) is not int or not 0 <= iterations <= 6 or not math.isfinite(margin) or margin <= 0:
        raise ValueError("Invalid iterations/margin")
    if obs.width*obs.height > MAX_OBS or any(a < 2*b for a, b in zip(obs.size, size)):
        raise ValueError("Require at least 2 observation pixels per native cell axis")
    # Budget is conservative, enforced before fitting. Crop search up to 30
    # base models and 2 shortlisted geometries x at most 13 optical variants.
    bound = 2*math.comb(crop_budget+4, 4)+26
    if obs.width*obs.height*bound > MAX_WORK:
        raise ValueError("Search budget exceeded; reduce crop budget or crop the reference")
    train, test = split_pixels((obs.height, obs.width), seed)
    o = rgb_array(obs)
    rows = []
    visited = set()
    failed = 0

    def run(model):
        nonlocal failed
        key = repr(model)
        if key in visited:
            return
        if len(visited) >= MAX_MODELS:
            raise ValueError("Model budget exceeded")
        visited.add(key)
        fitted = fit(obs, size, model, train, iterations)
        if fitted is None:
            failed += 1
            return
        native, pred, history = fitted
        rows.append((native, pred, model, history))

    for model in crop_models(obs.size, crop_budget):
        run(model)
    if not rows:
        return None, [], {"status": "unsupported_coverage", "attempted": len(visited),
                          "incomplete_support": failed}
    # Shortlist only by training error, not held-out loss.
    plain = sorted(rows, key=lambda r: r[3][-1])[:2]
    phase_evidence = []
    for _, pred, base, _ in plain:
        for blur, jpeg in ((.5, 0), (0., 65), (.5, 65)):
            run(replace(base, blur=blur, jpeg_quality=jpeg))
        phase = phase_proposal(obs, size, base, pred, train)
        if phase:
            pitch, q, contrast = phase
            phase_evidence.append(dict(base=base.as_dict(), pitch=pitch, phase=q, contrast=contrast))
            for gain, (blur, jpeg) in itertools.product((.6, .75, .9), ((0., 0), (.5, 0), (.5, 65))):
                run(replace(base, lcd_pitch=pitch, lcd_phase=q, lcd_gain=gain,
                            blur=blur, jpeg_quality=jpeg))
    scores = []
    for native, pred, model, history in rows:
        held = float(np.abs(o[test.ravel()]-pred[test.ravel()]).mean())
        scores.append(dict(model=model.as_dict(), raster_sha256=raster_id(native),
                           train_mae=history[-1], train_history=history, heldout_mae=held))
    order = sorted(range(len(rows)), key=lambda i: (scores[i]["heldout_mae"], scores[i]["train_mae"], i))
    best = order[0]
    near = [i for i in order if scores[i]["heldout_mae"] <= scores[best]["heldout_mae"]+margin]
    distinct = {scores[i]["raster_sha256"] for i in near}
    status = "ambiguous_raster" if len(distinct) > 1 else "conditional_candidate"
    native, pred, _, _ = rows[best]
    report = dict(status=status, size=list(size), seed=seed, crop_budget=crop_budget,
                  attempted=len(visited), incomplete_support=failed, margin=margin,
                  best=scores[best], near_count=len(near), near_distinct_rasters=len(distinct),
                  phase_evidence=phase_evidence, residual=residual_diagnostics(obs, pred, test),
                  trials=[scores[i] for i in order],
                  notice="Training-only fit, pixel holdout used for model selection; not independent "
                         "validation. No automatic acceptance, no all-data refit, no native size inference.")
    return native, [(rows[i][0], scores[i]) for i in near], report


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("observation", type=Path)
    p.add_argument("--size", nargs=2, type=int, required=True)
    p.add_argument("--crop-budget", type=int, default=0)
    p.add_argument("--out-dir", type=Path, required=True)
    args = p.parse_args()
    out = args.out_dir.resolve()
    root = Path(__file__).resolve().parents[1]
    if out.exists():
        raise FileExistsError("Choose a new output directory")
    if (root/"plugin.json").exists() and out.is_relative_to(root) and not out.is_relative_to(root/"work"):
        raise ValueError("Keep source-derived outputs local")
    with Image.open(args.observation) as im:
        native, near, report = optimize(im, args.size, crop_budget=args.crop_budget)
    report["source_sha256"] = hashlib.sha256(args.observation.read_bytes()).hexdigest()
    out.mkdir(parents=True)
    if native is not None:
        native.save(out/"best-ranked.png")
        seen = set()
        for im, row in near:
            key = row["raster_sha256"]
            if key not in seen:
                im.save(out/("candidate-"+key+".png"))
                seen.add(key)
    (out/"report.json").write_text(json.dumps(report, indent=2)+"\n", encoding="utf-8")


if __name__ == "__main__":
    main()
