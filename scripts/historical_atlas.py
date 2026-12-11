"""Study licensed historical PNGs, preserving their original bytes and alpha."""
import argparse
import base64
import hashlib
import io
import json
import re
from collections import Counter
from pathlib import Path

from PIL import Image, ImageDraw

CORPUS = Path(__file__).resolve().parents[1]/"assets/historical/silk-1-3.json"
ID = re.compile(r"[a-z][a-z0-9-]{0,63}")

def load(path=CORPUS):
    obj=json.loads(Path(path).read_text(encoding="utf-8"))
    c=obj["collection"]
    if obj.get("schema_version")!=1 or c.get("license")!="CC-BY-2.5":
        raise ValueError("Unsupported corpus or license")
    if not all(c.get(k) for k in ("creator","original_source","mirror","revision","license_url","license_evidence")):
        raise ValueError("Incomplete attribution")
    if not re.fullmatch(r"[0-9a-f]{40}",c["revision"]):
        raise ValueError("Expected pinned revision")
    result=[]
    seen=set()
    for entry in obj["assets"]:
        ident=entry["id"]
        if not ID.fullmatch(ident) or ident in seen:
            raise ValueError("Invalid or duplicate asset ID")
        seen.add(ident)
        raw=base64.b64decode(entry["data_base64"],validate=True)
        if len(raw)>65536:
            raise ValueError("Asset exceeds corpus budget")
        git_sha=hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
        if git_sha!=entry["git_blob_sha1"]:
            raise ValueError("Upstream blob hash mismatch: "+ident)
        with Image.open(io.BytesIO(raw)) as im:
            if im.format!="PNG" or im.size!=(16,16) or list(im.size)!=entry["expected_size"] or getattr(im,"n_frames",1)!=1:
                raise ValueError("Unexpected native PNG: "+ident)
            sprite=im.convert("RGBA")
        meta={k:v for k,v in entry.items() if k!="data_base64"}
        meta.update(collection=c["id"],creator=c["creator"],license=c["license"],
                    original_source=c["original_source"],revision=c["revision"],
                    source_url=c["mirror"]+"/blob/"+c["revision"]+"/"+entry["upstream_path"],
                    license_url=c["license_url"],license_evidence=c["license_evidence"],
                    evidence=c["evidence"],era=c["era"],platform=c["platform"],
                    sha256=hashlib.sha256(raw).hexdigest(),bytes=len(raw))
        result.append((meta,raw,sprite))
    return c,result

def metrics(image):
    im=image.convert("RGBA")
    pixels=list(im.getdata())
    visible=[p for p in pixels if p[3]>0]
    colors=Counter(p[:3] for p in visible)
    alpha=Counter(p[3] for p in pixels)
    bounds=im.getchannel("A").getbbox()
    return {"native_size":list(im.size),"visible_bounds_xyxy":list(bounds) if bounds else None,
            "visible_pixels":len(visible),"transparent_pixels":alpha[0],
            "opaque_pixels":alpha[255],"partial_alpha_pixels":sum(n for a,n in alpha.items() if 0<a<255),
            "visible_rgb_colors":len(colors),"visible_rgba_colors":len(set(visible)),
            "palette":[{"rgb":list(rgb),"count":n} for rgb,n in sorted(colors.items(),key=lambda p:(-p[1],p[0]))],
            "alpha_histogram":{str(a):n for a,n in sorted(alpha.items())}}

def select(records,category=None,size=None,limit=6):
    if size is not None and (len(size)!=2 or any(type(n) is not int or n<1 for n in size)):
        raise ValueError("Expected positive target dimensions")
    if not 1<=limit<=100:
        raise ValueError("Limit must be 1..100")
    candidates=[]
    for meta,raw,im in records:
        if category and meta["category"].casefold()!=category.casefold():
            continue
        w,h=im.size
        delta=abs(w-size[0])+abs(h-size[1]) if size else 0
        candidates.append((delta,meta["id"],meta,raw,im))
    return [(m,raw,im) for _,_,m,raw,im in sorted(candidates,key=lambda p:p[:2])[:limit]]

def build_atlas(collection,records,out,zoom=6):
    if not records:
        raise ValueError("No matching samples")
    if not 1<=zoom<=12:
        raise ValueError("Zoom must be 1..12")
    out=Path(out)
    if out.exists():
        raise FileExistsError("Choose a new output directory")
    out.mkdir(parents=True,exist_ok=False)
    (out/"originals").mkdir()
    tile=16*zoom
    cell_w=max(150,2*tile+24)
    cell_h=tile+54
    cols=min(3,len(records))
    rows=(len(records)+cols-1)//cols
    sheet=Image.new("RGB",(max(460,cols*cell_w),rows*cell_h+52),"#f0f0f0")
    draw=ImageDraw.Draw(sheet)
    draw.text((8,6),"Silk icon set 1.3 / Mark James / CC BY 2.5",fill="#222222")
    draw.text((8,22),"Historical web icons - not Nokia system graphics",fill="#222222")
    items=[]
    for i,(meta,raw,im) in enumerate(records):
        name=meta["id"]
        (out/"originals"/(name+".png")).write_bytes(raw)
        x=(i%cols)*cell_w+8
        y=(i//cols)*cell_h+42
        large=im.resize((tile,tile),Image.Resampling.NEAREST)
        for j,bg in enumerate(("#f7f7ff","#383b48")):
            panel=Image.new("RGBA",large.size,bg)
            panel.alpha_composite(large)
            sheet.paste(panel.convert("RGB"),(x+j*(tile+8),y))
        draw.text((x,y+tile+4),name,fill="#222222")
        m=metrics(im)
        draw.text((x,y+tile+19),f"16x16 / {m['visible_rgb_colors']} RGB colors",fill="#222222")
        items.append(dict(meta,analysis=m,original="originals/"+name+".png"))
    sheet.save(out/"atlas.png")
    report={"collection":collection,"assets":items,"preview_zoom":zoom,
            "notice":"Original PNGs unchanged. Preview uses nearest-neighbor and two backgrounds. Partial alpha may be present; not directly GIF-ready. Do not infer historical authenticity from counts alone."}
    (out/"index.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
    (out/"ATTRIBUTION.txt").write_text(
        "Silk icon set 1.3 by Mark James\n"+collection["original_source"]+"\n"+
        collection["license_url"]+"\n"+collection["mirror"]+"/tree/"+collection["revision"]+
        "\nOriginal PNG bytes unchanged; atlas previews composited onto backgrounds.\n",encoding="utf-8")
    return report

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--category")
    p.add_argument("--size",nargs=2,type=int)
    p.add_argument("--limit",type=int,default=6)
    p.add_argument("--out-dir",type=Path,required=True)
    p.add_argument("--zoom",type=int,default=6)
    args=p.parse_args()
    c,records=load()
    chosen=select(records,args.category,args.size,args.limit)
    report=build_atlas(c,chosen,args.out_dir,args.zoom)
    print(json.dumps({"assets":len(report["assets"]),"output":str(args.out_dir),
                      "categories":[m["category"] for m in report["assets"]]},indent=2))

if __name__=="__main__":
    main()
