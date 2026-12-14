import json
import random
import sys
import unittest
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from inverse_rendering import Model,render
from palette_detail_recovery import cells
from spatial_adaptive_reconstruction import (partition,phase_signature,structural_report,
    structural_candidates,residual_map,spatial_reconstruct)
from spatial_adaptive_benchmark import ROOT,benchmark


def fixture():
    im=Image.new("RGB",(24,24),(190,220,230))
    d=ImageDraw.Draw(im)
    d.rectangle((3,3,20,20),outline=(70,100,130))
    d.point((6,6),fill=(250,70,50))
    return im


class SpatialAdaptiveTests(unittest.TestCase):
    def test_clean_no_split(self):
        im=fixture()
        obs=render(im,Model((96,120)))
        leaves,decisions=partition(cells(obs,im.size))
        self.assertEqual(leaves,[[0,0,24,24]])
        self.assertFalse(decisions)
        best,_,_,bias,rep=spatial_reconstruct(obs,im.size)
        self.assertEqual(best.tobytes(),im.tobytes())
        self.assertEqual(np.max(np.asarray(bias)),0)
        self.assertFalse(rep["split"])

    def test_phase_split_partitions_exactly(self):
        im=fixture()
        clean=render(im,Model((96,120)))
        lcd=render(im,Model((96,120),lcd_pitch=(4,5),lcd_phase=(2,3),lcd_gain=.6))
        clean.paste(lcd.crop((48,0,96,120)),(48,0))
        leaves,decisions=partition(cells(clean,im.size))
        self.assertTrue(decisions)
        self.assertEqual(leaves,[[0,0,12,24],[12,0,24,24]])
        mask=np.zeros((24,24),dtype=int)
        for x,y,X,Y in leaves:
            mask[y:Y,x:X]+=1
        self.assertTrue((mask==1).all())

    def test_homogeneous_lcd_not_split(self):
        im=Image.new("RGB",(24,24),(190,220,230))
        obs=render(im,Model((96,120),lcd_pitch=(4,5),lcd_phase=(2,3),lcd_gain=.6))
        self.assertEqual(partition(cells(obs,im.size))[0],[[0,0,24,24]])

    def test_connected_regions_preserve_hole(self):
        im=Image.new("RGB",(12,12),(210,210,210))
        ImageDraw.Draw(im).rectangle((2,2,9,9),outline=(30,40,50))
        report=structural_report(im)
        self.assertTrue(report["contour_roundtrip"])
        self.assertEqual(len(report["regions"]),3)
        self.assertEqual(sum(r["area"] for r in report["regions"]),144)

    def test_exact_dither_structure(self):
        y,x=np.indices((12,12))
        im=Image.fromarray(np.repeat((80+(x+y)%2*40).astype(np.uint8)[:,:,None],3,axis=2))
        rep=structural_report(im)
        self.assertEqual(rep["pattern"]["kind"],"periodic")
        self.assertEqual(rep["pattern"]["period"],[2,2])
        proposals,h=structural_candidates(im)
        self.assertIn("periodic",h["eligible"])
        self.assertFalse(proposals)

    def test_bias_is_separate_from_disagreement(self):
        im=Image.new("RGB",(8,8),(120,120,120))
        obs=Image.new("RGB",(32,40),(130,125,120))
        bias=residual_map(obs,im,Model(obs.size))
        self.assertTrue((bias==10).all())

    def test_fractional_fallback(self):
        im=fixture()
        obs=render(im,Model((87,103),"bilinear"))
        best,_,_,_,rep=spatial_reconstruct(obs,im.size)
        self.assertEqual(best.size,im.size)
        self.assertFalse(rep["split"])
        self.assertFalse(rep["bias_available"])

    def test_mixed_reconstruction_is_local(self):
        im=fixture()
        clean=render(im,Model((96,120)))
        rng=random.Random(421)
        clean.frombytes(bytes(max(0,min(255,v+rng.randint(-15,15))) for v in clean.tobytes()))
        lcd=render(im,Model((96,120),lcd_pitch=(4,5),lcd_phase=(2,3),lcd_gain=.6))
        clean.paste(lcd.crop((48,0,96,120)),(48,0))
        best,bank,spread,bias,rep=spatial_reconstruct(clean,im.size)
        self.assertTrue(rep["split"])
        self.assertIn("global",bank)
        self.assertEqual(best.size,spread.size)
        self.assertTrue(any(r["mode"]=="bounded-noise-hypothesis" for r in rep["regions"]))
        self.assertEqual(sum((r["box"][2]-r["box"][0])*(r["box"][3]-r["box"][1]) for r in rep["regions"]),576)

    @unittest.skipUnless((ROOT/"index.json").is_file(),"Research corpus unavailable")
    def test_benchmark(self):
        rep=benchmark()
        self.assertEqual(len(rep["cases"]),48)
        self.assertEqual(rep["summary"]["clean"]["e16"]["exact"],1)
        print("E16 BENCHMARK "+json.dumps(rep["summary"],sort_keys=True),flush=True)


if __name__=="__main__":
    unittest.main()
