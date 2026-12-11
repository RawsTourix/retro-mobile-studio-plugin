"""RM-37 4.40 display research: verified scheme mapping and explicit mask hypothesis.
No firmware writes. No claim about active theme or playback time units.
"""
import struct
from collections import Counter
from PIL import Image

PALE_OFFSETS=(132,756,1372,1996,2616,3236,3864,4484)
NAMES=('COMM','VIOL','RED_','ORAN','GRAY','GREE','TURQ','PINK')

def subchunks(section,tag):
    if len(section)<36 or len(section)%4 or section[8:12]!=tag:
        raise ValueError('Invalid section')
    check,size=struct.unpack_from('>II',section)
    if size!=len(section) or check!=sum(x[0] for x in struct.iter_unpack('>I',section[4:]))&0xffffffff:
        raise ValueError('Section integrity mismatch')
    p=20;items=[]
    while p+16<=len(section):
        ident,n,name,flags=struct.unpack_from('>II4sI',section,p)
        if n<16 or n%4 or p+n>len(section):raise ValueError('Invalid subchunk length')
        if name==b'\0'*4:
            if (ident,n,flags)!=(0,16,0) or p+n!=len(section):raise ValueError('Invalid terminator')
            return items
        items.append((name.decode('ascii'),p,n,ident,flags));p+=n
    raise ValueError('Missing terminator')

def themes(pale,schm):
    a=subchunks(pale,b'PALE');b=subchunks(schm,b'SCHM')
    if tuple(x[0] for x in a)!=NAMES or tuple(x[0] for x in b)!=NAMES:
        raise ValueError('Unexpected scheme names/order')
    result={}
    for i,((name,p,n,_,_),(other,q,m,_,_)) in enumerate(zip(a,b)):
        offset=PALE_OFFSETS[i]
        if not p+16<=offset<=p+n-512:raise ValueError('Palette outside subchunk')
        words=struct.unpack_from('>256H',pale,offset)
        if any(v>4095 for v in words):raise ValueError('Invalid RGB444 word')
        rgb=schm[q+24:q+m];count=256 if i==0 else 24
        if len(rgb)!=3*count or any(v%17 for v in rgb):raise ValueError('Invalid SCHM RGB888 table')
        converted=tuple((r//17<<8)|(g//17<<4)|(b//17) for r,g,b in struct.iter_unpack('BBB',rgb))
        if converted!=(words if i==0 else words[225:249]):raise ValueError('PALE/SCHM disagreement')
        result[name]=words
    return result

def rgb444(word):
    return tuple(((word>>shift)&15)*17 for shift in (8,4,0))

def render(w,h,mode,pixels,mask,palette,*,apply_mask=False):
    if not 1<=w*h<=65535 or mode not in (5,0x83):raise ValueError('Invalid geometry or mode')
    stride=(w+7)//8
    if len(pixels)!=(stride*h if mode==5 else w*h):raise ValueError('Pixel length mismatch')
    if mask is not None and len(mask)!=stride*h:raise ValueError('Mask length mismatch')
    pad=(1<<(stride*8-w))-1
    for plane in (pixels if mode==5 else None,mask):
        if plane is not None and any(plane[y*stride+stride-1]&pad for y in range(h)):
            raise ValueError('Nonzero row padding')
    rgba=[];outside=inside_zero=0
    for y in range(h):
        for x in range(w):
            bit=128>>(x%8);offset=y*stride+x//8
            v=int(bool(pixels[offset]&bit)) if mode==5 else pixels[y*w+x]
            opaque=mask is None or bool(mask[offset]&bit)
            if not opaque:
                outside+=1
                if v:raise ValueError('Nonzero stored pixel outside mask')
            elif v==0:inside_zero+=1
            color=((0,0,0) if v else (255,255,255)) if mode==5 else rgb444(palette[v])
            rgba.append((*color,255 if opaque or not apply_mask else 0))
    im=Image.new('RGBA',(w,h));im.putdata(rgba)
    return im,{'outside_zero':outside,'inside_zero':inside_zero}

def classify(commands):
    """Structural classification only; do not interpret repeat counts or units."""
    if not commands or commands[-1][1]!=2:raise ValueError('Missing terminal command')
    if len(commands)==1:return 'single_terminal'
    if all(c[1]==3 for c in commands[:-1]):return 'linear'
    if all(c[1] in (1,2,3) and (c[1]!=1 or c[3] in (1,2)) for c in commands):
        depth=0
        for _,op,_,a,_ in commands:
            if op==1:
                depth+=1 if a==1 else -1
                if depth<0:raise ValueError('Unbalanced repeat-like commands')
        if depth:raise ValueError('Unbalanced repeat-like commands')
        return 'repeat_like'
    return 'complex'

def write_indexed_gif(frames,durations,palette,path):
    """Single-play linear preview. Callers explicitly supply assumed milliseconds."""
    if not frames or len(frames)!=len(durations) or any(type(t) is not int or not 10<=t<=655350 or t%10 for t in durations):
        raise ValueError('GIF timing must be positive whole centiseconds')
    w,h,_,_,_=frames[0]
    if len(palette)!=256 or any(not 0<=v<=4095 for v in palette):raise ValueError('Invalid palette')
    flat=[v for word in palette for v in rgb444(word)];images=[]
    for fw,fh,mode,pixels,mask in frames:
        if (fw,fh,mode,mask)!=(w,h,0x83,None) or len(pixels)!=w*h:
            raise ValueError('Preview requires equal-size unmasked indexed frames')
        im=Image.frombytes('P',(w,h),pixels);im.putpalette(flat);images.append(im)
    # In-memory round-trip before exclusive output: reject coalesced or altered frames.
    import io
    buf=io.BytesIO()
    images[0].save(buf,format='GIF',save_all=True,append_images=images[1:],duration=durations,optimize=False,disposal=1)
    buf.seek(0)
    with Image.open(buf) as gif:
        if gif.n_frames!=len(images):raise ValueError('GIF frame count mismatch')
        for i,im in enumerate(images):
            gif.seek(i)
            if gif.convert('RGB').tobytes()!=im.convert('RGB').tobytes() or gif.info.get('duration')!=durations[i]:
                raise ValueError('GIF round-trip mismatch')
    from pathlib import Path
    with Path(path).open('xb') as f:f.write(buf.getvalue())
