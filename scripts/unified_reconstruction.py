"""E15: unified, bounded reconstruction proposals and local arbitration.

No automatic visual acceptance or native-size proof. Uncertainty maps show
candidate disagreement, not calibrated probabilities or independent errors.
"""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image
from grid import analyze as strict_grid
from degradation_analysis import analyze as periodic_grid
from inverse_rendering import Model, opaque, render, compare, raster_id, known_canvas, ints
from joint_optimization import optimize
from palette_detail_recovery import recover

MAX_WORK = 10_000_000
MAX_EXTERNAL = 8


def grid_hypotheses(obs):
    strict = strict_grid(obs)
    periodic = periodic_grid(obs)
    proposals = {}
    def add(box, size, source):
        if not ints(size,2,1,128) or min(size)<2:
            return
        key = (tuple(box),tuple(size))
        proposals.setdefault(key, []).append(source)
    if strict["complete_cells"]:
        c = strict["complete_cells"]
        add(c["box_xyxy"],c["size"],"strict-edge")
    edge = periodic["edge_lattice"]
    if edge:
        px,py = edge["pitch"]
        x,y = edge["phase"]
        right = obs.width-(obs.width-x)%px
        bottom = obs.height-(obs.height-y)%py
        add((x,y,right,bottom),((right-x)//px,(bottom-y)//py),"periodic-edge")
    # A dark valley is NOT an established art-cell edge.
    return [dict(box=list(box),size=list(size),sources=sources)
            for (box,size),sources in proposals.items()], strict, periodic


def key_model(model):
    return json.dumps(model.as_dict(),sort_keys=True)


def array(im):
    return np.asarray(im,dtype=np.int16)


def disagreement(images):
    """Maximum RGB channel range per pixel across same-canvas alternatives."""
    if not images:
        raise ValueError("No candidate images")
    lo=hi=array(images[0])
    for im in images[1:]:
        if im.size != images[0].size:
            raise ValueError("Different geometry; no implicit alignment")
        a=array(im)
        lo=np.minimum(lo,a)
        hi=np.maximum(hi,a)
    return Image.fromarray(np.max(hi-lo,axis=2).astype(np.uint8))


def local_fusion(obs, anchor, model, alternatives, *, locked=None, tile=8, limit=12):
    """Use only the anchor observation model for all local comparisons.

    Propose tile substitutions using local predicted RGB residual; re-render
    the full image for every accepted edit, require strictly improved global
    E12 loss. No blending or neighborhood smoothing.
    """
    w,h=anchor.size
    if model.crop != (0,0,0,0) or tuple(model.extent)!=obs.size:
        return anchor,[], "unsupported_geometry"
    if locked is None:
        locked=np.zeros((h,w),dtype=bool)
    else:
        locked=np.asarray(locked,dtype=bool)
        if locked.shape != (h,w):
            raise ValueError("Lock mask size mismatch")
    if not 1<=limit<=12 or not 2<=tile<=16:
        raise ValueError("Invalid fusion budget")
    oa=array(obs)
    initial=array(anchor)
    current=anchor.copy()
    baseline=compare(obs,render(current,model))["loss"]
    ranked=[]
    for other in alternatives[:6]:
        if other.size!=anchor.size or raster_id(other)==raster_id(anchor):
            continue
        a=array(other)
        pred=array(render(other,model))
        residual=np.abs(oa-pred).mean(2)
        ranked.append((other,a,residual))
    anchor_res=np.abs(oa-array(render(anchor,model))).mean(2)
    proposals=[]
    for y in range(0,h,tile):
        for x in range(0,w,tile):
            x1,y1=min(w,x+tile),min(h,y+tile)
            # Conservative observation-space rectangle; fractional boundaries
            # are rounded inward for the proposal heuristic only.
            l,t=int(np.ceil(x*obs.width/w)),int(np.ceil(y*obs.height/h))
            r,b=int(x1*obs.width/w),int(y1*obs.height/h)
            if r<=l or b<=t:
                continue
            base=float(anchor_res[t:b,l:r].mean())
            for j,(_,a,res) in enumerate(ranked):
                changed=np.any(initial[y:y1,x:x1]!=a[y:y1,x:x1],axis=2)
                if not changed.any() or np.any(changed & locked[y:y1,x:x1]):
                    continue
                gain=base-float(res[t:b,l:r].mean())
                if gain>.05:
                    proposals.append((gain,x,y,x1,y1,j))
    proposals.sort(key=lambda p:(-p[0],p[2],p[1],p[5]))
    edits=[]
    occupied=set()
    attempts=0
    for _,x,y,x1,y1,j in proposals:
        if (x,y) in occupied or attempts>=limit:
            continue
        attempts+=1
        candidate=current.copy()
        candidate.paste(ranked[j][0].crop((x,y,x1,y1)),(x,y))
        loss=compare(obs,render(candidate,model))["loss"]
        if loss<baseline-1e-8:
            edits.append(dict(box=[x,y,x1,y1],source=raster_id(ranked[j][0]),before=baseline,after=loss))
            current=candidate
            baseline=loss
            occupied.add((x,y))
    return current,edits,"tested"


def reconstruct(obs, size, *, external=(), locked=None, fuse=True):
    obs=opaque(obs)
    size=tuple(size)
    if not ints(size,2,1,128) or any(a<2*b for a,b in zip(obs.size,size)):
        raise ValueError("Known canvas requires >=2 observation pixels per axis")
    if obs.width*obs.height*28>MAX_WORK:
        raise ValueError("Observation exceeds search budget")
    external=list(external)
    if len(external)>MAX_EXTERNAL:
        raise ValueError("Too many external structural candidates")
    if locked is not None and np.asarray(locked).shape!=(size[1],size[0]):
        raise ValueError("Lock mask size mismatch")
    trials=known_canvas(obs,size)
    base_models={key_model(m):m for _,_,m in trials}
    # E14 internally calls E13 and supplies its near alternatives and model scores.
    best14, near14, report14=recover(obs,size)
    for i,(im,row) in enumerate(near14):
        if "model" in row:
            trials.append(("E14-forward-"+str(i),im,Model(**row["model"])))
    # Retain the E13 family even if E14's general shortlist discarded it.
    best13, near13, report13=optimize(obs,size)
    if best13 is not None:
        trials.append(("E13-best",best13,Model(**report13["best"]["model"])))
        for i,(im,row) in enumerate(near13[:4]):
            trials.append(("E13-near-"+str(i),im,Model(**row["model"])))
    # Structural hypotheses are explicitly authored native rasters, not
    # automatically inferred E05–E08 geometry. Compare them with the same
    # finite model bank used for existing proposals.
    # Bound external evaluation to the standard E12 models plus E13 best.
    if best13 is not None:
        m=Model(**report13["best"]["model"])
        base_models[key_model(m)]=m
    for i,im in enumerate(external):
        im=opaque(im,native=True)
        if im.size!=size:
            raise ValueError("External raster canvas mismatch")
        for j,m in enumerate(base_models.values()):
            trials.append(("structural-%d:%d"%(i,j),im,m))
    rows=[]
    unique={}
    for label,im,m in trials:
        k=(raster_id(im),key_model(m))
        if k in unique:
            rows[unique[k]][0]["aliases"].append(label)
            continue
        unique[k]=len(rows)
        rows.append((dict(name=label,aliases=[label],sha256=k[0],model=m.as_dict(),
                          **compare(obs,render(im,m))),im,m))
    rows.sort(key=lambda row:(row[0]["loss"],row[0]["name"]))
    general,anchor,model=rows[0]
    family=report14["mode"]
    if family=="bounded-noise-hypothesis":
        # Never compare a negative log likelihood to an RGB MAE numerically.
        # Keep all feasible noise alternatives and the best general raster.
        chosen=best14
        noise=[im for im,row in near14 if "nll" in row]
        alternatives=[chosen]+noise
        edits=[]
        fusion_status="noise_family_not_fused"
        # Family disagreement is reported separately, not silently erased.
        competing=[anchor]
    else:
        alternatives=[im for row,im,_ in rows if row["loss"]<=general["loss"]+.5]
        chosen=anchor
        edits=[]
        fusion_status="disabled"
        if fuse:
            pool=[]
            seen={raster_id(anchor)}
            for row,im,_ in rows:
                sha=raster_id(im)
                if sha not in seen:
                    seen.add(sha)
                    pool.append(im)
                if len(pool)==6:
                    break
            chosen,edits,fusion_status=local_fusion(obs,anchor,model,pool,locked=locked)
        alternatives=[chosen]+alternatives
        competing=[]
    distinct={raster_id(im):im for im in alternatives}
    maps=disagreement(list(distinct.values()))
    combined=disagreement([*distinct.values(),*competing])
    best_loss=compare(obs,render(chosen,model))["loss"] if family!="bounded-noise-hypothesis" else None
    regions=[]
    spread=np.asarray(maps)
    for y in range(0,size[1],8):
        for x in range(0,size[0],8):
            block=spread[y:y+8,x:x+8]
            if np.any(block):
                regions.append(dict(box=[x,y,min(x+8,size[0]),min(y+8,size[1])],
                                    changed_pixels=int(np.count_nonzero(block)),
                                    max_channel_range=int(block.max())))
    report=dict(status="unreviewed_candidate",size=list(size),family=family,
                best_sha256=raster_id(chosen),general_best=general,
                chosen_forward_loss=best_loss,local_edits=edits,fusion_status=fusion_status,
                candidates=len(distinct),disagreement_regions=regions,general_trials=[r for r,_,_ in rows],
                noise_evidence=report14["noise_evidence"],noise_trials=report14["noise_trials"],
                uncertain_pixels=int(np.count_nonzero(np.asarray(maps))),
                cross_family_disagreement_pixels=int(np.count_nonzero(np.asarray(combined))),
                notice="Scores use observed pixels already used in proposal generation. "
                       "Candidate disagreement is not probability or a bound on actual error; "
                       "same-canvas only. No automatic acceptance or semantic reconstruction.")
    # Save all evaluated distinct rasters, not just near candidates. Maps use
    # the narrower declared sets above, rather than every rejected proposal.
    saved={**{raster_id(im):im for _,im,_ in rows},**distinct,**{raster_id(im):im for im in competing}}
    report["saved_distinct_rasters"]=len(saved)
    return chosen,saved,maps,combined,report


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("observation",type=Path)
    p.add_argument("--size",nargs=2,type=int)
    p.add_argument("--candidate",action="append",type=Path,default=[])
    p.add_argument("--lock-mask",type=Path,help="Nonzero native mask prevents local fusion edits")
    p.add_argument("--no-fusion",action="store_true")
    p.add_argument("--out-dir",required=True,type=Path)
    a=p.parse_args()
    out=a.out_dir.resolve()
    root=Path(__file__).resolve().parents[1]
    if out.exists() or (root/"plugin.json").exists() and out.is_relative_to(root) and not out.is_relative_to(root/"work"):
        raise ValueError("Choose new local output directory")
    with Image.open(a.observation) as im:
        obs=opaque(im)
    if a.size is None and (a.candidate or a.lock_mask):
        p.error("Explicit canvas required for structural candidates or lock mask")
    external=[]
    for path in a.candidate:
        with Image.open(path) as im:
            external.append(opaque(im,native=True))
    locked=None
    if a.lock_mask:
        with Image.open(a.lock_mask) as im:
            locked=np.asarray(im.convert("L"))>0
    if a.size:
        geometries=[dict(box=[0,0,*obs.size],size=a.size,sources=["supplied-canvas"])]
        strict=periodic=None
    else:
        geometries,strict,periodic=grid_hypotheses(obs)
    results=[]
    out.mkdir(parents=True)
    for i,g in enumerate(geometries):
        try:
            best,bank,uncertainty,cross,report=reconstruct(obs.crop(tuple(g["box"])),g["size"],
                external=external,locked=locked,fuse=not a.no_fusion)
        except ValueError as exc:
            if a.size:
                raise
            results.append(dict(geometry=g,status="unsupported",reason=str(exc)))
            continue
        folder=out/("geometry-%d"%i)
        folder.mkdir()
        best.save(folder/"best-ranked.png")
        uncertainty.save(folder/"disagreement.png")
        cross.save(folder/"cross-family-disagreement.png")
        for sha,im in bank.items():
            im.save(folder/("candidate-"+sha+".png"))
        (folder/"report.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
        results.append(dict(geometry=g,status=report["status"],folder=folder.name))
    report=dict(status=("supplied_canvas_candidates" if a.size else
                       "unverified_geometry_hypotheses" if geometries else "abstain_no_grid"),
                source_sha256=hashlib.sha256(a.observation.read_bytes()).hexdigest(),
                geometries=results,strict=strict,periodic=periodic,
                notice="Blind geometry crops complete observed cells only; no missing-cell recovery "
                       "or automatic full-canvas choice. Optical lattice is diagnostic only.")
    (out/"report.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")


if __name__=="__main__":
    main()
