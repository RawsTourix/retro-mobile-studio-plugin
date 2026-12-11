"""Compose reviewed native-size pixel assets; no automatic resampling."""
import argparse
import hashlib
import io
import json
from pathlib import Path, PurePosixPath

from PIL import Image, ImageColor
from digitize_reference import dimensions, integers, IDENTIFIER

def asset_path(root,name):
    if not isinstance(name,str) or "\\" in name or ":" in name:
        raise ValueError("Invalid asset path")
    p=PurePosixPath(name)
    if p.is_absolute() or ".." in p.parts or not p.parts:
        raise ValueError("Asset must be relative to layout")
    path=root
    for part in p.parts:
        path=path/part
        if path.is_symlink():
            raise ValueError("Symlink assets not allowed")
    if not path.is_file():
        raise ValueError("Missing asset: "+name)
    return path

def compose(layout,root):
    root=Path(root)
    if layout.get("schema_version")!=1:
        raise ValueError("Unsupported layout schema")
    size=dimensions(layout["canvas"])
    bg=ImageColor.getcolor(layout["background"],"RGBA")
    if bg[3]!=255:
        raise ValueError("Page background must be opaque")
    canvas=Image.new("RGBA",size,bg)
    used=Image.new("1",size)
    seen=set()
    records=[]
    if not isinstance(layout["layers"],list) or not layout["layers"]:
        raise ValueError("At least one layer required")
    for layer in layout["layers"]:
        name=layer["id"]
        if not isinstance(name,str) or not IDENTIFIER.fullmatch(name) or name in seen:
            raise ValueError("Invalid or duplicate layer ID")
        seen.add(name)
        if layer.get("status") not in ("draft","reviewed"):
            raise ValueError("Layer status must be draft or reviewed")
        path=asset_path(root,layer["file"])
        raw=path.read_bytes()
        with Image.open(io.BytesIO(raw)) as im:
            if getattr(im,"n_frames",1)!=1 or im.width*im.height>2_000_000:
                raise ValueError("Expected one small native raster")
            sprite=im.convert("RGBA")
        if not integers(layer["xy"],2) or not integers(layer["size"],2):
            raise ValueError("Integer position and explicit size required")
        if tuple(layer["size"])!=sprite.size:
            raise ValueError("Asset size mismatch; no resizing: "+name)
        x,y=layer["xy"]
        w,h=sprite.size
        if x<0 or y<0 or x+w>size[0] or y+h>size[1]:
            raise ValueError("Layer clips canvas: "+name)
        alpha=sprite.getchannel("A")
        if not set(alpha.getdata())<={0,255}:
            raise ValueError("Partial alpha forbidden; choose explicit pixels")
        mask=alpha.convert("1")
        from PIL import ImageChops
        overlap=ImageChops.logical_and(used.crop((x,y,x+w,y+h)),mask).getbbox()
        if overlap and layer.get("allow_overlap") is not True:
            raise ValueError("Unapproved pixel overlap: "+name)
        canvas.alpha_composite(sprite,(x,y))
        used.paste(1,(x,y,x+w,y+h),mask)
        records.append({"id":name,"file":layer["file"],"xy":[x,y],"size":[w,h],
                        "status":layer["status"],"sha256":hashlib.sha256(raw).hexdigest(),
                        "overlap":bool(overlap)})
    return canvas,{"schema_version":1,"canvas":list(size),"layers":records,
                   "status":"draft" if any(r["status"]=="draft" for r in records) else "reviewed_layers",
                   "warning":"Composition verifies geometry only, not visual fidelity or real WML behavior."}

def render(layout_path,out):
    layout_path,out=Path(layout_path),Path(out)
    if out.exists():
        raise FileExistsError("Choose a new output directory")
    raw=layout_path.read_bytes()
    image,report=compose(json.loads(raw),layout_path.parent)
    report["layout_sha256"]=hashlib.sha256(raw).hexdigest()
    out.mkdir(parents=True,exist_ok=False)
    image.save(out/"page.png")
    image.resize((image.width*4,image.height*4),Image.Resampling.NEAREST).save(out/"preview-4x.png")
    (out/"report.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
    return report

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--layout",required=True,type=Path)
    p.add_argument("--out-dir",required=True,type=Path)
    args=p.parse_args()
    print(json.dumps(render(args.layout,args.out_dir),indent=2))

if __name__=="__main__":
    main()
