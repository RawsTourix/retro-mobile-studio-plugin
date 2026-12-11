"""Deterministic offline retro graphics utilities."""
import argparse, json, hashlib, shutil, mimetypes, xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import urlsplit, unquote, quote
from PIL import Image, ImageChops, ImageColor, ImageDraw

def emit(o): print(json.dumps(o,ensure_ascii=False,indent=2))
def load(p):
    with Image.open(p) as i: return i.convert('RGBA')
def save(im,p):
    p=Path(p); p.parent.mkdir(parents=True,exist_ok=True); im.save(p)
def inspect(p):
    with Image.open(p) as i:
        return {'file':str(p),'format':i.format,'size':list(i.size),'mode':i.mode,'frames':getattr(i,'n_frames',1),'bytes':Path(p).stat().st_size,'sha256':hashlib.sha256(Path(p).read_bytes()).hexdigest(),'transparency':i.info.get('transparency') is not None or 'A' in i.getbands()}
def pixel_map(p):
    m=json.loads(Path(p).read_text()); rows=m['rows']; pal=m['palette']; w=len(rows[0]); assert w and all(len(r)==w for r in rows),'Nonrectangular map'
    colors={k:ImageColor.getcolor(v,'RGBA') if v is not None else (0,0,0,0) for k,v in pal.items()}; assert all(len(k)==1 for k in pal)
    im=Image.new('RGBA',(w,len(rows))); im.putdata([colors[c] for r in rows for c in r]); return im

def gif(im,p,n):
    if not 2<=n<=256: raise ValueError('colors must be 2..256')
    alpha=im.getchannel('A'); vals=set(alpha.getdata());
    if not vals <= {0,255}: raise ValueError('Partial alpha requires explicit threshold or background decision')
    transparent=0 in vals; rgb=im.convert('RGB'); q=rgb.quantize(colors=n-int(transparent),dither=Image.Dither.NONE)
    if transparent:
        # Reserve a unique index, independent of RGB palette matching.
        idx=n-1; palette=(q.getpalette()+[0]*768)[:768]; q.putpalette(palette); q.paste(idx,mask=alpha.point(lambda x:255-x)); save_kwargs={'transparency':idx,'optimize':False}
    else: save_kwargs={'optimize':True}
    Path(p).parent.mkdir(parents=True,exist_ok=True);q.save(p,format='GIF',**save_kwargs)
    return inspect(p)
def rectify(im,points,size):
    # Projective transform: map output rectangle corners to source corners.
    w,h=size
    if min(w,h)<2: raise ValueError('Rectified size must be at least 2x2')
    rows=[]
    for (x,y),(u,v) in zip([(0,0),(w-1,0),(w-1,h-1),(0,h-1)],zip(points[::2],points[1::2])):
        rows.extend([[x,y,1,0,0,0,-u*x,-u*y,u],[0,0,0,x,y,1,-v*x,-v*y,v]])
    for i in range(8):
        pivot=max(range(i,8),key=lambda j:abs(rows[j][i])); rows[i],rows[pivot]=rows[pivot],rows[i]
        if abs(rows[i][i])<1e-10: raise ValueError('Degenerate corner geometry')
        z=rows[i][i];rows[i]=[v/z for v in rows[i]]
        for j in range(8):
            if j!=i:
                z=rows[j][i];rows[j]=[a-z*b for a,b in zip(rows[j],rows[i])]
    return im.transform(tuple(size),Image.Transform.PERSPECTIVE,[r[-1] for r in rows],Image.Resampling.BILINEAR)
def sample(im,w,h,phase):
    if not all(0<=x<1 for x in phase): raise ValueError('phase must be >=0 and <1')
    out=Image.new('RGBA',(w,h));out.putdata([im.getpixel((min(im.width-1,int((x+phase[0])*im.width/w)),min(im.height-1,int((y+phase[1])*im.height/h)))) for y in range(h) for x in range(w)]);return out

def compare(a,b,p,f):
    if a.size!=b.size: raise ValueError('Dimensions differ; explicit alignment required')
    w,h=a.size; count=sum(x!=y for x,y in zip(a.getdata(),b.getdata())); diff=Image.new('RGB',(w,h));diff.putdata([(255,0,160) if x!=y else (235,235,235) for x,y in zip(a.getdata(),b.getdata())]);out=Image.new('RGB',(3*w*f+16, h*f+20),'white');d=ImageDraw.Draw(out)
    for i,(im,label) in enumerate([(a,'Reference'),(b,'Candidate'),(diff,'Changed')]):
        x=i*(w*f+8);d.text((x,2),label,fill='black');out.paste(im.resize((w*f,h*f),Image.Resampling.NEAREST),(x,20))
    save(out,p);return {'size':[w,h],'changed_pixels':count,'total_pixels':w*h,'comparison':str(p),'note':'Exact RGBA inequality; not a perceptual metric.'}
def validate(p):
    p=Path(p); errors=[]; warnings=[]
    try: doc=ET.parse(p).getroot()
    except ET.ParseError as e:return {'ok':False,'errors':[str(e)],'warnings':[]}
    if doc.tag!='wml':errors.append('Root must be wml')
    cards=doc.findall('card');ids={c.get('id') for c in cards if c.get('id')};
    if not cards:errors.append('No card elements')
    if len(ids)!=sum(bool(c.get('id')) for c in cards):errors.append('Duplicate card IDs')
    allowed={'wml','card','p','br','a','img','table','tr','td','b','i','u','strong','em','small','big','input','select','option','anchor','go','postfield','do','prev','noop','refresh','setvar','template','onevent','timer','head','meta','access','fieldset','optgroup'}
    for el in doc.iter():
        if el.tag not in allowed: warnings.append('Unrecognized subset tag: '+el.tag)
        if el.tag=='img' and el.get('alt') is None:errors.append('img missing alt')
        for attr in ('href','src'):
            v=el.get(attr)
            if not v:continue
            u=urlsplit(v)
            if u.scheme or u.netloc or '$' in v: warnings.append('Unverified external/dynamic URL: '+v);continue
            if not u.path:
                if u.fragment and u.fragment not in ids:errors.append('Missing card: '+v)
                continue
            if u.path.startswith('/'):warnings.append('Site-root URL not checked: '+v);continue
            path=p.parent/unquote(u.path)
            if not path.is_file():errors.append('Missing file: '+v);continue
            if el.tag=='img':
                try:
                    with Image.open(path) as im:
                        if im.width>122 or im.height>96:warnings.append('Exceeds provisional family graphics region: '+v)
                        if im.format!='GIF':warnings.append('Format not verified by GIF checker: '+v)
                except Exception:warnings.append('Cannot inspect image (WBMP may need separate tooling): '+v)
            if path.suffix.lower()=='.jad':
                kv={a.strip():b.strip() for line in path.read_text(errors='replace').splitlines() if ':' in line for a,b in [line.split(':',1)]}; jar=kv.get('MIDlet-Jar-URL',''); j=urlsplit(jar)
                if jar and not j.scheme and not j.netloc and not jar.startswith('/'):
                    jp=path.parent/j.path
                    if not jp.is_file():errors.append('Missing JAR: '+jar)
                    elif kv.get('MIDlet-Jar-Size')!=str(jp.stat().st_size):errors.append('JAD/JAR size mismatch: '+jar)
                else:warnings.append('JAR URL missing or not locally verifiable: '+v)
    return {'ok':not errors,'errors':errors,'warnings':warnings,'scope':'Static subset checks only; no DTD or device execution.'}
def render(p,out,size):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        exe=None if Path(pw.chromium.executable_path).is_file() else (shutil.which('chromium') or shutil.which('google-chrome'))
        kwargs={'headless':True}
        if exe: kwargs['executable_path']=exe
        b=pw.chromium.launch(**kwargs); page=b.new_page(viewport={'width':size[0],'height':size[1]},device_scale_factor=1)
        # Fulfill a synthetic origin from the explicitly selected local page directory.
        # No outbound HTTP or file:// navigation; reject traversal and foreign origins.
        src=Path(p).resolve();base=src.parent
        def route(r):
            u=urlsplit(r.request.url)
            if u.scheme!='http' or u.netloc!='retro.invalid':return r.abort()
            f=(base/unquote(u.path).lstrip('/')).resolve()
            if not f.is_relative_to(base) or not f.is_file():return r.fulfill(status=404,body='Not found')
            return r.fulfill(status=200,body=f.read_bytes(),content_type=mimetypes.guess_type(f.name)[0] or 'application/octet-stream')
        page.route('**/*',route)
        page.goto('http://retro.invalid/'+quote(src.name),wait_until='load');Path(out).parent.mkdir(parents=True,exist_ok=True);page.screenshot(path=out);metrics=page.evaluate('''() => ({scrollWidth:document.documentElement.scrollWidth,scrollHeight:document.documentElement.scrollHeight,images:[...document.images].map(i=>({src:i.getAttribute('src'),loaded:i.complete&&i.naturalWidth>0}))})''');b.close();return metrics

def main():
    ap=argparse.ArgumentParser();s=ap.add_subparsers(dest='cmd',required=True)
    for name in ['inspect','validate-wml']:
        a=s.add_parser(name);a.add_argument('source')
    for name in ['crop','rectify','sample-grid','pixel-map','gif','zoom','render-html']:
        a=s.add_parser(name);a.add_argument('source');a.add_argument('output')
        if name=='crop':a.add_argument('box',nargs=4,type=int)
        if name=='rectify':a.add_argument('corners',nargs=8,type=float);a.add_argument('--size',nargs=2,type=int,required=True)
        if name=='sample-grid':a.add_argument('width',type=int);a.add_argument('height',type=int);a.add_argument('--phase',nargs=2,type=float,default=[.5,.5])
        if name=='gif':a.add_argument('--colors',type=int,default=32)
        if name=='zoom':a.add_argument('--factor',type=int,default=4)
        if name=='render-html':a.add_argument('--size',nargs=2,type=int,default=[128,128])
    a=s.add_parser('compare');a.add_argument('source');a.add_argument('candidate');a.add_argument('output');a.add_argument('--factor',type=int,default=4)
    a=ap.parse_args();c=a.cmd
    if c=='inspect':emit(inspect(a.source));return
    if c=='validate-wml':r=validate(a.source);emit(r);raise SystemExit(0 if r['ok'] else 1)
    if Path(a.output).exists():raise FileExistsError('Output exists; use a new path')
    if c=='render-html':emit(render(a.source,a.output,a.size));return
    if c=='pixel-map':save(pixel_map(a.source),a.output)
    else:
        im=load(a.source)
        if c=='crop':save(im.crop(a.box),a.output)
        elif c=='rectify':save(rectify(im,a.corners,a.size),a.output)
        elif c=='sample-grid':save(sample(im,a.width,a.height,a.phase),a.output)
        elif c=='gif':emit(gif(im,a.output,a.colors));return
        elif c=='zoom':save(im.resize((im.width*a.factor,im.height*a.factor),Image.Resampling.NEAREST),a.output)
        elif c=='compare':emit(compare(im,load(a.candidate),a.output,a.factor));return
    emit(inspect(a.output))
if __name__=='__main__':main()
