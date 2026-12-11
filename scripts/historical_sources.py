"""Search the curated historical source catalog; does not fetch or import assets."""
import argparse
import json
from pathlib import Path

CATALOG=Path(__file__).resolve().parents[1]/"references/historical/sources.json"

def load_catalog(path=CATALOG):
    data=json.loads(Path(path).read_text(encoding="utf-8"))
    if data.get("schema_version")!=1:
        raise ValueError("Unknown catalog version")
    seen=set()
    for s in data["sources"]:
        if s["id"] in seen:
            raise ValueError("Duplicate source ID")
        seen.add(s["id"])
        if not s["url"].startswith("https://") or not s["topics"]:
            raise ValueError("Missing source URL or topics")
        if s["asset_policy"] not in ("link_only","conditional_import"):
            raise ValueError("Unsupported asset policy")
        if s["asset_policy"]=="conditional_import" and not all(s.get(k) for k in ("license","license_url","license_evidence")):
            raise ValueError("Conditional import requires license evidence")
        if s["access"] not in ("text_reviewed","partial_text_reviewed","catalog_reviewed","metadata_only","unavailable"):
            raise ValueError("Unknown review status")
    return data

def select(data,topics=(),period_only=False,include_leads=False):
    requested={t.casefold() for t in topics}
    result=[]
    for s in data["sources"]:
        if s["access"]=="unavailable" and not include_leads:
            continue
        if period_only and not (s["evidence"] in ("period_tutorial","period_vendor_manual","period_book") and isinstance(s["year"],int) and 1999<=s["year"]<=2009):
            continue
        score=len(requested.intersection(t.casefold() for t in s["topics"]))
        if requested and not score:
            continue
        result.append((score,s))
    priority={"text_reviewed":0,"partial_text_reviewed":1,"catalog_reviewed":2,"metadata_only":3,"unavailable":4}
    result.sort(key=lambda row:(-row[0],priority[row[1]["access"]],row[1]["id"]))
    return [dict(s,topic_matches=score) for score,s in result]

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--topic",action="append",default=[])
    p.add_argument("--period-only",action="store_true",help="Only dated original period publications; excludes later portfolios and archive mirrors")
    p.add_argument("--include-leads",action="store_true")
    args=p.parse_args()
    result=select(load_catalog(),args.topic,args.period_only,args.include_leads)
    print(json.dumps({"sources":result,"warning":"Catalog matches are research leads, not image assets or automatic redistribution permission."},indent=2,ensure_ascii=True))

if __name__=="__main__":
    main()
