"""Read-only decoder for the observed RM-37 4.40 D4_FONT section.
Geometry/bit order verified on this section; style names and advance unknown.
"""
import argparse
import hashlib
import json
import struct
from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]

def parse_font(data):
    if not 40 <= len(data) <= 2_000_000 or len(data)%4 or data[8:20]!=b'FONTD4_FONT\0':
        raise ValueError('Unsupported FONT section')
    checksum, size = struct.unpack_from('>II', data)
    if size!=len(data) or checksum!=(sum(x[0] for x in struct.iter_unpack('>I',data[4:]))&0xffffffff):
        raise ValueError('Invalid section length or checksum')
    count=struct.unpack_from('>I',data,36)[0]
    if not 1<=count<=64 or 40+32*count>len(data): raise ValueError('Invalid font count')
    records=[]
    for i in range(count):
        p=40+32*i
        a,b,c,d,e,default=struct.unpack_from('>IIIIHH',data,p)
        records.append((p+a,p+b,p+c,e+1,default))
    table=records[0][0]
    if any(a!=table for a,_,_,_,_ in records): raise ValueError('Inconsistent matrix table')
    if not 40+32*count<=table<=len(data)-12: raise ValueError('Invalid matrix table offset')
    first_offset=struct.unpack_from('>I',data,table)[0]
    if first_offset%12 or not 1<=first_offset//12<=64: raise ValueError('Invalid matrix table length')
    matrices=[];end=table+first_offset
    if end>len(data): raise ValueError('Truncated matrix table')
    for i in range(first_offset//12):
        p=table+12*i
        off,kind,w,h=struct.unpack_from('>IHHI',data,p)
        start=p+off;stop=start+w*h//8
        if kind!=1 or not 1<=w<=64 or not h or h%8 or start<end or stop>len(data):
            raise ValueError('Invalid matrix descriptor')
        matrices.append((start,w,h));end=stop
    fonts=[];group_end=40+32*count
    for a,b,c,n,default in records:
        if not group_end<=c<=c+8*n<=table or not 1<=n<=8192 or not 40+32*count<=b<=table-8:
            raise ValueError('Invalid glyph group range')
        group_end=c+8*n;glyphs={};last=-1
        for j in range(n):
            cp,extra,idx,packed=struct.unpack_from('>HBBI',data,c+8*j)
            y,h,baseline=packed>>10,(packed>>5)&31,packed&31
            if idx>=len(matrices) or cp<=last or cp+extra>65535 or not h or baseline>h:
                raise ValueError('Invalid glyph group')
            start,w,rows=matrices[idx]
            if y+(extra+1)*h>rows: raise ValueError('Glyph outside matrix')
            for k in range(extra+1):glyphs[cp+k]=(start,w,y+k*h,h,baseline)
            last=cp+extra
        fonts.append(glyphs)
    return fonts,matrices

def glyph(data,entry):
    start,w,y,h,baseline=entry
    im=Image.new('1',(w,h),1)
    for r in range(h):
        for x in range(w):
            row=y+r
            if data[start+(row//8)*w+x]&(1<<(row%8)):im.putpixel((x,r),0)
    return im

def specimen(data,entries,text):
    selected=[entries[ord(c)] for c in text]
    baseline=max(t[4] for t in selected);descent=max(t[3]-t[4] for t in selected)
    im=Image.new('1',(sum(t[1] for t in selected),baseline+descent),1)
    x=0
    for t in selected:
        im.paste(glyph(data,t),(x,baseline-t[4]));x+=t[1]
    return im

def build_atlas(data,fonts,out):
    out=Path(out)
    if out.exists():raise FileExistsError('Choose new output directory')
    if out.resolve().is_relative_to(ROOT) and not out.resolve().is_relative_to(ROOT/'work'):
        raise ValueError('Keep proprietary output in ignored work/ or outside checkout')
    out.mkdir(parents=True)
    samples=[]
    for i,entries in enumerate(fonts):
        lines=[]
        for text in ('Nokia 6610i WAP', 'Привет! Ёжик и кот', '0123456789'):
            if all(ord(c) in entries for c in text):lines.append(specimen(data,entries,text))
        if not lines:lines=[glyph(data,entries[c]) for c in sorted(entries)[:8]]
        samples.append((i,entries,lines))
    zoom=3; margin=12;left=190
    width=max(720,left+max(im.width*zoom for _,_,lines in samples for im in lines)+margin)
    height=54+sum(22+sum(im.height*zoom+5 for im in lines) for _,_,lines in samples)
    sheet=Image.new('RGB',(width,height),'#eeeeee');draw=ImageDraw.Draw(sheet)
    draw.text((12,10),'RM-37 4.40 | D4_FONT | native bitmap glyphs',fill='black')
    draw.text((12,28),'3x nearest-neighbor; stored cell widths, not verified text advance',fill='black')
    y=54;report=[]
    for i,entries,lines in samples:
        heights=sorted({t[3] for t in entries.values()})
        draw.text((12,y),f'Font {i:02d} | {len(entries)} glyphs',fill='black')
        draw.text((12,y+14),'height '+ '/'.join(map(str,heights))+' px',fill='black')
        for im in lines:
            native=im.convert('RGB');sheet.paste(native.resize((native.width*zoom,native.height*zoom),Image.Resampling.NEAREST),(left,y));y+=native.height*zoom+5
        y+=22
        report.append({'id':i,'mapped_codepoints':len(entries),'heights':heights,'ascii_printable':sum(c in entries for c in range(32,127)),'cyrillic_basic':sum(c in entries for c in range(0x410,0x450)),'yo':0x401 in entries and 0x451 in entries})
    sheet.save(out/'font-atlas.png')
    return report

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--input',required=True,type=Path,help='RM-37 PPM or complete checksum-bearing FONT section')
    p.add_argument('--out-dir',required=True,type=Path)
    a=p.parse_args()
    if a.input.stat().st_size>2_000_000:raise ValueError('Input too large')
    data=a.input.read_bytes()
    if data.startswith(b'\xa2'):
        from rm37_ppm import unpack_transport,parse_sections
        payload,_,_=unpack_transport(data)
        data=next(raw for meta,raw in parse_sections(payload) if meta['name']=='FONT')
    fonts,matrices=parse_font(data)
    report=build_atlas(data,fonts,a.out_dir)
    result={'input_sha256':hashlib.sha256(data).hexdigest(),'matrix_count':len(matrices),'font_records':report,'notice':'Stored bitmap geometry; font names, native spacing and device rendering unverified.'}
    (a.out_dir/'report.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(result,indent=2))

if __name__=='__main__':main()
