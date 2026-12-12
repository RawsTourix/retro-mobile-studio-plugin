import copy
import unittest
from pathlib import Path
import sys
from unittest.mock import patch
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import structured_reconstruction as s


def square(x0,y0,x1,y1):
    return [[x0,y0,0],[x1,y0,0],[x1,y1,0],[x0,y1,0]]


def text_spec():
    return {'size':[7,5],'text':'O','baseline':5,'ink':[0,0,0],
            'outlines':[{'char':'O','box':[1,0,6,5],'source_size':[5,5],
                         'contours':[square(0,0,5,5),square(1,1,4,4)]}]}


def rainbow_spec():
    return {'size':[8,8],'source_size':[8,8],'center':[8,8],
            'outer_axes':[8,8],'inner_axes':[4,4],
            'bands':[{'end':.5,'rgb':[255,0,0]},{'end':1,'rgb':[0,255,0]}],
            'cloud':{'start':[0,6],'segments':[[[0,6],[2,6],[2,6]],[[2,6],[2,8],[2,8]],[[2,8],[0,8],[0,8]],[[0,8],[0,6],[0,6]]],
                     'fill':[255,255,255],'stroke':[0,0,0],'stroke_width_px':.5}}


class StructuredTests(unittest.TestCase):
    def test_nested_bands(self):
        im=s.rainbow(rainbow_spec())
        self.assertEqual(im.getpixel((7,0)),(255,0,0,255))
        self.assertEqual(im.getpixel((7,2)),(0,255,0,255))
        self.assertEqual(im.getpixel((7,5))[3],0)
        self.assertEqual(im.getpixel((0,7)),(0,0,0,255))
        self.assertEqual(set(im.getchannel('A').getdata()),{0,255})
    def test_invalid_order(self):
        spec=rainbow_spec();spec['bands'][0]['end']=1
        with self.assertRaises(ValueError):s.rainbow(spec)
        spec=rainbow_spec();spec['inner_axes']=[9,4]
        with self.assertRaises(ValueError):s.rainbow(spec)
    def test_open_curve(self):
        with self.assertRaises(ValueError):s.curve_points([0,0],[[[1,0],[1,1],[0,1]]])
    def test_counter_preserved(self):
        im=s.outline_lettering(text_spec())
        self.assertEqual(im.getchannel('A').getbbox(),(1,0,6,5))
        self.assertEqual(im.getpixel((3,2))[3],0)
        self.assertEqual(sum(a>0 for a in im.getchannel('A').getdata()),16)
    def test_invalid_baseline_and_transcription(self):
        spec=text_spec();spec['baseline']=4
        with self.assertRaises(ValueError):s.outline_lettering(spec)
        spec=text_spec();spec['outlines'][0]['char']='X'
        with self.assertRaises(ValueError):s.outline_lettering(spec)
    def test_font_boxes(self):
        spec={'size':[7,5],'text':'AB','baseline':4,'glyph_boxes':[[0,1,3,4],[4,0,7,4]],'ink':[20,40,60]}
        with patch.object(s,'glyph_mask',side_effect=lambda f,c,size,threshold:Image.new('L',size,255)) as glyph:
            im=s.lettering(spec,'explicit-font.ttf')
            self.assertEqual(glyph.call_count,2)
        self.assertEqual(im.getpixel((3,2))[3],0)
        self.assertEqual(im.getpixel((6,3)),(20,40,60,255))
        self.assertEqual(im.getpixel((6,4))[3],0)
    def test_deterministic_and_no_spec_mutation(self):
        spec=text_spec();original=copy.deepcopy(spec)
        self.assertEqual(s.outline_lettering(spec).tobytes(),s.outline_lettering(spec).tobytes())
        self.assertEqual(spec,original)

if __name__=='__main__':unittest.main()
