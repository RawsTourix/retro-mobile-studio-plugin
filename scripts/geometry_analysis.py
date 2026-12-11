"""Native raster geometry and explicit-mask QA. No inferred segmentation or resizing."""
import argparse
import hashlib
import json
from collections import Counter, deque
from pathlib import Path
from PIL import Image

MAX_PIXELS=262144

def components(points, diagonal=False):
    remaining=set(points);sizes=[]
    offsets=[(-1,0),(1,0),(0,-1),(0,1)]
    if diagonal: offsets += [(-1,-1),(-1,1),(1,-1),(1,1)]
    while remaining:
        seed=remaining.pop();queue=deque([seed]);n=0
        while queue:
            x,y=queue.popleft();n+=1
            for dx,dy in offsets:
                p=x+dx,y+dy
                if p in remaining:remaining.remove(p);queue.append(p)
        sizes.append(n)
    return sorted(sizes,reverse=True)

def iou(a,b):
    union=a|b
    return len(a&b)/len(union) if union else None

def foreground(im,alpha_min=1):
    if type(alpha_min) is not int or not 1<=alpha_min<=255:raise ValueError('Invalid alpha threshold')
    if im.width*im.height>MAX_PIXELS:raise ValueError('Pixel budget')
    rgba=im.convert('RGBA');w,h=rgba.size
    return w,h,{(i%w,i//w):p[:3] for i,p in enumerate(rgba.getdata()) if p[3]>=alpha_min}

def geometry(im,alpha_min=1):
    w,h,colors=foreground(im,alpha_min);points=set(colors)
    result={'size':[w,h],'alpha_min':alpha_min,'visible_pixels':len(points),'bounds':None,'components4':[],'components8':[],'holes8':0,'boundary_edges4':0,'diagonal_only_contacts':0,'mirror_x_iou':None,'mirror_y_iou':None,'colors':[]}
    if not points:return result
    x0=min(x for x,y in points);x1=max(x for x,y in points)+1
    y0=min(y for x,y in points);y1=max(y for x,y in points)+1
    bw,bh=x1-x0,y1-y0
    # Background eight-connectivity complements four-connected foreground.
    # Count only components completely enclosed by foreground in a padded box.
    bg={(x,y) for y in range(y0-1,y1+1) for x in range(x0-1,x1+1)}-points
    result.update(bounds=[x0,y0,x1,y1],aspect_ratio=bw/bh,fill_fraction=len(points)/(bw*bh),components4=components(points),components8=components(points,True),holes8=len(components(bg,True))-1,
        boundary_edges4=sum((x+dx,y+dy) not in points for x,y in points for dx,dy in ((1,0),(-1,0),(0,1),(0,-1))),
        diagonal_only_contacts=sum((x+dx,y+1) in points and (x+dx,y) not in points and (x,y+1) not in points for x,y in points for dx in (-1,1)),
        mirror_x_iou=iou(points,{(x0+x1-1-x,y) for x,y in points}),mirror_y_iou=iou(points,{(x,y0+y1-1-y) for x,y in points}))
    by_color={}
    for p,c in colors.items():by_color.setdefault(c,set()).add(p)
    for c,ps in sorted(by_color.items()):
        runs=components(ps);result['colors'].append({'rgb':list(c),'pixels':len(ps),'clusters4':runs,'singleton_clusters':runs.count(1)})
    return result

def binary_mask(im):
    if im.mode!='L' or im.width*im.height>MAX_PIXELS or any(v not in (0,255) for v in im.getdata()):raise ValueError('Expected explicit binary L mask (0/255)')
    return {(i%im.width,i//im.width) for i,v in enumerate(im.getdata()) if v==255}

def compare_masks(reference,candidate,*,min_iou,max_landmark_error,landmarks=()):
    if reference.size!=candidate.size:raise ValueError('Masks must share explicit target canvas; no automatic alignment')
    if not 0<=min_iou<=1 or max_landmark_error<0:raise ValueError('Invalid thresholds')
    a,b=binary_mask(reference),binary_mask(candidate)
    score=iou(a,b);checks=[];seen=set()
    for item in landmarks:
        name=item['name'];r=item['reference_xy'];c=item['candidate_xy']
        if name in seen:raise ValueError('Duplicate landmark')
        seen.add(name)
        for p in (r,c):
            if len(p)!=2 or any(type(v) is not int for v in p) or not (0<=p[0]<reference.width and 0<=p[1]<reference.height):raise ValueError('Invalid landmark coordinate')
        error=((r[0]-c[0])**2+(r[1]-c[1])**2)**0.5
        checks.append({'name':name,'error_px':error,'pass':error<=max_landmark_error})
    return {'size':list(reference.size),'iou':score,'missing_pixels':len(a-b),'extra_pixels':len(b-a),'landmarks':checks,'geometry_gate_pass':bool(a and b and score>=min_iou and all(c['pass'] for c in checks)), 'notice':'Explicit user/agent annotated masks and landmarks only; passing is not visual or historical acceptance.'}

def main():
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='cmd',required=True)
    g=sub.add_parser('measure');g.add_argument('image',type=Path);g.add_argument('--alpha-min',type=int,default=1)
    c=sub.add_parser('compare');c.add_argument('reference',type=Path);c.add_argument('candidate',type=Path);c.add_argument('--contract',required=True,type=Path)
    a=p.parse_args()
    if a.cmd=='measure':
        with Image.open(a.image) as im:
            if getattr(im,'n_frames',1)!=1:raise ValueError('Choose one frame explicitly')
            r=geometry(im,a.alpha_min)
    else:
        spec=json.loads(a.contract.read_text(encoding='utf-8'))
        with Image.open(a.reference) as ref,Image.open(a.candidate) as cand:
            r=compare_masks(ref,cand,min_iou=spec['min_iou'],max_landmark_error=spec['max_landmark_error'],landmarks=spec.get('landmarks',[]))
    print(json.dumps(r,indent=2))
if __name__=='__main__':main()
