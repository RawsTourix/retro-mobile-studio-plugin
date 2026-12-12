import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent if (Path(__file__).resolve().parent/'adaptive_reconstruction.py').exists() else Path(__file__).resolve().parents[1]/'scripts'))
import unittest
import random
from PIL import Image
import adaptive_reconstruction as a

class AdaptiveTests(unittest.TestCase):
    def fixture(self):
        r=random.Random(87);im=Image.new('RGB',(12,11));im.putdata([r.choice([(0,0,0),(255,255,255),(120,80,30)]) for _ in range(132)]);return im
    def test_clean_known(self):
        im=self.fixture();raw,p,r=a.reconstruct(im.resize((60,55),Image.Resampling.NEAREST),im.size)
        self.assertEqual(raw.tobytes(),im.tobytes());self.assertEqual(p.tobytes(),im.tobytes());self.assertEqual(r['palette_radius'],0)
    def test_blind_grid(self):
        im=self.fixture();raw,p,r=a.reconstruct(im.resize((60,55),Image.Resampling.NEAREST));self.assertEqual(raw.size,im.size);self.assertEqual(p.tobytes(),im.tobytes())
    def test_partial_cells(self):
        im=self.fixture();obs=im.resize((60,55),Image.Resampling.NEAREST).crop((2,1,59,54));raw,p,r=a.reconstruct(obs)
        self.assertEqual(raw.tobytes(),im.crop((1,1,11,10)).tobytes())
    def test_flat_abstain(self):
        self.assertIsNone(a.reconstruct(Image.new('RGB',(50,50),'white'))[0])
    def test_undersampled(self):
        self.assertEqual(a.reconstruct(Image.new('RGB',(5,5)),(6,6))[2]['status'],'abstain')
    def test_alpha(self):
        with self.assertRaises(ValueError):a.reconstruct(Image.new('RGBA',(9,9)))
    def test_palette_preserves_isolated(self):
        im=Image.new('RGB',(3,1));im.putdata([(5,5,5),(6,6,6),(255,0,0)]);p,c=a.palette_candidate(im,4);self.assertEqual(len(c),2);self.assertEqual(p.getpixel((2,0)),(255,0,0))
    def test_zero_radius(self):
        im=self.fixture();self.assertEqual(a.palette_candidate(im,0)[0].tobytes(),im.tobytes())
    def test_determinism(self):
        im=self.fixture();self.assertEqual(a.reconstruct(im,(12,11))[2],a.reconstruct(im,(12,11))[2])
if __name__=='__main__':unittest.main()
