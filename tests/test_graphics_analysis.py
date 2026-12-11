import io
import json
import hashlib
import tempfile
import unittest
import zipfile
from pathlib import Path
from PIL import Image
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import graphics_analysis as ga

class AnalysisTests(unittest.TestCase):
    def test_hidden_rgb(self):
        im=Image.new('RGBA',(2,1),(19,23,51,0));im.putpixel((1,0),(255,0,0,255))
        m=ga.measure(im)
        self.assertEqual(m['colors'],1);self.assertEqual(m['visible_bounds'],[1,0,2,1]);self.assertTrue(m['rgb444_only']);self.assertIsNone(m['different_neighbor_fraction'])
    def test_checker(self):
        im=Image.new('RGB',(2,2),'white');im.putpixel((0,0),(0,0,0));im.putpixel((1,1),(0,0,0))
        m=ga.measure(im);self.assertEqual(m['different_neighbor_fraction'],1);self.assertEqual(m['alternating_2x2_fraction'],1)
    def test_partial_alpha(self):
        im=Image.new('RGBA',(2,2),(12,24,36,128));m=ga.measure(im)
        self.assertEqual(m['partial_alpha'],4);self.assertFalse(m['rgb444_only']);self.assertIsNone(m['alternating_2x2_fraction'])
    def test_empty(self):
        m=ga.measure(Image.new('RGBA',(3,3),(17,17,17,0)));self.assertEqual(m['colors'],0);self.assertIsNone(m['visible_bounds']);self.assertFalse(m['rgb444_only'])
    def test_grouping(self):
        a=dict(ga.measure(Image.new('RGB',(2,2),'red')),group='a');b=dict(ga.measure(Image.new('RGB',(3,3),'blue')),group='b')
        s=ga.summarize([a,a,b]);self.assertEqual(s['a']['count'],2);self.assertEqual(s['b']['width']['median'],3)
    def test_web_hash(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'web.zip';buf=io.BytesIO();Image.new('RGB',(2,2),'red').save(buf,format='PNG');raw=buf.getvalue()
            a={'collection':'silk','id':'silk:test','file':'sample.png','sha256':hashlib.sha256(raw).hexdigest(),'metrics_first_frame':{'native_size':[2,2]}}
            def make():
                with zipfile.ZipFile(p,'w') as z:z.writestr('index.json',json.dumps({'assets':[a]}));z.writestr('sample.png',raw)
            make();self.assertEqual(len(list(ga.web_samples(p))),1);a['sha256']='0'*64;make()
            with self.assertRaises(ValueError):list(ga.web_samples(p))
    def test_nokia_inventory(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td);(p/'rasters').mkdir();Image.new('RGBA',(2,2),'red').save(p/'rasters/0000.png')
            ref={'raster_id':0,'format':'0983','size':[2,2],'pixel_sha256':'test','mask_present':False,'status':'decoded'}
            r={'unsupported_references':0,'mask_hypothesis_applied':True,'distinct_raster_mask_pairs':1,'scheme':'COMM','records':[{'id':1,'references':[ref]}]}
            (p/'report.json').write_text(json.dumps(r));self.assertEqual(list(ga.nokia_samples(p))[0]['group'],'rm37:indexed:small_le24')
            (p/'rasters/0000.png').unlink()
            with self.assertRaises(ValueError):list(ga.nokia_samples(p))
if __name__=='__main__':unittest.main()
