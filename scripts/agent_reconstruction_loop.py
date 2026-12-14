"""E18: bounded reconstruction loop for a calling visual agent.

The caller supplies decisions and actual artistic review. No remote model,
automatic artistic acceptance, implicit image synthesis, or network access.
"""
import argparse
import json
from pathlib import Path
import numpy as np
from PIL import Image

import agent_decision_protocol as adp
from inverse_rendering import Model, render, compare
from spatial_adaptive_reconstruction import residual_map, structural_report

MAX_STEPS=96
MAX_REVISIONS=24
ACTIONS=("inspect","refresh","propose","candidate","decide","review","stop")


def start(workspace,*,max_steps=48,max_revisions=12,goal):
    root,meta,state=adp.state_of(workspace)
    if state["loop"] is not None:
        raise ValueError("Loop already started; use next")
    if type(max_steps) is not int or not 1<=max_steps<=MAX_STEPS:
        raise ValueError("Invalid step budget")
    if type(max_revisions) is not int or not 1<=max_revisions<=MAX_REVISIONS:
        raise ValueError("Invalid revision budget")
    if state["sequence"]+max_steps+1>adp.MAX_EVENTS:
        raise ValueError("Insufficient event budget")
    payload=dict(revision=state["current"],goal=adp.text(goal,"reconstruction goal"),
                 max_steps=max_steps,max_revisions=max_revisions,
                 initial_selected=sum(p["status"]=="select" for p in state["proposals"].values()))
    adp.append_event(root,state,"loop_start",payload)
    return next_packet(root)


def context(workspace):
    root,meta,state=adp.state_of(workspace)
    loop=state["loop"]
    if loop is None:
        raise ValueError("Start the loop first")
    steps=state["sequence"]-loop["start_sequence"]
    selected=sum(p["status"]=="select" for p in state["proposals"].values())-loop["initial_selected"]
    pending=[p for p in state["proposals"].values() if p["status"]=="pending"]
    inspected=any(i["revision"]==state["current"] and i["whole"] and
                  i["sequence"]>loop["start_sequence"] for i in state["inspections"])
    refresh=next((i for i in reversed(state["refreshes"]) if i["revision"]==state["current"]),None)
    # A passing review before loop start is not a loop acceptance.
    # Require an inspection event and a review event subsequent to start.
    reviewed=bool(state["review"] and state["review"]["verdict"]=="pass" and inspected)
    if reviewed:
        last_review=next((adp.read_json(p) for p in reversed(sorted((root/"events").glob("*.json")))
                          if adp.read_json(p)["kind"]=="review"),None)
        reviewed=bool(last_review and last_review["sequence"]>loop["start_sequence"] and
                      any(i["revision"]==state["current"] and i["whole"] and
                          loop["start_sequence"]<i["sequence"]<last_review["sequence"]
                          for i in state["inspections"]))
    if state["stop"]:
        status="stopped_unaccepted"
    elif reviewed and not pending:
        status="review_pass_attested"
    elif steps>=loop["max_steps"] or state["sequence"]>=adp.MAX_EVENTS:
        status="budget_exhausted_unaccepted"
    else:
        status="awaiting_agent"
    return root,meta,state,dict(status=status,steps=steps,remaining_steps=max(0,loop["max_steps"]-steps),
        selected_revisions=selected,remaining_revisions=max(0,loop["max_revisions"]-selected),
        pending=pending,whole_image_inspected=inspected,refresh=refresh)


def next_packet(workspace):
    root,meta,state,c=context(workspace)
    actions=list(ACTIONS) if c["status"]=="awaiting_agent" else []
    if c["remaining_revisions"]==0:
        actions=[a for a in actions if a not in ("propose","candidate")]
    # Recommendations never constrain spatial edit scope.
    if not actions:
        recommended=None
    elif c["pending"]:
        recommended="decide"
    elif not c["whole_image_inspected"]:
        recommended="inspect"
    elif c["refresh"] is None and state["current"]!=meta["map_revision"]:
        recommended="refresh"
    elif state["review"] and state["review"]["verdict"]!="pass" and c["remaining_revisions"]:
        recommended="inspect"
    else:
        recommended="review"
    regions=c["refresh"]["regions"] if c["refresh"] else meta["regions"]
    return dict(status=c["status"],head=state["head"],revision=state["current"],
        goal=state["loop"]["goal"],size=meta["size"],budget={k:c[k] for k in
            ("steps","remaining_steps","selected_revisions","remaining_revisions")},
        recommended_action=recommended,available_actions=actions,
        whole_image_packet_exported=c["whole_image_inspected"],
        initial_maps_stale=state["current"]!=meta["map_revision"],
        fresh_diagnostic=c["refresh"],regions=regions,
        pending=c["pending"],previous_review=state["review"],
        inspections=[i for i in state["inspections"] if i["revision"]==state["current"]],
        components=meta["components"],candidates=meta["candidates"],
        files=dict(observation="evidence/observation.png",
                   current="revisions/"+state["current"]+".png",
                   initial_evidence="manifest.json"),
        tools=adp.TOOLS,criteria=list(adp.CRITERIA),
        notice="Agent must inspect actual images and use source evidence. Suggestions are advisory. "
               "Review pass is an attestation, not proof or automatic publication.")


def record_files(root,folder):
    return [p.relative_to(root).as_posix() for p in folder.rglob("*") if p.is_file()]


def inspect(root,meta,state,spec):
    box=adp.checked_box(spec.get("box",[0,0,*meta["size"]]),meta["size"])
    reason=adp.text(spec["reason"],"inspection purpose")
    seq=state["sequence"]+1
    ident="i%04d"%seq
    folder=root/"loop-artifacts"/ident
    out=adp.inspect_region(root,box,folder,loop_export=True)
    # Supply refreshed maps as separate crops; never relabel original maps.
    refresh=next((r for r in reversed(state["refreshes"]) if r["revision"]==state["current"]),None)
    if refresh:
        f=root/refresh["folder"]
        for name in ("candidate-distance","residual-bias"):
            path=f/(name+".png")
            if path.is_file():
                adp.save_image(folder/("current-"+name+".png"),adp.read_image(path,"L",True).crop(box))
    payload=dict(id=ident,revision=state["current"],sequence=seq,box=list(box),
        whole=list(box)==[0,0,*meta["size"]],folder=folder.relative_to(root).as_posix(),
        reason=reason,
        refreshed_evidence=refresh["id"] if refresh else None,
        note="Exported visual packet; actual inspection must be performed by the agent.")
    adp.append_event(root,state,"loop_inspect",payload,record_files(root,folder))
    return dict(record=payload,inspection=out)


def refresh(root,meta,state,spec):
    """Current-revision residual and distance to the fixed initial bank.

    Does not rerun blind inference or update candidate probabilities.
    """
    reason=adp.text(spec["reason"],"refresh purpose")
    seq=state["sequence"]+1
    ident="d%04d"%seq
    folder=root/"loop-artifacts"/ident
    current=adp.current_image(root,state).convert("RGB")
    obs=adp.read_image(root/"evidence"/"observation.png","RGB")
    m=Model(**meta["global_model"])
    predicted=render(current,m)
    score=compare(obs,predicted)
    a=np.asarray(current,dtype=np.int16)
    distance=np.zeros(a.shape[:2],dtype=np.uint8)
    for rel in meta["candidates"].values():
        other=np.asarray(adp.read_image(adp.artifact(root,rel),"RGB",True),dtype=np.int16)
        distance=np.maximum(distance,np.max(np.abs(other-a),axis=2).astype(np.uint8))
    bias=residual_map(obs,current,m)
    distance=Image.fromarray(distance)
    bias_im=Image.fromarray(bias) if bias is not None else None
    regions=adp.evidence_regions(distance,bias_im,meta["components"])
    for i,r in enumerate(regions):
        r["id"]=ident+"-r%03d"%i
        if r["kind"]=="disagreement":
            r["kind"]="distance_to_initial_candidate_bank"
    folder.mkdir(parents=True,exist_ok=False)
    adp.save_image(folder/"candidate-distance.png",distance)
    adp.save_image(folder/"predicted.png",predicted)
    if bias_im is not None:
        adp.save_image(folder/"residual-bias.png",bias_im)
    payload=dict(id=ident,revision=state["current"],sequence=seq,reason=reason,
        folder=folder.relative_to(root).as_posix(),regions=regions,
        forward_score=score,bias_available=bias is not None,
        structure=structural_report(current),
        notice="Fixed global model and original candidate bank; distance and residual are not "
               "calibrated uncertainty. Spatial-model mismatch can remain. No optical refit.")
    adp.write_json(folder/"diagnostics.json",payload)
    adp.append_event(root,state,"loop_refresh",payload,record_files(root,folder))
    return payload


def propose_candidate(root,meta,state,spec):
    """Turn a selected existing native raster into an explicit E17 patch."""
    key=spec["candidate"]
    if key not in meta["candidates"]:
        raise ValueError("Unknown candidate hash")
    box=adp.checked_box(spec["box"],meta["size"])
    current=adp.current_image(root,state).convert("RGB")
    alternative=adp.read_image(adp.artifact(root,meta["candidates"][key]),"RGB",True)
    x,y,X,Y=box
    edits=[dict(xy=[u,v],rgb=list(alternative.getpixel((u,v))))
           for v in range(y,Y) for u in range(x,X)
           if current.getpixel((u,v))!=alternative.getpixel((u,v))]
    return adp.propose(root,dict(parent=state["current"],box=list(box),edits=edits,
        max_changes=spec["max_changes"],reason=spec["reason"],
        evidence=list(dict.fromkeys([*spec["evidence"],key]))))


def step(workspace,action):
    root,meta,state,c=context(workspace)
    if c["status"]!="awaiting_agent":
        raise ValueError("Loop is terminal: "+c["status"])
    if action["head"]!=state["head"] or action["revision"]!=state["current"]:
        raise ValueError("Stale agent packet; call next")
    kind=action["action"]
    spec=action.get("spec",{})
    if kind not in ACTIONS:
        raise ValueError("Unsupported action")
    if kind in ("propose","candidate") and c["remaining_revisions"]==0:
        raise ValueError("Revision budget exhausted")
    if kind=="inspect":
        out=inspect(root,meta,state,spec)
    elif kind=="refresh":
        out=refresh(root,meta,state,spec)
    elif kind=="candidate":
        out=propose_candidate(root,meta,state,spec)
    elif kind=="propose":
        out=adp.propose(root,spec)
    elif kind=="decide":
        if spec["decision"]=="select" and c["remaining_revisions"]==0:
            raise ValueError("Revision budget exhausted")
        out=adp.decide(root,spec)
    elif kind=="review":
        if not c["whole_image_inspected"]:
            raise ValueError("Export and inspect whole current revision first")
        if spec["verdict"]=="pass" and c["pending"]:
            raise ValueError("Resolve pending proposals before passing review")
        out=adp.review(root,spec)
    else:
        out=dict(revision=state["current"],reason=adp.text(spec["reason"],"stop reason"),
                 outcome="unaccepted")
        adp.append_event(root,state,"loop_stop",out)
    return dict(result=out,next=next_packet(root))


def run(workspace,policy):
    """Optional in-process caller adapter. Policy receives packet, returns action.

    This does not implement a vision model. Policy is provided by caller.
    """
    packet=next_packet(workspace)
    while packet["status"]=="awaiting_agent":
        action=policy(packet)
        if not isinstance(action,dict):
            raise ValueError("Policy must return an explicit action object")
        packet=step(workspace,action)["next"]
    return packet


def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="command",required=True)
    for name in ("start","next","step"):
        q=sub.add_parser(name)
        q.add_argument("--workspace",type=Path,required=True)
        if name=="start":
            q.add_argument("--goal",required=True)
            q.add_argument("--max-steps",type=int,default=48)
            q.add_argument("--max-revisions",type=int,default=12)
        elif name=="step":
            q.add_argument("--action",type=Path,required=True)
    a=p.parse_args()
    if a.command=="start":
        out=start(a.workspace,goal=a.goal,max_steps=a.max_steps,max_revisions=a.max_revisions)
    elif a.command=="next":
        out=next_packet(a.workspace)
    else:
        out=step(a.workspace,adp.read_json(a.action))
    print(json.dumps(out,indent=2,ensure_ascii=False,allow_nan=False))


if __name__=="__main__":
    main()
