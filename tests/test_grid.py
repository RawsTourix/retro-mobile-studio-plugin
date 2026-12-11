"""Synthetic integer-lattice controls."""
import json
import random
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import grid

def art():
    rng=random.Random(17)
    pal=[(17,34,51,255),(238,221,187,255),(187,85,136,255),(51,119,204,255)]
    im=Image.new("RGBA",(12,10))
    im.putdata([rng.choice(pal) for _ in range(120)])
    return im

def scaled(x,y):
    return art().resize((12*x,10*y),Image.Resampling.NEAREST)

class GridTests(unittest.TestCase):
    def test_independent_pitches(self):
        r=grid.analyze(scaled(5,3))
        self.assertEqual(r["status"],"candidate")
        self.assertEqual([r["axes"][k]["candidate"]["pitch"] for k in ("x","y")],[5,3])
        self.assertEqual(r["complete_cells"],{"box_xyxy":[0,0,60,30],"size":[12,10]})
    def test_cropped_phase(self):
        r=grid.analyze(scaled(5,3).crop((2,1,59,28)))
        self.assertEqual(r["status"],"candidate")
        self.assertEqual([r["axes"][k]["candidate"]["phase"] for k in ("x","y")],[3,2])
        self.assertEqual(r["complete_cells"],{"box_xyxy":[3,2,53,26],"size":[10,8]})
    def test_blank(self):
        self.assertEqual(grid.analyze(Image.new("RGB",(80,80),"white"))["status"],"abstain")
    def test_noise(self):
        rng=random.Random(223)
        im=Image.new("RGB",(72,72))
        im.putdata([tuple(rng.randrange(256) for _ in range(3)) for _ in range(72*72)])
        self.assertEqual(grid.analyze(im)["status"],"abstain")
    def test_gradient(self):
        im=Image.new("RGB",(80,80))
        im.putdata([(x*3,y*3,(x+y)//2) for y in range(80) for x in range(80)])
        self.assertEqual(grid.analyze(im)["status"],"abstain")
    def test_one_axis(self):
        im=Image.new("RGB",(60,60))
        im.putdata([((x//5%2)*255,0,0) for y in range(60) for x in range(60)])
        r=grid.analyze(im)
        self.assertEqual(r["status"],"abstain")
        self.assertEqual(r["axes"]["x"]["candidate"]["pitch"],5)
        self.assertIsNone(r["complete_cells"])
    def test_hidden_rgb(self):
        im=art()
        im.putdata([(r,g,b,0) for r,g,b,a in im.getdata()])
        self.assertEqual(grid.analyze(im.resize((48,40),Image.Resampling.NEAREST))["status"],"abstain")
    def test_harmonics(self):
        r=grid.analyze(scaled(6,4))
        self.assertEqual(r["axes"]["x"]["candidate"]["pitch"],6)
        self.assertEqual(r["axes"]["y"]["candidate"]["pitch"],4)
    def test_limits(self):
        for limit in (1,65):
            with self.assertRaises(ValueError):
                grid.analyze(art(),limit)
    def test_cli(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)
            src=p/"source.png"; out=p/"report.json"
            scaled(3,4).save(src)
            original=src.read_bytes()
            cmd=[sys.executable,str(ROOT/"scripts/grid.py"),str(src),"--output",str(out)]
            r=subprocess.run(cmd,capture_output=True,text=True,check=True)
            self.assertEqual(json.loads(r.stdout),json.loads(out.read_text(encoding="utf-8")))
            self.assertEqual(src.read_bytes(),original)
            self.assertEqual(len(json.loads(r.stdout)["source_sha256"]),64)
            self.assertNotEqual(subprocess.run(cmd,capture_output=True).returncode,0)

if __name__=="__main__":
    unittest.main()
