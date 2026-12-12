import unittest
import sys
from pathlib import Path
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import reconstruct_component as rc

class ReconstructionTests(unittest.TestCase):
    def test_exact_native(self):
        src=Image.new('RGB',(2,1),'red');src.putpixel((1,0),(0,0,255))
        images,mask=rc.candidates(src,Image.new('L',src.size,255),[2,1],[[255,0,0],[0,0,255]])
        for im in images.values():self.assertEqual(list(im.convert('RGB').getdata()),list(src.getdata()))
        self.assertEqual(list(mask.getdata()),[255,255])
    def test_masked_background(self):
        src=Image.new('RGB',(2,1),'red');src.putpixel((1,0),(0,0,255))
        m=Image.new('L',src.size,0);m.putpixel((0,0),255)
        images,mask=rc.candidates(src,m,[1,1],[[255,0,0],[0,0,255]])
        self.assertEqual(images['area-mean'].getpixel((0,0)),(255,0,0,255))
        self.assertEqual(images['area-vote'].getpixel((0,0)),(255,0,0,255))
        self.assertEqual(images['center'].getpixel((0,0))[3],0)
    def test_non_integer_area(self):
        src=Image.new('RGB',(3,1),'black');src.putpixel((1,0),(255,255,255))
        images,mask=rc.candidates(src,Image.new('L',src.size,255),[2,1],[[0,0,0],[85,85,85],[255,255,255]])
        self.assertEqual(list(images['area-mean'].getdata()),[(85,85,85,255)]*2)
        self.assertEqual(list(images['area-vote'].getdata()),[(0,0,0,255)]*2)
    def test_empty_mask(self):
        src=Image.new('RGB',(3,3),'white')
        images,mask=rc.candidates(src,Image.new('L',src.size),[1,1],[[255,255,255]])
        self.assertIsNone(rc.compare(mask,images['center'])['iou'])
        self.assertEqual(images['area-vote'].getpixel((0,0))[3],0)
    def test_bad_inputs(self):
        src=Image.new('RGB',(2,2),'red');mask=Image.new('L',src.size,255)
        for size,pal in [([3,2],[[1,2,3]]),([1,1],[[256,1,2]]),([1,1],[[1,2,3],[1,2,3]])]:
            with self.assertRaises(ValueError):rc.candidates(src,mask,size,pal)
        with self.assertRaises(ValueError):rc.candidates(src,Image.new('L',src.size,128),[1,1],[[1,2,3]])
    def test_deterministic_tie(self):
        src=Image.new('RGB',(2,1),'black');src.putpixel((1,0),(255,255,255))
        images,_=rc.candidates(src,Image.new('L',src.size,255),[1,1],[[0,0,0],[255,255,255]])
        self.assertEqual(images['area-vote'].getpixel((0,0)),(0,0,0,255))
    def test_mask_metrics(self):
        m=Image.new('L',(3,1));m.putpixel((0,0),255);m.putpixel((1,0),255)
        im=Image.new('RGBA',(3,1));im.putpixel((1,0),(1,2,3,255));im.putpixel((2,0),(1,2,3,255))
        self.assertEqual(rc.compare(m,im),{'iou':1/3,'missing':1,'extra':1,'visible_colors':1})
if __name__=='__main__':unittest.main()
