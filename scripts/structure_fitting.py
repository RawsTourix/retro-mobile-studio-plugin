"""Fit shared boundary families and detect exact native patterns. No semantic inference."""
import math
from PIL import Image


def groups_checked(groups):
    if not 2 <= len(groups) <= 32 or any(not 3 <= len(g) <= 256 for g in groups):
        raise ValueError('Need 2..32 ordered boundaries with 3..256 samples each')
    if sum(map(len,groups))>4096:raise ValueError('Sample budget')
    for g in groups:
        for p in g:
            if len(p)!=2 or any(not math.isfinite(v) or abs(v)>4096 for v in p):
                raise ValueError('Invalid sample')
    return groups


def fit(groups, kind, *, tolerance, min_width=0.25):
    """Samples are already mapped into target coordinates, ordered across bands.
    Circle search is local from an algebraic seed; line fit uses common normal.
    Reject large residuals and crossing/coincident boundaries.
    """
    groups_checked(groups)
    if not math.isfinite(tolerance) or tolerance<=0 or not math.isfinite(min_width) or min_width<=0:
        raise ValueError('Invalid constraints')
    def mean(v):return sum(v)/len(v)
    means=[(mean([p[0] for p in g]),mean([p[1] for p in g])) for g in groups]
    centered=[[(x-a,y-b) for x,y in g] for g,(a,b) in zip(groups,means)]
    xx=sum(x*x for g in centered for x,y in g);yy=sum(y*y for g in centered for x,y in g);xy=sum(x*y for g in centered for x,y in g)
    if xx+yy<1e-9:raise ValueError('Degenerate sample extent')
    if kind=='line':
        if math.hypot(xx-yy,2*xy)<1e-6*(xx+yy):raise ValueError('Ambiguous line direction')
        theta=.5*math.atan2(2*xy,xx-yy)+math.pi/2
        normal=(math.cos(theta),math.sin(theta))
        if sum((b-a)*n for a,b,n in zip(means[0],means[-1],normal))<0:normal=tuple(-v for v in normal)
        dist=lambda p:sum(a*b for a,b in zip(p,normal))
        params={'normal':normal}
    elif kind=='circle':
        # Solve centered algebraic circle equations with a separate intercept per boundary.
        det=xx*yy-xy*xy
        if det<=1e-7*(xx+yy)**2:raise ValueError('Insufficient curvature evidence')
        u=v=0.
        for g,cg in zip(groups,centered):
            r=[x*x+y*y for x,y in g];m=mean(r)
            for (x,y),z in zip(cg,r):u+=x*(z-m)/2;v+=y*(z-m)/2
        center=((yy*u-xy*v)/det,(xx*v-xy*u)/det)
        def loss(c):
            d=[[math.hypot(x-c[0],y-c[1]) for x,y in g] for g in groups]
            return sum(sum((r-m)**2 for r in q) for q,m in zip(d,map(mean,d)))
        # Deterministic bounded refinement of geometric residual, no SciPy dependency.
        step=max(1.,math.sqrt((xx+yy)/sum(map(len,groups))))
        for _ in range(80):
            options=[center]+[(center[0]+dx*step,center[1]+dy*step) for dx,dy in ((1,0),(-1,0),(0,1),(0,-1),(1,1),(1,-1),(-1,1),(-1,-1))]
            best=min(options,key=loss)
            if best==center:step/=2
            else:center=best
            if step<1e-5:break
        if max(map(abs,center))>8192:raise ValueError('Unstable circle center')
        dist=lambda p:math.hypot(p[0]-center[0],p[1]-center[1])
        params={'center':center}
    else:raise ValueError('Unknown geometry family')
    measured=[[dist(p) for p in g] for g in groups];levels=[mean(g) for g in measured]
    residuals=[abs(v-r) for g,r in zip(measured,levels) for v in g]
    widths=[b-a for a,b in zip(levels,levels[1:])]
    direction=1 if levels[-1]>levels[0] else -1
    if any(direction*w<min_width for w in widths):raise ValueError('Boundaries cross or are too narrow')
    max_error=max(residuals)
    return {'kind':kind,**params,'levels':levels,'widths':[abs(w) for w in widths],
            'rms':math.sqrt(mean([r*r for r in residuals])),'max_error':max_error,
            'accepted':max_error<=tolerance,'tolerance':tolerance,'sample_count':len(residuals)}


def render_bands(size, model, colors, *, sector=None):
    if not model['accepted']:raise ValueError('Fit failed residual gate')
    if len(size)!=2 or any(type(v)is not int or not 1<=v<=128 for v in size):raise ValueError('Invalid canvas')
    levels=model['levels']
    if model['kind'] not in ('line','circle') or len(levels)<2 or any(not math.isfinite(v) for v in levels):raise ValueError('Invalid model')
    direction=1 if levels[-1]>levels[0] else -1
    if any(direction*(b-a)<=0 for a,b in zip(levels,levels[1:])):raise ValueError('Unordered levels')
    if sector is not None and (model['kind']!='circle' or len(sector)!=2 or any(not math.isfinite(v) for v in sector) or not 0<sector[1]<=360):raise ValueError('Invalid sector')
    if len(colors)!=len(levels)-1 or any(len(c)!=3 or any(type(v)is not int or not 0<=v<=255 for v in c) for c in colors):raise ValueError('Invalid colors')
    im=Image.new('RGBA',size)
    for y in range(size[1]):
        for x in range(size[0]):
            px,py=x+.5,y+.5
            if model['kind']=='circle':
                dx,dy=px-model['center'][0],py-model['center'][1]
                if sector is not None:
                    start,sweep=sector
                    if (math.degrees(math.atan2(dy,dx))-start)%360>=sweep:continue
                d=math.hypot(dx,dy)
            else:d=px*model['normal'][0]+py*model['normal'][1]
            for i,(a,b) in enumerate(zip(levels,levels[1:])):
                if min(a,b)<=d<max(a,b):im.putpixel((x,y),tuple(colors[i])+(255,));break
    return im


def contour(size, points, fill, stroke, width, *, boundary_mode="distance"):
    """Rasterize an explicit closed polygon sampled from a source contour."""
    if len(size)!=2 or any(type(v)is not int or not 1<=v<=128 for v in size):raise ValueError('Invalid canvas')
    if not 4<=len(points)<=257 or points[0]!=points[-1] or not 0<=width<=2 or boundary_mode not in ('distance','inner-edge'):raise ValueError('Closed contour and explicit stroke required')
    if any(len(p)!=2 or any(not math.isfinite(v) or abs(v)>4096 for v in p) for p in points):raise ValueError('Invalid contour sample')
    if any(len(c)!=3 or any(type(v)is not int or not 0<=v<=255 for v in c) for c in (fill,stroke)):raise ValueError('Invalid colors')
    if boundary_mode=='inner-edge' and width!=1:raise ValueError('Inner edge is one pixel')
    im=Image.new('RGBA',size);points_inside=set()
    def dist(p,a,b):
        dx,dy=b[0]-a[0],b[1]-a[1];n=dx*dx+dy*dy
        t=max(0,min(1,((p[0]-a[0])*dx+(p[1]-a[1])*dy)/n)) if n else 0
        return math.hypot(p[0]-a[0]-t*dx,p[1]-a[1]-t*dy)
    edges=list(zip(points,points[1:]))
    for y in range(size[1]):
        for x in range(size[0]):
            p=(x+.5,y+.5);inside=False
            for (a,b),(c,d) in edges:
                if (b>p[1])!=(d>p[1]) and p[0]<(c-a)*(p[1]-b)/(d-b)+a:inside=not inside
            if inside:points_inside.add((x,y))
    for x,y in points_inside:
        if boundary_mode=='inner-edge':
            is_edge=any((x+dx,y+dy) not in points_inside for dx,dy in ((1,0),(-1,0),(0,1),(0,-1)))
        else:is_edge=width>0 and min(dist((x+.5,y+.5),a,b) for a,b in edges)<=width
        im.putpixel((x,y),tuple(stroke if is_edge else fill)+(255,))
    return im


def exact_pattern(im, max_period=8):
    """Native opaque rectangular sample only. Exact periodicity is not intent."""
    if im.width*im.height>16384 or type(max_period)is not int or not 1<=max_period<=16:raise ValueError('Pattern budget')
    im=im.convert('RGBA');w,h=im.size;p=im.load()
    if any(v[3]!=255 for v in im.getdata()):return {'kind':'unknown','reason':'nonopaque region'}
    if len(set(im.getdata()))==1:return {'kind':'solid'}
    for a,b in sorted(((a,b) for a in range(1,max(1,min(max_period,w//2))+1) for b in range(1,max(1,min(max_period,h//2))+1)),key=lambda s:(s[0]*s[1],s)):
        if all(p[x,y]==p[x%a,y%b] for y in range(h) for x in range(w)):
            return {'kind':'periodic','period':[a,b],'tile':[[list(p[x,y][:3]) for x in range(a)] for y in range(b)],'notice':'Exact repetition only; artistic intent unverified.'}
    return {'kind':'unknown','reason':'no exact small period'}


def main():
    import argparse,json,hashlib
    from pathlib import Path
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest='command',required=True)
    b=sub.add_parser('bands');b.add_argument('--spec',required=True,type=Path);b.add_argument('--out-dir',required=True,type=Path)
    c=sub.add_parser('contour');c.add_argument('--spec',required=True,type=Path);c.add_argument('--out-dir',required=True,type=Path)
    d=sub.add_parser('pattern');d.add_argument('--image',required=True,type=Path);d.add_argument('--max-period',type=int,default=8)
    a=p.parse_args()
    if a.command=='pattern':
        with Image.open(a.image) as im:
            if getattr(im,'n_frames',1)!=1:raise ValueError('Choose frame explicitly')
            r=exact_pattern(im,a.max_period)
        print(json.dumps(r,indent=2));return
    root=Path(__file__).resolve().parents[1];out=a.out_dir.resolve()
    if (root/'plugin.json').exists() and out.is_relative_to(root) and not out.is_relative_to(root/'work'):raise ValueError('Keep source-derived outputs local')
    if out.exists():raise FileExistsError('Choose new output directory')
    raw=a.spec.read_bytes();s=json.loads(raw)
    if a.command=='bands':
        r=fit(s['groups'],s['kind'],tolerance=s['tolerance'],min_width=s.get('min_width',.25))
        im=render_bands(s['size'],r,s['colors'],sector=s.get('sector')) if r['accepted'] else None
    else:
        im=contour(s['size'],s['points'],s['fill'],s['stroke'],s['width'],boundary_mode=s.get('boundary_mode','distance'))
        r={'kind':'annotated-contour','accepted':None,'notice':'No independent geometric fit'}
    r.update(spec_sha256=hashlib.sha256(raw).hexdigest(),raster_written=im is not None)
    out.mkdir(parents=True,exist_ok=False)
    if im is not None:im.save(out/'candidate.png')
    (out/'report.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(r,indent=2))

if __name__=='__main__':main()
