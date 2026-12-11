"""Find mobile pictogram research leads and index explicitly supplied local rasters.

No network access; no public upload, copying or export of vendor artwork.
"""
import argparse
import hashlib
import io
import json
import re
from pathlib import Path, PurePosixPath
from PIL import Image
from historical_atlas import metrics

ROOT=Path(__file__).resolve().parents[1]
CATALOG=ROOT/"references/historical/mobile-pictograms.json"
MAX_FILE=4*1024*1024
MAX_PIXELS=262144
MAX_FRAMES=256
MAX_FRAME_PIXELS=2_000_000
ID=re.compile(r"[a-z0-9][a-z0-9-]{0,63}")

def read_catalog(path=CATALOG):
    obj=json.loads(Path(path).read_text(encoding="utf-8"))
    if obj.get("schema_version")!=1:raise ValueError("Unsupported catalog version")
    collections={c["id"]:c for c in obj["collections"]}
    if len(collections)!=len(obj["collections"]):raise ValueError("Duplicate collection")
    seen=set()
    for e in obj["entries"]:
        if e["id"] in seen or e["collection"] not in collections or not ID.fullmatch(e["id"]):
            raise ValueError("Invalid or duplicate catalog entry")
        if e["rights"]!="unverified" or e["status"]!="link_only" or not e["tags"]:
            raise ValueError("Vendor entries must remain link-only")
        seen.add(e["id"])
    return obj

def search(catalog,topic=None,collection=None):
    collections={c["id"]:c for c in catalog["collections"]}
    return [dict(e,archive_source=collections[e["collection"]]["source"]) for e in catalog["entries"]
            if (not topic or topic.casefold() in e["tags"]) and
            (not collection or collection==e["collection"])]

def inspect_raster(raw):
    if len(raw)>MAX_FILE:raise ValueError("File exceeds size limit")
    with Image.open(io.BytesIO(raw)) as im:
        if im.format not in ("PNG","GIF","BMP") or im.width*im.height>MAX_PIXELS:
            raise ValueError("Unsupported format or image dimensions")
        frames=getattr(im,"n_frames",1)
        if frames>MAX_FRAMES or frames*im.width*im.height>MAX_FRAME_PIXELS:
            raise ValueError("Animation exceeds analysis budget")
        result=[]
        for i in range(frames):
            im.seek(i)
            m=metrics(im)
            m.pop("palette");m.pop("alpha_histogram")
            result.append({"index":i,"duration_ms":im.info.get("duration"),"metrics":m})
        return {"format":im.format,"native_size":list(im.size),"frames":result,
                "frame_semantics":"Decoded display frames; not original animation subrectangles or encoded palette indices."}

def index_local(manifest_path,output,catalog=None):
    manifest_path=Path(manifest_path).resolve()
    output=Path(output).resolve()
    if output.exists():raise FileExistsError("Choose new report path")
    # Only ignored work/ or a separate directory outside this checkout.
    if output.is_relative_to(ROOT) and not output.is_relative_to(ROOT/"work"):
        raise ValueError("Local research report must stay in work/ or outside the checkout")
    obj=json.loads(manifest_path.read_text(encoding="utf-8"))
    if obj.get("schema_version")!=1 or obj.get("research_only") is not True:
        raise ValueError("Explicit local research-only manifest required")
    catalog=read_catalog() if catalog is None else catalog
    leads={e["id"]:e for e in catalog["entries"]}
    base=manifest_path.parent
    items=[];seen=set()
    for e in obj["assets"]:
        ident=e["id"]
        if not ID.fullmatch(ident) or ident in seen or e["lead_id"] not in leads:
            raise ValueError("Unknown lead or duplicate asset ID")
        seen.add(ident)
        rel=PurePosixPath(e["file"])
        if rel.is_absolute() or ".." in rel.parts or any("\\" in part or ":" in part for part in rel.parts):
            raise ValueError("Unsafe local file path")
        p=base
        for part in rel.parts:
            p=p/part
            if p.is_symlink():raise ValueError("Symlink not allowed")
        if not p.is_file() or p.stat().st_size>MAX_FILE:
            raise ValueError("Missing or oversized local file")
        if not isinstance(e.get("provenance_note"),str) or not e["provenance_note"].strip():
            raise ValueError("Local provenance note required")
        raw=p.read_bytes()
        items.append({"id":ident,"lead_id":e["lead_id"],"file":str(rel),
                      "provenance_note":e["provenance_note"],"sha256":hashlib.sha256(raw).hexdigest(),
                      "rights":"unverified","export_allowed":False,"analysis":inspect_raster(raw)})
    if not items:raise ValueError("At least one local file required")
    report={"schema_version":1,"research_only":True,"assets":items,
            "notice":"Local user-supplied data; no rights or period authenticity inferred. Do not publish report or source files."}
    output.parent.mkdir(parents=True,exist_ok=True)
    with output.open("x",encoding="utf-8") as f:json.dump(report,f,indent=2,ensure_ascii=True);f.write("\n")
    return report

def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="cmd",required=True)
    s=sub.add_parser("search");s.add_argument("--topic");s.add_argument("--collection")
    i=sub.add_parser("index-local");i.add_argument("--manifest",required=True,type=Path);i.add_argument("--output",required=True,type=Path)
    a=p.parse_args()
    if a.cmd=="search":
        result={"entries":search(read_catalog(),a.topic,a.collection),"notice":"Link-only research leads, not downloadable or licensed assets."}
    else:result=index_local(a.manifest,a.output)
    print(json.dumps(result,indent=2,ensure_ascii=True))

if __name__=="__main__":main()
