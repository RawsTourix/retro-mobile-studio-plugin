import unittest
from pathlib import Path
import sys
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import geometry_analysis as g
class GeometryTests(unittest.TestCase):
    def test_ring(self):
        im=Image.new('RGBA',(3,3),'black');im.putpixel((1,1),(0,0,0,0));m=g.geometry(im)
        self.assertEqual(m['holes8'],1);self.assertEqual(m['boundary_edges4'],16);self.assertEqual(m['components4'],[8]);self.assertEqual(m['mirror_x_iou'],1)
    def test_diagonal(self):
        im=Image.new('RGBA',(2,2));im.putpixel((0,0),(255,0,0,255));im.putpixel((1,1),(255,0,0,255));m=g.geometry(im)
        self.assertEqual(m['components4'],[1,1]);self.assertEqual(m['components8'],[2]);self.assertEqual(m['diagonal_only_contacts'],1);self.assertEqual(m['colors'][0]['singleton_clusters'],2)
    def test_alpha(self):
        im=Image.new('RGBA',(2,1),(255,0,0,128));self.assertEqual(g.geometry(im,255)['visible_pixels'],0);self.assertEqual(g.geometry(im)['visible_pixels'],2)
    def test_exact_colors(self):
        im=Image.new('RGB',(3,1),'red');im.putpixel((1,0),(0,0,255));m=g.geometry(im);self.assertEqual(sorted(c['clusters4'] for c in m['colors']),[[1],[1,1]])
    def test_shift(self):
        a=Image.new('L',(3,2));b=a.copy();a.putpixel((0,0),255);b.putpixel((1,0),255);r=g.compare_masks(a,b,min_iou=.9,max_landmark_error=0)
        self.assertFalse(r['geometry_gate_pass']);self.assertEqual(r['iou'],0);self.assertEqual(r['missing_pixels'],1)
    def test_landmarks(self):
        a=Image.new('L',(3,2),255);r=g.compare_masks(a,a,min_iou=1,max_landmark_error=0,landmarks=[{'name':'eye','reference_xy':[0,0],'candidate_xy':[1,0]}]);self.assertFalse(r['geometry_gate_pass'])
    def test_reject_resize_and_grayscale(self):
        a=Image.new('L',(3,2),255)
        for b in (Image.new('L',(2,2),255),Image.new('L',(3,2),128)):
            with self.assertRaises(ValueError):g.compare_masks(a,b,min_iou=1,max_landmark_error=0)
    def test_empty_mask(self):
        a=Image.new('L',(2,2));self.assertFalse(g.compare_masks(a,a,min_iou=0,max_landmark_error=0)['geometry_gate_pass'])
if __name__=='__main__':unittest.main()
