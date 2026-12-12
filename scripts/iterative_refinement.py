"""Bounded native RGBA revisions: explicit edit masks, locks and reversible audit."""
import argparse
import hashlib
import json
from pathlib import Path
from PIL import Image

MAX_PIXELS=128*128


def digest(im):
    if im.mode!='RGBA':raise ValueError('Expected RGBA')
    return hashlib.sha256(f'{im.width}x{im.height}:RGBA:'.encode()+im.tobytes()).hexdigest()


def binary(im,size):
    if im.mode!='L' or im.size!=size or any(v not in (0,255) for v in im.getdata()):
        raise ValueError('Expected same-size binary L mask')
    return {i for i,v in enumerate(im.getdata()) if v==255}


def revise(base,candidate,allowed,locked,spec):
    if base.mode!='RGBA' or candidate.mode!='RGBA' or base.size!=candidate.size or base.width*base.height>MAX_PIXELS or max(base.size)>128:
        raise ValueError('Same native RGBA canvas required')
    if any(p[3] not in (0,255) for im in (base,candidate) for p in im.getdata()):raise ValueError('Binary alpha required')
    if spec['base_sha256']!=digest(base) or spec['candidate_sha256']!=digest(candidate):raise ValueError('Stale base or candidate')
    reason=spec['reason'];limit=spec['max_changes']
    if not isinstance(reason,str) or not reason.strip() or type(limit) is not int or not 1<=limit<=MAX_PIXELS:
        raise ValueError('Explicit reason and pixel budget required')
    permit=binary(allowed,base.size);protect=binary(locked,base.size)
    if not permit or permit&protect:raise ValueError('Empty edit region or overlapping lock')
    a,b=list(base.getdata()),list(candidate.getdata());changed={i for i,(x,y) in enumerate(zip(a,b)) if x!=y}
    if changed-permit or changed&protect:raise ValueError('Change outside permitted region')
    if not changed or len(changed)>limit:raise ValueError('Empty revision or pixel budget exceeded')
    w,h=base.size;diff=Image.new('RGBA',base.size);changes=[]
    for i in sorted(changed):
        x,y=i%w,i//w;changes.append({'xy':[x,y],'before':list(a[i]),'after':list(b[i])})
        diff.putpixel((x,y),(0,170,100,255) if not a[i][3] and b[i][3] else (220,70,70,255) if a[i][3] and not b[i][3] else (230,160,30,255))
    report={'schema_version':1,'size':[w,h],'reason':reason,'base_sha256':digest(base),'result_sha256':digest(candidate),
            'allowed_sha256':hashlib.sha256(allowed.tobytes()).hexdigest(),'locked_sha256':hashlib.sha256(locked.tobytes()).hexdigest(),
            'allowed_pixels':len(permit),'locked_pixels':len(protect),'changed_pixels':len(changed),'unchanged_pixels':w*h-len(changed),
            'outside_edit_changes':0,'locked_changes':0,'max_changes':limit,'changes':changes,'visual_status':'unreviewed'}
    return candidate.copy(),diff,report


def rollback(result,report):
    if digest(result)!=report['result_sha256'] or list(result.size)!=report['size']:raise ValueError('Revision result mismatch')
    restored=result.copy();seen=set()
    for edit in report['changes']:
        x,y=edit['xy'];p=(x,y)
        if p in seen or not (0<=x<result.width and 0<=y<result.height) or result.getpixel(p)!=tuple(edit['after']):raise ValueError('Invalid edit log')
        seen.add(p);restored.putpixel(p,tuple(edit['before']))
    if digest(restored)!=report['base_sha256']:raise ValueError('Rollback integrity mismatch')
    return restored


def load(path,mode):
    with Image.open(path) as im:
        if im.format!='PNG' or im.mode!=mode or getattr(im,'n_frames',1)!=1 or max(im.size)>128:raise ValueError('Expected native single-frame PNG: '+str(path))
        return im.copy()


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--base',type=Path,required=True);p.add_argument('--candidate',type=Path,required=True);p.add_argument('--allowed',type=Path,required=True);p.add_argument('--locked',type=Path,required=True);p.add_argument('--spec',type=Path,required=True);p.add_argument('--out-dir',type=Path,required=True);a=p.parse_args()
    root=Path(__file__).resolve().parents[1];out=a.out_dir.resolve()
    if (root/'plugin.json').exists() and out.is_relative_to(root) and not out.is_relative_to(root/'work'):raise ValueError('Keep private revisions local')
    if out.exists():raise FileExistsError('Choose new revision directory')
    base=load(a.base,'RGBA');candidate=load(a.candidate,'RGBA');allowed=load(a.allowed,'L');locked=load(a.locked,'L')
    im,diff,report=revise(base,candidate,allowed,locked,json.loads(a.spec.read_text(encoding='utf-8')))
    if rollback(im,report).tobytes()!=base.tobytes():raise ValueError('Rollback failed')
    out.mkdir(parents=True,exist_ok=False)
    for name,img in [('base',base),('result',im),('diff',diff),('allowed',allowed),('locked',locked)]:img.save(out/(name+'.png'))
    report['rollback_verified']=True
    (out/'revision.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8');print(json.dumps({k:v for k,v in report.items() if k!='changes'},indent=2))

if __name__=='__main__':main()
