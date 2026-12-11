"""Read-only parser for the observed RM-37 4.40 plaintext PPM layout.

Only this measured container variant is supported. Never writes firmware.
ANIM bitmap planes are candidates; palette, compositing and system roles unverified.
"""
import argparse
import hashlib
import json
import struct
from pathlib import Path
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
MAX_INPUT=16*1024*1024

def u32(b,p):
    return struct.unpack_from(">I",b,p)[0]

def unpack_transport(data):
    if len(data)<5 or len(data)>MAX_INPUT or data[0]!=0xa2:
        raise ValueError("Unsupported DCT4 container")
    pos=5+u32(data,1)
    if pos>len(data) or b"DCT4 ALGORITHM" not in data[:pos]:
        raise ValueError("Missing transport header")
    out=bytearray();base=None;count=0
    while pos<len(data):
        if pos+10>len(data) or data[pos]!=0x14:
            raise ValueError("Unsupported transport record")
        addr=u32(data,pos+1)
        size=int.from_bytes(data[pos+6:pos+9],"big")
        end=pos+10+size
        if not size or end>len(data):
            raise ValueError("Invalid record length")
        if base is None:base=addr
        if addr!=base+len(out):
            raise ValueError("Noncontiguous PPM address")
        out.extend(data[pos+10:end])
        pos=end;count+=1
    if base!=0x1800000 or not out.startswith(b"PPM\0"):
        raise ValueError("Not the observed plaintext RM-37 PPM variant")
    return bytes(out),base,count

def parse_sections(payload):
    if len(payload)<44 or not payload.startswith(b"PPM\0V 4.40\n28-10-05\nRM-37\n"):
        raise ValueError("Unsupported PPM header")
    sections=[];pos=44;terminal=False
    while pos<len(payload):
        if pos+20>len(payload):raise ValueError("Truncated section")
        checksum,size,tag,version=struct.unpack_from(">II4s8s",payload,pos)
        if size<20 or size%4 or pos+size>len(payload):
            raise ValueError("Invalid section size")
        body=payload[pos:pos+size]
        if tag==b"\0"*4:
            if checksum or size!=36 or version!=b"DUMFILE\0" or pos+size!=len(payload):
                raise ValueError("Invalid terminal section")
            terminal=True
        else:
            calculated=sum(v[0] for v in struct.iter_unpack(">I",body[4:]))&0xffffffff
            if calculated!=checksum:raise ValueError("Section checksum mismatch")
            name=tag.rstrip(b"\0").decode("ascii")
            if name in [s["name"] for s,_ in sections]:raise ValueError("Duplicate section")
            sections.append(({"name":name,"offset":pos,"size":size,"checksum":f"{checksum:08x}","checksum_verified":True},body))
        pos+=size
    if not terminal:raise ValueError("Missing terminal section")
    return sections

def anim_entries(section):
    if len(section)<40 or section[8:12]!=b"ANIM" or section[28:32]!=b"COMM":
        raise ValueError("Unsupported ANIM table")
    count=u32(section,36);base=40+count*8
    if not 1<=count<=4096 or base>=len(section):
        raise ValueError("Invalid ANIM table count")
    table=[struct.unpack_from(">II",section,40+8*i) for i in range(count)]
    if [ident for ident,_ in table]!=list(range(0x80000000,0x80000000+count)):
        raise ValueError("Unsupported ANIM IDs")
    offsets=[off for _,off in table]+[len(section)-base]
    if offsets[0]!=0 or any(a>=b for a,b in zip(offsets,offsets[1:])):
        raise ValueError("Invalid ANIM offsets")
    return [(ident,section[base+offsets[i]:base+offsets[i+1]]) for i,(ident,_) in enumerate(table)]

def bitplanes(record):
    if len(record)<20 or record[:4]!=b"\0\2\0\0":return None
    a,z=struct.unpack_from(">II",record,4)
    if a!=12 or z<=a+8 or z>len(record):return None
    w,h,k,flags=struct.unpack_from(">HHHH",record,a)
    if flags!=0x0005 or not (1<=w<=128 and 1<=h<=128):return None
    if k!=((w+7)//8)*h or a+8+k>z or z+k>len(record):return None
    if any(record[a+8+k:z]) or any(record[z+k:]):return None
    first,second=record[a+8:a+8+k],record[z:z+k]
    stride=(w+7)//8
    padding=(1<<(stride*8-w))-1
    if any((first[y*stride+stride-1]|second[y*stride+stride-1])&padding for y in range(h)):return None
    if any(x&~y for x,y in zip(first,second)):return None
    return {"size":[w,h],"flags":f"{flags:04x}","bytes_per_plane":k,
            "interpretation":"0005 row-packed MSB-first candidate; subset and padding checks passed; palette and mask polarity unverified"},first,second

def render_plane(raw,w,h):
    stride=(w+7)//8
    if len(raw)!=stride*h:raise ValueError("Invalid plane length")
    im=Image.new("1",(w,h),1)
    for y in range(h):
        for x in range(w):
            if raw[y*stride+x//8]&(128>>(x%8)):im.putpixel((x,y),0)
    return im

def analyze(data):
    payload,base,count=unpack_transport(data)
    sections=parse_sections(payload)
    by_name={m["name"]:b for m,b in sections}
    records=anim_entries(by_name["ANIM"])
    candidates=[];unsupported=[]
    for ident,record in records:
        result=bitplanes(record)
        if result:
            m,a,b=result;candidates.append((dict(m,id=f"{ident:08x}"),a,b))
        elif len(record)>=20 and record[:8]==b"\0\2\0\0\0\0\0\x0c":
            w,h,k,flags=struct.unpack_from(">HHHH",record,12)
            if flags&255==5:
                unsupported.append({"id":f"{ident:08x}","size":[w,h],"flags":f"{flags:04x}","reason":"unsupported flags or inconsistent bitplanes"})
    font=by_name["FONT"]
    if len(font)<40 or font[12:20]!=b"D4_FONT\0":raise ValueError("Unsupported FONT header")
    report={"input_sha256":hashlib.sha256(data).hexdigest(),"transport_records":count,
            "flash_base":f"{base:08x}","payload_bytes":len(payload),
            "payload_sha256":hashlib.sha256(payload).hexdigest(),"sections":[m for m,_ in sections],
            "anim_record_count":len(records),"bitplane_candidates":[m for m,_,_ in candidates],
            "unsupported_05_records":unsupported,
            "font_count_field_candidate":u32(font,36),
            "notice":"Observed RM-37 plaintext PPM variant only. No full ANIM color decoding, glyph decoding or device validation."}
    return report,candidates

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--input",type=Path,required=True)
    p.add_argument("--out-dir",type=Path,required=True)
    p.add_argument("--render-local-planes",action="store_true")
    a=p.parse_args();out=a.out_dir.resolve()
    if out.exists():raise FileExistsError("Choose new output directory")
    if out.is_relative_to(ROOT) and not out.is_relative_to(ROOT/"work"):
        raise ValueError("Keep research data local, outside tracked directories")
    if a.input.stat().st_size>MAX_INPUT:raise ValueError("Input too large")
    report,candidates=analyze(a.input.read_bytes())
    out.mkdir(parents=True,exist_ok=False)
    if a.render_local_planes:
        for m,first,second in candidates:
            for i,raw in enumerate((first,second)):
                render_plane(raw,*m["size"]).save(out/(m["id"]+f"-plane{i}.png"))
    (out/"report.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({"sections":len(report["sections"]),"anim_records":report["anim_record_count"],"planes":len(candidates)}))

if __name__=="__main__":main()
