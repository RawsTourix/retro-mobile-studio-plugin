"""Read-only RM-37 4.40 ANIM 0983 prefix decoder.
Decode stored indices exactly; palette selection and mask semantics are separate.
Only top-level observed records are supported.
"""
import argparse
import hashlib
import json
import struct
from pathlib import Path
from PIL import Image, ImageDraw

from rm37_ppm import unpack_transport, parse_sections, anim_entries

ROOT=Path(__file__).resolve().parents[1]
PALETTE_OFFSETS=(132,756,1372,1996,2616,3236,3864,4484)
MAX_PIXELS=65535

def palettes(section):
    if len(section)!=5012 or section[8:12]!=b"PALE":
        raise ValueError("Unsupported PALE layout")
    result=[struct.unpack_from(">256H",section,p) for p in PALETTE_OFFSETS]
    if any(v>4095 for t in result for v in t):
        raise ValueError("Not RGB444 palette words")
    expected=tuple((r<<8)|(g<<4)|b for r in range(15,-1,-3)
                   for g in range(15,-1,-3) for b in range(15,-1,-3))
    if any(t[:216]!=expected or t[:226]!=result[0][:226] for t in result):
        raise ValueError("Unexpected shared palette prefix")
    return result

def decode0983(record):
    if len(record)<28 or record[:8]!=b"\0\2\0\0\0\0\0\x0c" or record[18:20]!=b"\x09\x83":
        raise ValueError("Unsupported record format")
    z=struct.unpack_from(">I",record,8)[0]
    w,h,k=struct.unpack_from(">HHH",record,12)
    if not 1<=w*h<=MAX_PIXELS or k!=w*h:
        raise ValueError("Unexpected decoded pixel count")
    n=record[20];start=24+4*n
    end=len(record) if z==3 else z
    if not 2<=n<=255 or record[21:24]!=b"\0"*3 or not start<end<=len(record):
        raise ValueError("Invalid prefix table or stream bounds")
    table={};symbols=set()
    for code,length,symbol in struct.iter_unpack(">HBB",record[24:start]):
        if not 1<=length<=16 or code>=1<<length or (length,code) in table or symbol in symbols:
            raise ValueError("Invalid prefix code")
        table[length,code]=symbol;symbols.add(symbol)
    for length,code in table:
        if any((l,code>>(length-l)) in table for l in range(1,length)):
            raise ValueError("Prefix collision")
    if sum(1<<(16-l) for l,c in table)!=1<<16:
        raise ValueError("Incomplete prefix tree")
    raw=record[start:end];indices=bytearray()
    code=length=pos=0
    while len(indices)<k and pos<len(raw)*8:
        code=(code<<1)|((raw[pos//8]>>(7-pos%8))&1)
        pos+=1;length+=1
        if (length,code) in table:
            indices.append(table[length,code]);length=code=0
        elif length>16:
            raise ValueError("Invalid encoded symbol")
    if len(indices)!=k or set(indices)!=symbols:
        raise ValueError("Pixel count or symbol coverage mismatch")
    tail=len(raw)*8-pos
    if tail>32 or any(raw[i//8]&(128>>(i%8)) for i in range(pos,len(raw)*8)):
        raise ValueError("Unexpected stream tail")
    mask=None
    if z!=3:
        stride=(w+7)//8;size=stride*h
        if z+size>len(record) or any(record[z+size:]):
            raise ValueError("Invalid mask length or padding")
        mask=record[z:z+size];padding=(1<<(stride*8-w))-1
        if any(mask[(y+1)*stride-1]&padding for y in range(h)):
            raise ValueError("Invalid mask row padding")
    return {"size":[w,h],"flags":"0983","symbol_count":n,
            "stream_bits":pos,"zero_tail_bits":tail,"mask_present":mask is not None,
            "palette_indices":sorted(symbols)},bytes(indices),mask

def rgb444(word):
    return tuple(((word>>s)&15)*17 for s in (8,4,0))

def render(meta,indices,palette,mask=None):
    w,h=meta["size"]
    if len(indices)!=w*h:raise ValueError("Unexpected index count")
    im=Image.new("RGB",(w,h))
    im.putdata([rgb444(palette[i]) for i in indices])
    # The optional mask is deliberately not composited here.
    # Its role and polarity are not established independently.
    return im

def analyze(data):
    payload,_,_=unpack_transport(data)
    sections={m["name"]:raw for m,raw in parse_sections(payload)}
    pal=palettes(sections["PALE"]);results=[];unsupported=[]
    for ident,record in anim_entries(sections["ANIM"]):
        if record[:8]==b"\0\2\0\0\0\0\0\x0c" and record[18:20]==b"\x09\x83":
            meta,indices,mask=decode0983(record)
            meta.update(id=ident-0x80000000,record_sha256=hashlib.sha256(record).hexdigest(),
                        indices_sha256=hashlib.sha256(indices).hexdigest(),
                        theme_dependent_indices=[i for i in meta["palette_indices"] if len({p[i] for p in pal})>1])
            results.append((meta,indices,mask))
        else:
            unsupported.append({"id":ident-0x80000000,"record_bytes":len(record),
                                "status":"not handled by top-level 0983 decoder"})
    return pal,results,unsupported

def build_atlas(results,palette,out):
    if not results:raise ValueError("No matching records")
    sheet=Image.new("RGB",(1000,((len(results)+4)//5)*120+40),"#eeeeee")
    draw=ImageDraw.Draw(sheet)
    draw.text((12,8),"RM-37 | 0983 stored indices | selected PALE RGB444 palette",fill="black")
    for j,(meta,indices,mask) in enumerate(results):
        im=render(meta,indices,palette)
        w,h=im.size;x=j%5*200+8;y=j//5*120+36
        draw.text((x,y),f"{meta['id']:03d} {w}x{h}",fill="black")
        zoom=max(1,min(4,180//w,90//h))
        sheet.paste(im.resize((w*zoom,h*zoom),Image.Resampling.NEAREST),(x,y+16))
    sheet.save(out)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--input",required=True,type=Path)
    p.add_argument("--out-dir",required=True,type=Path)
    p.add_argument("--palette",type=int,choices=range(8),default=0)
    a=p.parse_args();out=a.out_dir.resolve()
    if out.exists():raise FileExistsError("Choose new output directory")
    if out.is_relative_to(ROOT) and not out.is_relative_to(ROOT/"work"):
        raise ValueError("Keep proprietary output in ignored work/ or outside checkout")
    if a.input.stat().st_size>16*1024*1024:raise ValueError("Input too large")
    data=a.input.read_bytes();pal,results,unsupported=analyze(data)
    out.mkdir(parents=True,exist_ok=False)
    build_atlas(results,pal[a.palette],out/"atlas.png")
    report={"input_sha256":hashlib.sha256(data).hexdigest(),"palette":a.palette,
            "records":[m for m,_,_ in results],"unsupported":unsupported,
            "notice":"Stored indices decoded; chosen palette not verified against device theme. Mask not applied. No animation parsing."}
    (out/"report.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({"decoded_records":len(results),"other_records":len(unsupported)}))
if __name__=="__main__":main()
