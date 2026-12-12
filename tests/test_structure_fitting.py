import math
import sys
import unittest
from pathlib import Path
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import structure_fitting as f

class StructureTests(unittest.TestCase):
    def test_parallel_lines(self):
        m=f.fit([[(x,.5*x+c) for x in (2,5,9,14)] for c in (1,4,7)],'line',tolerance=1e-6)
        self.assertTrue(m['accepted']);self.assertAlmostEqual(m['widths'][0],3/math.sqrt(1.25));self.assertAlmostEqual(m['widths'][0],m['widths'][1])
    def test_circles(self):
        g=[[(10+r*math.cos(a),8+r*math.sin(a)) for a in (0,.6,1.2,1.9,2.5)] for r in (4,7,10)]
        m=f.fit(g,'circle',tolerance=1e-6)
        self.assertTrue(m['accepted']);self.assertAlmostEqual(m['center'][0],10);self.assertAlmostEqual(m['widths'][1],3)
        im=f.render_bands((21,21),m,[(255,0,0),(0,255,0)])
        self.assertEqual(im.getpixel((10,8))[3],0);self.assertEqual(im.getpixel((15,8)),(255,0,0,255));self.assertEqual(im.getpixel((18,8)),(0,255,0,255))
    def test_reject_bad_fit(self):
        g=[[(0,0),(3,3),(6,0)],[(0,5),(3,5),(6,5)]]
        m=f.fit(g,'line',tolerance=.1);self.assertFalse(m['accepted'])
        with self.assertRaises(ValueError):f.render_bands((8,8),m,[(255,0,0)])
    def test_unordered_boundaries(self):
        with self.assertRaises(ValueError):f.fit([[(x,c) for x in (0,2,4)] for c in (1,5,3)],'line',tolerance=.1)
    def test_circle_degenerate(self):
        with self.assertRaises(ValueError):f.fit([[(x,c) for x in (0,2,4)] for c in (1,5)],'circle',tolerance=.1)
    def test_contour_inner_edge(self):
        im=f.contour((7,7),[(1,1),(6,1),(6,6),(1,6),(1,1)],(255,255,255),(0,0,0),1,boundary_mode='inner-edge')
        self.assertEqual(im.getchannel('A').getbbox(),(1,1,6,6));self.assertEqual(im.getpixel((1,3)),(0,0,0,255));self.assertEqual(im.getpixel((3,3)),(255,255,255,255))
        for y in range(7):
            for x in range(7):
                if im.getpixel((x,y))[3] and any(im.getpixel((x+dx,y+dy))[3]==0 for dx,dy in ((1,0),(-1,0),(0,1),(0,-1))):self.assertEqual(im.getpixel((x,y)),(0,0,0,255))
    def test_patterns(self):
        im=Image.new('RGB',(12,12));im.putdata([(255,255,255) if (x+y)%2 else (0,0,0) for y in range(12) for x in range(12)])
        self.assertEqual(f.exact_pattern(im)['period'],[2,2]);im.putpixel((6,7),(12,34,56));self.assertEqual(f.exact_pattern(im)['kind'],'unknown')
        self.assertEqual(f.exact_pattern(Image.new('RGB',(4,4),'red'))['kind'],'solid')
    def test_stripes_and_transparency(self):
        im=Image.new('RGBA',(12,5));im.putdata([(255,255,255,255) if x%3==0 else (0,0,0,255) for y in range(5) for x in range(12)])
        self.assertEqual(f.exact_pattern(im)['period'],[3,1]);im.putpixel((1,1),(0,0,0,0));self.assertEqual(f.exact_pattern(im)['kind'],'unknown')

if __name__=='__main__':unittest.main()
