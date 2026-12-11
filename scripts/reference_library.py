"""Build and search an optional local historical raster reference library.

Downloads only explicitly requested pinned data archives; never executes upstream code.
The generated library stays outside the plugin runtime archive.
"""
import argparse
import hashlib
import io
import json
import re
import urllib.request
import zipfile
from pathlib import Path, PurePosixPath
from PIL import Image, ImageDraw
from historical_atlas import metrics

ROOT=Path(__file__).resolve().parents[1]
PACKS=ROOT/"references/historical/collections.json"
MAX_ARCHIVE=32*1024*1024
MAX_FILE=1024*1024
MAX_ENTRIES=10000
ALIASES={
    "folder":["folder","directory"],"files":["file","page","document","folder","disk"],
    "music":["music","sound","audio","note"],"games":["game","controller","joystick"],
    "chat":["chat","comment","comments","message","bubble"],"book":["book","books","note"],
    "links":["link","world","web","globe"],"characters":["user","person","group","animal"],
    "decorations":["heart","star","flower","rainbow","weather","emoticon"]
}
def config():
    return json.loads(PACKS.read_text(encoding="utf-8"))

def archive_url(pack):
    return "https://codeload.github.com/"+pack["repo"]+"/zip/"+pack["revision"]

def download(pack,cache):
    cache=Path(cache);cache.mkdir(parents=True,exist_ok=True)
    p=cache/(pack["id"]+"-"+pack["revision"]+".zip")
    if p.exists():
        raise FileExistsError("Archive already exists; use --archives for explicit reuse: "+str(p))
    with urllib.request.urlopen(archive_url(pack),timeout=60) as response:
        data=response.read(MAX_ARCHIVE+1)
    if len(data)>MAX_ARCHIVE:
        raise ValueError("Archive too large")
    with p.open("xb") as f:f.write(data)
    return p

def scan_archive(pack,archive):
    archive=Path(archive)
    if archive.stat().st_size>MAX_ARCHIVE:raise ValueError("Archive too large")
    raw=archive.read_bytes()
    expected=pack["repo"].split("/")[-1]+"-"+pack["revision"]
    entries=[]
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        infos=z.infolist()
        if len(infos)>MAX_ENTRIES:raise ValueError("Too many archive members")
        by_name={i.filename:i for i in infos}
        if len(by_name)!=len(infos):raise ValueError("Duplicate archive names")
        license_name=expected+"/LICENSE.md"
        notice=by_name.get(license_name)
        if notice is None or notice.file_size>MAX_FILE:raise ValueError("Missing or oversized license")
        license_raw=z.read(notice)
        if pack["license_marker"] not in license_raw.decode("utf-8"):
            raise ValueError("License evidence does not match reviewed pack")
        prefix=expected+"/"+pack["subdir"]+"/"
        for name,i in sorted(by_name.items()):
            if i.is_dir() or not name.startswith(prefix):continue
            leaf=name[len(prefix):]
            if "/" in leaf or "\\" in leaf or not leaf.endswith(pack["extension"]):continue
            if not re.fullmatch(r"[a-zA-Z0-9_-]+\.[a-zA-Z]+",leaf):
                raise ValueError("Invalid asset basename")
            if i.file_size>MAX_FILE:raise ValueError("Asset too large")
            data=z.read(i)
            with Image.open(io.BytesIO(data)) as im:
                if im.format!={".png":"PNG",".gif":"GIF"}[pack["extension"]]:
                    raise ValueError("Unexpected format: "+leaf)
                if pack.get("size") is not None and list(im.size)!=pack["size"]:
                    raise ValueError("Unexpected format or native size: "+leaf)
                if pack.get("size_bounds") and not all(pack["size_bounds"][0]<=n<=pack["size_bounds"][1] for n in im.size):
                    raise ValueError("Native dimensions out of bounds: "+leaf)
                frames=getattr(im,"n_frames",1)
                m=metrics(im)
            # Compact index; full palette can be computed on selected assets later.
            summary={k:v for k,v in m.items() if k not in ("palette","alpha_histogram")}
            meta={"id":pack["id"]+":"+Path(leaf).stem,"collection":pack["id"],
                  "filename":leaf,"file":"originals/"+pack["id"]+"/"+leaf,
                  "source_url":"https://github.com/"+pack["repo"]+"/blob/"+pack["revision"]+"/"+pack["subdir"]+"/"+leaf,
                  "revision":pack["revision"],"creator":pack["creator"],"license":pack["license"],
                  "license_url":pack["license_url"],"license_evidence":pack["license_evidence"],
                  "platform":pack["platform"],"era":pack["era"],"year":pack["year"],
                  "sha256":hashlib.sha256(data).hexdigest(),"bytes":len(data),"frames":frames,
                  "metrics_first_frame":summary}
            entries.append((meta,data))
    if not pack["expected_count"][0]<=len(entries)<=pack["expected_count"][1]:
        raise ValueError("Unexpected asset count for "+pack["id"]+": "+str(len(entries)))
    if len({m["id"].casefold() for m,_ in entries})!=len(entries):
        raise ValueError("Duplicate asset IDs")
    return entries,license_raw,hashlib.sha256(raw).hexdigest()

def build(packs,archives,out):
    out=Path(out)
    if out.exists():raise FileExistsError("Choose a new output directory")
    if len(packs)!=len(archives):raise ValueError("One archive per pack required")
    prepared=[scan_archive(p,a) for p,a in zip(packs,archives)]
    out.mkdir(parents=True,exist_ok=False)
    (out/"licenses").mkdir()
    index={"schema_version":1,"collections":[],"assets":[]}
    for pack,(items,notice,sha) in zip(packs,prepared):
        (out/"originals"/pack["id"]).mkdir(parents=True)
        (out/"licenses"/(pack["id"]+".txt")).write_bytes(notice)
        index["collections"].append(dict(pack,archive_sha256=sha,asset_count=len(items)))
        for m,data in items:
            (out/m["file"]).write_bytes(data)
            index["assets"].append(m)
    (out/"index.json").write_text(json.dumps(index,indent=2)+"\n",encoding="utf-8")
    (out/"ATTRIBUTION.txt").write_text("\n\n".join(
        p["title"]+" by "+p["creator"]+"\n"+p["original_source"]+"\n"+p["license_url"]+
        "\nLicense notice: licenses/"+p["id"]+".txt\nOriginal files unmodified."
        for p in packs)+"\n",encoding="utf-8")
    return index

def search(index,query="",size=None,collection=None,limit=24):
    if not 1<=limit<=96:raise ValueError("Limit must be 1..96")
    if size and (len(size)!=2 or min(size)<1):raise ValueError("Invalid size")
    words=re.findall(r"[a-z0-9]+",query.casefold())
    terms=set(words)
    for w in words:terms.update(ALIASES.get(w,[]))
    hits=[]
    for a in index["assets"]:
        if collection and a["collection"]!=collection:continue
        tokens=set(re.findall(r"[a-z0-9]+",Path(a["filename"]).stem.casefold()))
        score=len(tokens&terms)
        if terms and not score:continue
        w,h=a["metrics_first_frame"]["native_size"]
        delta=abs(w-size[0])+abs(h-size[1]) if size else 0
        hits.append((-score,delta,a["id"],a))
    return [a for _,_,_,a in sorted(hits,key=lambda v:v[:3])[:limit]]

def preview(root,assets,out,zoom=4):
    if not assets:raise ValueError("No matching samples")
    if not 1<=zoom<=8:raise ValueError("Zoom must be 1..8")
    out=Path(out)
    if out.exists():raise FileExistsError("Choose a new output path")
    root=Path(root).resolve()
    cols=min(6,len(assets))
    max_w=max(a["metrics_first_frame"]["native_size"][0] for a in assets)
    max_h=max(a["metrics_first_frame"]["native_size"][1] for a in assets)
    cw=max(160,max_w*zoom+16);ch=max_h*zoom+48
    sheet=Image.new("RGB",(max(480,cols*cw),((len(assets)+cols-1)//cols)*ch+44),"#f0f0f0")
    draw=ImageDraw.Draw(sheet)
    draw.text((8,4),"Silk / Mini by Mark James - see library ATTRIBUTION.txt",fill="black")
    draw.text((8,20),"Original historical web assets; first frames, nearest-neighbor",fill="black")
    for i,a in enumerate(assets):
        rel=PurePosixPath(a["file"])
        if rel.is_absolute() or ".." in rel.parts:raise ValueError("Unsafe index path")
        p=(root/rel).resolve()
        if not p.is_relative_to(root):raise ValueError("Asset outside library")
        data=p.read_bytes()
        if hashlib.sha256(data).hexdigest()!=a["sha256"]:raise ValueError("Asset hash mismatch")
        with Image.open(io.BytesIO(data)) as im:
            pic=im.convert("RGBA").resize((im.width*zoom,im.height*zoom),Image.Resampling.NEAREST)
        x=(i%cols)*cw+8;y=(i//cols)*ch+40
        sheet.paste(pic,(x,y),pic)
        draw.text((x,y+max_h*zoom+3),a["id"][:25],fill="black")
    out.parent.mkdir(parents=True,exist_ok=True)
    with out.open("xb") as f:sheet.save(f,format="PNG")

def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="command",required=True)
    b=sub.add_parser("build");b.add_argument("--out-dir",required=True,type=Path)
    b.add_argument("--pack",action="append",choices=["silk","mini"])
    mode=b.add_mutually_exclusive_group(required=True)
    mode.add_argument("--download-cache",type=Path)
    mode.add_argument("--archives",nargs="+",type=Path)
    s=sub.add_parser("search");s.add_argument("--library",required=True,type=Path)
    s.add_argument("--query",default="");s.add_argument("--size",nargs=2,type=int)
    s.add_argument("--collection",choices=["silk","mini"]);s.add_argument("--limit",type=int,default=24)
    s.add_argument("--preview",type=Path)
    a=p.parse_args()
    if a.command=="build":
        packs=[v for v in config()["packs"] if not a.pack or v["id"] in a.pack]
        if a.out_dir.exists():raise FileExistsError("Choose a new output directory")
        archives=a.archives if a.archives is not None else [download(v,a.download_cache) for v in packs]
        result=build(packs,archives,a.out_dir)
        print(json.dumps({"assets":len(result["assets"]),"collections":[{"id":v["id"],"asset_count":v["asset_count"]} for v in result["collections"]]}))
    else:
        index=json.loads((a.library/"index.json").read_text(encoding="utf-8"))
        hits=search(index,a.query,a.size,a.collection,a.limit)
        if a.preview:preview(a.library,hits,a.preview)
        print(json.dumps(hits,indent=2))

if __name__=="__main__":main()
