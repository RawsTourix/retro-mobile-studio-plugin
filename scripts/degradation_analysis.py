"""Periodic edge and dark-line evidence; separate optical from artwork lattices."""
import argparse
import hashlib
import json
import math
from pathlib import Path
from PIL import Image
from grid import edge_profiles


def dark_profiles(im):
    w,h=im.size
    p=list(im.convert('L').getdata());xs=[0.]*w;ys=[0.]*h
    for y in range(h):
        for x in range(w):
            i=y*w+x
            if 0<x<w-1:xs[x]+=max(0,min(p[i-1],p[i+1])-p[i])/h
            if 0<y<h-1:ys[y]+=max(0,min(p[i-w],p[i+w])-p[i])/w
    return xs,ys


def periodic(profile,max_pitch=32,*,min_contrast=2.,min_score=.30):
    """Fit phase means on alternating cycles and predict the other cycles.
    The same observations select period; this is not independent validation.
    """
    n=len(profile);candidates=[]
    for p in range(2,min(max_pitch,(n-2)//6)+1):
        buckets=[[[] for _ in range(p)] for _ in range(2)]
        for i in range(1,n-1):buckets[(i//p)%2][i%p].append(profile[i])
        if any(len(v)<2 for fold in buckets for v in fold):continue
        means=[[sum(v)/len(v) for v in fold] for fold in buckets]
        peak=[max(range(p),key=lambda k:m[k]) for m in means]
        if peak[0]!=peak[1]:continue
        contrast=min(max(m)-sum(m)/p for m in means)
        if contrast<min_contrast:continue
        errors=[]
        for fold in range(2):
            base=sum(v for b in buckets[1-fold] for v in b)/sum(map(len,buckets[1-fold]))
            denom=sum((v-base)**2 for b in buckets[fold] for v in b)
            numer=sum((v-means[1-fold][k])**2 for k,b in enumerate(buckets[fold]) for v in b)
            errors.append(1-numer/denom if denom>1e-12 else -1.)
        score=min(errors)
        if score>=min_score:candidates.append(dict(pitch=p,phase=peak[0],score=score,contrast=contrast))
    candidates.sort(key=lambda c:(-c['score'],c['pitch']))
    if not candidates:return {'status':'abstain','candidate':None,'alternatives':[]}
    best=candidates[0]
    # Prefer a supported fundamental over multiples with similar score and phase.
    near=[c for c in candidates if best['score']-c['score']<=.08]
    best=min(near,key=lambda c:c['pitch'])
    if any(c['pitch']%best['pitch']!=0 or c['phase']%best['pitch']!=best['phase'] for c in near):
        return {'status':'ambiguous','candidate':None,'alternatives':candidates[:8]}
    return {'status':'candidate','candidate':best,'alternatives':candidates[:8]}


def analyze(im,max_pitch=32):
    if getattr(im,'n_frames',1)!=1 or not 1<=im.width*im.height<=2_000_000:raise ValueError('Single frame within source budget required')
    if type(max_pitch)is not int or not 2<=max_pitch<=64:raise ValueError('Invalid maximum pitch')
    if im.convert('RGBA').getchannel('A').getextrema()!=(255,255):raise ValueError('Opaque observation required')
    edge=edge_profiles(im);dark=dark_profiles(im)
    axes={}
    for i,name in enumerate(('x','y')):
        axes[name]={'edge':periodic(edge[i],max_pitch),'dark':periodic(dark[i],max_pitch,min_contrast=.8,min_score=.30)}
    def joint(kind):
        a,b=(axes[k][kind]['candidate'] for k in ('x','y'))
        if not a or not b:return None
        return {'pitch':[a['pitch'],b['pitch']],'phase':[a['phase'],b['phase']]}
    art=joint('edge');optical=joint('dark')
    return {'size':list(im.size),'axes':axes,'edge_lattice':art,'dark_line_lattice':optical,
            'notice':'Periodic evidence only, not proof of a native art grid. Dark-line phase is a valley pixel, not an established cell edge. Repeated art and compression can imitate both. No fractional/perspective estimation.'}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('image',type=Path);p.add_argument('--max-pitch',type=int,default=32);p.add_argument('--output',type=Path);a=p.parse_args()
    with Image.open(a.image) as im:r=analyze(im,a.max_pitch)
    r['source_sha256']=hashlib.sha256(a.image.read_bytes()).hexdigest();s=json.dumps(r,indent=2)+'\n'
    if a.output:
        with a.output.open('x',encoding='utf-8') as f:f.write(s)
    print(s,end='')
if __name__=='__main__':main()
