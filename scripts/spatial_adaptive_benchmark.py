"""E16: held-out asset IDs and new mixed spatial corruption experiments."""
import hashlib
import json
import random
import numpy as np
from PIL import Image, ImageDraw
from inverse_rendering import Model, render, raster_id
from palette_detail_benchmark import ROOT, assets as e14_assets
from unified_reconstruction_benchmark import historical as e15_assets
from unified_reconstruction import reconstruct
from joint_optimization_benchmark import native_metrics
from spatial_adaptive_reconstruction import spatial_reconstruct


def historical(root=ROOT):
    old=[*e14_assets(root),*e15_assets(root)]
    excluded={name for name,_ in old}
    seen={raster_id(im) for _,im in old}
    data=json.loads((root/"index.json").read_text(encoding="utf-8"))
    if data["collection"]["license"]!="CC-BY-NC-SA-4.0":
        raise ValueError("Expected research-only corpus")
    count=0
    for e in sorted(data["assets"],key=lambda e:hashlib.sha256(("E16-v1:"+e["id"]).encode()).digest()):
        m=e["metrics_first_frame"]
        w,h=m["native_size"]
        if e["id"] in excluded or e["frames"]!=1 or not 12<=min(w,h)<=max(w,h)<=48 or m["visible_rgb_colors"]<2:
            continue
        path=root/e["file"]
        if hashlib.sha256(path.read_bytes()).hexdigest()!=e["sha256"]:
            raise ValueError("Source hash mismatch")
        with Image.open(path) as source:
            fg=source.convert("RGBA")
            im=Image.new("RGBA",fg.size,"white")
            im.alpha_composite(fg)
            im=im.convert("RGB")
        sha=raster_id(im)
        if sha in seen:
            continue
        seen.add(sha)
        yield e["id"],im
        count+=1
        if count==4:
            break


def synthetic():
    for name in ("diagonal-contours","low-contrast-dither","isolated-marks","nonlinear-ramp"):
        im=Image.new("RGB",(24,24),(208,224,237))
        d=ImageDraw.Draw(im)
        if name=="diagonal-contours":
            d.polygon([(2,3),(19,5),(21,19),(7,21)],fill=(232,174,81),outline=(55,44,72))
            d.line((2,21,22,2),fill=(48,100,133))
            d.ellipse((8,8,15,15),outline=(235,240,245))
        elif name=="low-contrast-dither":
            for y in range(24):
                for x in range(24):
                    q=((x%3)+2*(y%2))%3
                    im.putpixel((x,y),(128+q*3,175+q*2,203+q*3))
            d.rectangle((3,3,13,17),outline=(38,75,109))
        elif name=="isolated-marks":
            d.rectangle((2,2,21,21),fill=(165,184,214))
            for x,y,c in [(4,7,(169,188,218)),(18,8,(240,70,60)),(9,17,(240,70,60)),(17,18,(0,0,0))]:
                d.point((x,y),fill=c)
            d.line((1,12,22,12),fill=(225,231,240))
        else:
            for y in range(24):
                for x in range(24):
                    p=round(90+120*(x/23)**2)
                    im.putpixel((x,y),(p,min(255,p+25),210-y*3))
            d.arc((3,2,21,22),20,280,fill=(248,242,197),width=1)
        yield "synthetic:"+name,im


def observations(im,seed):
    w,h=im.size
    extent=(w*4,h*5)
    clean=render(im,Model(extent))
    yield "clean",clean
    rng=random.Random(seed)
    noise=clean.copy()
    noise.frombytes(bytes(max(0,min(255,v+rng.randint(-16,16))) for v in clean.tobytes()))
    yield "noise",noise
    yield "jpeg",render(im,Model(extent,jpeg_quality=52))
    lcd=render(im,Model(extent,lcd_pitch=(4,5),lcd_phase=(2,3),lcd_gain=.62,blur=.45,jpeg_quality=72))
    yield "lcd",lcd
    mixed=noise.copy()
    x=(w//2)*4
    mixed.paste(lcd.crop((x,0,extent[0],extent[1])),(x,0))
    yield "mixed_vertical",mixed
    mixed=noise.copy()
    y=(h//4)*5
    mixed.paste(lcd.crop((0,y,extent[0],extent[1])),(0,y))
    yield "mixed_offset",mixed


def benchmark(root=ROOT):
    rows=[]
    for name,truth in [*historical(root),*synthetic()]:
        seed=int.from_bytes(hashlib.sha256(("E16:"+name).encode()).digest()[:8],"big")
        for profile,obs in observations(truth,seed):
            base=reconstruct(obs,truth.size)
            result,_,spread,bias,rep=spatial_reconstruct(obs,truth.size,baseline=base)
            wrong=np.any(np.asarray(truth)!=np.asarray(result),axis=2)
            marked=np.asarray(spread)>0
            bias_mark=np.asarray(bias)>=4
            rows.append(dict(asset=name,profile=profile,split=rep["split"],
                regions=len(rep["regions"]),changed=rep["changed_pixels"],
                e15=native_metrics(truth,base[0]),e16=native_metrics(truth,result),
                wrong=int(wrong.sum()),marked_wrong=int((wrong&marked).sum()),
                bias_wrong=int((wrong&bias_mark).sum()),bias_marked=int(bias_mark.sum()),
                pixels=int(wrong.size)))
    summary={}
    for profile in sorted({r["profile"] for r in rows}):
        cases=[r for r in rows if r["profile"]==profile]
        s=dict(cases=len(cases),splits=sum(r["split"] for r in cases),
               changed=sum(r["changed"] for r in cases),
               improved=sum(r["e16"]["mae"]<r["e15"]["mae"]-1e-9 for r in cases),
               worsened=sum(r["e16"]["mae"]>r["e15"]["mae"]+1e-9 for r in cases))
        for method in ("e15","e16"):
            s[method]={}
            for key in ("mae","exact","rare","edge_f1"):
                vals=[r[method][key] for r in cases if r[method][key] is not None]
                s[method][key]=round(sum(vals)/len(vals),5) if vals else None
        wrong=sum(r["wrong"] for r in cases)
        s["disagreement_coverage"]=round(sum(r["marked_wrong"] for r in cases)/wrong,5) if wrong else None
        s["bias_coverage"]=round(sum(r["bias_wrong"] for r in cases)/wrong,5) if wrong else None
        s["bias_marked_fraction"]=round(sum(r["bias_marked"] for r in cases)/sum(r["pixels"] for r in cases),5)
        summary[profile]=s
    return dict(summary=summary,cases=rows,notice="Four new historical IDs excluding E14/E15 and exact raster duplicates, same provenance family. "
                "Four new synthetic patterns. Known canvas, simulated piecewise corruption, no private WAP input. "
                "Bias threshold 4 diagnostic only; no calibrated confidence or true region boundaries inferred.")


if __name__=="__main__":
    print(json.dumps(benchmark(),indent=2))
