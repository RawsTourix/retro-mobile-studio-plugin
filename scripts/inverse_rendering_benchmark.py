"""Independent synthetic E12 benchmark; true raster never supplied to candidate generation."""
import hashlib
import json
import random
from PIL import Image, ImageDraw
from inverse_rendering import Model, render, evaluate, known_canvas
from reconstruction_benchmark import metrics


def fixtures():
    # New fixtures, not the E09 synthetic set. Distinct colors, small features,
    # periodic native art, asymmetric geometry, and smooth/stepped transitions.
    for kind in ("cloud", "nested-arcs", "stipple", "stairs", "letters", "stripes", "gradient", "mixed"):
        im = Image.new("RGB", (19, 17), (242, 230, 207))
        d = ImageDraw.Draw(im)
        if kind == "cloud":
            for box in ((2, 7, 9, 13), (5, 4, 12, 12), (10, 7, 16, 13)):
                d.ellipse(box, fill=(95, 170, 220))
            d.rectangle((4, 11, 15, 13), fill=(95, 170, 220))
        elif kind == "nested-arcs":
            for i, color in enumerate(("#aa3355", "#f4a156", "#eedf80", "#50a690")):
                d.arc((i*2, i*2, 34-i*2, 30-i*2), 180, 270, fill=color, width=1)
        elif kind == "stipple":
            im.putdata([(25, 90, 120) if (x*7+y*3)%11 < x//2 else (210, 225, 220)
                        for y in range(17) for x in range(19)])
        elif kind == "stairs":
            for x in range(19):
                d.line((x, 15-x//2, x, 16), fill=(60, 44, 145))
            d.point((3, 2), fill=(240, 15, 15))
        elif kind == "letters":
            for i, rows in enumerate(("110/101/110/101/101", "111/010/010/010/111", "101/101/111/101/101")):
                for y, row in enumerate(rows.split("/")):
                    for x, v in enumerate(row):
                        if v == "1":
                            d.point((2+i*5+x, 5+y), fill=(25, 40, 80))
        elif kind == "stripes":
            im.putdata([(70, 80, 90) if x%4 == 0 or y%5 == 0 else (215, 225, 235)
                        for y in range(17) for x in range(19)])
        elif kind == "gradient":
            im.putdata([(30+x*9, 20+y*11, 100+(x+y)//2) for y in range(17) for x in range(19)])
        else:
            d.polygon(((1, 2), (16, 5), (12, 15), (4, 12)), fill=(80, 155, 95))
            d.line((2, 2, 15, 5), fill=(25, 40, 70))
            d.point((9, 7), fill=(250, 10, 70))
        yield kind, im


def distortions(im, seed):
    w, h = im.size
    extent = (4*w, 6*h)
    clean = render(im, Model(extent))
    yield "clean", clean
    rng = random.Random(seed)
    noisy = clean.copy()
    noisy.frombytes(bytes(max(0, min(255, v+rng.randint(-19, 19))) for v in clean.tobytes()))
    yield "noise", noisy
    yield "jpeg", render(im, Model(extent, jpeg_quality=43))
    yield "lcd", render(im, Model(extent, lcd_pitch=(4, 6), lcd_phase=(1, 2),
                                 lcd_gain=.64, blur=.45, jpeg_quality=72))
    yield "fractional", render(im, Model((round(w*3.7), round(h*4.4)),
                                         "bilinear", jpeg_quality=74))


def benchmark():
    rows = []
    for kind, original in fixtures():
        seed = int.from_bytes(hashlib.sha256(("E12-v1:"+kind).encode()).digest()[:8], "big")
        for profile, obs in distortions(original, seed):
            proposals = known_canvas(obs, original.size)
            report = evaluate(obs, proposals)
            selected = next(im for name, im, _ in proposals if name == report["best_trial"])
            baseline = next(im for name, im, _ in proposals if name == "center:0")
            unique = {name.split(":")[0]: im for name, im, _ in proposals}
            def native_mae(im):
                m = metrics(original, im)
                return m["abs_rgb_error"]/(3*m["pixels"])
            rows.append(dict(kind=kind, profile=profile, status=report["status"],
                             selected_mae=native_mae(selected), center_mae=native_mae(baseline),
                             oracle_candidate_mae=min(native_mae(im) for im in unique.values()),
                             exact=selected.tobytes() == original.tobytes(),
                             selected=report["best_trial"]))
    summary = {}
    for profile in sorted({r["profile"] for r in rows}):
        subset = [r for r in rows if r["profile"] == profile]
        summary[profile] = {
            "cases": len(subset),
            "preferred": sum(r["status"] == "preferred_candidate" for r in subset),
            "ambiguous": sum(r["status"] == "ambiguous_raster" for r in subset),
            "unsupported": sum(r["status"] == "unsupported" for r in subset),
            "no_raster_competition": sum(r["status"] == "no_raster_competition" for r in subset),
            "exact_best": sum(r["exact"] for r in subset),
            **{k: round(sum(r[k] for r in subset)/len(subset), 4)
               for k in ("selected_mae", "center_mae", "oracle_candidate_mae")}
        }
    return {"summary": summary, "cases": rows,
            "notice": "Known canvas, new synthetic assets, same broad degradation families; "
                      "oracle used only for scoring, best trial reported even on abstention."}


if __name__ == "__main__":
    print(json.dumps(benchmark(), indent=2))
