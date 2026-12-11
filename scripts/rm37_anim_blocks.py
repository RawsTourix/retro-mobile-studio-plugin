"""Read-only RM-37 4.40 command and raster-block research.
No firmware changes; masks, playback control and active palette remain unverified.
"""
import struct
import hashlib
from collections import Counter


def parse_commands(record):
    commands=[]
    for p in range(0,len(record)-11,12):
        op, param, a,b=struct.unpack_from('>HHII',record,p)
        if op not in (1,2,3,4):raise ValueError('Unknown command')
        commands.append((p,op,param,a,b))
        if op==2:break
    if not commands or commands[-1][1]!=2:raise ValueError('Missing terminal command')
    floor=commands[-1][0]+12
    for p,op,param,a,b in commands:
        if op==1:continue
        for v in (a,b):
            if v!=3 and not floor<=p+v<len(record):raise ValueError('Invalid relative offset')
    return commands


def raster_refs(record):
    commands=parse_commands(record)
    starts=sorted({p+v for p,op,t,a,b in commands if op!=1 for v in (a,b) if v!=3})
    bounds=dict(zip(starts,starts[1:]+[len(record)]))
    return [(p,op,t,p+a,record[p+a:bounds[p+a]],None if b==3 else record[p+b:bounds[p+b]])
            for p,op,t,a,b in commands if op!=1 and a!=3]


def decode_block(raw,mask=None):
    if len(raw)<8:raise ValueError('Short raster header')
    w,h,k,f=struct.unpack_from('>4H',raw)
    if not 1<=w*h<=65535:raise ValueError('Pixel budget')
    stride=(w+7)//8
    if f not in (5,0x105,0x205,0xb05,0xc05,0xd05,0xf05,0x583,0xf83,0x983,0xe05,0xe83):raise NotImplementedError(f'{f:04x}')
    expected=stride*h if f&255==5 else w*h
    if k!=expected:raise ValueError('Wrong decoded length')
    payload=raw[8:];n=0
    if f==5:
        decoded=payload[:k];n=k
    elif f in (0xf05,0xf83):
        decoded=bytearray()
        while len(decoded)<k and n+3<=len(payload):
            count,a,b=payload[n:n+3];n+=3
            decoded.extend(bytes([a])*(count>>4)+bytes([b])*(count&15))
        decoded=bytes(decoded)
    elif f in (0x105,0x205,0xb05,0xc05,0xd05,0xe05,0xe83):
        width={0x105:1,0x205:1,0xb05:1,0xc05:2,0xd05:4,0xe05:8,0xe83:8}[f]
        bitpos=0;out=bytearray();acc=used=written=0
        def read_bits(nbits):
            nonlocal bitpos
            if bitpos+nbits>len(payload)*8:raise ValueError('Truncated RLE bits')
            value=0
            for _ in range(nbits):
                value=(value<<1)|((payload[bitpos//8]>>(7-bitpos%8))&1);bitpos+=1
            return value
        while written<k*8:
            value=read_bits(width)
            if f in (0x105,0x205):
                count=read_bits(7 if f==0x105 else 3)
            else:
                count=read_bits((2,6,4,8)[read_bits(2)])+1 if read_bits(1) else 1
            if written+count*width>k*8:raise ValueError('RLE overflow')
            written+=count*width
            for _ in range(count):
                acc=(acc<<width)|value;used+=width
                if used==8:
                    out.append(acc);acc=used=0
        if len(payload)*8-bitpos>32 or any(payload[j//8]&(128>>(j%8)) for j in range(bitpos,len(payload)*8)):raise ValueError('Invalid RLE tail')
        decoded=bytes(out);n=len(payload)
    elif f==0x583:
        if len(payload)<2 or payload[1]!=k:raise ValueError('Single run count mismatch')
        decoded=bytes([payload[0]])*k;n=2
    else:
        if len(payload)<4:raise ValueError('Short prefix header')
        count=payload[0];start=4+4*count
        if count<2 or payload[1:4]!=b'\0'*3 or start>=len(payload):raise ValueError('Bad prefix header')
        table={};symbols=set()
        for code,l,s in struct.iter_unpack('>HBB',payload[4:start]):
            if not 1<=l<=16 or code>=1<<l or (l,code) in table or s in symbols:raise ValueError('Invalid prefix code')
            table[l,code]=s;symbols.add(s)
        if any((j,c>>(l-j)) in table for l,c in table for j in range(1,l)) or sum(1<<(16-l) for l,c in table)!=65536:raise ValueError('Invalid prefix tree')
        out=bytearray();c=l=0;bitpos=start*8
        while len(out)<k and bitpos<len(payload)*8:
            c=(c<<1)|((payload[bitpos//8]>>(7-bitpos%8))&1);l+=1;bitpos+=1
            if (l,c) in table:out.append(table[l,c]);c=l=0
            elif l>16:raise ValueError('Invalid prefix stream')
        if set(out)!=symbols or any(payload[j//8]&(128>>(j%8)) for j in range(bitpos,len(payload)*8)) or len(payload)*8-bitpos>32:raise ValueError('Invalid prefix tail or symbol coverage')
        n=len(payload);decoded=bytes(out)
    if len(decoded)!=k or len(payload)-n>4 or any(payload[n:]):raise ValueError('Unexpected decoded length or tail')
    padding=(1<<(stride*8-w))-1
    if mask is not None:
        if len(mask)<stride*h or len(mask)-stride*h>3 or any(mask[stride*h:]):raise ValueError('Invalid mask length')
        mask=mask[:stride*h]
        if any(mask[y*stride+stride-1]&padding for y in range(h)):raise ValueError('Nonzero mask padding')
    if f&255==5:
        if any(decoded[y*stride+stride-1]&padding for y in range(h)):raise ValueError('Nonzero raster padding')
        if mask is not None and any(a&~b for a,b in zip(decoded,mask)):raise ValueError('Ink outside mask')
    return (w,h,f),decoded,mask


def main():
    import argparse,json
    from pathlib import Path
    from PIL import Image
    from rm37_ppm import unpack_transport,parse_sections,anim_entries
    from rm37_display import themes,NAMES,render,classify,write_indexed_gif
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input',required=True,type=Path)
    parser.add_argument('--out-dir',required=True,type=Path)
    selection=parser.add_mutually_exclusive_group()
    selection.add_argument('--palette',type=int,choices=range(8))
    selection.add_argument('--scheme',choices=NAMES)
    parser.add_argument('--apply-mask-hypothesis',action='store_true')
    parser.add_argument('--startup-preview-assume-ms',action='store_true')
    parser.add_argument('--export-local',action='store_true')
    args=parser.parse_args()
    root=Path(__file__).resolve().parents[1];out=args.out_dir.resolve()
    if out.exists():raise FileExistsError('Choose new output directory')
    if out.is_relative_to(root) and not out.is_relative_to(root/'work'):
        raise ValueError('Keep firmware outputs local')
    if args.input.stat().st_size>16*1024*1024:raise ValueError('Input too large')
    data=args.input.read_bytes()
    payload,_,_=unpack_transport(data)
    sections={m['name']:raw for m,raw in parse_sections(payload)}
    schemes=themes(sections['PALE'],sections['SCHM'])
    scheme=args.scheme or NAMES[args.palette if args.palette is not None else 0]
    palette=schemes[scheme]
    records=[];unique={};counts=Counter();errors=Counter();classes=Counter();startup=[];durations=[]
    for ident,record in anim_entries(sections['ANIM']):
        ident-=0x80000000
        refs=[];commands=parse_commands(record);category=classify(commands);classes[category]+=1
        for p,op,t,offset,raw,mask in raster_refs(record):
            item=dict(command_offset=p,opcode=op,parameter_raw=t,raster_offset=offset)
            try:
                (w,h,f),pixels,plane=decode_block(raw,mask)
            except (ValueError,NotImplementedError) as exc:
                errors[type(exc).__name__+': '+str(exc)]+=1
                item.update(status='unsupported',reason=str(exc))
            else:
                key=(w,h,f&255,pixels,plane)
                if key not in unique:
                    unique[key]=len(unique)
                counts[f'{f:04x}']+=1
                if ident==0 and op==3:
                    startup.append(key);durations.append(t)
                item.update(status='decoded',format=f'{f:04x}',size=[w,h],
                            raster_id=unique[key],pixel_sha256=hashlib.sha256(pixels).hexdigest(),
                            mask_present=plane is not None)
            refs.append(item)
        records.append(dict(id=ident,commands=commands,command_class=category,references=refs))
    out.mkdir(parents=True,exist_ok=False)
    if args.export_local:
        (out/'rasters').mkdir()
        for (w,h,mode,pixels,plane),index in unique.items():
            im,_=render(w,h,mode,pixels,plane,palette,apply_mask=args.apply_mask_hypothesis)
            im.save(out/'rasters'/f'{index:04d}.png')
    if args.startup_preview_assume_ms:
        if len(startup)!=13 or records[0]['command_class']!='linear':raise ValueError('Unexpected startup sequence')
        write_indexed_gif(startup,durations,palette,out/'startup-preview.gif')
    report=dict(input_sha256=hashlib.sha256(data).hexdigest(),palette=NAMES.index(scheme),scheme=scheme,
                command_classes=dict(classes),mask_hypothesis_applied=args.apply_mask_hypothesis,
                startup_preview_assumed_ms=durations if args.startup_preview_assume_ms else None,
                record_count=len(records),decoded_references=sum(counts.values()),
                decoded_by_format=dict(counts),unsupported_references=sum(errors.values()),
                errors=dict(errors),distinct_raster_mask_pairs=len(unique),records=records,
                notice='Stored command order only; optional mask=1 opaque is a data-supported hypothesis. Active theme, playback semantics and time units unverified.')
    (out/'report.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:v for k,v in report.items() if k!='records'}))


if __name__=='__main__':main()
