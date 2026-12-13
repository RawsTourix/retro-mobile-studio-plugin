"""E14: conservative palette proposals and clipped-noise color recovery.

Known complete canvas. All results are hypotheses, not original-palette proof.
"""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image
from inverse_rendering import Model, opaque, render, compare, raster_id, known_canvas, ints
from joint_optimization import optimize


def cells(obs, size):
    w, h = size
    if obs.width % w or obs.height % h:
        return None
    sx, sy = obs.width//w, obs.height//h
    if min(sx, sy) < 3:
        return None
    return np.asarray(obs, dtype=np.int16).reshape(h, sy, w, sx, 3).transpose(0, 2, 1, 3, 4)


def image(a, size):
    return Image.fromarray(np.clip(np.rint(a), 0, 255).astype(np.uint8).reshape(size[1], size[0], 3))


def noise_evidence(blocks):
    """Heuristic screening for independent, bounded additive channel noise."""
    flat = blocks.reshape(-1, blocks.shape[2]*blocks.shape[3], 3)
    lo, hi = flat.min(1), flat.max(1)
    mid = np.median(flat, axis=1)
    interior = (lo > 0) & (hi < 255)
    # At endpoints the observable range is one-sided.
    ranges = (hi-lo).astype(float)
    clipped = ((lo == 0) & (mid < 25)) | ((hi == 255) & (mid > 230))
    est = ranges[interior]/2 if interior.sum() >= 12 else ranges[clipped]
    if len(est) < 12:
        return {"supported": False, "reason": "insufficient noise range evidence"}
    amp = int(np.rint(np.quantile(est, .95)))
    residual = blocks.astype(float)-blocks.mean(axis=(2, 3), keepdims=True)
    phase_bias = np.abs(residual.mean(axis=(0, 1))).max()
    # Centering within cells itself induces a small negative correlation.
    corr = []
    for a, b in ((residual[:, :, :, :-1], residual[:, :, :, 1:]),
                 (residual[:, :, :-1], residual[:, :, 1:])):
        a, b = a.ravel(), b.ravel()
        den = np.sqrt(np.dot(a, a)*np.dot(b, b))
        corr.append(float(np.dot(a, b)/den) if den else 0.)
    supported = 3 <= amp <= 32 and phase_bias <= max(2.5, amp*.20) and max(map(abs,corr)) <= .23
    return dict(supported=bool(supported), amplitude=amp, phase_bias=float(phase_bias),
                correlation_xy=corr, samples=int(len(est)),
                notice="Heuristic screening; structured or correlated noise can fool it.")


def intervals(flat, amplitude):
    """Feasible integer native RGB intervals for clipped uniform jitter."""
    lo = np.maximum(0, flat.max(1)-amplitude)
    hi = np.minimum(255, flat.min(1)+amplitude)
    return lo, hi


def mle(lo, hi, zeros, whites, amplitude):
    # For a feasible c, P(0)=(A-c+1)/(2A+1), P(255)=(A+c-254)/(2A+1).
    # Unclipped observations contribute a constant likelihood.
    out = (lo+hi)//2
    out = np.where(zeros > 0, lo, out)
    out = np.where(whites > 0, hi, out)
    # A<=32, so feasible observations cannot clip both endpoints.
    return out


def interval_palette(blocks, amplitude, pool=True):
    flat = blocks.reshape(-1, blocks.shape[2]*blocks.shape[3], 3)
    lo, hi = intervals(flat, amplitude)
    if np.any(lo > hi):
        return None
    zeros, whites = (flat == 0).sum(1), (flat == 255).sum(1)
    out = mle(lo, hi, zeros, whites, amplitude)
    if not pool:
        return out, len(np.unique(out, axis=0))
    # Frequency-ordered seeds, then exact joint interval intersection.
    # A member can be merged only if a single color explains every sample.
    unique, inverse, counts = np.unique(out, axis=0, return_inverse=True, return_counts=True)
    inverse = inverse.ravel()
    if len(unique) > 2048:
        return out, len(unique)  # bound pooling; retain per-cell estimate
    remaining = np.ones(len(out), dtype=bool)
    for k in sorted(range(len(unique)), key=lambda k: (-int(counts[k]), tuple(unique[k]))):
        members = np.flatnonzero(remaining & (inverse == k))
        if not len(members):
            continue
        # All members contain the seed, so the initial intersection is nonempty.
        low, high = lo[members].max(0), hi[members].min(0)
        group = list(members)
        remaining[members] = False
        # Search only cells whose feasible box intersects the current group.
        compatible = np.flatnonzero(remaining & (lo <= high).all(1) & (hi >= low).all(1))
        for i in compatible:
            l, h = np.maximum(low, lo[i]), np.minimum(high, hi[i])
            if (l <= h).all():
                low, high = l, h
                group.append(int(i))
                remaining[i] = False
        out[group] = mle(low, high, zeros[group].sum(0), whites[group].sum(0), amplitude)
    return out, len(np.unique(out, axis=0))


def noise_cost(blocks, candidate, amplitude):
    flat = blocks.reshape(-1, blocks.shape[2]*blocks.shape[3], 3)
    c = candidate[:, None, :].astype(np.int16)
    if np.any(np.abs(flat-c) > amplitude):
        return None
    n = 2*amplitude+1
    prob = np.ones_like(flat, dtype=float)/n
    prob = np.where(flat == 0, (amplitude-c+1)/n, prob)
    prob = np.where(flat == 255, (amplitude+c-254)/n, prob)
    if np.any(prob <= 0):
        return None
    return float(-np.log(prob).sum())


def detail_mask(base, evidence):
    """Protect observed local ramps and corroborated isolated colors.

    Evidence is another sampler of the same image, not independent ground truth.
    A protected pixel is not modified by this palette proposal.
    """
    a = np.asarray(base, dtype=np.int16)
    b = np.asarray(evidence, dtype=np.int16)
    h,w,_ = a.shape
    agree = np.max(np.abs(a-b), axis=2) <= 3
    protect = np.zeros((h,w), dtype=bool)
    for y in range(h):
        for x in range(w):
            p = a[y,x]
            neighbors = [a[yy,xx] for yy,xx in ((y-1,x),(y+1,x),(y,x-1),(y,x+1))
                         if 0 <= yy < h and 0 <= xx < w]
            if agree[y,x] and neighbors and min(np.max(np.abs(p-q)) for q in neighbors) >= 5:
                protect[y,x] = True
            for dy,dx in ((0,1),(1,0)):
                if 0 <= y-dy and y+dy < h and 0 <= x-dx and x+dx < w:
                    u,v = p-a[y-dy,x-dx], a[y+dy,x+dx]-p
                    # Preserve a coherent monotonic ramp even if colors are close.
                    if np.max(np.abs(u)) >= 1 and np.max(np.abs(v)) >= 1 and np.dot(u.astype(float),v) > 0 and np.max(np.abs(u-v)) <= 4:
                        protect[y,x] = True
    return protect


def palette_proposal(base, evidence, radius=5):
    a = np.asarray(base, dtype=np.int16)
    b = np.asarray(evidence, dtype=np.int16)
    protect = detail_mask(base,evidence)
    flat = a.reshape(-1,3)
    colors, counts = np.unique(flat, axis=0, return_counts=True)
    # Only actual frequent colors from this candidate, never a device palette.
    anchors = colors[counts >= max(3, len(flat)//100)]
    out = flat.copy()
    if len(anchors):
        for i,p in enumerate(flat):
            if protect.ravel()[i]:
                continue
            distances = np.max(np.abs(anchors-p), axis=1)
            k = int(np.argmin(distances))
            if distances[k] <= radius and np.max(np.abs(anchors[k]-b.reshape(-1,3)[i])) <= radius:
                out[i] = anchors[k]
    return image(out,base.size), int(protect.sum()), int(np.any(out != flat,axis=1).sum())


def recover(observation, size):
    obs = opaque(observation)
    size = tuple(size)
    if obs.width*obs.height*28 > 10_000_000:
        raise ValueError("Observation exceeds bounded search budget")
    if not ints(size,2,1,128) or any(a < 2*b for a,b in zip(obs.size,size)):
        raise ValueError("Known canvas and >=2x observation required")
    proposals = known_canvas(obs,size)
    scored = [(compare(obs,render(im,m))["loss"],name,im,m) for name,im,m in proposals]
    scored.sort(key=lambda v:(v[0],v[1]))
    e13, near13, report13 = optimize(obs,size)
    evidence = next(im for name,im,m in proposals if name=="median-center:0")
    bank = [(name,im,m) for _,name,im,m in scored[:6]]
    # Include best distinct E12 raster for each sampling family, not just six near model variants.
    seen = {raster_id(im) for _,im,_ in bank}
    for _,name,im,m in scored:
        if raster_id(im) not in seen:
            bank.append((name,im,m))
            seen.add(raster_id(im))
    if e13 is not None:
        bank.append(("E13",e13,Model(**report13["best"]["model"])))
        for i,(im,row) in enumerate(near13[:4]):
            bank.append(("E13-near-"+str(i),im,Model(**row["model"])))
    alternatives = []
    for name,im,m in bank[:20]:
        candidate,protected,changed = palette_proposal(im,evidence)
        alternatives.append((name+":palette",candidate,m,protected,changed))
    bank += [(name,im,m) for name,im,m,_,_ in alternatives]
    rows = [dict(name=name,raster_sha256=raster_id(im),model=m.as_dict(),**compare(obs,render(im,m)))
            for name,im,m in bank]
    order = sorted(range(len(rows)),key=lambda i:(rows[i]["loss"],rows[i]["name"]))
    best = order[0]
    close = [i for i in order if rows[i]["loss"] <= rows[best]["loss"]+.5]
    chosen = bank[best][1]
    candidates = [(bank[i][1],rows[i]) for i in close]
    block = cells(obs,size)
    diagnosis = noise_evidence(block) if block is not None else {"supported":False,"reason":"noninteger or small cells"}
    noise_rows = []
    noise_bank = []
    if diagnosis["supported"]:
        A = diagnosis["amplitude"]
        for amplitude in range(max(1,A-2),min(32,A+3)+1):
            for pool in (False,True):
                result = interval_palette(block,amplitude,pool)
                if result is None:
                    continue
                a,k = result
                nll = noise_cost(block,a,amplitude)
                if nll is None:
                    continue
                # Weak explicit palette description penalty, not calibrated BIC.
                score = nll + 3*k
                im = image(a,size)
                noise_rows.append(dict(amplitude=amplitude,pooled=pool,colors=k,
                                       nll=nll,score=score,raster_sha256=raster_id(im)))
                noise_bank.append(im)
    mode = "forward-comparison"
    if noise_rows:
        ranking = sorted(range(len(noise_rows)),key=lambda i:(noise_rows[i]["score"],i))
        winner = ranking[0]
        chosen = noise_bank[winner]
        mode = "bounded-noise-hypothesis"
        # Retain all distinct feasible noise candidates and the best general candidate.
        candidates = [(noise_bank[i],noise_rows[i]) for i in ranking]+candidates
    return chosen,candidates,dict(status="unreviewed_candidate",mode=mode,
        best_sha256=raster_id(chosen),noise_evidence=diagnosis,noise_trials=noise_rows,
        forward_trials=[rows[i] for i in order],
        palette_proposals=[dict(name=n,protected=p,changed=c) for n,_,_,p,c in alternatives],
        notice="Full observation used for proposal generation and scoring. No independent acceptance, "
               "true palette, physical noise classification or uniqueness guarantee.")


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("observation",type=Path)
    p.add_argument("--size",nargs=2,type=int,required=True)
    p.add_argument("--out-dir",type=Path,required=True)
    a=p.parse_args()
    out=a.out_dir.resolve()
    root=Path(__file__).resolve().parents[1]
    if out.exists() or (root/"plugin.json").exists() and out.is_relative_to(root) and not out.is_relative_to(root/"work"):
        raise ValueError("Choose new local output directory")
    with Image.open(a.observation) as im:
        best, candidates, report=recover(im,a.size)
    report["source_sha256"]=hashlib.sha256(a.observation.read_bytes()).hexdigest()
    out.mkdir(parents=True)
    best.save(out/"best-ranked.png")
    seen=set()
    for im,row in candidates:
        sha=raster_id(im)
        if sha not in seen:
            im.save(out/("candidate-"+sha+".png"))
            seen.add(sha)
    (out/"report.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")


if __name__=="__main__":
    main()
