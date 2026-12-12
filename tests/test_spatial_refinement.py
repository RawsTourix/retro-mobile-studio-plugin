import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent if (Path(__file__).resolve().parent/'spatial_refinement.py').exists() else Path(__file__).resolve().parents[1]/'scripts'))
import unittest
from PIL import Image
from structural_evidence import palette_evidence
from spatial_refinement import propose

class RefinementTests(unittest.TestCase):
    def fixture(self,im,missing):
        e=palette_evidence(im)
        for i in missing:e['labels'][i]=-1
        return e
    def test_flat_hole(self):
        im=Image.new('RGB',(9,9),(30,40,50));e=self.fixture(im,[40]);n,r=propose(im,e)
        self.assertEqual(n['labels'][40],0);self.assertEqual(r['proposed'],1);self.assertEqual(e['labels'][40],-1)
    def test_known_unchanged(self):
        im=Image.new('RGB',(9,9),'white');im.putpixel((4,4),(0,0,0));e=palette_evidence(im);n,r=propose(im,e)
        self.assertEqual(n['labels'],e['labels']);self.assertEqual(r['proposed'],0)
    def test_checker(self):
        im=Image.new('RGB',(12,12));im.putdata([(0,0,0) if (x+y)%2 else (255,255,255) for y in range(12) for x in range(12)])
        truth=palette_evidence(im);e=self.fixture(im,[65,66]);n,r=propose(im,e)
        for i,v in enumerate(n['labels']):self.assertIn(v,(-1,truth['labels'][i]))
        self.assertEqual(r['proposed'],2)
    def test_transparent(self):
        im=Image.new('RGBA',(9,9),'white');im.putpixel((4,4),(255,255,255,0));e=palette_evidence(im);n,r=propose(im,e)
        self.assertEqual(n['labels'][40],-1);self.assertEqual(r['rejected']['nonopaque'],1)
    def test_no_anchors(self):
        im=Image.new('RGB',(9,9),'white');e=self.fixture(im,range(81));n,r=propose(im,e);self.assertEqual(r['proposed'],0)
    def test_palette_conflict(self):
        im=Image.new('RGB',(9,9),(30,30,30));im.putpixel((4,4),(60,60,60));e=self.fixture(im,[40]);n,r=propose(im,e)
        self.assertEqual(n['labels'][40],-1);self.assertEqual(r['rejected']['palette_conflict'],1)
    def test_no_propagation(self):
        im=Image.new('RGB',(15,15),'white');e=self.fixture(im,[y*15+x for y in range(2,13) for x in range(2,13)]);n,r=propose(im,e)
        self.assertEqual(n['labels'][7*15+7],-1)
    def test_bad_exact_label(self):
        im=Image.new('RGB',(4,4),'white');e=palette_evidence(im);e['palette'][0]=(0,0,0)
        with self.assertRaises(ValueError):propose(im,e)
    def test_determinism(self):
        im=Image.new('RGB',(9,9),'white');e=self.fixture(im,[40,41]);self.assertEqual(propose(im,e),propose(im,e))
if __name__=='__main__':unittest.main()
