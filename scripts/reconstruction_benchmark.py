"""Known-canvas raster reconstruction benchmark; not blind grid or alpha recovery."""
import argparse
import hashlib
import io
import json
import random
from pathlib import Path
from PIL import Image, ImageChops, ImageDraw, ImageFilter

PROFILES=('clean5','noise5','jpeg5','lcd5','fractional','undersampled')
METHODS=('center','area','median-center','core-mean')
MAX_SIDE=128


def flatten(im):
    if not 1<=im.width<=MAX_SIDE or not 1<=im.height<=MAX_SIDE:
        raise ValueError('Native canvas budget')
    bg=Image.new('RGBA',im.size,(255,255,255,255))
    bg.alpha_composite(im.convert('RGBA'))
    return bg.convert('RGB')


def jpeg(im,q):
    b=io.BytesIO();im.save(b,format='JPEG',quality=q,subsampling=2);b.seek(0)
    with Image.open(b) as p:return p.convert('RGB')


def distort(im,profile,seed=0):
    if im.mode!='RGB' or max(im.size)>MAX_SIDE or profile not in PROFILES:raise ValueError('Invalid input/profile')
    w,h=im.size
    if profile=='fractional':
        return jpeg(im.resize((max(1,round(w*3.4)),max(1,round(h*3.4))),Image.Resampling.BILINEAR),60)
    if profile=='undersampled':
        return im.resize((max(1,round(w*.75)),max(1,round(h*.75))),Image.Resampling.BOX)
    p=im.resize((w*5,h*5),Image.Resampling.NEAREST)
    if profile=='clean5':return p
    if profile=='jpeg5':return jpeg(p,55)
    if profile=='noise5':
        rng=random.Random(seed)
        p.frombytes(bytes(max(0,min(255,v+rng.randint(-12,12))) for v in p.tobytes()));return p
    # Synthetic grid, not a measured optical model of the Nokia LCD.
    a=p.load()
    for y in range(p.height):
        for x in range(p.width):
            if x%5==0 or y%5==0:a[x,y]=tuple(round(v*.72) for v in a[x,y])
    return jpeg(p.filter(ImageFilter.GaussianBlur(.65)),60)


def recover(observation,size,method):
    if observation.mode!='RGB' or len(size)!=2 or any(type(v)is not int or not 1<=v<=MAX_SIDE for v in size) or method not in METHODS:raise ValueError('Invalid recovery settings')
    if method=='center':return observation.resize(size,Image.Resampling.NEAREST)
    if method=='area':return observation.resize(size,Image.Resampling.BOX)
    if method=='median-center':return observation.filter(ImageFilter.MedianFilter(3)).resize(size,Image.Resampling.NEAREST)
    # Five samples within each known cell. No neighboring target cell is mixed in.
    sx,sy=observation.width/size[0],observation.height/size[1]
    samples=[observation.transform(size,Image.Transform.AFFINE,(sx,0,dx*sx,0,sy,dy*sy),Image.Resampling.NEAREST) for dx,dy in ((0,0),(-.2,0),(.2,0),(0,-.2),(0,.2))]
    out=Image.new('RGB',size)
    out.putdata([tuple((sum(p[c] for p in row)+2)//5 for c in range(3)) for row in zip(*(im.getdata() for im in samples))])
    return out


def apply_palette(im,colors):
    if not 1<=len(colors)<=256 or len(set(colors))!=len(colors):raise ValueError('Invalid oracle palette')
    # Exact RGB matches must survive quantization; deterministic ties by RGB order.
    colors=sorted(colors);cache={c:c for c in colors}
    def nearest(p):
        if p not in cache:
            r,g,b=p
            cache[p]=min(colors,key=lambda c:(r-c[0])**2+(g-c[1])**2+(b-c[2])**2)
        return cache[p]
    out=Image.new('RGB',im.size);out.putdata([nearest(p) for p in im.getdata()]);return out


def metrics(original,candidate):
    if original.mode!='RGB' or candidate.mode!='RGB' or original.size!=candidate.size:raise ValueError('No automatic alignment')
    a,b=list(original.getdata()),list(candidate.getdata());w,h=original.size
    from collections import Counter
    counts=Counter(a);rare={v for v,n in counts.items() if n<=max(1,len(a)*.02)}
    exact=sum(x==y for x,y in zip(a,b));rare_n=sum(x in rare for x in a)
    rare_hit=sum(x in rare and x==y for x,y in zip(a,b));err=sum(abs(v-u) for x,y in zip(a,b) for v,u in zip(x,y))
    tp=fp=fn=0
    for y in range(h):
        for x in range(w):
            i=y*w+x
            for j in ([i+1] if x+1<w else [])+([i+w] if y+1<h else []):
                t=a[i]!=a[j];p=b[i]!=b[j];tp+=t and p;fp+=p and not t;fn+=t and not p
    return dict(pixels=len(a),exact=exact,abs_rgb_error=err,rare_pixels=rare_n,rare_exact=rare_hit,edge_tp=tp,edge_fp=fp,edge_fn=fn)


def synthetic():
    # Independent exact bitmap fixtures; no user/firmware artwork.
    for kind in ('diagonal','thin-ring','bands','checker','bayer','glyphs','gradient','mixed'):
        im=Image.new('RGB',(24,24),'white');d=ImageDraw.Draw(im)
        if kind=='diagonal':d.line((1,22,22,1),fill='black',width=1);d.point((2,2),fill='red')
        elif kind=='thin-ring':d.ellipse((2,3,21,20),outline='black',width=1);d.point((12,12),fill='red')
        elif kind=='bands':
            for i,c in enumerate(('#cc6688','#ffcc88','#ffffaa','#88cc99','#6699cc')):d.arc((2+i*2,2+i*2,44-i*2,44-i*2),180,270,fill=c,width=2)
        elif kind=='checker':im.putdata([(30,60,90) if (x+y)%2 else (200,210,220) for y in range(24) for x in range(24)])
        elif kind=='bayer':
            tile=((0,8,2,10),(12,4,14,6),(3,11,1,9),(15,7,13,5));im.putdata([(0,0,0) if tile[y%4][x%4]<x*16/24 else (255,255,255) for y in range(24) for x in range(24)])
        elif kind=='glyphs':
            for i,rows in enumerate(('101/101/101/111/010','010/101/111/101/101','110/101/110/100/100')):
                for y,row in enumerate(rows.split('/')):
                    for x,v in enumerate(row):
                        if v=='1':d.rectangle((1+i*8+x*2,6+y*2,2+i*8+x*2,7+y*2),fill='navy')
        elif kind=='gradient':im.putdata([(17*(x//2),17*(y//2),102) for y in range(24) for x in range(24)])
        else:
            d.polygon([(1,20),(10,1),(22,20)],fill='#ffddaa',outline='black');d.line((1,20,22,20),fill='navy');d.point((11,10),fill='red');d.ellipse((8,13,15,18),outline='black')
        yield 'synthetic:'+kind,im


def evaluate(im,asset_id):
    truth=flatten(im);colors=sorted(set(truth.getdata()));rows=[]
    for profile in PROFILES:
        seed=int.from_bytes(hashlib.sha256((asset_id+':'+profile).encode()).digest()[:8],'big')
        obs=distort(truth,profile,seed)
        for method in METHODS:
            result=recover(obs,truth.size,method)
            rows.append(dict(profile=profile,method=method,palette='none',**metrics(truth,result)))
            if len(colors)<=256:
                rows.append(dict(profile=profile,method=method,palette='oracle',**metrics(truth,apply_palette(result,colors))))
    return rows


def aggregate(rows):
    from collections import defaultdict
    groups=defaultdict(list)
    for r in rows:groups[(r['profile'],r['method'],r['palette'])].append(r)
    out=[]
    for (profile,method,palette),items in sorted(groups.items()):
        totals={k:sum(r[k] for r in items) for k in ('pixels','exact','abs_rgb_error','rare_pixels','rare_exact','edge_tp','edge_fp','edge_fn')}
        t=totals;den=2*t['edge_tp']+t['edge_fp']+t['edge_fn']
        out.append(dict(profile=profile,method=method,palette=palette,assets=len(items),**t,exact_fraction=t['exact']/t['pixels'],mean_asset_exact=sum(r['exact']/r['pixels'] for r in items)/len(items),mae=t['abs_rgb_error']/(3*t['pixels']),rare_recall=t['rare_exact']/t['rare_pixels'] if t['rare_pixels'] else None,edge_f1=2*t['edge_tp']/den if den else None))
    return out


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--input-dir',type=Path,help='Optional directory of native PNG samples; first-frame only');p.add_argument('--out-dir',type=Path,required=True);a=p.parse_args()
    out=a.out_dir.resolve();root=Path(__file__).resolve().parents[1]
    if out.exists():raise FileExistsError('Choose new output directory')
    if (root/'plugin.json').exists() and out.is_relative_to(root) and not out.is_relative_to(root/'work'):raise ValueError('Keep private benchmark reports local')
    samples=list(synthetic());manifest=[];rows=[]
    if a.input_dir:
        for path in sorted(a.input_dir.glob('*.png')):
            with Image.open(path) as im:
                if getattr(im,'n_frames',1)!=1:raise ValueError('Single frame required')
                samples.append((path.name,im.convert('RGBA')))
    for name,im in samples:
        truth=flatten(im);manifest.append(dict(id=name,size=list(im.size),rgb_sha256=hashlib.sha256(truth.tobytes()).hexdigest()))
        rows.extend(dict(asset=name,**r) for r in evaluate(im,name))
    report=dict(profiles=PROFILES,methods=METHODS,assets=manifest,summary=aggregate(rows),cases=rows,notice='Known complete canvas and dimensions; white RGB composite; oracle uses true original palette only as diagnostic upper-bound prior. No alpha, perspective, unknown grid, or exact real-world recovery claim. No tuning on reported benchmark.')
    out.mkdir(parents=True);(out/'report.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(report['summary'],indent=2))

if __name__=='__main__':main()
