"""Conservative edge lattice diagnostic for axis-aligned integer-scaled rasters."""
import argparse
import hashlib
import json
import math
from pathlib import Path
from PIL import Image

MAX_PIXELS = 2_000_000

def premul(p):
    r,g,b,a = p
    return ((r*a+127)//255,(g*a+127)//255,(b*a+127)//255,a)

def distance(a,b):
    return max(abs(x-y) for x,y in zip(a,b))

def edge_profiles(image):
    w,h = image.size
    if w*h > MAX_PIXELS:
        raise ValueError("Crop an individual element first (maximum 2 million pixels)")
    xs,ys = [0.0]*w,[0.0]*h
    pixels = iter(image.convert("RGBA").getdata())
    previous = None
    for y in range(h):
        row = [premul(next(pixels)) for _ in range(w)]
        for x in range(1,w):
            xs[x] += distance(row[x-1],row[x])
        if previous is not None:
            ys[y] = sum(distance(a,b) for a,b in zip(previous,row))/w
        previous = row
    return [v/h for v in xs],ys

def axis_report(edges,max_pitch=32):
    n,total,peak = len(edges),sum(edges),max(edges,default=0.0)
    if not total or peak < 2:
        return {"status":"insufficient_edges","candidate":None,"alternatives":[]}
    strong = max(2,0.1*peak)
    candidates = []
    for pitch in range(2,min(max_pitch,(n-1)//3)+1):
        energies = [0.0]*pitch
        support = [[] for _ in range(pitch)]
        for k in range(1,n):
            phase = k%pitch
            energies[phase] += edges[k]
            if edges[k] >= strong:
                support[phase].append(k)
        phase = max(range(pitch),key=lambda i: energies[i])
        points = support[phase]
        fraction = energies[phase]/total
        score = (fraction-1/pitch)/(1-1/pitch)
        gcd = 0
        for a,b in zip(points,points[1:]):
            gcd = math.gcd(gcd,b-a)
        accepted = (len(points)>=4 and gcd==pitch and fraction>=0.85
                    and score>=0.70 and points[-1]-points[0]>=(n-1)*0.4)
        last = n-((n-phase)%pitch)
        candidates.append({"pitch":pitch,"phase":phase,"score":round(score,6),
            "edge_fraction":round(fraction,6),"support":len(points),"observed_gcd":gcd,
            "complete_cell_interval":[phase,last],"complete_cells":max(0,(last-phase)//pitch),
            "eligible":accepted})
    candidates.sort(key=lambda c:(-c["score"],-c["support"],-c["pitch"]))
    eligible = [c for c in candidates if c["eligible"]]
    if not eligible:
        status,best = "no_supported_lattice",None
    elif len(eligible)>1 and eligible[0]["score"]-eligible[1]["score"]<0.05:
        status,best = "ambiguous",None
    else:
        status,best = "candidate",eligible[0]
    return {"status":status,"candidate":best,"alternatives":candidates[:5]}

def analyze(image,max_pitch=32):
    if not 2<=max_pitch<=64:
        raise ValueError("max_pitch must be between 2 and 64")
    x,y = edge_profiles(image)
    axes = {"x":axis_report(x,max_pitch),"y":axis_report(y,max_pitch)}
    a,b = axes["x"]["candidate"],axes["y"]["candidate"]
    cells = None
    if a is not None and b is not None:
        cells = {"box_xyxy":[a["complete_cell_interval"][0],b["complete_cell_interval"][0],
                             a["complete_cell_interval"][1],b["complete_cell_interval"][1]],
                 "size":[a["complete_cells"],b["complete_cells"]]}
    return {"algorithm":"integer-edge-lattice-v1","source_size":list(image.size),
            "status":"candidate" if cells else "abstain","axes":axes,
            "complete_cells":cells,"max_pitch":max_pitch,
            "limits":["Axis-aligned integer pitch >=2 only.",
                      "Score is edge concentration, not calibrated probability.",
                      "Repeated patterns and subpixels may imitate an art grid.",
                      "No proof of native size or missing pixels.",
                      "JPEG, perspective and generated references are not validated."]}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("source",type=Path)
    p.add_argument("--max-pitch",type=int,default=32)
    p.add_argument("--output",type=Path)
    args=p.parse_args()
    with Image.open(args.source) as im:
        if getattr(im,"n_frames",1)!=1:
            p.error("Select a single frame first")
        report=analyze(im,args.max_pitch)
    report["source_sha256"]=hashlib.sha256(args.source.read_bytes()).hexdigest()
    result=json.dumps(report,indent=2)+"\n"
    if args.output:
        args.output.parent.mkdir(parents=True,exist_ok=True)
        with args.output.open("x",encoding="utf-8",newline="\n") as f:
            f.write(result)
    print(result,end="")

if __name__=="__main__":
    main()
