"""E17: local, auditable agent decisions; diagnostics are advice, not authority."""
import argparse
import hashlib
import json
import math
import re
from pathlib import Path
from collections import Counter

import numpy as np
from PIL import Image
from inverse_rendering import Model, opaque, render, compare, raster_id
from unified_reconstruction import reconstruct
from spatial_adaptive_reconstruction import spatial_reconstruct
from iterative_refinement import revise, rollback, digest

SCHEMA=1
MAX_EVENTS=128
MAX_REGIONS=64
CRITERIA=("geometry","proportions","contours","details","palette","texture",
          "legibility","composition","historical_style")
TOOLS={
    "inspect":"Inspect source and candidate at native size and integer zoom.",
    "geometry_analysis":"Compare explicitly annotated bounds, masks and landmarks.",
    "structure_fitting":"Test source-supported lines, curves and contours; no forced templates.",
    "structural_evidence":"Examine color labels, gradients and periodic texture.",
    "bitmap-typography":"Inspect individual glyphs, baseline, spacing and native legibility.",
    "palette_detail_recovery":"Compare alternative colors and detail retention.",
    "propose":"Submit explicit native edits; retain current revision.",
    "decide":"Select or reject proposal with evidence and reason.",
    "review":"Review whole composition and declared components on current revision."
}


def canonical(obj):
    return json.dumps(obj,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False).encode("utf-8")


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def write_json(path,obj):
    with Path(path).open("x",encoding="utf-8") as f:
        json.dump(obj,f,indent=2,ensure_ascii=False,allow_nan=False)
        f.write("\n")


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def text(value, name):
    if not isinstance(value,str) or not value.strip() or len(value)>4000:
        raise ValueError("Explicit "+name+" required (1..4000 characters)")
    return value.strip()


def checked_box(box,size):
    if not isinstance(box,(tuple,list)) or len(box)!=4 or any(type(v) is not int for v in box):
        raise ValueError("Integer native rectangle required")
    x,y,X,Y=box
    if not 0<=x<X<=size[0] or not 0<=y<Y<=size[1]:
        raise ValueError("Rectangle outside native canvas")
    return tuple(box)


def local_dir(path):
    p=Path(path).resolve()
    root=Path(__file__).resolve().parents[1]
    if (root/"plugin.json").exists() and p.is_relative_to(root) and not p.is_relative_to(root/"work"):
        raise ValueError("Keep private workspace outside repository or under work/")
    return p


def read_image(path,mode=None,native=False):
    with Image.open(path) as im:
        if getattr(im,"n_frames",1)!=1:
            raise ValueError("Single-frame image required")
        if mode and im.mode!=mode:
            raise ValueError("Expected "+mode)
        if native and (max(im.size)>128 or im.format!="PNG"):
            raise ValueError("Expected native PNG <=128 per axis")
        return im.copy()


def save_image(path,im):
    with Path(path).open("xb") as f:
        im.save(f,format="PNG")


def artifact(root,relative):
    if not isinstance(relative,str):
        raise ValueError("Invalid artifact path")
    p=Path(relative)
    if p.is_absolute() or ".." in p.parts:
        raise ValueError("Unsafe artifact path")
    target=root/p
    for parent in [target,*target.parents]:
        if parent==root:
            break
        if parent.is_symlink():
            raise ValueError("Symlink in workspace")
    if not target.resolve().is_relative_to(root):
        raise ValueError("Artifact outside workspace")
    return target


def files_manifest(root,paths):
    return {str(p):sha(artifact(root,str(p)).read_bytes()) for p in sorted(paths)}


def verify_files(root,entries):
    for p,h in entries.items():
        if sha(artifact(root,p).read_bytes())!=h:
            raise ValueError("Artifact integrity mismatch: "+p)


def append_event(root,state,kind,payload,paths=()):
    if state["sequence"]>=MAX_EVENTS:
        raise ValueError("Event budget reached")
    event=dict(sequence=state["sequence"]+1,previous=state["head"],kind=kind,
               payload=payload,files=files_manifest(root,paths))
    event["hash"]=sha(canonical(event))
    write_json(root/"events"/("%04d.json"%event["sequence"]),event)
    return event


def state_of(root):
    root=local_dir(root)
    meta=read_json(root/"manifest.json")
    if meta["schema_version"]!=SCHEMA:
        raise ValueError("Unknown protocol version")
    verify_files(root,meta["files"])
    state=dict(sequence=0,head=sha(canonical(meta)),current=meta["initial"],
               proposals={},review=None,loop=None,inspections=[],refreshes=[],stop=None)
    paths=sorted((root/"events").glob("*.json"))
    if len(paths)>MAX_EVENTS:
        raise ValueError("Event budget exceeded")
    for path in paths:
        e=read_json(path)
        h=e.pop("hash")
        if (h!=sha(canonical(e)) or e["previous"]!=state["head"] or
            e["sequence"]!=state["sequence"]+1 or path.name!="%04d.json"%e["sequence"]):
            raise ValueError("Broken event chain")
        verify_files(root,e["files"])
        p=e["payload"]
        if e["kind"]=="proposal":
            if p["parent"]!=state["current"] or p["id"] in state["proposals"]:
                raise ValueError("Invalid proposal history")
            state["proposals"][p["id"]]=dict(p,status="pending")
        elif e["kind"]=="decision":
            prop=state["proposals"].get(p["id"])
            if not prop or prop["status"]!="pending" or prop["parent"]!=state["current"]:
                raise ValueError("Invalid decision history")
            if p["decision"] not in ("select","reject"):
                raise ValueError("Invalid decision")
            prop["status"]=p["decision"]
            if p["decision"]=="select":
                state["current"]=prop["result"]
                state["review"]=None
                for other in state["proposals"].values():
                    if other["status"]=="pending":
                        other["status"]="stale"
        elif e["kind"]=="review":
            if p["revision"]!=state["current"]:
                raise ValueError("Review does not target current revision")
            state["review"]=p
        elif e["kind"]=="loop_start":
            if state["loop"] is not None or p["revision"]!=state["current"]:
                raise ValueError("Invalid loop start")
            state["loop"]=dict(p,start_sequence=e["sequence"])
        elif e["kind"] in ("loop_inspect","loop_refresh"):
            if state["loop"] is None or state["stop"] is not None or p["revision"]!=state["current"]:
                raise ValueError("Invalid loop evidence history")
            target="inspections" if e["kind"]=="loop_inspect" else "refreshes"
            state[target].append(p)
        elif e["kind"]=="loop_stop":
            if state["loop"] is None or state["stop"] is not None or p["revision"]!=state["current"]:
                raise ValueError("Invalid loop stop")
            state["stop"]=p
        else:
            raise ValueError("Unknown event")
        state["sequence"],state["head"]=e["sequence"],h
    state["status"]=("artistically_reviewed" if state["review"] and
                    state["review"]["verdict"]=="pass" else "unreviewed_or_needs_revision")
    return root,meta,state


def connected_boxes(mask):
    h,w=mask.shape
    visited=np.zeros((h,w),dtype=bool)
    result=[]
    for y,x in zip(*np.nonzero(mask)):
        if visited[y,x]:
            continue
        q=[(int(x),int(y))]
        visited[y,x]=True
        points=[]
        while q:
            a,b=q.pop()
            points.append((a,b))
            for c,d in ((a-1,b),(a+1,b),(a,b-1),(a,b+1)):
                if 0<=c<w and 0<=d<h and mask[d,c] and not visited[d,c]:
                    visited[d,c]=True
                    q.append((c,d))
        result.append(([min(a for a,b in points),min(b for a,b in points),
                        max(a for a,b in points)+1,max(b for a,b in points)+1],len(points)))
    return sorted(result,key=lambda p:(-p[1],p[0]))


def evidence_regions(spread,bias,components):
    result=[]
    for c in components:
        result.append(dict(id="r%03d"%len(result),box=c["box"],kind="declared_component",
                           label=c["label"],authority="user_or_agent_annotation"))
    for name,im,threshold in (("disagreement",spread,1),("residual_bias",bias,4)):
        if im is None:
            continue
        for box,n in connected_boxes(np.asarray(im)>=threshold)[:24]:
            result.append(dict(id="r%03d"%len(result),box=box,kind=name,pixels=n,
                               threshold=threshold,authority="advisory"))
    return result[:MAX_REGIONS]


def create_workspace(root,source,size,*,components=(),source_class="unknown",lock=None,
                     baseline=None,spatial=None):
    root=local_dir(root)
    if root.exists():
        raise FileExistsError("Choose new workspace")
    if source_class not in ("native","display_photo","generated_reference","emulator","unknown"):
        raise ValueError("Invalid evidence class")
    if len(size)!=2 or any(type(v)is not int or not 1<=v<=128 for v in size):
        raise ValueError("Invalid canvas")
    size=tuple(size)
    raw=Path(source).read_bytes()
    obs=opaque(read_image(source))
    if any(a<2*b for a,b in zip(obs.size,size)):
        raise ValueError("Supply aligned observation at >=2x per native axis")
    comps=[]
    if len(components)>16:
        raise ValueError("Component budget exceeded")
    for c in components:
        comps.append(dict(id="c%02d"%len(comps),label=text(c["label"],"component label"),
                          box=list(checked_box(c["box"],size))))
    locked=Image.new("L",size) if lock is None else lock.copy()
    if locked.mode!="L" or locked.size!=size or set(locked.getdata())-{0,255}:
        raise ValueError("Expected native binary lock mask")
    base=reconstruct(obs,size) if baseline is None else baseline
    s=spatial_reconstruct(obs,size,baseline=base) if spatial is None else spatial
    best,_,spread,bias,rep=s
    if best.size!=size or base[0].size!=size or spread.mode!='L' or spread.size!=size or bias.mode!='L' or bias.size!=size:
        raise ValueError("Candidate canvas mismatch")
    root.mkdir(parents=True)
    for name in ("evidence","candidates","revisions","events","proposals"):
        (root/name).mkdir()
    with (root/"evidence"/"source.bin").open("xb") as f:
        f.write(raw)
    save_image(root/"evidence"/"observation.png",obs)
    save_image(root/"evidence"/"disagreement.png",spread)
    if rep["bias_available"]:
        save_image(root/"evidence"/"residual-bias.png",bias)
    save_image(root/"evidence"/"locks.png",locked)
    write_json(root/"evidence"/"e15.json",base[4])
    write_json(root/"evidence"/"e16.json",rep)
    candidates={}
    for im in [best,base[0],*base[1].values()]:
        im=opaque(im,native=True)
        if im.size!=size:
            raise ValueError("Candidate geometry mismatch")
        h=raster_id(im)
        if h not in candidates:
            rel="candidates/"+h+".png"
            save_image(root/rel,im)
            candidates[h]=rel
    initial=digest(best.convert("RGBA"))
    save_image(root/"revisions"/(initial+".png"),best.convert("RGBA"))
    regions=evidence_regions(spread,bias if rep["bias_available"] else None,comps)
    meta=dict(schema_version=SCHEMA,source_sha256=sha(raw),source_class=source_class,
              observation_size=list(obs.size),size=list(size),initial=initial,
              candidates=candidates,components=comps,regions=regions,
              global_model=base[4]["general_best"]["model"],
              map_revision=initial,
              authority=dict(strict=["native_canvas","opaque_rgb","explicit_edit_mask","user_locks","revision_integrity"],
                             advisory=["model_fit","disagreement","residual_bias","structural_hypotheses"],
                             final="explicit_whole_image_artistic_review"),
              notice="Aligned supplied canvas only. Diagnostic regions are suggestions, not edit permissions. "
                     "Maps are tied to initial revision; recompute for later evidence when needed.")
    meta["files"]=files_manifest(root,[p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()])
    write_json(root/"manifest.json",meta)
    return meta


def current_image(root,state):
    im=read_image(root/"revisions"/(state["current"]+".png"),"RGBA",True)
    if digest(im)!=state["current"]:
        raise ValueError("Revision hash mismatch")
    return im


def inspect_region(root,box=None,out_dir=None,*,loop_export=False):
    root,meta,state=state_of(root)
    box=checked_box(box or [0,0,*meta["size"]],meta["size"])
    x,y,X,Y=box
    w,h=meta["size"]
    W,H=meta["observation_size"]
    ob=[math.floor(x*W/w),math.floor(y*H/h),math.ceil(X*W/w),math.ceil(Y*H/h)]
    im=current_image(root,state).crop(box)
    colors=Counter(im.getdata())
    current=np.asarray(im,dtype=np.int16)[:,:,:3]
    differences=[]
    for sha256,rel in meta["candidates"].items():
        a=np.asarray(read_image(artifact(root,rel),"RGB",True).crop(box),dtype=np.int16)
        delta=np.abs(a-current)
        differences.append(dict(candidate=sha256,changed_pixels=int(np.any(delta,axis=2).sum()),
                                mean_rgb_difference=float(delta.mean())))
    differences.sort(key=lambda r:(r["changed_pixels"],r["mean_rgb_difference"],r["candidate"]))
    out=dict(revision=state["current"],box=list(box),observation_box=ob,
             observation_file="evidence/observation.png",candidate_file="revisions/"+state["current"]+".png",
             alternatives=differences,
             coordinate_note="Rounded enclosing observation rectangle; no optical proof.",
             palette=[dict(rgba=list(c),count=n) for c,n in colors.most_common(32)],
             palette_count=len(colors),pixels=[list(c) for c in im.getdata()],
             pixel_order="row-major",map_revision=meta["map_revision"],
             maps_stale=state["current"]!=meta["map_revision"],
             suggestions=[r for r in meta["regions"] if not (r["box"][2]<=x or r["box"][0]>=X or r["box"][3]<=y or r["box"][1]>=Y)],
             tools=TOOLS)
    if out_dir is not None:
        folder=local_dir(out_dir)
        if folder.is_relative_to(root) and not (loop_export and folder.parent==root/"loop-artifacts"):
            raise ValueError("Inspection output must be separate from evidence workspace")
        folder.mkdir(parents=True,exist_ok=False)
        save_image(folder/"observation-crop.png",read_image(root/"evidence"/"observation.png","RGB").crop(tuple(ob)))
        save_image(folder/"native-crop.png",im)
        save_image(folder/"native-zoom.png",im.resize((im.width*6,im.height*6),Image.Resampling.NEAREST))
        for name in ("disagreement","residual-bias"):
            path=root/"evidence"/(name+".png")
            if path.is_file():
                save_image(folder/(name+".png"),read_image(path,"L",True).crop(box))
        for i,row in enumerate(differences[:4]):
            alt=read_image(artifact(root,meta["candidates"][row["candidate"]]),"RGB",True).crop(box)
            name="alternative-%d.png"%i
            save_image(folder/name,alt)
            row["inspection_file"]=name
        write_json(folder/"inspection.json",out)
    return out


def require_evidence(meta,refs,state=None):
    allowed={"source","observation","e15","e16","disagreement"}
    if "evidence/residual-bias.png" in meta["files"]:
        allowed.add("residual_bias")
    allowed.update(meta["candidates"])
    allowed.update(r["id"] for r in meta["regions"])
    allowed.update(c["id"] for c in meta["components"])
    if state is not None:
        for record in [*state["inspections"],*state["refreshes"]]:
            allowed.add(record["id"])
            allowed.update(r["id"] for r in record.get("regions",[]))
    if not isinstance(refs,list) or not refs or any(not isinstance(r,str) or r not in allowed for r in refs):
        raise ValueError("Explicit valid evidence references required")
    return list(dict.fromkeys(refs))


def propose(root,spec):
    root,meta,state=state_of(root)
    if state["sequence"]>=MAX_EVENTS:
        raise ValueError("Event budget reached")
    if spec["parent"]!=state["current"]:
        raise ValueError("Stale parent")
    reason=text(spec["reason"],"proposal reason")
    refs=require_evidence(meta,spec["evidence"],state)
    box=checked_box(spec["box"],meta["size"])
    base=current_image(root,state)
    candidate=base.copy()
    edits=spec["edits"]
    if not isinstance(edits,list) or not 1<=len(edits)<=16384:
        raise ValueError("Explicit pixel edits required")
    seen=set()
    x,y,X,Y=box
    for edit in edits:
        p=edit["xy"]
        rgb=edit["rgb"]
        if len(p)!=2 or any(type(v)is not int for v in p) or not (x<=p[0]<X and y<=p[1]<Y):
            raise ValueError("Edit outside proposed region")
        if tuple(p) in seen or len(rgb)!=3 or any(type(v)is not int or not 0<=v<=255 for v in rgb):
            raise ValueError("Invalid or duplicate edit")
        seen.add(tuple(p))
        candidate.putpixel(tuple(p),tuple(rgb)+(255,))
    locks=read_image(root/"evidence"/"locks.png","L",True)
    allowed=Image.new("L",base.size)
    allowed.paste(255,box)
    # Existing hard locks are never editable, even within a region.
    allowed=Image.fromarray(np.where(np.asarray(locks)==255,0,np.asarray(allowed)).astype(np.uint8))
    result,diff,report=revise(base,candidate,allowed,locks,dict(
        base_sha256=digest(base),candidate_sha256=digest(candidate),reason=reason,max_changes=spec["max_changes"]))
    if rollback(result,report).tobytes()!=base.tobytes():
        raise ValueError("Rollback failed")
    obs=read_image(root/"evidence"/"observation.png","RGB")
    model=Model(**meta["global_model"])
    before=compare(obs,render(base,model))
    after=compare(obs,render(result,model))
    pid="p%04d"%(state["sequence"]+1)
    folder=root/"proposals"/pid
    folder.mkdir()
    save_image(folder/"candidate.png",result)
    save_image(folder/"diff.png",diff)
    write_json(folder/"revision.json",report)
    rel="revisions/"+digest(result)+".png"
    if not (root/rel).exists():
        save_image(root/rel,result)
    elif digest(read_image(root/rel,"RGBA",True))!=digest(result):
        raise ValueError("Existing revision mismatch")
    payload=dict(id=pid,parent=state["current"],result=digest(result),box=list(box),
                 maps_stale=state["current"]!=meta["map_revision"],
                 reason=reason,evidence=refs,changed_pixels=report["changed_pixels"],
                 before=before,after=after,loss_delta=after["loss"]-before["loss"],
                 model_notice="Fixed global observation model; may be inappropriate for spatial distortion. Advisory only.",
                 rollback_verified=True,visual_status="unreviewed")
    append_event(root,state,"proposal",payload,[rel,*[p.relative_to(root).as_posix() for p in folder.iterdir()]])
    return payload


def decide(root,spec):
    root,meta,state=state_of(root)
    prop=state["proposals"].get(spec["id"])
    if not prop or prop["status"]!="pending" or prop["parent"]!=state["current"]:
        raise ValueError("Proposal stale or unavailable")
    decision=spec["decision"]
    if decision not in ("select","reject"):
        raise ValueError("Select or reject explicitly")
    reason=text(spec["reason"],"decision reason")
    refs=require_evidence(meta,spec["evidence"],state)
    override=decision=="select" and prop["loss_delta"]>1e-8
    explanation=text(spec.get("tradeoff"),"worse-score artistic tradeoff") if override else None
    payload=dict(id=spec["id"],decision=decision,reason=reason,evidence=refs,
                 mathematical_override=override,tradeoff=explanation,visual_status="unreviewed")
    append_event(root,state,"decision",payload)
    return payload


def review(root,spec):
    root,meta,state=state_of(root)
    if spec["revision"]!=state["current"]:
        raise ValueError("Review of stale revision")
    if spec.get("whole_image_inspected") is not True:
        raise ValueError("Whole-image review required")
    reviewer=text(spec["reviewer"],"reviewer identity or role")
    criteria=spec["criteria"]
    if set(criteria)!=set(CRITERIA):
        raise ValueError("All artistic criteria required")
    def check(item):
        if item["status"] not in ("pass","fail","uncertain","not_applicable"):
            raise ValueError("Invalid review status")
        return dict(status=item["status"],reason=text(item["reason"],"review observation"))
    criteria={k:check(v) for k,v in criteria.items()}
    components=spec["components"]
    if set(components)!={c["id"] for c in meta["components"]}:
        raise ValueError("Review all declared components")
    components={k:check(v) for k,v in components.items()}
    verdict=spec["verdict"]
    if verdict not in ("pass","revise","uncertain"):
        raise ValueError("Invalid review verdict")
    if verdict=="pass" and (any(v["status"] not in ("pass","not_applicable") for v in [*criteria.values(),*components.values()])
                           or any(criteria[k]["status"]!="pass" for k in ("geometry","proportions","composition"))
                           or any(v["status"]!="pass" for v in components.values())):
        raise ValueError("Unresolved artistic findings block pass")
    payload=dict(revision=state["current"],reviewer=reviewer,whole_image_inspected=True,
                 criteria=criteria,components=components,verdict=verdict,
                 reason=text(spec["reason"],"overall review"),attestation="Reviewer supplied, not verified by software")
    append_event(root,state,"review",payload)
    return payload


def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="command",required=True)
    init=sub.add_parser("init")
    init.add_argument("source",type=Path)
    init.add_argument("--size",nargs=2,type=int,required=True)
    init.add_argument("--workspace",type=Path,required=True)
    init.add_argument("--source-class",default="unknown")
    init.add_argument("--components",type=Path)
    init.add_argument("--lock-mask",type=Path)
    for cmd in ("status","inspect","propose","decide","review"):
        q=sub.add_parser(cmd)
        q.add_argument("--workspace",type=Path,required=True)
        if cmd=="inspect":
            q.add_argument("--box",nargs=4,type=int)
            q.add_argument("--out-dir",type=Path)
        elif cmd in ("propose","decide","review"):
            q.add_argument("--spec",type=Path,required=True)
    a=p.parse_args()
    if a.command=="init":
        out=create_workspace(a.workspace,a.source,a.size,source_class=a.source_class,
            components=read_json(a.components) if a.components else [],
            lock=read_image(a.lock_mask,"L",True) if a.lock_mask else None)
    elif a.command=="status":
        _,meta,state=state_of(a.workspace)
        out=dict(state=state,authority=meta["authority"],regions=meta["regions"],tools=TOOLS)
    elif a.command=="inspect":
        out=inspect_region(a.workspace,a.box,a.out_dir)
    else:
        out={"propose":propose,"decide":decide,"review":review}[a.command](a.workspace,read_json(a.spec))
    print(json.dumps(out,indent=2,ensure_ascii=False))


if __name__=="__main__":
    main()
