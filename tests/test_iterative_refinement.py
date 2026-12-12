import unittest
import sys
from pathlib import Path
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import iterative_refinement as r

class RevisionTests(unittest.TestCase):
    def setUp(self):
        self.base=Image.new('RGBA',(4,3),(0,0,0,0));self.candidate=self.base.copy();self.candidate.putpixel((1,1),(17,34,51,255))
        self.allowed=Image.new('L',self.base.size);self.allowed.putpixel((1,1),255)
        self.locked=Image.new('L',self.base.size,255);self.locked.putpixel((1,1),0)
    def spec(self):return {'base_sha256':r.digest(self.base),'candidate_sha256':r.digest(self.candidate),'reason':'synthetic local edit','max_changes':1}
    def run_revision(self):return r.revise(self.base,self.candidate,self.allowed,self.locked,self.spec())
    def test_exact_and_rollback(self):
        im,diff,report=self.run_revision();self.assertEqual(report['changed_pixels'],1);self.assertEqual(report['unchanged_pixels'],11);self.assertEqual(report['locked_changes'],0);self.assertEqual(r.rollback(im,report).tobytes(),self.base.tobytes());self.assertEqual(diff.getpixel((1,1)),(0,170,100,255))
    def test_outside_hidden_rgb(self):
        self.candidate.putpixel((0,0),(1,0,0,0))
        with self.assertRaises(ValueError):self.run_revision()
    def test_overlap_lock(self):
        self.locked.putpixel((1,1),255)
        with self.assertRaises(ValueError):self.run_revision()
    def test_stale(self):
        spec=self.spec();spec['base_sha256']='0'*64
        with self.assertRaises(ValueError):r.revise(self.base,self.candidate,self.allowed,self.locked,spec)
    def test_budget(self):
        self.allowed.putpixel((2,1),255);self.locked.putpixel((2,1),0);self.candidate.putpixel((2,1),(0,0,0,255))
        with self.assertRaises(ValueError):self.run_revision()
    def test_invalid_mask_and_alpha(self):
        self.allowed.putpixel((1,1),128)
        with self.assertRaises(ValueError):self.run_revision()
        self.allowed.putpixel((1,1),255);self.candidate.putpixel((1,1),(0,0,0,128))
        with self.assertRaises(ValueError):self.run_revision()
    def test_noop(self):
        self.candidate=self.base.copy()
        with self.assertRaises(ValueError):self.run_revision()
    def test_tampered_rollback(self):
        im,_,report=self.run_revision();im.putpixel((0,0),(1,0,0,255))
        with self.assertRaises(ValueError):r.rollback(im,report)

if __name__=='__main__':unittest.main()
