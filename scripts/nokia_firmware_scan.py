"""Read-only research scan of explicitly supplied offline Nokia firmware files.

Not a DCT4 decoder: candidates are not proof of a PPM chunk or a system icon.
No device I/O, firmware writes, code execution, or network requests.
"""
import argparse
import hashlib
import io
import json
import re
import struct
import zlib
from pathlib import Path

from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
MAX_INPUT=64*1024*1024
MAX_IMAGE=2*1024*1024
MAX_PIXELS=262144
MAX_FRAMES=128
MAX_CANDIDATES=4096
PNG=b"\x89PNG\r\n\x1a\n"
SIGS=re.compile(rb"\x89PNG\r\n\x1a\n|GIF8[79]a")
TAGS=re.compile(rb"PPM\x00|FONT|ANIM|VFTN|LPCS|GSMC|DUMFILE")

def png_end(data,start):
    p=start+8;first=True;idat=False
    while p+12<=len(data) and p-start<=MAX_IMAGE:
        n=int.from_bytes(data[p:p+4],"big")
        end=p+12+n
        if end>len(data) or end-start>MAX_IMAGE:raise ValueError("PNG chunk outside budget")
        tag=data[p+4:p+8];body=data[p+8:p+8+n]
        crc=int.from_bytes(data[p+8+n:end],"big")
        if zlib.crc32(tag+body)!=crc:raise ValueError("PNG CRC mismatch")
        if first:
            if tag!=b"IHDR" or n!=13:raise ValueError("Missing IHDR")
            w,h=struct.unpack(">II",body[:8])
            if not w or not h or w*h>MAX_PIXELS:raise ValueError("PNG pixel budget")
            first=False
        if tag==b"IDAT":idat=True
        if tag==b"IEND":
            if n or not idat:raise ValueError("Invalid IEND")
            return end
        p=end
    raise ValueError("Truncated PNG")

def gif_end(data,start):
    endlimit=min(len(data),start+MAX_IMAGE)
    def take(p,n):
        if p+n>endlimit:raise ValueError("Truncated GIF")
        return p+n
    p=take(start,13)
    w,h=struct.unpack_from("<HH",data,start+6)
    if not w or not h or w*h>MAX_PIXELS:raise ValueError("GIF pixel budget")
    packed=data[start+10]
    if packed&128:p=take(p,3*(2**((packed&7)+1)))
    frames=0
    def subblocks(p):
        while True:
            q=take(p,1);n=data[p];p=q
            if not n:return p
            p=take(p,n)
    while p<endlimit:
        kind=data[p];p+=1
        if kind==0x3b:
            if not frames:raise ValueError("Empty GIF")
            return p
        if kind==0x21:
            p=take(p,1);p=subblocks(p)
        elif kind==0x2c:
            q=take(p,9)
            x,y,fw,fh=struct.unpack_from("<HHHH",data,p)
            if not fw or not fh or x+fw>w or y+fh>h:raise ValueError("GIF frame outside logical screen")
            packed=data[p+8];p=q
            if packed&128:p=take(p,3*(2**((packed&7)+1)))
            p=take(p,1);p=subblocks(p)
            frames+=1
            if frames>MAX_FRAMES or frames*w*h>2_000_000:raise ValueError("GIF frame budget")
        else:raise ValueError("Unknown GIF block")
    raise ValueError("Truncated GIF")

def decode(data,start):
    end=png_end(data,start) if data.startswith(PNG,start) else gif_end(data,start)
    raw=data[start:end]
    with Image.open(io.BytesIO(raw)) as im:
        w,h=im.size
        count=getattr(im,"n_frames",1)
        if count>MAX_FRAMES or w*h*count>2_000_000:raise ValueError("Frame budget")
        durations=[]
        for i in range(count):
            im.seek(i);im.load()
            durations.append(im.info.get("duration"))
        m={"offset":start,"end_exclusive":end,"bytes":len(raw),"format":im.format,
           "native_size":[w,h],"frames":count,"frame_duration_ms":durations,
           "sha256":hashlib.sha256(raw).hexdigest(),
           "evidence":"complete standard image decoded from input; role and origin unverified"}
    return m,raw

def scan(data):
    if len(data)>MAX_INPUT:raise ValueError("Input exceeds budget")
    tags=[];images=[];rejected=0;count=0;covered=0
    for m in TAGS.finditer(data):
        if len(tags)>=MAX_CANDIDATES:raise ValueError("Too many tag matches")
        start=m.start()
        rec={"offset":start,"marker":m.group().rstrip(b"\0").decode("ascii"),"evidence":"signature only"}
        # DCT3-era chunk layout hypothesis, not validated for DCT4.
        if start>=8 and start+12<=len(data) and m.group()!=b"PPM\0":
            length=int.from_bytes(data[start-4:start],"big")
            if 20<=length<=len(data)-(start-8):
                rec["dct3_layout_hypothesis"]={"chunk_offset":start-8,"length":length,"end_exclusive":start-8+length}
        tags.append(rec)
    for m in SIGS.finditer(data):
        if m.start()<covered:continue
        count+=1
        if count>MAX_CANDIDATES:raise ValueError("Too many image candidates")
        try:
            meta,raw=decode(data,m.start())
        except (ValueError,OSError,EOFError,SyntaxError,struct.error):
            rejected+=1
            continue
        images.append((meta,raw));covered=meta["end_exclusive"]
    report={"schema_version":1,"input_bytes":len(data),"input_sha256":hashlib.sha256(data).hexdigest(),
            "tag_candidates":tags,"image_candidates":[m for m,_ in images],
            "rejected_image_signatures":rejected,
            "notice":"Not a firmware decoder. Absence of candidates does not mean absence of resources. Proprietary files stay local; image role and firmware identity are not established by carving."}
    return report,images

def inspect_file(path,out,extract=False):
    path=Path(path).resolve();out=Path(out).resolve()
    if out.exists():raise FileExistsError("Choose new output directory")
    if out.is_relative_to(ROOT) and not out.is_relative_to(ROOT/"work"):
        raise ValueError("Research output must stay in ignored work/ or outside checkout")
    if not path.is_file() or path.stat().st_size>MAX_INPUT:raise ValueError("Missing or oversized input")
    with path.open("rb") as f:data=f.read(MAX_INPUT+1)
    report,images=scan(data)
    out.mkdir(parents=True,exist_ok=False)
    if extract:
        (out/"carved").mkdir()
        for meta,raw in images:
            name=f"{meta['offset']:08x}.{meta['format'].lower()}"
            (out/"carved"/name).write_bytes(raw)
            meta["local_file"]="carved/"+name
    (out/"report.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
    return report

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--input",required=True,type=Path)
    p.add_argument("--out-dir",required=True,type=Path)
    p.add_argument("--extract-local",action="store_true")
    a=p.parse_args();r=inspect_file(a.input,a.out_dir,a.extract_local)
    print(json.dumps({"input_bytes":r["input_bytes"],"input_sha256":r["input_sha256"],
        "tags":len(r["tag_candidates"]),"decoded_images":len(r["image_candidates"]),
        "rejected":r["rejected_image_signatures"]}))
if __name__=="__main__":main()
