import copy
import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import historical_atlas as ha

class AtlasTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.collection,cls.records=ha.load()
    def test_originals(self):
        self.assertEqual(len(self.records),6)
        for meta,raw,im in self.records:
            self.assertEqual(im.size,(16,16))
            self.assertEqual(hashlib.sha256(raw).hexdigest(),meta["sha256"])
            self.assertEqual(meta["license"],"CC-BY-2.5")
            self.assertEqual(meta["creator"],"Mark James")
    def test_alpha_accounting(self):
        for _,_,im in self.records:
            m=ha.metrics(im)
            self.assertEqual(m["transparent_pixels"]+m["partial_alpha_pixels"]+m["opaque_pixels"],256)
            self.assertEqual(sum(v["count"] for v in m["palette"]),m["visible_pixels"])
    def test_hidden_rgb(self):
        im=Image.new("RGBA",(2,2),(255,0,0,0))
        im.putpixel((1,1),(0,0,255,128))
        m=ha.metrics(im)
        self.assertEqual(m["visible_rgb_colors"],1)
        self.assertEqual(m["partial_alpha_pixels"],1)
        self.assertEqual(m["visible_bounds_xyxy"],[1,1,2,2])
    def test_select(self):
        r=ha.select(self.records,"folder",[14,12])
        self.assertEqual(len(r),1)
        self.assertEqual(r[0][0]["id"],"silk-folder")
        self.assertEqual(r[0][2].size,(16,16))
        self.assertEqual(ha.select(self.records,"unknown"),[])
    def test_invalid_size(self):
        with self.assertRaises(ValueError):
            ha.select(self.records,size=[0,16])
    def test_tamper(self):
        data=json.loads(ha.CORPUS.read_text(encoding="utf-8"))
        data["assets"][0]["git_blob_sha1"]="0"*40
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"bad.json"
            p.write_text(json.dumps(data),encoding="utf-8")
            with self.assertRaisesRegex(ValueError,"blob hash mismatch"):
                ha.load(p)
    def test_atlas(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"atlas"
            report=ha.build_atlas(self.collection,self.records,p,4)
            self.assertEqual(len(report["assets"]),6)
            for meta,raw,_ in self.records:
                self.assertEqual((p/"originals"/(meta["id"]+".png")).read_bytes(),raw)
            self.assertIn("Mark James",(p/"ATTRIBUTION.txt").read_text(encoding="utf-8"))
            with Image.open(p/"atlas.png") as im:
                self.assertEqual(im.format,"PNG")
            with self.assertRaises(FileExistsError):
                ha.build_atlas(self.collection,self.records,p,4)

if __name__=="__main__":
    unittest.main()
