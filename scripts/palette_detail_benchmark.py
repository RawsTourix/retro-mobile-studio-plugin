"""E14: noncommercial research benchmark on disjoint J2ME source family.

No derived image files are exported. Only numerical metrics and source IDs.
"""
import hashlib
import json
import random
from pathlib import Path
from PIL import Image
from inverse_rendering import Model, render, known_canvas, evaluate
from joint_optimization import optimize
from palette_detail_recovery import recover
from joint_optimization_benchmark import native_metrics

ROOT=Path(__file__).resolve().parents[1]/"library/historical/research-only/lethalmetal"


def assets(root=ROOT):
    index=json.loads((root/"index.json").read_text(encoding="utf-8"))
    if index["collection"]["license"]!="CC-BY-NC-SA-4.0":
        raise ValueError("Expected research-only source")
    groups=[[],[],[]]
    for e in index["assets"]:
        m=e["metrics_first_frame"]
        w,h=m["native_size"]
        c=m["visible_rgb_colors"]
        if not (6<=min(w,h)<=max(w,h)<=48 and c>=2 and e["frames"]==1):
            continue
        groups[0 if c<=3 else 1 if c<=12 else 2].append(e)
    seen=set()
    for group in groups:
        count=0
        for e in sorted(group,key=lambda e:hashlib.sha256(("E14-v1:"+e["id"]).encode()).digest()):
            raw=(root/e["file"]).read_bytes()
            if hashlib.sha256(raw).hexdigest()!=e["sha256"]:
                raise ValueError("Source hash mismatch")
            with Image.open(root/e["file"]) as source:
                im=source.convert("RGBA")
                bg=Image.new("RGBA",im.size,"white")
                bg.alpha_composite(im)
                im=bg.convert("RGB")
            key=hashlib.sha256(str(im.size).encode()+im.tobytes()).hexdigest()
            if key in seen:
                continue
            seen.add(key)
            yield e["id"],im
            count+=1
            if count==4:
                break


def distortions(im,seed):
    w,h=im.size
    extent=(w*4,h*5)
    clean=render(im,Model(extent))
    yield "clean",clean
    rng=random.Random(seed)
    noise=clean.copy()
    noise.frombytes(bytes(max(0,min(255,v+rng.randint(-17,17))) for v in clean.tobytes()))
    yield "noise",noise
    yield "jpeg",render(im,Model(extent,jpeg_quality=51))
    yield "lcd",render(im,Model(extent,lcd_pitch=(4,5),lcd_phase=(2,1),lcd_gain=.7,blur=.55,jpeg_quality=68))
    yield "fractional",render(im,Model((round(w*3.8),round(h*4.6)),"bilinear",jpeg_quality=71))


def benchmark(root=ROOT):
    rows=[]
    for name,truth in assets(root):
        seed=int.from_bytes(hashlib.sha256(("E14-noise:"+name).encode()).digest()[:8],"big")
        for profile,obs in distortions(truth,seed):
            props=known_canvas(obs,truth.size)
            old=evaluate(obs,props)
            e12=next(im for label,im,_ in props if label==old["best_trial"])
            e13,_,_=optimize(obs,truth.size)
            e14,_,report=recover(obs,truth.size)
            rows.append(dict(asset=name,profile=profile,mode=report["mode"],
                             e12=native_metrics(truth,e12),e13=native_metrics(truth,e13),
                             e14=native_metrics(truth,e14)))
    summary={}
    for profile in sorted({r["profile"] for r in rows}):
        cases=[r for r in rows if r["profile"]==profile]
        summary[profile]={"cases":len(cases),"noise_mode":sum(r["mode"]=="bounded-noise-hypothesis" for r in cases)}
        for method in ("e12","e13","e14"):
            summary[profile][method]={}
            for k in ("mae","exact","rare","edge_f1"):
                values=[r[method][k] for r in cases if r[method][k] is not None]
                summary[profile][method][k]=round(sum(values)/len(values),5) if values else None
    return dict(summary=summary,cases=rows,notice="Known canvas. Later mirror of period project; per-asset originality unverified. "
                "Research only, CC BY-NC-SA 4.0, Stefan Dicu (2024); original Cyberninja art credited to Iulian Agapie. "
                "No derived graphics distributed. Related assets not independent sources. No oracle palette.")


if __name__=="__main__":
    print(json.dumps(benchmark(),indent=2))
