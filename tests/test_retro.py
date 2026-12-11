import sys, tempfile, unittest, json, os
from pathlib import Path
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import retro
class RetroTests(unittest.TestCase):
    def setUp(self):
        self.t=tempfile.TemporaryDirectory();self.p=Path(self.t.name)
        self.im=Image.new('RGBA',(4,2));self.im.putdata([(0,0,0,0),(18,52,86,255),(18,52,86,255),(0,0,0,0)]+[(18,52,86,255)]*4)
    def tearDown(self):self.t.cleanup()
    def test_pixel_map(self):
        p=self.p/'map.json';p.write_text(json.dumps({'palette':{'.':None,'X':'#123456'},'rows':['.XX.','XXXX']}));self.assertEqual(retro.pixel_map(p).tobytes(),self.im.tobytes())
    def test_gif_transparency(self):
        p=self.p/'a.gif';retro.gif(self.im,p,4);self.assertEqual(retro.load(p).tobytes(),self.im.tobytes())
    def test_compare(self):
        self.assertEqual(retro.compare(self.im,self.im,self.p/'c.png',4)['changed_pixels'],0)
        with self.assertRaises(ValueError):retro.compare(self.im,Image.new('RGBA',(3,3)),self.p/'bad.png',2)
    def test_sampling(self):self.assertEqual(retro.sample(self.im,4,2,[.5,.5]).tobytes(),self.im.tobytes())
    def test_rectify(self):self.assertEqual(retro.rectify(self.im,[0,0,3,0,3,1,0,1],[4,2]).tobytes(),self.im.tobytes())
    def test_wml(self):
        self.assertTrue(retro.validate(Path(__file__).resolve().parents[1]/'assets/templates/index.wml')['ok'])
        p=self.p/'bad.wml';p.write_text('<wml><card><p><a href="missing.wml">bad</a></p></card></wml>');self.assertFalse(retro.validate(p)['ok'])
    def test_jad_size(self):
        (self.p/'a.jar').write_bytes(b'abc');(self.p/'a.jad').write_text('MIDlet-Jar-URL: a.jar\nMIDlet-Jar-Size: 4\n');p=self.p/'index.wml';p.write_text('<wml><card><p><a href="a.jad">game</a></p></card></wml>');self.assertFalse(retro.validate(p)['ok']);(self.p/'a.jad').write_text('MIDlet-Jar-URL: a.jar\nMIDlet-Jar-Size: 3\n');self.assertTrue(retro.validate(p)['ok'])
    @unittest.skipUnless(os.environ.get('RETRO_TEST_BROWSER')=='1','Optional browser test')
    def test_browser(self):
        p=self.p/'a.html';p.write_text('<html><body style="margin:0">Test</body></html>');o=self.p/'render.png';res=retro.render(p,str(o),[128,128]);self.assertEqual(Image.open(o).size,(128,128));self.assertEqual(res['scrollWidth'],128)
if __name__=='__main__':unittest.main()
