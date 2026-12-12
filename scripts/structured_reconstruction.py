"""Source-constrained curve and glyph candidates; explicit annotations, no automatic recognition."""
import argparse
import hashlib
import json
import math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont


def canvas(size):
    if len(size)!=2 or any(type(v) is not int or not 1<=v<=128 for v in size):
        raise ValueError('Invalid target size')
    return Image.new('RGBA',tuple(size))


def rgb(c):
    if len(c)!=3 or any(type(v) is not int or not 0<=v<=255 for v in c):
        raise ValueError('Invalid RGB')
    return tuple(c)+(255,)


def curve_points(start,segments,steps=32):
    p=tuple(start);points=[p]
    if not 1<=len(segments)<=64:raise ValueError('Invalid path length')
    for a,b,c in segments:
        for i in range(1,steps+1):
            t=i/steps;u=1-t
            points.append(tuple(u**3*p[j]+3*u*u*t*a[j]+3*u*t*t*b[j]+t**3*c[j] for j in (0,1)))
        p=tuple(c)
    if p!=tuple(start):raise ValueError('Path must close explicitly')
    return points


def inside(p,poly):
    x,y=p;hit=False
    for (a,b),(c,d) in zip(poly,poly[1:]):
        if (b>y)!=(d>y) and x<(c-a)*(y-b)/(d-b)+a:hit=not hit
    return hit


def distance(p,a,b):
    dx,dy=b[0]-a[0],b[1]-a[1];den=dx*dx+dy*dy
    t=max(0,min(1,((p[0]-a[0])*dx+(p[1]-a[1])*dy)/den)) if den else 0
    return math.hypot(p[0]-a[0]-t*dx,p[1]-a[1]-t*dy)


def rainbow(spec):
    im=canvas(spec['size']);w,h=im.size;sw,sh=spec['source_size']
    if not 0<sw<=4096 or not 0<sh<=4096:raise ValueError('Invalid source extent')
    cx,cy=spec['center'];outer=spec['outer_axes'];inner=spec['inner_axes']
    if not all(0<i<o for i,o in zip(inner,outer)):raise ValueError('Ellipses must nest')
    bands=spec['bands'];ends=[b['end'] for b in bands]
    if not ends or ends[-1]!=1 or any(a>=b for a,b in zip([0]+ends,ends)):raise ValueError('Band boundaries must be strictly ordered')
    radii=[tuple(o+(i-o)*t for o,i in zip(outer,inner)) for t in [0]+ends]
    colors=[rgb(b['rgb']) for b in bands]
    cloud=spec['cloud'];poly=curve_points(cloud['start'],cloud['segments']);poly=[(x*w/sw,y*h/sh) for x,y in poly]
    fill=rgb(cloud['fill']);stroke=rgb(cloud['stroke']);width=cloud['stroke_width_px']
    if not 0<width<=2:raise ValueError('Invalid stroke width')
    for y in range(h):
        for x in range(w):
            sx,sy=(x+.5)*sw/w,(y+.5)*sh/h
            if sx<=cx and sy<=cy:
                q=[((sx-cx)/a)**2+((sy-cy)/b)**2 for a,b in radii]
                for j,col in enumerate(colors):
                    if q[j]<=1<q[j+1]:im.putpixel((x,y),col);break
            p=x+.5,y+.5
            if inside(p,poly):
                dist=min(distance(p,a,b) for a,b in zip(poly,poly[1:]))
                im.putpixel((x,y),stroke if dist<=width else fill)
    return im


def glyph_mask(font,char,size,threshold=128):
    if not 1<=threshold<=255:raise ValueError('Invalid threshold')
    f=ImageFont.truetype(str(font),160);bb=f.getbbox(char)
    mask=Image.new('L',(bb[2]-bb[0],bb[3]-bb[1]));ImageDraw.Draw(mask).text((-bb[0],-bb[1]),char,font=f,fill=255)
    box=mask.getbbox()
    if not box:raise ValueError('Empty glyph')
    # Coverage sampling of a font master, then one binary rasterization.
    return mask.crop(box).resize(tuple(size),Image.Resampling.BOX).point(lambda v:255 if v>=threshold else 0)


def lettering(spec,font):
    im=canvas(spec['size']);w,h=im.size;text=spec['text'];boxes=spec['glyph_boxes'];baseline=spec['baseline'];ink=rgb(spec['ink'])
    if not text or len(text)!=len(boxes) or len(text)>32:raise ValueError('Transcribe and annotate each glyph')
    right=0
    for char,(x0,y0,x1,y1) in zip(text,boxes):
        if any(type(v) is not int for v in (x0,y0,x1,y1)) or not right<=x0<x1<=w or not 0<=y0<y1==baseline<=h:raise ValueError('Glyph boxes must be ordered on shared baseline')
        mask=glyph_mask(font,char,(x1-x0,y1-y0),spec.get('threshold',128));im.paste(ink,(x0,y0,x1,y1),mask);right=x1
    return im


def rounded_contour(vertices):
    # Each vertex contains x, y and a reviewed corner fraction in [0,.49].
    if not 3<=len(vertices)<=64:raise ValueError('Invalid contour')
    pts=[]
    for i,(x,y,r) in enumerate(vertices):
        if not 0<=r<=.49:raise ValueError('Invalid corner fraction')
        a,b=vertices[i-1],vertices[(i+1)%len(vertices)]
        p=(x+(a[0]-x)*r,y+(a[1]-y)*r);q=(x+(b[0]-x)*r,y+(b[1]-y)*r)
        for j in range(9):
            t=j/8;u=1-t
            pts.append((u*u*p[0]+2*u*t*x+t*t*q[0],u*u*p[1]+2*u*t*y+t*t*q[1]))
    return pts+[pts[0]]


def outline_lettering(spec):
    im=canvas(spec['size']);w,h=im.size;ink=rgb(spec['ink']);text=spec['text'];glyphs=spec['outlines'];baseline=spec['baseline']
    if not text or len(glyphs)!=len(text) or len(text)>32:raise ValueError('One outline entry per transcribed glyph')
    right=0
    for char,g in zip(text,glyphs):
        x0,y0,x1,y1=g['box'];sw,sh=g['source_size']
        if g['char']!=char or any(type(v) is not int for v in g['box']) or not right<=x0<x1<=w or not 0<=y0<y1==baseline<=h or not 0<sw<=4096 or not 0<sh<=4096:raise ValueError('Invalid glyph geometry')
        if not 1<=len(g['contours'])<=8:raise ValueError('Invalid contour count')
        contours=[]
        for vertices in g['contours']:
            if any(not (0<=x<=sw and 0<=y<=sh) for x,y,r in vertices):raise ValueError('Contour outside glyph master')
            contours.append(rounded_contour(vertices))
        for y in range(y0,y1):
            for x in range(x0,x1):
                # Even-odd fill preserves explicitly annotated counters.
                p=((x-x0+.5)*sw/(x1-x0),(y-y0+.5)*sh/(y1-y0))
                if sum(inside(p,c) for c in contours)%2:im.putpixel((x,y),ink)
        right=x1
    return im


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--kind',choices=['rainbow','text','outline-text'],required=True);p.add_argument('--spec',type=Path,required=True);p.add_argument('--font',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    spec=json.loads(a.spec.read_text(encoding='utf-8'))
    if a.kind=='text' and a.font is None:raise ValueError('Supply an explicit font candidate')
    im=rainbow(spec) if a.kind=='rainbow' else outline_lettering(spec) if a.kind=='outline-text' else lettering(spec,a.font)
    with a.output.open('xb') as f:im.save(f,format='PNG')
    print(json.dumps({'size':list(im.size),'bounds':im.getchannel('A').getbbox(),'spec_sha256':hashlib.sha256(a.spec.read_bytes()).hexdigest(),'font_sha256':hashlib.sha256(a.font.read_bytes()).hexdigest() if a.font else None,'notice':'Annotated geometric or font candidate, not recovered source pixels.'}))

if __name__=='__main__':main()
