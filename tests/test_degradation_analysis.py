import random
import unittest
import sys
from pathlib import Path
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parent if (Path(__file__).resolve().parent/'degradation_analysis.py').exists() else Path(__file__).resolve().parents[1]/'scripts'))
import degradation_analysis as d

class DegradationTests(unittest.TestCase):
    def fixture(self):
        rng=random.Random(19);im=Image.new('RGB',(21,19));im.putdata([rng.choice([(10,20,30),(230,210,190),(80,130,200)]) for _ in range(399)]);return im
    def test_clean(self):
        im=self.fixture().resize((105,95),Image.Resampling.NEAREST)
        self.assertEqual(d.analyze(im)['edge_lattice'],{'pitch':[5,5],'phase':[0,0]})
    def test_crop(self):
        im=self.fixture().resize((84,114),Image.Resampling.NEAREST).crop((1,2,83,113))
        self.assertEqual(d.analyze(im)['edge_lattice'],{'pitch':[4,6],'phase':[3,4]})
    def test_noise(self):
        im=self.fixture().resize((105,95),Image.Resampling.NEAREST);rng=random.Random(88)
        im.frombytes(bytes(max(0,min(255,v+rng.randint(-15,15))) for v in im.tobytes()))
        self.assertEqual(d.analyze(im)['edge_lattice']['pitch'],[5,5])
    def test_dark_lines(self):
        im=Image.new('RGB',(100,100),'white');p=im.load()
        for y in range(100):
            for x in range(100):
                if x%5==0 or y%5==0:p[x,y]=(160,160,160)
        self.assertEqual(d.analyze(im)['dark_line_lattice'],{'pitch':[5,5],'phase':[0,0]})
    def test_flat(self):
        r=d.analyze(Image.new('RGB',(100,100),'white'));self.assertIsNone(r['edge_lattice']);self.assertIsNone(r['dark_line_lattice'])
    def test_random(self):
        im=Image.new('RGB',(96,96));rng=random.Random(91);im.frombytes(bytes(rng.randrange(256) for _ in range(96*96*3)));r=d.analyze(im);self.assertIsNone(r['edge_lattice']);self.assertIsNone(r['dark_line_lattice'])
    def test_small(self):
        self.assertIsNone(d.analyze(Image.new('RGB',(5,5)))['edge_lattice'])
    def test_alpha(self):
        with self.assertRaises(ValueError):d.analyze(Image.new('RGBA',(20,20)))
    def test_deterministic(self):
        im=self.fixture().resize((105,95),Image.Resampling.NEAREST);self.assertEqual(d.analyze(im),d.analyze(im))
if __name__=='__main__':unittest.main()
