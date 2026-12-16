"""One local visual-study packet for a drawing agent, not an automatic artist."""
import argparse
import hashlib
import io
import json
from pathlib import Path
from PIL import Image, ImageDraw
from historical_atlas import load, metrics
from reference_library import search
from graphics_analysis import measure, nokia_samples
from extended_references import specimen

ROOT=Path(__file__).resolve().parents[1]
LIBRARY=ROOT/"library/historical"

GUIDANCE={
    "shape":"Study silhouette, turns, stroke widths and internal landmarks. Preserve the source's own proportions; don't transplant the example's shape.",
    "palette":"Study intentional color roles and clusters, not a mandatory color count. Compare against the actual background.",
    "texture":"Inspect periodic pixel patterns and color transitions at native scale. Preserve intentional dithering; do not add it by default.",
    "type":"Compare baseline, glyph widths, spacing and counters. Reconstruct custom lettering separately; terminal fonts are not Nokia fonts.",
    "layout":"Allocate target boxes, align baselines, preserve relative visual weight, redraw at final size rather than stretching the master."
}


def verified(root,e):
    path=root/e["file"]
    if not path.resolve().is_relative_to(root.resolve()) or path.is_symlink():
        raise ValueError("Unsafe sample path")
    raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=e["sha256"]:
        raise ValueError("Sample hash mismatch: "+e["id"])
    return raw


def raster(raw):
    with Image.open(io.BytesIO(raw)) as im:
        if max(im.size)>512 or im.width*im.height>262144:
            raise ValueError("Study sample exceeds budget")
        return im.convert("RGBA")


def rank_size(e,size):
    w,h=e["metrics_first_frame"]["native_size"]
    return abs(w-size[0])+abs(h-size[1])


def samples(library,query,size,focus,limit,nokia=None,word=None,research=None):
    """Separate named hits from technique examples; never imply semantic matches."""
    results=[]
    library=Path(library)
    available=[]
    if (library/"index.json").is_file():
        index=json.loads((library/"index.json").read_text(encoding="utf-8"))
        hits=search(index,query,size,limit=limit) if query.strip() else []
        # Named hits are useful but web art is not the device-native corpus.
        for e in hits:
            results.append((e,raster(verified(library,e)),"named_web_match"))
        available.append("Silk / Mini: "+str(len(index["assets"]))+" web icons")
        # Supplement with examples of the requested technique, even with no
        # filename match. Rank by size first, then descriptive pixel evidence.
        seen={e["id"] for e,_,_ in results}
        pool=[]
        for e in sorted(index["assets"],key=lambda e:(rank_size(e,size),hashlib.sha256(e["id"].encode()).digest()))[:160]:
            if e["id"] in seen:
                continue
            im=raster(verified(library,e))
            m=measure(im)
            if focus=="texture":
                score=-(m["alternating_2x2_fraction"] or 0)
            elif focus=="palette":
                score=m["colors"]
            elif focus=="shape":
                score=m["partial_alpha"]/(im.width*im.height)
            else:
                score=rank_size(e,size)
            pool.append((score,rank_size(e,size),e["id"],e,im))
        for _,_,_,e,im in sorted(pool,key=lambda p:p[:3])[:min(4,limit)]:
            results.append((e,im,"technique_example_not_semantic_match"))
    else:
        _,records=load()
        available.append("Bundled six Silk icons only; extended data unavailable")
        for e,raw,im in records:
            if query.strip() and query.casefold() in (e["category"].casefold(),e["id"].casefold()):
                results.append((e,im,"named_web_match"))
        if not results:
            results=[(e,im,"technique_example_not_semantic_match") for e,_,im in records[:limit]]

    if nokia is not None:
        root=Path(nokia)
        records=list(nokia_samples(root))
        available.insert(0,"Local RM-37 decoded raster export: "+str(len(records))+" (mask/scheme hypothesis)")
        def order(e):
            d=abs(e["width"]-size[0])+abs(e["height"]-size[1])
            if focus=="texture":
                secondary=-(e["alternating_2x2_fraction"] or 0)
            elif focus=="palette":
                secondary=e["colors"]
            else:
                secondary=0
            return d,secondary,e["id"]
        local=[]
        for e in sorted((e for e in records if e["colors"]),key=order)[:limit]:
            rel="rasters/"+e["id"].split(":")[1]+".png"
            im=raster(verified(root,dict(e,file=rel)))
            meta=dict(e,platform="Nokia RM-37 local decoded preview",license="Private study only; no redistribution",
                      file=rel,creator="Nokia",source_url=None)
            local.append((meta,im,"device_native_size_analogue_not_semantic_match"))
        results=local+results

    if research is not None:
        research=Path(research)
        data=json.loads((research/"index.json").read_text(encoding="utf-8"))
        collection=data["collection"]
        if collection["id"]!="lethalmetal" or collection["license"]!="CC-BY-NC-SA-4.0":
            raise ValueError("Expected separate Lethal Metal research collection")
        available.append("Explicit noncommercial J2ME research collection; per-asset date unverified")
        local=[]
        for e in sorted(data["assets"],key=lambda e:(rank_size(e,size),e["id"]))[:limit]:
            im=raster(verified(research,e))
            meta=dict(e,platform="Nokia 3510i/J2ME later mirror",creator=collection["credits"])
            local.append((meta,im,"noncommercial_research_only"))
        results=local+results

    extended=library/"extended-index.json"
    if extended.is_file():
        data=json.loads(extended.read_text(encoding="utf-8"))
        available.append("Six X11 bitmap fonts and two CC0 game tilesheets")
        if focus=="type" or word:
            fonts=[e for e in data["assets"] if e["kind"]=="bitmap_font"]
            font_results=[]
            for e in sorted(fonts,key=lambda e:(abs(e["cell"][1]-size[1]),abs(e["cell"][0]-size[0]),e["id"]))[:3]:
                try:
                    im=specimen(verified(library,e),word or "Aa 123").convert("RGBA")
                except ValueError as exc:
                    # A missing glyph is not silently substituted.
                    if "Missing glyph" not in str(exc):
                        raise
                    continue
                font_results.append((e,im,"native_bitmap_font_specimen"))
            results=font_results+results
        if focus in ("texture","layout"):
            for e in data["assets"]:
                if e["kind"]=="tilesheet":
                    results.append((e,raster(verified(library,e)),"native_tilesheet_study"))
    return results,available


def study(out,*,library=LIBRARY,query="",size,focus="shape",limit=6,nokia=None,word=None,reference=None,research=None):
    out=Path(out).resolve()
    if out.exists() or ((ROOT/"plugin.json").exists() and out.is_relative_to(ROOT) and not out.is_relative_to(ROOT/"work")):
        raise ValueError("Choose new private output folder outside repository or in work/")
    if len(size)!=2 or any(type(v) is not int or not 1<=v<=512 for v in size) or not 1<=limit<=12:
        raise ValueError("Invalid target size or sample limit")
    if focus not in GUIDANCE or (word is not None and (not word or len(word)>32)):
        raise ValueError("Invalid study focus or specimen text")
    records,available=samples(library,query,size,focus,limit,nokia,word,research)
    if reference:
        raw=Path(reference).read_bytes()
        with Image.open(io.BytesIO(raw)) as im:
            if im.width*im.height>2_000_000:
                raise ValueError("Reference exceeds budget; supply a crop")
            ref=im.convert("RGBA")
    else:
        ref=None
    out.mkdir(parents=True)
    report=dict(query=query,target_size=list(size),focus=focus,available=available,
                guidance=GUIDANCE[focus],samples=[],reference=None,
                note="Visual analogues, not automatic shape matches or authenticity scores. Open the atlas and native samples. "
                     "Copy techniques, not unrelated object silhouettes. Private device samples remain local.")
    if ref is not None:
        ref.save(out/"reference.png")
        report["reference"]=dict(file="reference.png",source_sha256=hashlib.sha256(raw).hexdigest(),
                                 size=list(ref.size),note="Unscaled analysis crop; not a native grid assertion.")
    # Individual integer-zoom panels, plus contact sheet. Large tilesheets
    # get native-scale panels rather than enormous resized illustrations.
    panels=[]
    for i,(e,im,role) in enumerate(records):
        name="sample-%02d"%i
        im.save(out/(name+".png"))
        zoom=max(1,min(8,192//max(im.size)))
        large=im.resize((im.width*zoom,im.height*zoom),Image.Resampling.NEAREST)
        panel=Image.new("RGB",(max(240,large.width+16),large.height+44),"#ececf1")
        panel.paste(large,(8,8),large)
        d=ImageDraw.Draw(panel)
        d.text((8,large.height+12),name+" "+e["id"][:27],fill="black")
        d.text((8,large.height+26),f"{im.width}x{im.height}, {zoom}x",fill="black")
        panels.append(panel)
        m=metrics(im)
        report["samples"].append(dict(id=e["id"],file=name+".png",role=role,
            platform=e.get("platform"),license=e.get("license"),creator=e.get("creator"),
            source=e.get("source_url",e.get("source")),source_sha256=e["sha256"],size=list(im.size),
            native_metrics=measure(im),palette=m["palette"][:16],
            note="First-frame RGBA study copy or rendered font specimen; original library bytes unchanged."))
    if panels:
        cols=min(3,len(panels));cw=max(p.width for p in panels);ch=max(p.height for p in panels)
        sheet=Image.new("RGB",(cols*cw,((len(panels)+cols-1)//cols)*ch),"#ececf1")
        for i,p in enumerate(panels):
            sheet.paste(p,(i%cols*cw,i//cols*ch))
        sheet.save(out/"atlas.png")
    report["atlas"]="atlas.png" if panels else None
    (out/"study.json").write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    return report


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--query",default="",help="Optional English motif or filename tokens")
    p.add_argument("--size",nargs=2,required=True,type=int)
    p.add_argument("--focus",choices=list(GUIDANCE),default="shape")
    p.add_argument("--limit",type=int,default=6)
    p.add_argument("--library",type=Path,default=LIBRARY)
    p.add_argument("--nokia-display",type=Path,help="Explicit private local RM-37 display export")
    p.add_argument("--research-library",type=Path,help="Explicit noncommercial Lethal Metal study corpus; do not reuse as output artwork")
    p.add_argument("--text",dest="word")
    p.add_argument("--reference",type=Path)
    p.add_argument("--out-dir",type=Path,required=True)
    a=p.parse_args()
    report=study(a.out_dir,library=a.library,query=a.query,size=a.size,focus=a.focus,limit=a.limit,
                 nokia=a.nokia_display,word=a.word,reference=a.reference,research=a.research_library)
    print(json.dumps(dict(atlas=report["atlas"],samples=len(report["samples"]),
                          available=report["available"],guidance=report["guidance"],
                          report=str(a.out_dir/"study.json")),ensure_ascii=False,indent=2))


if __name__=="__main__": main()
