"""Materialize and inspect historically dated bitmap fonts and tiles.

Only explicit, reviewed catalog entries are fetched. No upstream code runs.
"""
import argparse
import hashlib
import io
import json
import re
import urllib.request
from pathlib import Path
from PIL import Image
from historical_atlas import metrics

ROOT=Path(__file__).resolve().parents[1]
SPEC=ROOT/"references/historical/extended-collections.json"
MAX_BYTES=4*1024*1024

def bdf_parse(raw):
    text=raw.decode("ascii")
    if not text.startswith("STARTFONT 2.1") or not text.rstrip().endswith("ENDFONT"):
        raise ValueError("Expected BDF 2.1")
    box=re.search(r"^FONTBOUNDINGBOX (\d+) (\d+) (-?\d+) (-?\d+)$",text,re.M)
    count=re.search(r"^CHARS (\d+)$",text,re.M)
    if not box or not count:raise ValueError("Missing font metrics")
    cell=tuple(map(int,box.groups()))
    if not (1<=cell[0]<=64 and 1<=cell[1]<=64):raise ValueError("Cell outside bounds")
    glyphs={}
    blocks=re.findall(r"^STARTCHAR [^\n]+\n(.*?)^ENDCHAR\s*$",text,re.M|re.S)
    if len(blocks)!=int(count.group(1)):raise ValueError("Glyph count mismatch")
    for block in blocks:
        enc=re.search(r"^ENCODING (-?\d+)(?: \d+)?$",block,re.M)
        bb=re.search(r"^BBX (\d+) (\d+) (-?\d+) (-?\d+)$",block,re.M)
        adv=re.search(r"^DWIDTH (-?\d+) (-?\d+)$",block,re.M)
        if not enc or not bb or not adv or "\nBITMAP\n" not in block:raise ValueError("Invalid glyph")
        n=int(enc.group(1));w,h,x,y=map(int,bb.groups())
        rows=block.split("\nBITMAP\n",1)[1].split()
        if len(rows)!=h or w>64 or h>64 or any(not re.fullmatch(r"[0-9A-Fa-f]+",r) or len(r)!=2*((w+7)//8) for r in rows):
            raise ValueError("Invalid glyph bitmap")
        if n<0:continue
        if n in glyphs:raise ValueError("Duplicate encoding")
        glyphs[n]={"box":(w,h,x,y),"advance":tuple(map(int,adv.groups())),"rows":rows}
    return cell,glyphs

def verify_font(entry,raw):
    sha=hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
    if sha!=entry["git_blob_sha1"]:raise ValueError("Font blob mismatch")
    text=raw.decode("ascii")
    if not re.search(r'^COPYRIGHT "Public domain[^"\n]*"$',text,re.M):
        raise ValueError("Missing public domain notice")
    cell,glyphs=bdf_parse(raw)
    if list(cell[:2])!=entry["cell"]:raise ValueError("Unexpected font cell")
    return {"native_cell":list(cell[:2]),"glyph_count":len(glyphs),
            "ascii_printable":sum(i in glyphs for i in range(32,127)),
            "cyrillic_basic":sum(i in glyphs for i in range(0x410,0x450)),
            "contains_yo":0x401 in glyphs and 0x451 in glyphs}

def specimen(raw,text):
    cell,glyphs=bdf_parse(raw)
    w,h,xoff,yoff=cell
    positions=[];pen=0
    for char in text:
        glyph=glyphs.get(ord(char))
        if glyph is None:raise ValueError("Missing glyph: "+repr(char))
        gw,gh,gx,gy=glyph["box"]
        advance,dy=glyph["advance"]
        if dy!=0 or advance<0:raise ValueError("Unsupported glyph advance")
        positions.append((pen,glyph));pen+=advance
    if pen<1 or pen>4096:raise ValueError("Specimen width outside bounds")
    im=Image.new("RGB",(pen,h),"#ffffff")
    for pen,glyph in positions:
        gw,gh,gx,gy=glyph["box"]
        for row,bits in enumerate(glyph["rows"]):
            v=int(bits,16)
            for col in range(gw):
                if v & (1<<(8*((gw+7)//8)-1-col)):
                    xx=pen+gx+col;yy=h+yoff-gy-gh+row
                    if not (0<=xx<im.width and 0<=yy<h):raise ValueError("Glyph ink clips specimen")
                    im.putpixel((xx,yy),(0,0,0))
    return im

def fetch(url):
    if not url.startswith(("https://raw.githubusercontent.com/IT-Studio-Rech/bdf-fonts/","https://opengameart.org/sites/default/files/")):
        raise ValueError("URL outside reviewed sources")
    request=urllib.request.Request(url,headers={"User-Agent":"RetroMobileStudio historical research"})
    with urllib.request.urlopen(request,timeout=45) as r:raw=r.read(MAX_BYTES+1)
    if len(raw)>MAX_BYTES:raise ValueError("File too large")
    return raw

def materialize(root,spec=SPEC,fetcher=fetch):
    root=Path(root)
    data=json.loads(Path(spec).read_text(encoding="utf-8"))
    if data["schema_version"]!=1:raise ValueError("Unknown catalog")
    entries=[]
    if (root/"extended-index.json").exists():raise FileExistsError("Extended index already exists")
    for e in data["fonts"]+data["tiles"]:
        rel=Path(e["file"])
        if rel.is_absolute() or ".." in rel.parts or (root/rel).exists():
            raise ValueError("Unsafe or existing output path")
        raw=fetcher(e["url"])
        if e["kind"]=="bitmap_font":
            m=verify_font(e,raw)
        elif e["kind"]=="tilesheet":
            with Image.open(io.BytesIO(raw)) as im:
                if im.format!="PNG" or im.width*im.height>1_000_000:raise ValueError("Invalid PNG")
                m=metrics(im)
                m.pop("palette");m.pop("alpha_histogram")
        else:raise ValueError("Unknown asset kind")
        entries.append((dict(e,sha256=hashlib.sha256(raw).hexdigest(),bytes=len(raw),analysis=m),raw))
    root.mkdir(parents=True,exist_ok=True)
    for e,raw in entries:
        p=root/e["file"];p.parent.mkdir(parents=True,exist_ok=True)
        with p.open("xb") as f:f.write(raw)
    result={"schema_version":1,"assets":[e for e,_ in entries],"mobile_research":data["mobile_research"]}
    (root/"extended-index.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
    return result

def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="cmd",required=True)
    b=sub.add_parser("import-reviewed");b.add_argument("--library",required=True,type=Path)
    s=sub.add_parser("specimen");s.add_argument("--font",required=True,type=Path);s.add_argument("--text",required=True);s.add_argument("--output",required=True,type=Path);s.add_argument("--zoom",type=int,default=1)
    a=p.parse_args()
    if a.cmd=="import-reviewed":
        result=materialize(a.library);print(json.dumps({"assets":len(result["assets"]),"kinds":[e["kind"] for e in result["assets"]]}))
    else:
        if not 1<=a.zoom<=12:raise ValueError("Zoom outside bounds")
        im=specimen(a.font.read_bytes(),a.text)
        if a.zoom!=1:im=im.resize((im.width*a.zoom,im.height*a.zoom),Image.Resampling.NEAREST)
        with a.output.open("xb") as f:im.save(f,format="PNG")

if __name__=="__main__":main()
