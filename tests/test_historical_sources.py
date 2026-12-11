import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import historical_sources as hs

class HistoricalTests(unittest.TestCase):
    def setUp(self):
        self.data=hs.load_catalog()
    def test_catalog_and_rule_links(self):
        text=(ROOT/"references/historical/techniques.md").read_text(encoding="utf-8")
        for ident in ("mini-icons-2007","nokia-wap-2002","tietze-softgames","henderson-pixel-font","yu-basics-modern"):
            self.assertIn(ident,text)
            self.assertTrue(any(s["id"]==ident for s in self.data["sources"]))
    def test_topic_filter(self):
        result=hs.select(self.data,["FOLDER"])
        self.assertIn("silk-1-3",[s["id"] for s in result])
        self.assertTrue(all("folder" in s["topics"] for s in result))
    def test_period_only(self):
        result=hs.select(self.data,["icons"],period_only=True)
        ids={s["id"] for s in result}
        self.assertIn("mini-icons-2007",ids)
        self.assertNotIn("yu-basics-modern",ids)
        self.assertNotIn("tietze-softgames",ids)
    def test_unavailable_leads(self):
        self.assertFalse(any(s["access"]=="unavailable" for s in hs.select(self.data)))
        self.assertTrue(any(s["access"]=="unavailable" for s in hs.select(self.data,include_leads=True)))
    def test_conditional_rights(self):
        broken=copy.deepcopy(self.data)
        s=next(s for s in broken["sources"] if s["asset_policy"]=="conditional_import")
        s["license"]=None
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"sources.json";p.write_text(json.dumps(broken),encoding="utf-8")
            with self.assertRaises(ValueError):
                hs.load_catalog(p)
    def test_empty_results(self):
        self.assertEqual(hs.select(self.data,["not-a-topic"]),[])
    def test_duplicate_id_rejected(self):
        broken=copy.deepcopy(self.data)
        broken["sources"].append(broken["sources"][0])
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"sources.json";p.write_text(json.dumps(broken),encoding="utf-8")
            with self.assertRaises(ValueError):
                hs.load_catalog(p)

if __name__=="__main__":
    unittest.main()
