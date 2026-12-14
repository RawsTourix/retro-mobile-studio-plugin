import json
import sys
import unittest
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from inverse_rendering import Model, render, compare, raster_id
from unified_reconstruction import reconstruct, disagreement, local_fusion, grid_hypotheses
from unified_reconstruction_benchmark import benchmark, ROOT


def fixture():
    im=Image.new("RGB",(16,16),(200,210,220))
    d=ImageDraw.Draw(im)
    for x in range(16):
        for y in range(16):
            if (x*7+y*3)%11<4:
                d.point((x,y),fill=(30,60,100))
    d.point((3,3),fill=(255,10,20))
    return im


class UnifiedTests(unittest.TestCase):
    def test_exact_clean(self):
        im=fixture()
        obs=render(im,Model((64,80)))
        best,bank,spread,cross,rep=reconstruct(obs,im.size)
        self.assertEqual(best.tobytes(),im.tobytes())
        self.assertIn(raster_id(best),bank)
        self.assertEqual(rep["chosen_forward_loss"],0)
        self.assertEqual(rep["uncertain_pixels"],0)

    def test_disagreement_is_exact_range_not_probability(self):
        a=Image.new("RGB",(2,2),(10,20,30))
        b=a.copy()
        b.putpixel((1,0),(15,50,29))
        np.testing.assert_array_equal(np.asarray(disagreement([a,b])),[[0,30],[0,0]])
        with self.assertRaises(ValueError):
            disagreement([a,Image.new("RGB",(3,2))])

    def test_local_fusion_can_recover_complementary_blocks(self):
        im=fixture()
        model=Model((64,80))
        obs=render(im,model)
        anchor=im.copy()
        anchor.paste((0,0,0),(0,0,8,8))
        alternative=im.copy()
        alternative.paste((0,0,0),(8,8,16,16))
        out,edits,status=local_fusion(obs,anchor,model,[alternative])
        self.assertEqual(out.tobytes(),im.tobytes())
        self.assertEqual(len(edits),1)
        self.assertTrue(all(e["after"]<e["before"] for e in edits))

    def test_lock_and_immutable_inputs(self):
        im=fixture()
        model=Model((64,80))
        obs=render(im,model)
        anchor=im.copy()
        anchor.paste((0,0,0),(0,0,8,8))
        before=anchor.tobytes()
        locked=np.zeros((16,16),dtype=bool)
        locked[1,1]=True
        out,edits,_=local_fusion(obs,anchor,model,[im],locked=locked)
        self.assertEqual(out.tobytes(),before)
        self.assertEqual(anchor.tobytes(),before)
        self.assertFalse(edits)

    def test_external_candidate_and_wrong_extent(self):
        im=fixture()
        obs=render(im,Model((64,80)))
        _,_,_,_,rep=reconstruct(obs,im.size,external=[im],fuse=False)
        self.assertTrue(any("structural-" in a for r in rep["general_trials"] for a in r["aliases"]))
        with self.assertRaises(ValueError):
            reconstruct(obs,im.size,external=[Image.new("RGB",(3,3))])

    def test_grid_hypothesis_and_flat_abstention(self):
        im=fixture()
        obs=render(im,Model((64,80)))
        geometry,_,_=grid_hypotheses(obs)
        self.assertTrue(any(g["size"]==[16,16] and g["box"]==[0,0,64,80] for g in geometry))
        geometry,_,_=grid_hypotheses(Image.new("RGB",(64,80),"white"))
        self.assertEqual(geometry,[])

    def test_dark_line_not_a_geometry_source(self):
        im=Image.new("RGB",(16,16),(200,200,200))
        obs=render(im,Model((64,80),lcd_pitch=(4,5),lcd_phase=(1,2),lcd_gain=.6))
        geometry,_,diagnostic=grid_hypotheses(obs)
        self.assertIsNotNone(diagnostic["dark_line_lattice"])
        self.assertTrue(all("dark-line" not in g["sources"] for g in geometry))

    def test_budget(self):
        with self.assertRaises(ValueError):
            reconstruct(Image.new("RGB",(16,16)),(16,16))

    @unittest.skipUnless((ROOT/"index.json").is_file(),"Research corpus unavailable")
    def test_benchmark(self):
        rep=benchmark()
        self.assertEqual(len(rep["cases"]),60)
        self.assertEqual(rep["summary"]["clean"]["e15"]["exact"],1)
        print("E15 BENCHMARK "+json.dumps(rep["summary"],sort_keys=True),flush=True)


if __name__=="__main__":
    unittest.main()
