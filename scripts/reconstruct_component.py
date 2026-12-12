"""Explicit-mask, native-size palette sampling. No inferred grid or automatic stroke repair."""
import argparse
import hashlib
import json
import math
from pathlib import Path
from PIL import Image

MAX_SOURCE=262144
MAX_TARGET=4096

def nearest(rgb,palette):
    return min(range(len(palette)),key=lambda i:sum((rgb[j]-palette[i][j])**2 for j in range(3)))

def validate(source,mask,size,palette):
    if source.size!=mask.size or source.width*source.height>MAX_SOURCE or mask.mode!='L' or any(v not in (0,255) for v in mask.getdata()):raise ValueError('Expected same-size RGB source and explicit binary L mask')
    if len(size)!=2 or any(type(v) is not int or v<1 for v in size) or math.prod(size)>MAX_TARGET or any(t>s for t,s in zip(size,source.size)):raise ValueError('Invalid target dimensions; downsampling only')
    if not 1<=len(palette)<=256 or any(len(c)!=3 or any(type(v) is not int or not 0<=v<=255 for v in c) for c in palette) or len({tuple(c) for c in palette})!=len(palette):raise ValueError('Invalid palette')

def candidates(source,mask,size,palette):
    validate(source,mask,size,palette)
    src=source.convert('RGB');sw,sh=src.size;tw,th=size
    rgb=src.load();alpha=mask.load();labels=[[nearest(rgb[x,y],palette) if alpha[x,y] else -1 for x in range(sw)] for y in range(sh)]
    images={name:Image.new('RGBA',size) for name in ('center','area-vote','area-mean')};target_mask=Image.new('L',size)
    for ty in range(th):
        for tx in range(tw):
            # Integer overlap weights in a common coordinate system, no interpolation.
            x0,x1=tx*sw,(tx+1)*sw;y0,y1=ty*sh,(ty+1)*sh
            weights=[0]*len(palette);sums=[0,0,0];inside=0
            for y in range(y0//th,(y1+th-1)//th):
                wy=min(y1,(y+1)*th)-max(y0,y*th)
                for x in range(x0//tw,(x1+tw-1)//tw):
                    wx=min(x1,(x+1)*tw)-max(x0,x*tw);weight=wx*wy;lab=labels[y][x]
                    if lab<0:continue
                    inside+=weight;weights[lab]+=weight
                    for j,c in enumerate(rgb[x,y]):sums[j]+=c*weight
            # Majority of source-cell area defines declared comparison mask.
            if inside*2>=sw*sh:
                target_mask.putpixel((tx,ty),255)
                vote=max(range(len(palette)),key=lambda j:weights[j])
                mean=nearest([v/inside for v in sums],palette)
                for name,lab in [('area-vote',vote),('area-mean',mean)]:images[name].putpixel((tx,ty),(*palette[lab],255))
            cx=((2*tx+1)*sw)//(2*tw);cy=((2*ty+1)*sh)//(2*th)
            lab=labels[cy][cx]
            if lab>=0:images['center'].putpixel((tx,ty),(*palette[lab],255))
    return images,target_mask

def compare(mask,im):
    a={i for i,v in enumerate(mask.getdata()) if v};b={i for i,v in enumerate(im.getchannel('A').getdata()) if v}
    return {'iou':len(a&b)/len(a|b) if a|b else None,'missing':len(a-b),'extra':len(b-a),'visible_colors':len({p[:3] for p in im.getdata() if p[3]})}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--source',required=True,type=Path);p.add_argument('--mask',required=True,type=Path);p.add_argument('--spec',required=True,type=Path);p.add_argument('--out-dir',required=True,type=Path);a=p.parse_args()
    root=Path(__file__).resolve().parents[1];out=a.out_dir.resolve()
    if (root/'plugin.json').exists() and out.is_relative_to(root) and not out.is_relative_to(root/'work'):raise ValueError('Keep private experiment outputs local')
    if out.exists():raise FileExistsError('Choose new output directory')
    spec=json.loads(a.spec.read_text());size=spec['target_size'];palette=spec['palette']
    with Image.open(a.source) as src,Image.open(a.mask) as m:
        if getattr(src,'n_frames',1)!=1 or getattr(m,'n_frames',1)!=1:raise ValueError('Single-frame inputs required')
        ims,mask=candidates(src,m,size,palette)
    out.mkdir(parents=True);mask.save(out/'target-mask.png')
    for name,im in ims.items():im.save(out/(name+'.png'))
    report={'source_sha256':hashlib.sha256(a.source.read_bytes()).hexdigest(),'mask_sha256':hashlib.sha256(a.mask.read_bytes()).hexdigest(),'spec':spec,'candidates':{n:compare(mask,im) for n,im in ims.items()},'notice':'Reference mask is annotated, projected by area coverage. Area variants share the comparison mask by construction. Not ground truth or visual acceptance. No grid recovery.'}
    (out/'report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
if __name__=='__main__':main()
