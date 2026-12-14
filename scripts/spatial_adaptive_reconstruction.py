"""E16: spatial corruption hypotheses and structural evidence on a known canvas.

No reference-specific templates, semantic recognition or calibrated confidence.
"""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image
from inverse_rendering import Model, opaque, render, compare, raster_id, ints
from palette_detail_recovery import cells, recover, detail_mask
from unified_reconstruction import reconstruct
from structural_evidence import palette_evidence, hypotheses
from spatial_regions import segment
from structure_fitting import exact_pattern
from spatial_refinement import propose as propose_unknown

MIN_SIDE=6
MAX_LEAVES=8
MAX_DEPTH=3


def phase_signature(block):
    # Subtract each cell's mean, normalize bright cells only. A periodic
    # optical gain then has a reproducible signed phase signature.
    a=block.astype(float)
    means=a.mean(axis=(2,3),keepdims=True)
    valid=means[:,:,:, :, :].reshape(*a.shape[:2],3).mean(2)>40
    if valid.sum()<12:
        return None
    residual=(a-means)/np.maximum(means,40)
    return residual[valid].mean(axis=(0,3)).ravel()


def partition(block, threshold=.075):
    """Bounded axis split by optical-phase contrast, not semantic classes."""
    h,w=block.shape[:2]
    leaves=[]
    decisions=[]
    def visit(box,depth,budget):
        x,y,X,Y=box
        best=None
        if depth<MAX_DEPTH and budget>=2:
            for axis,lo,hi in ((0,x,X),(1,y,Y)):
                if hi-lo<2*MIN_SIDE:
                    continue
                for k in sorted({lo+(hi-lo)*i//4 for i in (1,2,3)}):
                    if min(k-lo,hi-k)<MIN_SIDE:
                        continue
                    aa=(x,y,k,Y) if axis==0 else (x,y,X,k)
                    bb=(k,y,X,Y) if axis==0 else (x,k,X,Y)
                    def sig(b):
                        l,t,r,bottom=b
                        return phase_signature(block[t:bottom,l:r])
                    a,b=sig(aa),sig(bb)
                    if a is None or b is None:
                        continue
                    distance=float(np.max(np.abs(a-b)))
                    if best is None or distance>best[0]:
                        best=(distance,aa,bb)
        if best and best[0]>=threshold:
            gain,aa,bb=best
            decisions.append(dict(box=list(box),children=[list(aa),list(bb)],phase_contrast=gain))
            visit(aa,depth+1,budget//2)
            visit(bb,depth+1,budget-budget//2)
        else:
            leaves.append(list(box))
    visit((0,0,w,h),0,MAX_LEAVES)
    return leaves,decisions


def evidence_for(im):
    a=np.asarray(im)
    colors,counts=np.unique(a.reshape(-1,3),axis=0,return_counts=True)
    if len(colors)<=256:
        evidence=palette_evidence(im)
    else:
        # Frequent observed colors only. Uncertain pixels stay unknown.
        order=sorted(range(len(colors)),key=lambda i:(-int(counts[i]),tuple(colors[i])))[:32]
        evidence=palette_evidence(im,[colors[i].tolist() for i in order],max_distance=12,min_margin=3)
    return evidence


def structural_report(im):
    evidence=evidence_for(im)
    regions=segment(evidence)
    # Full contours are exact on the provisional labels, never fitted to
    # idealized shapes. Compact summary; no huge embedded coordinate lists.
    return dict(mode=evidence["mode"],unknown_pixels=evidence["unknown_pixels"],
                regions=[{k:r[k] for k in ("id","label","area","bounds","boundary_edges","neighbors")}
                         for r in regions["regions"]],
                contour_roundtrip=regions["contours_roundtrip"],
                pattern=exact_pattern(im),notice="Candidate structure only; no object identity.")


def structural_candidates(im):
    """Reuse E06 affine/periodic hypotheses as optional raster proposals."""
    h=hypotheses(im,tolerance=3,max_period=4)
    w,H=im.size
    result=[]
    for m in h.get("models",[]):
        if m["kind"] not in h.get("eligible",[]):
            continue
        if m["kind"]=="constant":
            a=np.broadcast_to(m["rgb"],(H,w,3))
        elif m["kind"]=="affine_rgb":
            y,x=np.indices((H,w))
            a=np.stack([np.ones_like(x),x/max(1,w-1),y/max(1,H-1)],axis=2) @ np.array(m["coefficients"]).T
        else:
            tw,th=m["period"]
            y,x=np.indices((H,w))
            a=np.asarray(m["tile"])[y%th,x%tw]
        candidate=Image.fromarray(np.clip(np.rint(a),0,255).astype(np.uint8))
        if raster_id(candidate)!=raster_id(im):
            result.append((m["kind"],candidate))
    evidence=evidence_for(im)
    if 0<evidence['unknown_pixels']<=1024 and evidence['palette']:
        updated,rep=propose_unknown(im,evidence)
        h['unknown_label_proposals']=rep['proposed']
        if rep['proposed']:
            a=np.array(im)
            for i,(old,new) in enumerate(zip(evidence['labels'],updated['labels'])):
                if old<0 and new>=0:
                    a[i//w,i%w]=updated['palette'][new]
            result.append(('unknown_labels',Image.fromarray(a)))
    return result,h


def residual_map(obs, im, model):
    predicted=np.asarray(render(im,model),dtype=float)
    a=np.asarray(obs,dtype=float)-predicted
    w,h=im.size
    if obs.width%w or obs.height%h:
        return None
    sx,sy=obs.width//w,obs.height//h
    b=a.reshape(h,sy,w,sx,3).transpose(0,2,1,3,4)
    # Persistent signed error in an RGB channel, distinct from disagreement.
    bias=np.max(np.abs(b.mean(axis=(2,3))),axis=2)
    return np.clip(np.rint(bias),0,255).astype(np.uint8)


def spatial_reconstruct(observation,size,*,baseline=None):
    obs=opaque(observation)
    size=tuple(size)
    if not ints(size,2,1,128):
        raise ValueError("Invalid native canvas")
    if baseline is None:
        baseline=reconstruct(obs,size)
    anchor,_,spread,_,prior=baseline
    if anchor.size!=size:
        raise ValueError("Baseline canvas mismatch")
    block=cells(obs,size)
    leaves,decisions=partition(block) if block is not None else ([[0,0,*size]],[])
    candidate=anchor.copy()
    sx,sy=(obs.width//size[0],obs.height//size[1])
    reports=[]
    saved={"global":anchor}
    bias=np.zeros((size[1],size[0]),dtype=np.uint8)
    bias_available=block is not None
    # No split => no local overrides; preserve E15 exactly.
    if len(leaves)==1:
        m=Model(**prior["general_best"]["model"])
        if prior["family"]=="bounded-noise-hypothesis":
            m=Model(obs.size)
        b=residual_map(obs,anchor,m)
        if b is not None:
            bias=b
        else:
            bias_available=False
        reports.append(dict(box=leaves[0],mode=prior["family"],changed=0,
                            structure=structural_report(anchor)))
    else:
        for i,box in enumerate(leaves):
            x,y,X,Y=box
            native=anchor.crop(tuple(box))
            local=obs.crop((x*sx,y*sy,X*sx,Y*sy))
            best,_,report=recover(local,native.size)
            mode=report["mode"]
            row=report["forward_trials"][0]
            m=Model(**row["model"])
            oldloss=compare(local,render(native,m))["loss"]
            newloss=compare(local,render(best,m))["loss"]
            chosen=native
            reason="no_local_improvement"
            if mode=="bounded-noise-hypothesis":
                # Distinct likelihood family: do not compare NLL to RGB loss.
                # Preserve original anchor separately, and report the switch.
                chosen=best
                m=Model(local.size)
                reason="local_feasible_noise_family"
            elif newloss<oldloss-1e-8:
                chosen=best
                reason="local_forward_loss_improvement"
            # Structural alternatives evaluated under the same local model.
            # No modification to corroborated isolated colors or local ramps.
            proposals,h=structural_candidates(chosen)
            protected=detail_mask(chosen,chosen)
            structural=[]
            for kind,prop in proposals:
                changed=np.any(np.asarray(chosen)!=np.asarray(prop),axis=2)
                if np.any(changed & protected):
                    structural.append(dict(kind=kind,accepted=False,reason="protected_detail"))
                    continue
                a=compare(local,render(chosen,m))["loss"]
                b=compare(local,render(prop,m))["loss"]
                # Noise-family proposals retain their censored-likelihood result.
                accept=mode!="bounded-noise-hypothesis" and b<a-1e-8
                structural.append(dict(kind=kind,accepted=accept,before=a,after=b))
                if accept:
                    chosen=prop
            candidate.paste(chosen,(x,y))
            saved["local-%d"%i]=chosen
            b=residual_map(local,chosen,m)
            if b is not None:
                bias[y:Y,x:X]=b
            else:
                bias_available=False
            reports.append(dict(box=box,mode=mode,reason=reason,model=m.as_dict(),
                                changed=int(np.any(np.asarray(native)!=np.asarray(chosen),axis=2).sum()),
                                global_anchor_local_loss=oldloss,local_proposal_loss=newloss,
                                structural_hypotheses=h,structural_trials=structural,
                                structure=structural_report(chosen)))
    # Local-model mosaic is itself an unreviewed hypothesis, not an accepted
    # replacement. Cross-leaf JPEG/blur interactions are not reconstructed.
    changed=np.any(np.asarray(candidate)!=np.asarray(anchor),axis=2)
    combined=np.maximum(np.asarray(spread),np.max(np.abs(np.asarray(candidate,dtype=np.int16)-
                                                        np.asarray(anchor,dtype=np.int16)),axis=2))
    return candidate, saved, Image.fromarray(combined.astype(np.uint8)), Image.fromarray(bias), dict(
        status="unreviewed_candidate",size=list(size),global_sha256=raster_id(anchor),
        best_sha256=raster_id(candidate),split=len(leaves)>1,split_decisions=decisions,
        regions=reports,changed_pixels=int(changed.sum()),bias_available=bias_available,
        notice="Axis-aligned phase-driven partition, not semantic segmentation. Local fits reuse "
               "observations, crop boundaries change JPEG/blur, shared model errors can remain. "
               "Bias and disagreement are descriptive, not calibrated confidence.")


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("observation",type=Path)
    p.add_argument("--size",nargs=2,type=int,required=True)
    p.add_argument("--out-dir",type=Path,required=True)
    a=p.parse_args()
    out=a.out_dir.resolve()
    root=Path(__file__).resolve().parents[1]
    if out.exists() or (root/"plugin.json").exists() and out.is_relative_to(root) and not out.is_relative_to(root/"work"):
        raise ValueError("Choose new local output directory")
    with Image.open(a.observation) as im:
        best,bank,spread,bias,report=spatial_reconstruct(im,a.size)
    report["source_sha256"]=hashlib.sha256(a.observation.read_bytes()).hexdigest()
    out.mkdir(parents=True)
    best.save(out/"spatial-candidate.png")
    spread.save(out/"disagreement.png")
    if report["bias_available"]:
        bias.save(out/"residual-bias.png")
    for name,im in bank.items():
        im.save(out/(name+".png"))
    (out/"report.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")


if __name__=="__main__":
    main()
