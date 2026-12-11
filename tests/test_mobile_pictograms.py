import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import mobile_pictograms as mp

class PictogramTests(unittest.TestCase):
    def test_catalog_and_topics(self):
        catalog=mp.read_catalog()
        self.assertEqual(len(catalog["collections"]),5)
        self.assertEqual(len(catalog["entries"]),38)
        self.assertEqual({a["collection"] for a in mp.search(catalog,"cat")},{"docomo","kddi","softbank"})
        self.assertEqual([a["id"] for a in mp.search(catalog,"rainbow")],["softbank-e44c"])
        self.assertTrue(all(a["status"]=="link_only" for a in mp.search(catalog,"animation")))
    def test_native_frames(self):
        a=Image.new("RGB",(12,10),"red");b=Image.new("RGB",(12,10),"blue")
        raw=io.BytesIO()
        a.save(raw,format="GIF",save_all=True,append_images=[b],duration=[100,200],loop=0)
        result=mp.inspect_raster(raw.getvalue())
        self.assertEqual(result["native_size"],[12,10])
        self.assertEqual([f["duration_ms"] for f in result["frames"]],[100,200])
        self.assertEqual(len(result["frames"]),2)
    def test_local_report_and_source_preservation(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td);img=p/"example.png";Image.new("RGBA",(12,12),(1,2,3,255)).save(img)
            original=img.read_bytes()
            manifest=p/"manifest.json"
            manifest.write_text(json.dumps({"schema_version":1,"research_only":True,"assets":[{"id":"example","lead_id":"docomo-basic-101","file":"example.png","provenance_note":"synthetic test, not historical artwork"}]}),encoding="utf-8")
            result=mp.index_local(manifest,p/"report.json")
            self.assertEqual(result["assets"][0]["analysis"]["native_size"],[12,12])
            self.assertFalse(result["assets"][0]["export_allowed"])
            self.assertEqual(img.read_bytes(),original)
            with self.assertRaises(FileExistsError):mp.index_local(manifest,p/"report.json")
    def test_manifest_without_research_flag(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td);m=p/"manifest.json";m.write_text('{"schema_version":1,"assets":[]}',encoding="utf-8")
            with self.assertRaises(ValueError):mp.index_local(m,p/"report.json")
    def test_path_traversal(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td);m=p/"manifest.json"
            m.write_text(json.dumps({"schema_version":1,"research_only":True,"assets":[{"id":"example","lead_id":"docomo-basic-101","file":"../escape.png","provenance_note":"test"}]}),encoding="utf-8")
            with self.assertRaises(ValueError):mp.index_local(m,p/"report.json")
    def test_unknown_lead(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td);m=p/"manifest.json"
            m.write_text(json.dumps({"schema_version":1,"research_only":True,"assets":[{"id":"example","lead_id":"not-in-catalog","file":"example.png","provenance_note":"test"}]}),encoding="utf-8")
            with self.assertRaises(ValueError):mp.index_local(m,p/"report.json")

if __name__=="__main__":unittest.main()
