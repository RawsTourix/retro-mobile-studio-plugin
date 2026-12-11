"""Import a separately licensed, noncommercial J2ME research snapshot.

Reads a pinned archive as data only. No execution, game installation, or firmware access.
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
SPEC=ROOT/"references/historical/mobile-research.json"
MAX_ARCHIVE=64*1024*1024
MAX_FILE=4*1024*1024
MAX_PIXELS=1_000_000
MAX_ENTRIES=20000

def read_spec(path=SPEC):
    data=json.loads(Path(path).read_text(encoding="utf-8"))
    if data["schema_version"]!=1 or data["id"]!="lethalmetal":
        raise ValueError("Unsupported research collection")
    if data["license"]!="CC-BY-NC-SA-4.0" or not re.fullmatch(r"[0-9a-f]{40}",data["revision"]):
        raise ValueError("Expected pinned noncommercial collection")
    return data

def download(spec):
    url="https://codeload.github.com/"+spec["repository"]+"/zip/"+spec["revision"]
    with urllib.request.urlopen(url,timeout=60) as response:
        raw=response.read(MAX_ARCHIVE+1)
    if len(raw)>MAX_ARCHIVE:raise ValueError("Archive too large")
    return raw

def scan(spec,raw):
    if len(raw)>MAX_ARCHIVE:raise ValueError("Archive too large")
    prefix=spec["repository"].split("/")[-1]+"-"+spec["revision"]+"/"
    entries=[];inventory=[]
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        infos=z.infolist()
        if len(infos)>MAX_ENTRIES:raise ValueError("Too many archive entries")
        names={i.filename:i for i in infos}
        if len(names)!=len(infos):raise ValueError("Duplicate archive entries")
        lic=names.get(prefix+spec["license_file"])
        if lic is None or lic.file_size>MAX_FILE:raise ValueError("Missing artwork license")
        notice=z.read(lic)
        text=notice.decode("utf-8")
        if spec["copyright"] not in text or "Attribution-NonCommercial-ShareAlike 4.0 International" not in text:
            raise ValueError("Artwork license evidence mismatch")
        used=set()
        for name,info in sorted(names.items()):
            if info.is_dir() or not name.startswith(prefix):continue
            rel=PurePosixPath(name[len(prefix):])
            if not rel.parts or rel.parts[0] not in spec["allowed_roots"]:continue
            if rel.is_absolute() or ".." in rel.parts or any("\\" in p or ":" in p for p in rel.parts):
                raise ValueError("Unsafe archive path")
            ext=rel.suffix.lower()
            inventory.append({"path":str(rel),"bytes":info.file_size,"extension":ext})
            if ext not in spec["extensions"]:continue
            if info.file_size>MAX_FILE:raise ValueError("Asset too large: "+str(rel))
            if not all(re.fullmatch(r"[A-Za-z0-9_. -]+",p) for p in rel.parts):
                raise ValueError("Unsafe asset name")
            key=str(rel).casefold()
            if key in used:raise ValueError("Case-colliding asset paths")
            used.add(key)
            data=z.read(info)
            with Image.open(io.BytesIO(data)) as im:
                expected={".png":"PNG",".gif":"GIF",".bmp":"BMP"}[ext]
                if im.format!=expected or im.width*im.height>MAX_PIXELS:
                    raise ValueError("Unexpected format or size: "+str(rel))
                frames=getattr(im,"n_frames",1)
                m=metrics(im)
                m.pop("palette");m.pop("alpha_histogram")
            entries.append(({"id":spec["id"]+":"+str(rel),"file":"originals/"+str(rel),
                "source_path":str(rel),"source_url":spec["source"].replace("/tree/","/blob/")+"/"+str(rel),
                "sha256":hashlib.sha256(data).hexdigest(),"bytes":len(data),"format":expected,
                "frames":frames,"metrics_first_frame":m,"license":spec["license"],
                "evidence":spec["evidence"],"reuse_scope":"noncommercial research; not runtime"},data))
    if not entries:raise ValueError("No raster images in reviewed archive roots")
    return entries,notice,inventory

def build(spec,raw,out):
    out=Path(out)
    if out.exists():raise FileExistsError("Choose new output directory")
    entries,notice,inventory=scan(spec,raw)
    out.mkdir(parents=True,exist_ok=False)
    for asset,data in entries:
        p=out/asset["file"];p.parent.mkdir(parents=True,exist_ok=True)
        with p.open("xb") as f:f.write(data)
    (out/"LICENSE.txt").write_bytes(notice)
    (out/"ATTRIBUTION.txt").write_text(spec["title"]+"\n"+spec["copyright"]+"\n"+
        spec["credits"]+"\n"+spec["source"]+"\n"+spec["license_url"]+
        "\nOriginal archive raster bytes unmodified. See LICENSE.txt.\n"+
        spec["history"]["warning"]+"\n",encoding="utf-8")
    index={"schema_version":1,"collection":spec,"archive_sha256":hashlib.sha256(raw).hexdigest(),
           "assets":[a for a,_ in entries],"inventory":inventory}
    (out/"index.json").write_text(json.dumps(index,indent=2)+"\n",encoding="utf-8")
    return index

def verify(root):
    root=Path(root).resolve()
    index=json.loads((root/"index.json").read_text(encoding="utf-8"))
    expected=set()
    for a in index["assets"]:
        p=(root/a["file"]).resolve()
        if not p.is_relative_to(root) or hashlib.sha256(p.read_bytes()).hexdigest()!=a["sha256"]:
            raise ValueError("Asset integrity error")
        expected.add(p)
    actual={p.resolve() for p in (root/"originals").rglob("*") if p.is_file()}
    if expected!=actual or len(expected)!=len(index["assets"]):raise ValueError("Snapshot inventory mismatch")
    if not (root/"LICENSE.txt").is_file() or not (root/"ATTRIBUTION.txt").is_file():raise ValueError("Missing license notice")
    return index

def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="cmd",required=True)
    b=sub.add_parser("import-reviewed");b.add_argument("--out-dir",required=True,type=Path)
    b.add_argument("--archive",type=Path,help="Explicit local copy; source identity not independently authenticated")
    v=sub.add_parser("verify");v.add_argument("--library",required=True,type=Path)
    a=p.parse_args()
    if a.cmd=="import-reviewed":
        spec=read_spec()
        raw=a.archive.read_bytes() if a.archive else download(spec)
        index=build(spec,raw,a.out_dir)
    else:index=verify(a.library)
    print(json.dumps({"assets":len(index["assets"]),"inventory":len(index["inventory"]),
                      "formats":sorted({a["format"] for a in index["assets"]}),
                      "paths":[a["source_path"] for a in index["assets"]]},indent=2))
if __name__=="__main__":main()
