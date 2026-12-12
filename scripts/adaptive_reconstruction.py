"""Candidate native recovery with explicit grid uncertainty and observed palette only."""
import argparse
import hashlib
import json
import math
from collections import Counter, defaultdict
from pathlib import Path
from statistics import median
from PIL import Image
from grid import analyze

MAX_PIXELS = 2_000_000


def cell_samples(im, size):
    size=tuple(size); w,h=size; sw,sh=im.size
    if not 1<=w<=128 or not 1<=h<=128 or sw<w or sh<h:
        raise ValueError('Require at least one observation pixel per target cell')
    center=im.resize(size,Image.Resampling.NEAREST)
    area=im.resize(size,Image.Resampling.BOX)
    samples=[im.transform(size,Image.Transform.AFFINE,(sw/w,0,dx*sw/w,0,sh/h,dy*sh/h),Image.Resampling.NEAREST) for dx,dy in ((0,0),(-.2,0),(.2,0),(0,-.2),(0,.2))]
    core=Image.new('RGB',size);rows=list(zip(*(v.getdata() for v in samples)))
    core.putdata([tuple(round(sum(p[c] for p in row)/len(row)) for c in range(3)) for row in rows])
    spread=median([max(max(p[c] for p in row)-min(p[c] for p in row) for c in range(3)) for row in rows])
    delta=median([sum(abs(a-b) for a,b in zip(p,q))/3 for p,q in zip(core.getdata(),area.getdata())])
    pitch=min(sw/w,sh/h)
    method='center' if pitch<4 else 'area' if delta<=3 else 'core'
    return {'center':center,'area':area,'core':core}[method],{'method':method,'pitch_min':pitch,'median_core_range':spread,'median_area_core_difference':delta}


def palette_candidate(im, radius):
    """Deterministic frequency-ordered bounded-radius seed clusters, no true palette."""
    if not math.isfinite(radius) or not 0<=radius<=24:raise ValueError('Invalid radius')
    counts=Counter(im.getdata()); remaining=set(counts); mapping={};clusters=[]
    step=max(1.,radius); bins=defaultdict(list)
    def bucket(p):return tuple(int(v//step) for v in p)
    for p in counts:bins[bucket(p)].append(p)
    for seed in sorted(counts,key=lambda p:(-counts[p],p)):
        if seed not in remaining:continue
        x,y,z=bucket(seed)
        members=sorted(p for dx in (-1,0,1) for dy in (-1,0,1) for dz in (-1,0,1) for p in bins.get((x+dx,y+dy,z+dz),()) if p in remaining and math.dist(seed,p)<=radius)
        weight=sum(counts[p] for p in members)
        mean=tuple(round(sum(p[c]*counts[p] for p in members)/weight) for c in range(3))
        # Use an observed color as representative. Preserve a rare isolated color.
        representative=min(members,key=lambda p:(math.dist(p,mean),-counts[p],p))
        for p in members:mapping[p]=representative
        remaining.difference_update(members);clusters.append({'rgb':list(representative),'pixels':weight,'distinct_colors':len(members)})
    out=Image.new('RGB',im.size);out.putdata([mapping[p] for p in im.getdata()])
    return out,clusters


def reconstruct(image, size=None):
    if getattr(image,'n_frames',1)!=1 or not 1<=image.width*image.height<=MAX_PIXELS:raise ValueError('Single frame within source budget required')
    rgba=image.convert('RGBA')
    if rgba.getchannel('A').getextrema()!=(255,255):raise ValueError('Opaque observations only; no alpha inference')
    im=rgba.convert('RGB');grid=None
    if size is None:
        grid=analyze(im)
        if grid['status']!='candidate':return None,None,{'status':'abstain','reason':'No supported integer lattice','grid':grid}
        cells=grid['complete_cells'];size=cells['size'];im=im.crop(tuple(cells['box_xyxy']))
        mode='integer_grid_candidate'
    else:mode='supplied_canvas'
    if len(size)!=2 or any(type(v)is not int or not 1<=v<=128 for v in size):return None,None,{'status':'abstain','reason':'Target canvas outside budget','grid':grid}
    if im.width<size[0] or im.height<size[1]:return None,None,{'status':'abstain','reason':'Undersampled observation','grid':grid}
    raw,diagnostics=cell_samples(im,size)
    # Noise-derived radius is only a heuristic; retain raw as an alternative.
    radius=min(12.,float(diagnostics['median_core_range']))
    candidate,clusters=palette_candidate(raw,radius)
    return raw,candidate,{'status':'candidate','mode':mode,'grid':grid,'size':list(size),'sampling':diagnostics,'palette_radius':radius,'palette_clusters':clusters,'raw_colors':len(set(raw.getdata())),'candidate_colors':len(set(candidate.getdata())),'notice':'Two unreviewed RGB candidates; inferred lattice is not proof of native size. No oracle palette, alpha recovery or semantic classification.'}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('image',type=Path);p.add_argument('--size',nargs=2,type=int);p.add_argument('--out-dir',required=True,type=Path);a=p.parse_args()
    out=a.out_dir.resolve();root=Path(__file__).resolve().parents[1]
    if out.exists():raise FileExistsError('Choose new output directory')
    if (root/'plugin.json').exists() and out.is_relative_to(root) and not out.is_relative_to(root/'work'):raise ValueError('Keep source-derived results local')
    with Image.open(a.image) as im:raw,candidate,report=reconstruct(im,a.size)
    report['source_sha256']=hashlib.sha256(a.image.read_bytes()).hexdigest()
    out.mkdir(parents=True,exist_ok=False)
    if raw is not None:raw.save(out/'raw.png');candidate.save(out/'palette-candidate.png')
    (out/'report.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8');print(json.dumps({k:v for k,v in report.items() if k not in ('grid','palette_clusters')}))
if __name__=='__main__':main()
