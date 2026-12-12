import unittest
import sys
from pathlib import Path
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parent if (Path(__file__).resolve().parent/'reconstruction_benchmark.py').exists() else Path(__file__).resolve().parents[1]/'scripts'))
import reconstruction_benchmark as b

class BenchmarkTests(unittest.TestCase):
    def test_clean(self):
        for _,im in b.synthetic():
            obs=b.distort(im,'clean5')
            for method in b.METHODS:self.assertEqual(b.recover(obs,im.size,method).tobytes(),im.tobytes())
    def test_noise_seed(self):
        im=Image.new('RGB',(4,4),'gray');self.assertEqual(b.distort(im,'noise5',1).tobytes(),b.distort(im,'noise5',1).tobytes());self.assertNotEqual(b.distort(im,'noise5',1).tobytes(),b.distort(im,'noise5',2).tobytes())
    def test_profiles(self):
        im=Image.new('RGB',(8,6),'red')
        for p in b.PROFILES:
            for m in b.METHODS:self.assertEqual(b.recover(b.distort(im,p),im.size,m).size,im.size)
    def test_oracle(self):
        im=Image.new('RGB',(2,1),(245,5,5));self.assertEqual(list(b.apply_palette(im,[(255,0,0),(0,0,0)]).getdata()),[(255,0,0)]*2)
    def test_palette_exact(self):
        colors=[(x,0,0) for x in range(256)];im=Image.new('RGB',(16,16));im.putdata(colors)
        self.assertEqual(b.apply_palette(im,colors).tobytes(),im.tobytes())
    def test_metrics(self):
        im=Image.new('RGB',(3,1),'white');im.putpixel((1,0),(0,0,0));m=b.metrics(im,Image.new('RGB',(3,1),'white'))
        self.assertEqual((m['exact'],m['rare_pixels'],m['rare_exact'],m['edge_fn']), (2,1,0,2))
    def test_flatten(self):
        im=Image.new('RGBA',(2,1),(0,0,0,0));im.putpixel((1,0),(0,0,0,255));self.assertEqual(list(b.flatten(im).getdata()),[(255,255,255),(0,0,0)])
    def test_alignment(self):
        with self.assertRaises(ValueError):b.metrics(Image.new('RGB',(2,1)),Image.new('RGB',(1,2)))
    def test_aggregate(self):
        im=Image.new('RGB',(2,2),'white');rows=[dict(profile='clean5',method='center',palette='none',**b.metrics(im,im))];r=b.aggregate(rows)[0];self.assertEqual(r['exact_fraction'],1);self.assertIsNone(r['edge_f1'])
if __name__=='__main__':unittest.main()
