"""E13 historical-family benchmark (X11 BDF and surt CC0 tile crops).

No prior Nokia/Silk/Mini IDs and no E12 synthetic fixtures. Historical sources
are related within families; these are not 10 independent provenance sources.
"""
import hashlib
import json
import random
from pathlib import Path
from PIL import Image
from extended_references import specimen
from inverse_rendering import Model, render, known_canvas, evaluate
from joint_optimization import optimize
from reconstruction_benchmark import metrics

ROOT = Path(__file__).resolve().parents[1]/"library/historical"


def assets(root=ROOT):
    index = json.loads((root/"extended-index.json").read_text(encoding="utf-8"))
    for entry in index["assets"]:
        path = root/entry["file"]
        raw = path.read_bytes()
        if hashlib.sha256(raw).hexdigest() != entry["sha256"]:
            raise ValueError("Historical source hash mismatch: "+entry["file"])
        if entry["kind"] == "bitmap_font":
            yield entry["file"], specimen(raw, "WAP!"), entry["sha256"]
        elif entry["kind"] == "tilesheet":
            with Image.open(path) as im:
                rgb = im.convert("RGB")
                # Fixed coordinate crops, not inferred tile boundaries.
                for x, y in ((0, 0), (32, 16)):
                    box = (x, y, x+16, y+16)
                    yield f"{entry['file']}:{box}", rgb.crop(box), entry["sha256"]


def observations(im, seed):
    w, h = im.size
    extent = (w*4, h*5)
    clean = render(im, Model(extent))
    yield "clean", clean, 0
    rng = random.Random(seed)
    noise = clean.copy()
    noise.frombytes(bytes(max(0, min(255, v+rng.randint(-21, 21))) for v in clean.tobytes()))
    yield "noise", noise, 0
    yield "jpeg", render(im, Model(extent, jpeg_quality=47)), 0
    yield "lcd", render(im, Model(extent, lcd_pitch=(4, 5), lcd_phase=(1, 3),
                                 lcd_gain=.68, blur=.45, jpeg_quality=73)), 0
    yield "fractional", render(im, Model((round(w*3.6), round(h*4.3)),
                                         "bilinear", blur=.3, jpeg_quality=73)), 0
    yield "crop", render(im, Model(extent, crop=(1, 1, 0, 0))), 2


def native_metrics(truth, im):
    m = metrics(truth, im)
    den = 2*m["edge_tp"]+m["edge_fp"]+m["edge_fn"]
    return {"mae": m["abs_rgb_error"]/(3*m["pixels"]),
            "exact": m["exact"]/m["pixels"],
            "rare": m["rare_exact"]/m["rare_pixels"] if m["rare_pixels"] else None,
            "edge_f1": 2*m["edge_tp"]/den if den else None}


def benchmark(root=ROOT):
    rows = []
    for name, original, sha in assets(root):
        seed = int.from_bytes(hashlib.sha256(("E13-v1:"+name).encode()).digest()[:8], "big")
        for profile, obs, crop_budget in observations(original, seed):
            props = known_canvas(obs, original.size)
            prev = evaluate(obs, props)
            e12 = next(im for label, im, _ in props if label == prev["best_trial"])
            center = next(im for label, im, _ in props if label == "center:0")
            best, _, report = optimize(obs, original.size, crop_budget=crop_budget)
            rows.append(dict(asset=name, source_sha256=sha, profile=profile, status=report["status"],
                             center=native_metrics(original, center), e12=native_metrics(original, e12),
                             e13=native_metrics(original, best) if best is not None else None,
                             selected_model=report.get("best", {}).get("model")))
    summary = {}
    for profile in sorted({r["profile"] for r in rows}):
        cases = [r for r in rows if r["profile"] == profile]
        paired = [r for r in cases if r["e13"] is not None]
        summary[profile] = {"cases": len(cases), "paired": len(paired),
                            "ambiguous": sum(r["status"] == "ambiguous_raster" for r in cases),
                            "conditional": sum(r["status"] == "conditional_candidate" for r in cases)}
        for method in ("center", "e12", "e13"):
            summary[profile][method] = {}
            for key in ("mae", "exact", "rare", "edge_f1"):
                values = [r[method][key] for r in paired if r[method][key] is not None]
                summary[profile][method][key] = round(sum(values)/len(values), 5) if values else None
    return {"summary": summary, "cases": rows,
            "notice": "New historical source families, known dimensions, fixed crops. E12 baseline "
                      "has no crop search. Best ranked candidates scored even on ambiguity. "
                      "Truth never used for fitting; no physical LCD or independent noise trials."}


if __name__ == "__main__":
    print(json.dumps(benchmark(), indent=2))
