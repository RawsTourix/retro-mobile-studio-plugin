import random
import sys
import unittest
from pathlib import Path
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parent if (Path(__file__).resolve().parent/'structural_evidence.py').exists() else Path(__file__).resolve().parents[1]/'scripts'))
import structural_evidence as s

class EvidenceTests(unittest.TestCase):
    def test_exact_edges(self):
        im=Image.new('RGB',(4,3),'red')
        for y in range(3):
            for x in (2,3):im.putpixel((x,y),(0,0,255))
        r=s.palette_evidence(im);self.assertEqual(r['unknown_pixels'],0);self.assertEqual(r['boundaries'][0]['samples'],[[2,.5],[2,1.5],[2,2.5]])
        self.assertEqual(s.label_preview(r).convert('RGB').tobytes(),im.tobytes())
    def test_uncertain_not_bridged(self):
        im=Image.new('RGB',(3,1));im.putdata([(0,0,0),(100,100,100),(200,200,200)])
        r=s.palette_evidence(im,[[0,0,0],[200,200,200]],max_distance=200,min_margin=5)
        self.assertEqual(r['labels'],[0,-1,1]);self.assertEqual(r['boundaries'],[])
    def test_alpha(self):
        im=Image.new('RGBA',(4,4),(255,0,0,128));r=s.palette_evidence(im)
        self.assertEqual(r['unknown_pixels'],16);self.assertEqual(s.hypotheses(im)['status'],'unknown')
    def test_solid(self):
        r=s.hypotheses(Image.new('RGB',(16,16),'red'));self.assertEqual(r['eligible'],['constant'])
    def test_gradient(self):
        im=Image.new('RGB',(16,16));im.putdata([(20+8*x,30+6*y,50+3*x+2*y) for y in range(16) for x in range(16)])
        self.assertEqual(s.hypotheses(im,tolerance=1)['eligible'],['affine_rgb'])
    def test_noisy_pattern(self):
        rng=random.Random(5);im=Image.new('RGB',(20,20));im.putdata([tuple((180 if (x+y)%2 else 40)+rng.randint(-3,3) for _ in range(3)) for y in range(20) for x in range(20)])
        r=s.hypotheses(im,tolerance=5);self.assertEqual(r['eligible'],['periodic']);self.assertEqual(r['models'][-1]['period'],[2,2])
    def test_noise_abstains(self):
        rng=random.Random(11);im=Image.new('RGB',(20,20));im.putdata([tuple(rng.randrange(256) for _ in range(3)) for _ in range(400)])
        self.assertEqual(s.hypotheses(im)['status'],'unknown')
    def test_bounds(self):
        with self.assertRaises(ValueError):s.palette_evidence(Image.new('RGB',(129,129)))
        with self.assertRaises(ValueError):s.palette_evidence(Image.new('RGB',(2,2)),[[0,0,0],[0,0,0]])
    def test_determinism(self):
        im=Image.new('RGB',(12,12));im.putdata([(50 if x%3 else 200,0,0) for y in range(12) for x in range(12)])
        a=s.hypotheses(im,tolerance=1);self.assertEqual(a,s.hypotheses(im,tolerance=1));self.assertEqual(a['models'][-1]['period'],[3,1])
if __name__=='__main__':unittest.main()
