"""Conservative, non-propagating proposals for unknown opaque color labels."""
import argparse
import hashlib
import json
import math
from collections import Counter
from pathlib import Path
from PIL import Image
from spatial_regions import segment
from structural_evidence import native, label_preview

DEFAULTS = dict(radius=2, min_support=3, dominance=.85, max_neighbor_distance=65., max_palette_distance=65., max_color_penalty=12.)


def propose(image, evidence, **options):
    cfg = dict(DEFAULTS, **options)
    if set(cfg) != set(DEFAULTS):
        raise ValueError('Unknown setting')
    radius, support = cfg['radius'], cfg['min_support']
    dominance = cfg['dominance']
    if type(radius) is not int or not 1 <= radius <= 4 or type(support) is not int or not 2 <= support <= 32:
        raise ValueError('Invalid neighborhood settings')
    if not math.isfinite(dominance) or not .5 < dominance <= 1:
        raise ValueError('Invalid dominance')
    for key in ('max_neighbor_distance','max_palette_distance','max_color_penalty'):
        if not math.isfinite(cfg[key]) or not 0 <= cfg[key] <= 442:
            raise ValueError('Invalid color threshold')
    if not cfg['max_neighbor_distance']:
        raise ValueError('Neighbor distance must be positive')
    im = native(image); w,h = im.size
    if list(im.size) != evidence['size']:
        raise ValueError('Source size mismatch')
    segment(evidence)  # validates label map and palette
    labels = evidence['labels']; palette = evidence['palette']; pixels = list(im.getdata())
    if any(l >= 0 and p[3] != 255 for p,l in zip(pixels,labels)):
        raise ValueError('Known label on nonopaque input')
    if evidence.get('mode') == 'exact' and any(l >= 0 and tuple(palette[l]) != p[:3] for p,l in zip(pixels,labels)):
        raise ValueError('Exact label inconsistent with source')
    updated = labels.copy(); edits=[]; rejected=Counter()
    # All votes use only original known labels, never previous proposals.
    for i,l in enumerate(labels):
        if l >= 0: continue
        if pixels[i][3] != 255:
            rejected['nonopaque'] += 1; continue
        if not palette:
            rejected['no_palette'] += 1; continue
        x,y = i%w,i//w; color = pixels[i][:3]
        ds = [math.dist(color,c) for c in palette]; nearest = min(ds)
        votes=[]
        for rad in (radius,radius*2):
            weights=Counter(); counts=Counter()
            for b in range(max(0,y-rad),min(h,y+rad+1)):
                for a in range(max(0,x-rad),min(w,x+rad+1)):
                    k=b*w+a; d2=(a-x)**2+(b-y)**2
                    if not d2 or d2>rad*rad or labels[k]<0:continue
                    d=math.dist(color,pixels[k][:3]); limit=cfg['max_neighbor_distance']
                    if d>=limit:continue
                    weights[labels[k]] += (1-d/limit)**2/(1+d2)
                    counts[labels[k]] += 1
            if not weights:break
            winner=min(weights,key=lambda z:(-weights[z],z))
            share=weights[winner]/sum(weights.values())
            if counts[winner]<support or share<dominance:break
            votes.append((winner,share,counts[winner]))
        if len(votes)!=2 or votes[0][0]!=votes[1][0]:
            rejected['insufficient_spatial_agreement']+=1;continue
        winner=votes[0][0]
        if ds[winner]>cfg['max_palette_distance'] or ds[winner]-nearest>cfg['max_color_penalty']:
            rejected['palette_conflict']+=1;continue
        updated[i]=winner
        edits.append({'xy':[x,y],'label':winner,'palette_distance':ds[winner], 'color_penalty':ds[winner]-nearest,'support':[v[2] for v in votes],'vote_share':[v[1] for v in votes]})
    result={'size':[w,h],'palette':palette,'labels':updated,'mode':'spatial_proposals','unknown_pixels':updated.count(-1)}
    return result, {'settings':cfg,'proposed':len(edits),'known_changes':0,'unknown_before':labels.count(-1),'unknown_after':updated.count(-1),'rejected':dict(rejected),'edits':edits,'notice':'Unknown-only proposals, not verified labels. Votes use fixed original seeds; no propagation, native-grid recovery, or semantic classification.'}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--image',type=Path,required=True);p.add_argument('--evidence',type=Path,required=True);p.add_argument('--settings',type=Path);p.add_argument('--out-dir',type=Path,required=True);a=p.parse_args()
    root=Path(__file__).resolve().parents[1];out=a.out_dir.resolve()
    if (root/'plugin.json').exists() and out.is_relative_to(root) and not out.is_relative_to(root/'work'):raise ValueError('Keep private reports local')
    if out.exists():raise FileExistsError('Choose new directory')
    raw=a.evidence.read_bytes();source=a.image.read_bytes();e=json.loads(raw)
    if e.get('source_sha256') and e['source_sha256']!=hashlib.sha256(source).hexdigest():raise ValueError('Evidence source hash mismatch')
    with Image.open(a.image) as im:r,report=propose(im,e,**(json.loads(a.settings.read_text()) if a.settings else {}))
    report.update(source_sha256=hashlib.sha256(source).hexdigest(),evidence_sha256=hashlib.sha256(raw).hexdigest())
    out.mkdir(parents=True,exist_ok=False);label_preview(r).save(out/'labels.png');(out/'evidence.json').write_text(json.dumps(r,indent=2)+'\n');(out/'proposals.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k!='edits'}))
if __name__=='__main__':main()
