"""Prepare measured reference crops without pretending to recover native pixels."""
import argparse
import hashlib
import json
import re
from pathlib import Path

from PIL import Image
from retro import rectify
from grid import analyze

MAX_PIXELS = 2_000_000
IDENTIFIER = re.compile(r"[a-z][a-z0-9_-]{0,63}")

def integers(values, length):
    return isinstance(values,list) and len(values)==length and all(type(x) is int for x in values)

def dimensions(value):
    if not integers(value,2) or min(value)<1 or value[0]*value[1]>MAX_PIXELS:
        raise ValueError("Invalid dimensions")
    return tuple(value)

def validate_regions(regions,size):
    if not isinstance(regions,list) or not regions:
        raise ValueError("Specify at least one measured region")
    seen=set()
    for item in regions:
        name=item["id"]
        box=item["box_xyxy"]
        if not isinstance(name,str) or not IDENTIFIER.fullmatch(name) or name in seen:
            raise ValueError("Invalid or duplicate region ID")
        seen.add(name)
        if not integers(box,4):
            raise ValueError("Region box must contain four integer coordinates")
        x,y,r,b=box
        if not (0<=x<r<=size[0] and 0<=y<b<=size[1]):
            raise ValueError("Region outside reference frame: "+name)

def prepare(source,spec,out):
    source,out=Path(source),Path(out)
    if out.exists():
        raise FileExistsError("Choose a new output directory")
    raw=source.read_bytes()
    import io
    with Image.open(io.BytesIO(raw)) as im:
        if getattr(im,"n_frames",1)!=1 or im.width*im.height>MAX_PIXELS:
            raise ValueError("Select a single reference frame of <=2 million pixels")
        frame=im.convert("RGBA")
    original_size=list(frame.size)
    if spec.get("source_size")!=original_size:
        raise ValueError("Measured source size does not match input")
    transform=spec.get("rectification")
    if transform is not None:
        size=dimensions(transform["size"])
        corners=transform["corners"]
        if not isinstance(corners,list) or len(corners)!=4:
            raise ValueError("Four corners required (UL, UR, LR, LL)")
        if not all(integers(p,2) and 0<=p[0]<frame.width and 0<=p[1]<frame.height for p in corners):
            raise ValueError("Invalid source corner coordinates")
        cross=[]
        for i in range(4):
            a,b,c=(corners[(i+j)%4] for j in range(3))
            cross.append((b[0]-a[0])*(c[1]-b[1])-(b[1]-a[1])*(c[0]-b[0]))
        if not all(v>0 for v in cross):
            raise ValueError("Corners must form a convex clockwise quadrilateral")
        frame=rectify(frame,[v for p in corners for v in p],size)
    validate_regions(spec["regions"],frame.size)
    target=dimensions(spec["target_size"])
    records=[]
    crops=[]
    for item in spec["regions"]:
        crop=frame.crop(item["box_xyxy"])
        report=analyze(crop)
        name=item["id"]
        records.append({"id":name,"box_xyxy":item["box_xyxy"],"crop":"crops/"+name+".png",
                        "grid_report":report,"status":"reference_only"})
        crops.append((name,crop))
    result={"schema_version":1,"source_sha256":hashlib.sha256(raw).hexdigest(),
            "source_size":original_size,"frame_size":list(frame.size),
            "rectification":transform,"target_size":list(target),
            "regions":records,"status":"analysis_only",
            "warning":"Crops and grid hypotheses are not reconstructed sprites. Target size is a design constraint, not an inferred native resolution."}
    out.mkdir(parents=True,exist_ok=False)
    (out/"crops").mkdir()
    frame.save(out/"reference-frame.png")
    for name,crop in crops:
        crop.save(out/"crops"/(name+".png"))
    (out/"analysis.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
    return result

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--input",required=True,type=Path)
    p.add_argument("--spec",required=True,type=Path)
    p.add_argument("--out-dir",required=True,type=Path)
    args=p.parse_args()
    result=prepare(args.input,json.loads(args.spec.read_text(encoding="utf-8")),args.out_dir)
    print(json.dumps(result,indent=2))

if __name__=="__main__":
    main()
