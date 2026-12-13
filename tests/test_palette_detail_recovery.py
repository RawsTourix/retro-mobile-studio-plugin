import json
import random
import sys
import unittest
from pathlib import Path
import numpy as np
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from inverse_rendering import Model,render
from palette_detail_recovery import cells,interval_palette,noise_cost,detail_mask,palette_proposal,recover
from palette_detail_benchmark import ROOT,benchmark


class PaletteDetailTests(unittest.TestCase):
    def test_clipped_uniform_likelihood(self):
        # Full enumeration of jitter values, including channel clipping.
        a=np.array([0,120,255],dtype=np.int16)
        obs=np.clip(a+np.arange(-12,13)[:,None],0,255)
        block=obs.reshape(1,1,5,5,3)
        result,k=interval_palette(block,12)
        np.testing.assert_array_equal(result,[a])
        self.assertEqual(k,1)
        self.assertIsNotNone(noise_cost(block,result,12))
        self.assertIsNone(interval_palette(block,11))

    def test_pooling_never_merges_disjoint_intervals(self):
        x=np.array([[40,60,80],[43,60,80],[200,210,220]],dtype=np.int16)
        b=(x[:,None,:]+np.arange(-4,5)[None,:,None]).reshape(1,3,3,3,3)
        out,k=interval_palette(b,4)
        np.testing.assert_array_equal(out,x)
        self.assertEqual(k,3)

    def test_pooling_combines_compatible_samples(self):
        b=np.array([[[[[40,40,40],[44,44,44],[45,45,45]]],
                     [[[42,42,42],[46,46,46],[48,48,48]]]]],dtype=np.int16)
        out,k=interval_palette(b,5)
        self.assertEqual(k,1)
        self.assertIsNotNone(noise_cost(b,out,5))

    def test_detail_protection(self):
        a=np.full((9,9,3),100,dtype=np.uint8)
        a[4,4]=108
        im=Image.fromarray(a)
        self.assertTrue(detail_mask(im,im)[4,4])
        out,_,_=palette_proposal(im,im,radius=12)
        self.assertEqual(out.getpixel((4,4)),(108,108,108))

    def test_ramp_protection(self):
        a=np.tile(np.arange(80,89,dtype=np.uint8)[None,:,None],(9,1,3))
        im=Image.fromarray(a)
        mask=detail_mask(im,im)
        self.assertTrue(mask[:,1:-1].all())

    def test_clean_dither(self):
        a=np.indices((12,12)).sum(0)%2
        im=Image.fromarray(np.repeat((a*4+100).astype(np.uint8)[:,:,None],3,axis=2))
        obs=render(im,Model((48,60)))
        out,_,rep=recover(obs,im.size)
        self.assertEqual(out.tobytes(),im.tobytes())
        self.assertEqual(rep["mode"],"forward-comparison")

    def test_noise_recovery(self):
        im=Image.new("RGB",(16,16),(100,140,180))
        im.paste((0,255,20),(0,0,8,8))
        im.putpixel((10,10),(235,35,90))
        obs=render(im,Model((64,80)))
        rng=random.Random(413)
        obs.frombytes(bytes(max(0,min(255,v+rng.randint(-17,17))) for v in obs.tobytes()))
        out,_,rep=recover(obs,im.size)
        self.assertEqual(rep["mode"],"bounded-noise-hypothesis")
        self.assertLess(np.abs(np.asarray(im,dtype=float)-np.asarray(out,dtype=float)).mean(),1)
        self.assertLess(max(abs(a-b) for a,b in zip(im.getpixel((10,10)),out.getpixel((10,10)))),4)

    def test_fractional_grid_abstains_from_noise_model(self):
        im=Image.new("RGB",(8,9),(80,150,220))
        obs=render(im,Model((31,44),"bilinear"))
        self.assertIsNone(cells(obs,im.size))
        _,_,rep=recover(obs,im.size)
        self.assertEqual(rep["mode"],"forward-comparison")

    @unittest.skipUnless((ROOT/"index.json").is_file(),"Research corpus unavailable")
    def test_historical_benchmark(self):
        rep=benchmark()
        self.assertEqual(len(rep["cases"]),60)
        self.assertEqual(rep["summary"]["clean"]["e14"]["exact"],1)
        print("E14 BENCHMARK "+json.dumps(rep["summary"],sort_keys=True),flush=True)


if __name__=="__main__":
    unittest.main()
