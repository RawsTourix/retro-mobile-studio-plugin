"""Partition E06 label maps into exact spatial regions, without inventing pixels."""
import argparse
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path
from PIL import Image

LIMIT=16384
DIR=((1,0),(0,1),(-1,0),(0,-1))


def loops_for(cells):
    # Directed grid edges, foreground on the right in image coordinates.
    edges=set()
    for x,y in cells:
        for dx,dy,a,b in ((0,-1,(x,y),(x+1,y)),(1,0,(x+1,y),(x+1,y+1)),(0,1,(x+1,y+1),(x,y+1)),(-1,0,(x,y+1),(x,y))):
            if (x+dx,y+dy) not in cells:edges.add((a,b))
    outgoing=defaultdict(list)
    for a,b in edges:outgoing[a].append(b)
    remaining=set(edges);loops=[]
    for start in sorted(edges):
        if start not in remaining:continue
        edge=start;points=[edge[0]]
        while True:
            if edge not in remaining:raise ValueError('Invalid boundary traversal')
            remaining.remove(edge);a,b=edge;points.append(b)
            d=DIR.index((b[0]-a[0],b[1]-a[1]))
            # Prefer right turn at corner contacts; deterministic even at a pinch.
            nxt=min(outgoing[b],key=lambda c:(1,0,3,2).index((DIR.index((c[0]-b[0],c[1]-b[1]))-d)%4))
            edge=(b,nxt)
            if edge==start:break
        area2=sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(points,points[1:]))
        loops.append({'points':points,'signed_area2':area2})
    return loops


def recover(loops):
    """Even-odd scanline at cell centers; no smoothing or interpolation."""
    crossings=defaultdict(list)
    for loop in loops:
        p=loop['points']
        if len(p)<5 or p[0]!=p[-1]:raise ValueError('Open boundary')
        for a,b in zip(p,p[1:]):
            if abs(a[0]-b[0])+abs(a[1]-b[1])!=1:raise ValueError('Expected unit grid edge')
            if a[0]==b[0]:crossings[min(a[1],b[1])].append(a[0])
    cells=set()
    for y,xs in crossings.items():
        xs.sort()
        if len(xs)%2:raise ValueError('Odd scanline crossing count')
        for a,b in zip(xs[::2],xs[1::2]):cells.update((x,y) for x in range(a,b))
    return cells


def segment(evidence):
    size=evidence['size'];labels=evidence['labels'];palette=evidence['palette']
    if len(size)!=2 or any(type(v)is not int or v<1 for v in size):raise ValueError('Invalid canvas')
    w,h=size
    if w*h>LIMIT or len(labels)!=w*h or len(palette)>256 or any(type(v)is not int or not -1<=v<len(palette) for v in labels):raise ValueError('Invalid label map')
    if any(len(c)!=3 or any(type(v)is not int or not 0<=v<=255 for v in c) for c in palette):raise ValueError('Invalid palette')
    ids=[-1]*(w*h);regions=[]
    for i,label in enumerate(labels):
        if ids[i]>=0:continue
        rid=len(regions);ids[i]=rid;stack=[i];cells=set()
        while stack:
            j=stack.pop();x,y=j%w,j//w;cells.add((x,y))
            for dx,dy in DIR:
                a,b=x+dx,y+dy;k=b*w+a
                if 0<=a<w and 0<=b<h and ids[k]<0 and labels[k]==label:
                    ids[k]=rid;stack.append(k)
        bounds=[min(x for x,y in cells),min(y for x,y in cells),max(x for x,y in cells)+1,max(y for x,y in cells)+1]
        loops=loops_for(cells)
        if recover(loops)!=cells or sum(l['signed_area2'] for l in loops)!=2*len(cells):raise ValueError('Contour round-trip failed')
        regions.append({'id':rid,'label':label,'area':len(cells),'bounds':bounds,'touches_canvas':bounds[0]==0 or bounds[1]==0 or bounds[2]==w or bounds[3]==h,'loops':loops,'boundary_edges':sum(len(l['points'])-1 for l in loops),'neighbors':[]})
    edges=Counter()
    for y in range(h):
        for x in range(w):
            a=ids[y*w+x]
            for dx,dy in ((1,0),(0,1)):
                if x+dx>=w or y+dy>=h:continue
                b=ids[(y+dy)*w+x+dx]
                if a!=b:edges[tuple(sorted((a,b)))]+=1
    for (a,b),n in sorted(edges.items()):
        regions[a]['neighbors'].append({'id':b,'shared_edges':n})
        regions[b]['neighbors'].append({'id':a,'shared_edges':n})
    for r in regions:
        if r['label']==-1:
            r['adjacent_known_labels']=sorted({regions[n['id']]['label'] for n in r['neighbors'] if regions[n['id']]['label']>=0})
    return {'size':size,'palette':palette,'source_mode':evidence.get('mode'),'region_ids':ids,'regions':regions,'unknown_pixels':labels.count(-1),'adjacency':[{'regions':[a,b],'shared_edges':n} for (a,b),n in sorted(edges.items())],'contours_roundtrip':True,'notice':'Exact partition of input labels, not semantic segmentation. Unknown includes unclassified/nonopaque pixels; no gap filling or inferred occlusion. Boundary loops may touch at vertices.'}


def preview(report):
    im=Image.new('RGB',report['size']);colors=[]
    for r in report['regions']:
        if r['label']==-1:colors.append((128,128,128))
        else:
            raw=hashlib.sha256(str(r['id']).encode()).digest();colors.append(tuple(45+v%190 for v in raw[:3]))
    im.putdata([colors[i] for i in report['region_ids']]);return im


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--evidence',required=True,type=Path);p.add_argument('--out-dir',required=True,type=Path);a=p.parse_args()
    root=Path(__file__).resolve().parents[1];out=a.out_dir.resolve()
    if (root/'plugin.json').exists() and out.is_relative_to(root) and not out.is_relative_to(root/'work'):raise ValueError('Keep source-derived output local')
    if out.exists():raise FileExistsError('Choose new directory')
    raw=a.evidence.read_bytes();r=segment(json.loads(raw));r['evidence_sha256']=hashlib.sha256(raw).hexdigest()
    out.mkdir(parents=True,exist_ok=False);preview(r).save(out/'regions.png');(out/'regions.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'regions':len(r['regions']),'adjacencies':len(r['adjacency']),'unknown_pixels':r['unknown_pixels'],'contours_roundtrip':True}))

if __name__=='__main__':main()
