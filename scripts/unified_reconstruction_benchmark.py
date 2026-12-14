"""E15 benchmark: new J2ME IDs and synthetic mixed-degradation controls.

The J2ME snapshot is noncommercial research only; report metrics, not images.
"""
import hashlib
import json
import random
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from inverse_rendering import Model, render, known_canvas, evaluate, raster_id
from joint_optimization import optimize
from palette_detail_recovery import recover
from palette_detail_benchmark import ROOT, assets as e14_assets
from joint_optimization_benchmark import native_metrics
from unified_reconstruction import reconstruct


def historical(root=ROOT):
    old=list(e14_assets(root))
    excluded={name for name,_ in old}
    seen={raster_id(im) for _,im in old}
    index=json.loads((root/"index.json").read_text(encoding="utf-8"))
    if index["collection"]["license"]!="CC-BY-NC-SA-4.0":
        raise ValueError("Expected research-only collection")
    groups=[[],[],[]]
    for e in index["assets"]:
        m=e["metrics_first_frame"]
        w,h=m["native_size"]
        c=m["visible_rgb_colors"]
        if e["id"] in excluded or e["frames"]!=1 or not (6<=min(w,h)<=max(w,h)<=48 and c>=2):
            continue
        groups[0 if c<=3 else 1 if c<=12 else 2].append(e)
    for group in groups:
        n=0
        for e in sorted(group,key=lambda e:hashlib.sha256(("E15-v1:"+e["id"]).encode()).digest()):
            raw=(root/e["file"]).read_bytes()
            if hashlib.sha256(raw).hexdigest()!=e["sha256"]:
                raise ValueError("Source hash mismatch")
            with Image.open(root/e["file"]) as source:
                fg=source.convert("RGBA")
                im=Image.new("RGBA",fg.size,"white")
                im.alpha_composite(fg)
                im=im.convert("RGB")
            sha=raster_id(im)
            if sha in seen:
                continue
            seen.add(sha)
            yield e["id"],im
            n+=1
            if n==2:
                break


def synthetic():
    for kind in ("dither-ramp","thin-shapes","rare-accent","mixed-structure"):
        im=Image.new("RGB",(24,24),(210,230,240))
        d=ImageDraw.Draw(im)
        if kind=="dither-ramp":
            for y in range(24):
                for x in range(24):
                    k=70+x*5
                    im.putpixel((x,y),(k,k+((x+y)%2)*5,180))
        elif kind=="thin-shapes":
            d.ellipse((2,2,21,15),outline=(40,60,100))
            d.line((1,23,23,1),fill=(100,20,30))
            d.rectangle((3,18,8,21),outline=(20,160,90))
        elif kind=="rare-accent":
            d.rectangle((2,2,20,20),fill=(105,130,155))
            d.point((4,4),fill=(110,133,156))
            d.point((17,17),fill=(250,40,20))
        else:
            for y in range(8):
                for x in range(24):
                    if (x+y)%2:
                        im.putpixel((x,y),(90,120,180))
            d.arc((1,8,22,23),180,360,fill=(240,60,30),width=2)
            d.arc((4,11,19,23),180,360,fill=(230,180,50),width=1)
            d.ellipse((8,15,15,21),fill=(255,255,255))
        yield "synthetic:"+kind,im


def observations(im,seed):
    w,h=im.size
    extent=(w*4,h*5)
    clean=render(im,Model(extent))
    yield "clean",clean
    rng=random.Random(seed)
    noise=clean.copy()
    noise.frombytes(bytes(max(0,min(255,v+rng.randint(-15,15))) for v in clean.tobytes()))
    yield "noise",noise
    jpeg=render(im,Model(extent,jpeg_quality=49))
    yield "jpeg",jpeg
    lcd=render(im,Model(extent,lcd_pitch=(4,5),lcd_phase=(1,2),lcd_gain=.65,blur=.5,jpeg_quality=67))
    yield "lcd",lcd
    yield "fractional",render(im,Model((round(w*3.6),round(h*4.4)),"bilinear",jpeg_quality=72))
    mixed=noise.copy()
    x=extent[0]//2
    mixed.paste(lcd.crop((x,0,extent[0],extent[1])),(x,0))
    yield "mixed",mixed


def benchmark(root=ROOT):
    rows=[]
    for name,truth in [*historical(root),*synthetic()]:
        seed=int.from_bytes(hashlib.sha256(("E15:"+name).encode()).digest()[:8],"big")
        for profile,obs in observations(truth,seed):
            props=known_canvas(obs,truth.size)
            old=evaluate(obs,props)
            e12=next(im for label,im,_ in props if label==old["best_trial"])
            e13,_,_=optimize(obs,truth.size)
            e14,_,_=recover(obs,truth.size)
            e15,_,uncertainty,_,report=reconstruct(obs,truth.size)
            wrong=np.any(np.asarray(truth)!=np.asarray(e15),axis=2)
            marked=np.asarray(uncertainty)>0
            rows.append(dict(asset=name,profile=profile,family=report["family"],
                edits=len(report["local_edits"]),e12=native_metrics(truth,e12),
                e13=native_metrics(truth,e13),e14=native_metrics(truth,e14),e15=native_metrics(truth,e15),
                marked=int(marked.sum()),wrong=int(wrong.sum()),marked_wrong=int((marked&wrong).sum()),
                pixels=int(wrong.size)))
    summary={}
    for profile in sorted({r["profile"] for r in rows}):
        cases=[r for r in rows if r["profile"]==profile]
        s=dict(cases=len(cases),edits=sum(r["edits"] for r in cases),
               noise_mode=sum(r["family"]=="bounded-noise-hypothesis" for r in cases))
        for method in ("e12","e13","e14","e15"):
            s[method]={}
            for k in ("mae","exact","rare","edge_f1"):
                vals=[r[method][k] for r in cases if r[method][k] is not None]
                s[method][k]=round(sum(vals)/len(vals),5) if vals else None
        sums={k:sum(r[k] for r in cases) for k in ("marked","wrong","marked_wrong","pixels")}
        s["disagreement_fraction"]=round(sums["marked"]/sums["pixels"],5)
        s["wrong_pixel_coverage"]=round(sums["marked_wrong"]/sums["wrong"],5) if sums["wrong"] else None
        summary[profile]=s
    return dict(summary=summary,cases=rows,notice="Six new J2ME raster IDs excluding E14 and exact raster duplicates; "
                "same source family, not independent provenance. Four new procedural rasters. "
                "CC BY-NC-SA 4.0 research corpus; no derived images distributed. Known canvas. "
                "Disagreement is not confidence or an error bound; mixed corruption not modeled explicitly.")


if __name__=="__main__":
    print(json.dumps(benchmark(),indent=2))
