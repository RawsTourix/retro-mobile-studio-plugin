"""Structural hypotheses from observed pixels, not semantic labels or recovered grids."""
import argparse
import hashlib
import json
import math
from collections import Counter, defaultdict
from pathlib import Path
from statistics import median
from PIL import Image

MAX_PIXELS=16384

def native(im):
    if not 1<=im.width*im.height<=MAX_PIXELS or getattr(im,'n_frames',1)!=1:
        raise ValueError('Single frame within 16384-pixel budget required')
    return im.convert('RGBA')

def palette_evidence(im,palette=None,*,max_distance=45,min_margin=5):
    """Native exact labels or explicit palette hypothesis; uncertain cells remain -1."""
    im=native(im);w,h=im.size;data=list(im.getdata())
    if not all(math.isfinite(v) and v>=0 for v in (max_distance,min_margin)):
        raise ValueError('Invalid color thresholds')
    if palette is None:
        palette=sorted({p[:3] for p in data if p[3]==255})
        if len(palette)>256:raise ValueError('Too many exact colors; supply explicit palette hypothesis')
        lookup={tuple(c):i for i,c in enumerate(palette)}
        labels=[lookup[p[:3]] if p[3]==255 else -1 for p in data]
        mode='exact'
    else:
        if not 1<=len(palette)<=256 or any(len(c)!=3 or any(type(v)is not int or not 0<=v<=255 for v in c) for c in palette) or len(set(map(tuple,palette)))!=len(palette):raise ValueError('Invalid palette')
        labels=[];mode='palette_hypothesis'
        for p in data:
            if p[3]!=255:labels.append(-1);continue
            ds=sorted((math.dist(p[:3],c),i) for i,c in enumerate(palette))
            labels.append(ds[0][1] if ds[0][0]<=max_distance and (len(ds)==1 or ds[1][0]-ds[0][0]>=min_margin) else -1)
    edges=defaultdict(list)
    for y in range(h):
        for x in range(w):
            a=labels[y*w+x]
            if a<0:continue
            for dx,dy in ((1,0),(0,1)):
                if x+dx>=w or y+dy>=h:continue
                b=labels[(y+dy)*w+x+dx]
                if b>=0 and a!=b:
                    edges[tuple(sorted((a,b)))].append([x+.5+dx/2,y+.5+dy/2])
    return {'size':[w,h],'mode':mode,'palette':[list(c) for c in palette],
            'thresholds':{'max_distance':max_distance,'min_margin':min_margin} if mode!='exact' else None,
            'labels':labels,'counts':dict(Counter(labels)),'unknown_pixels':labels.count(-1),
            'boundaries':[{'pair':list(k),'samples':v} for k,v in sorted(edges.items())],
            'notice':'Observed adjacent label transitions only; unknowns are not filled. Not semantic segmentation or native-grid recovery.'}

def label_preview(report):
    im=Image.new('RGBA',report['size']);p=report['palette']
    im.putdata([tuple(p[i])+(255,) if i>=0 else (0,0,0,0) for i in report['labels']]);return im

def solve3(a,b):
    m=[list(row)+[v] for row,v in zip(a,b)]
    for i in range(3):
        pivot=max(range(i,3),key=lambda j:abs(m[j][i]))
        if abs(m[pivot][i])<1e-10:raise ValueError('Degenerate affine sample')
        m[i],m[pivot]=m[pivot],m[i];v=m[i][i];m[i]=[x/v for x in m[i]]
        for j in range(3):
            if j!=i:
                v=m[j][i];m[j]=[x-v*y for x,y in zip(m[j],m[i])]
    return [r[-1] for r in m]

def hypotheses(im,*,tolerance=8,max_period=4):
    """Compare constant, affine RGB and repeated tile on a deterministic holdout.
    RMSE per channel (0..255); all eligible alternatives reported, not probabilities.
    """
    im=native(im);w,h=im.size
    if not math.isfinite(tolerance) or not 0<=tolerance<=255 or type(max_period)is not int or not 1<=max_period<=8:raise ValueError('Invalid hypothesis thresholds')
    if w<4 or h<4 or any(p[3]!=255 for p in im.getdata()):return {'status':'unknown','reason':'Need opaque rectangular sample at least 4x4'}
    data=[(i%w,i//w,p[:3]) for i,p in enumerate(im.getdata())]
    # Stable split independent of colors, with phase coverage checked for each tile.
    train=[];test=[]
    for x,y,p in data:
        (test if ((x*73856093)^(y*19349663))%5==0 else train).append((x,y,p))
    if not test or not train:return {'status':'unknown','reason':'Empty split'}
    def error(rows,predict):
        return math.sqrt(sum((v-u)**2 for x,y,p in rows for v,u in zip(p,predict(x,y)))/(3*len(rows)))
    def metrics(kind,predict,params,variation):
        a,b=error(train,predict),error(test,predict)
        return {'kind':kind,'train_rmse':a,'holdout_rmse':b,'within_tolerance':max(a,b)<=tolerance,'variation':variation,**params}
    constant=[sum(p[c] for x,y,p in train)/len(train) for c in range(3)]
    result=[metrics('constant',lambda x,y:constant,{'rgb':constant},0)]
    def basis(x,y):return (1,x/(w-1),y/(h-1))
    rows=[(basis(x,y),p) for x,y,p in train]
    a=[[sum(v[i]*v[j] for v,p in rows) for j in range(3)] for i in range(3)]
    try:coeff=[solve3(a,[sum(v[i]*p[c] for v,p in rows) for i in range(3)]) for c in range(3)]
    except ValueError:coeff=None
    if coeff:
        def pred(x,y):return [max(0,min(255,sum(a*b for a,b in zip(c,basis(x,y))))) for c in coeff]
        corners=[pred(x,y) for x in (0,w-1) for y in (0,h-1)]
        var=max(math.dist(a,b)/math.sqrt(3) for a in corners for b in corners)
        result.append(metrics('affine_rgb',pred,{'coefficients':coeff},var))
    tiles=[]
    for tw in range(1,min(max_period,w//2)+1):
        for th in range(1,min(max_period,h//2)+1):
            if tw*th==1:continue
            phases=defaultdict(list);held=Counter((x%tw,y%th) for x,y,p in test)
            for x,y,p in train:phases[x%tw,y%th].append(p)
            if len(phases)!=tw*th or len(held)!=tw*th or min(map(len,phases.values()))<2:continue
            tile={k:[median([p[c] for p in v]) for c in range(3)] for k,v in phases.items()}
            var=max(math.dist(a,b)/math.sqrt(3) for a in tile.values() for b in tile.values())
            if var<=max(1,2*tolerance):continue
            tiles.append(metrics('periodic',lambda x,y:tile[x%tw,y%th],{'period':[tw,th],'tile':[[tile[x,y] for x in range(tw)] for y in range(th)]},var))
    if tiles:
        # Prefer smallest passing tile; otherwise report lowest held-out error.
        passing=[r for r in tiles if r['within_tolerance']]
        result.append(min(passing,key=lambda r:(math.prod(r['period']),r['holdout_rmse'],r['period'])) if passing else min(tiles,key=lambda r:(r['holdout_rmse'],math.prod(r['period']),r['period'])))
    eligible=[r['kind'] for r in result if r['within_tolerance'] and (r['kind']=='constant' or r['variation']>max(1,2*tolerance))]
    return {'status':'evidence' if eligible else 'unknown','eligible':eligible,'models':result,'train_pixels':len(train),'holdout_pixels':len(test),'tolerance':tolerance,'notice':'Hypotheses only. Holdout drawn from same region, not independent source. Periodicity is not proof of dithering; affine RGB is not proof of gradient intent.'}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('image',type=Path);p.add_argument('--palette',type=Path);p.add_argument('--max-distance',type=float,default=45);p.add_argument('--min-margin',type=float,default=5);p.add_argument('--tolerance',type=float,default=8);p.add_argument('--out-dir',type=Path,required=True);a=p.parse_args()
    root=Path(__file__).resolve().parents[1];out=a.out_dir.resolve()
    if (root/'plugin.json').exists() and out.is_relative_to(root) and not out.is_relative_to(root/'work'):raise ValueError('Keep source-derived reports local')
    if out.exists():raise FileExistsError('Choose new output directory')
    with Image.open(a.image) as im:
        palette=json.loads(a.palette.read_text()) if a.palette else None
        report=palette_evidence(im,palette,max_distance=a.max_distance,min_margin=a.min_margin)
        h=hypotheses(im,tolerance=a.tolerance)
    report['source_sha256']=hashlib.sha256(a.image.read_bytes()).hexdigest();report['hypotheses']=h
    out.mkdir(parents=True,exist_ok=False);label_preview(report).save(out/'labels.png');(out/'report.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'unknown_pixels':report['unknown_pixels'],'boundary_pairs':len(report['boundaries']),'hypotheses':h.get('eligible',[])}))

if __name__=='__main__':main()
