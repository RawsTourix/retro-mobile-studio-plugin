import json
import sys
import tempfile
import unittest
from pathlib import Path
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from digitize_reference import prepare
from render_page import compose, render

class ReferenceTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.p=Path(self.temp.name)
        self.source=self.p/"source.png"
        Image.new("RGB",(24,32),"#f0a0c0").save(self.source)
        self.spec={"source_size":[24,32],"target_size":[128,128],
                   "regions":[{"id":"banner","box_xyxy":[0,0,24,10]},
                              {"id":"menu","box_xyxy":[0,10,24,32]}]}
        self.sprite=self.p/"icon.png"
        im=Image.new("RGBA",(3,2),(0,0,0,0))
        im.putpixel((1,0),(20,30,40,255))
        im.save(self.sprite)
        self.layer={"id":"icon","file":"icon.png","xy":[4,8],"size":[3,2],"status":"draft"}
        self.layout={"schema_version":1,"canvas":[128,128],"background":"#ffffff","layers":[self.layer]}
    def test_prepare_repeatability(self):
        original=self.source.read_bytes()
        a=prepare(self.source,self.spec,self.p/"a")
        b=prepare(self.source,self.spec,self.p/"b")
        self.assertEqual(a,b)
        self.assertEqual(self.source.read_bytes(),original)
        self.assertEqual(a["frame_size"],[24,32])
        self.assertEqual(a["target_size"],[128,128])
        self.assertEqual(a["status"],"analysis_only")
        with Image.open(self.p/"a/crops/banner.png") as im:
            self.assertEqual(im.size,(24,10))
    def test_invalid_crop(self):
        self.spec["regions"][0]["box_xyxy"]=[0,0,25,10]
        with self.assertRaises(ValueError):
            prepare(self.source,self.spec,self.p/"a")
        self.assertFalse((self.p/"a").exists())
    def test_rectification_preserves_chosen_aspect(self):
        self.spec["rectification"]={"corners":[[0,0],[23,0],[23,31],[0,31]],"size":[24,32]}
        r=prepare(self.source,self.spec,self.p/"a")
        self.assertEqual(r["frame_size"],[24,32])
    def test_bad_corner_order(self):
        self.spec["rectification"]={"corners":[[0,0],[23,31],[23,0],[0,31]],"size":[24,32]}
        with self.assertRaises(ValueError):
            prepare(self.source,self.spec,self.p/"a")
    def test_existing_directory(self):
        with self.assertRaises(FileExistsError):
            prepare(self.source,self.spec,self.p)
    def test_native_composition(self):
        im,r=compose(self.layout,self.p)
        self.assertEqual(im.size,(128,128))
        self.assertEqual(im.getpixel((5,8)),(20,30,40,255))
        self.assertEqual(im.getpixel((4,8)),(255,255,255,255))
        self.assertEqual(r["status"],"draft")
    def test_no_resize(self):
        self.layer["size"]=[4,2]
        with self.assertRaises(ValueError):
            compose(self.layout,self.p)
    def test_no_clipping(self):
        self.layer["xy"]=[127,8]
        with self.assertRaises(ValueError):
            compose(self.layout,self.p)
    def test_overlap_requires_opt_in(self):
        layer=dict(self.layer,id="other")
        self.layout["layers"].append(layer)
        with self.assertRaises(ValueError):
            compose(self.layout,self.p)
        layer["allow_overlap"]=True
        im,r=compose(self.layout,self.p)
        self.assertTrue(r["layers"][1]["overlap"])
    def test_partial_alpha_rejected(self):
        Image.new("RGBA",(3,2),(0,0,0,127)).save(self.sprite)
        with self.assertRaises(ValueError):
            compose(self.layout,self.p)
    def test_path_traversal(self):
        self.layer["file"]="../icon.png"
        with self.assertRaises(ValueError):
            compose(self.layout,self.p)
    def test_render_repeatable(self):
        p=self.p/"layout.json"
        p.write_text(json.dumps(self.layout),encoding="utf-8")
        a=render(p,self.p/"one")
        b=render(p,self.p/"two")
        self.assertEqual(a,b)
        self.assertEqual((self.p/"one/page.png").read_bytes(),(self.p/"two/page.png").read_bytes())
        with Image.open(self.p/"one/preview-4x.png") as im:
            self.assertEqual(im.size,(512,512))
        with self.assertRaises(FileExistsError):
            render(p,self.p/"one")

if __name__=="__main__":
    unittest.main()
