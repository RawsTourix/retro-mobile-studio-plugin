"""Measure native raster properties; not an automatic authenticity classifier."""
import argparse
import hashlib
import io
import json
import statistics
import zipfile
from pathlib import Path
from collections import defaultdict
from PIL import Image

MAX_PIXELS=262144


def measure(im):
    if im.width*im.height>MAX_PIXELS: raise ValueError('Pixel budget')
    im=im.convert('RGBA');w,h=im.size;pixels=list(im.getdata())
    visible=[p[:3] for p in pixels if p[3]>0]
    colors=set(visible);box=im.getchannel('A').getbbox()
    edges=contrast=checker=blocks=0
    for y in range(h):
        for x in range(w):
            a=pixels[y*w+x]
            if a[3]==255:
                for j in ([y*w+x+1] if x+1<w else [])+([(y+1)*w+x] if y+1<h else []):
                    b=pixels[j]
                    if b[3]==255:
                        edges+=1;contrast+=a[:3]!=b[:3]
            if x+1<w and y+1<h:
                b,c,d=pixels[y*w+x+1],pixels[(y+1)*w+x],pixels[(y+1)*w+x+1]
                if all(p[3]==255 for p in (a,b,c,d)):
                    blocks+=1;checker+=a==d and b==c and a!=b
    return {'width':w,'height':h,'visible_bounds':list(box) if box else None,
            'visible_fraction':len(visible)/(w*h),'colors':len(colors),
            'partial_alpha':sum(0<p[3]<255 for p in pixels),
            'rgb444_only':bool(colors) and all(v%17==0 for p in colors for v in p),
            'opaque_neighbor_pairs':edges,'different_neighbor_fraction':contrast/edges if edges else None,
            'opaque_2x2_blocks':blocks,'alternating_2x2_fraction':checker/blocks if blocks else None}


def nokia_samples(root):
    root=Path(root);raw=(root/'report.json').read_bytes();report=json.loads(raw)
    if report['unsupported_references'] or not report['mask_hypothesis_applied']:
        raise ValueError('Expected complete explicit-mask export')
    refs=defaultdict(list)
    for r in report['records']:
        for a in r['references']:
            if a['status']!='decoded':raise ValueError('Undecoded reference')
            refs[a['raster_id']].append((r['id'],a))
    if set(refs)!=set(range(report['distinct_raster_mask_pairs'])):raise ValueError('Incomplete raster index')
    if {p.name for p in (root/'rasters').glob('*.png')}!={f'{i:04d}.png' for i in refs}:raise ValueError('Raster inventory mismatch')
    for i,items in sorted(refs.items()):
        a=items[0][1];mode=a['format'][-2:];w,h=a['size']
        if any((b['size'],b['format'][-2:],b['pixel_sha256'],b['mask_present'])!=(a['size'],mode,a['pixel_sha256'],a['mask_present']) for _,b in items):raise ValueError('Inconsistent raster metadata')
        path=root/'rasters'/f'{i:04d}.png';data=path.read_bytes()
        with Image.open(io.BytesIO(data)) as im:
            if im.format!='PNG' or im.size!=(w,h):raise ValueError('Raster mismatch')
            m=measure(im)
        family='mono' if mode=='05' else 'indexed'
        size='small_le24' if max(w,h)<=24 else 'large_ge64' if max(w,h)>=64 else 'medium_25_63'
        yield dict(m,id=f'rm37:{i:04d}',group='rm37:'+family+':'+size,collection='rm37',sha256=hashlib.sha256(data).hexdigest(),references=len(items),mask=a['mask_present'],scheme=report['scheme'])


def web_samples(archive):
    with zipfile.ZipFile(archive) as z:
        index=json.loads(z.read('index.json'));seen=set()
        for a in index['assets']:
            if a['collection'] not in ('silk','mini') or a['id'] in seen:raise ValueError('Unexpected collection or duplicate ID')
            seen.add(a['id']);raw=z.read(a['file'])
            if hashlib.sha256(raw).hexdigest()!=a['sha256']:raise ValueError('Source hash mismatch')
            with Image.open(io.BytesIO(raw)) as im:
                if list(im.size)!=a['metrics_first_frame']['native_size']:raise ValueError('Native size mismatch')
                m=measure(im)
            yield dict(m,id=a['id'],group=a['collection'],collection=a['collection'],sha256=a['sha256'])


def summarize(samples):
    groups=defaultdict(list)
    for a in samples:groups[a['group']].append(a)
    def stats(values):
        values=sorted(v for v in values if v is not None)
        if not values:return None
        return {'n':len(values),'min':values[0],'median':statistics.median(values),'max':values[-1]}
    return {g:{'count':len(items),'width':stats([a['width'] for a in items]),'height':stats([a['height'] for a in items]),'colors':stats([a['colors'] for a in items]),'visible_fraction':stats([a['visible_fraction'] for a in items]),'different_neighbor_fraction':stats([a['different_neighbor_fraction'] for a in items]),'alternating_2x2_fraction':stats([a['alternating_2x2_fraction'] for a in items]),'partial_alpha_assets':sum(a['partial_alpha']>0 for a in items),'rgb444_assets':sum(a['rgb444_only'] for a in items)} for g,items in sorted(groups.items())}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--nokia-display',type=Path);p.add_argument('--web-library-zip',type=Path);p.add_argument('--out-dir',required=True,type=Path);a=p.parse_args()
    if not (a.nokia_display or a.web_library_zip):raise ValueError('Specify a source')
    root=Path(__file__).resolve().parents[1];out=a.out_dir.resolve()
    if (root/'plugin.json').exists() and out.is_relative_to(root) and not out.is_relative_to(root/'work'):raise ValueError('Keep derived asset reports local')
    if out.exists():raise FileExistsError('Choose new output directory')
    samples=list(nokia_samples(a.nokia_display)) if a.nokia_display else []
    if a.web_library_zip:samples.extend(web_samples(a.web_library_zip))
    report={'schema_version':1,'count':len(samples),'groups':summarize(samples),'limitations':['Nokia RGBA uses explicit mask hypothesis and selected scheme; not verified LCD appearance.','Size buckets are geometric, not semantic categories.','Animation frames are correlated; distinct raster/mask tuples are not independent designs.','Alternating 2x2 patterns are a dither indicator, not proof of artistic intent.','Only opaque neighbors/blocks contribute to adjacency metrics; partial alpha counted separately.','First frame only for web assets. No automatic authenticity score.']}
    out.mkdir(parents=True);(out/'summary.json').write_text(json.dumps(report,indent=2)+'\n');(out/'private-assets.json').write_text(json.dumps(samples,indent=2)+'\n');print(json.dumps(report,indent=2))

if __name__=='__main__':main()
