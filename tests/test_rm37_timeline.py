import sys
import tempfile
import unittest
from pathlib import Path
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import rm37_timeline as t


def record(commands, refs):
    return {'id':0,'commands':commands,'references':[{'command_offset':p,'raster_id':i,'status':'decoded'} for p,i in refs]}


class TimelineTests(unittest.TestCase):
    def test_repeat_and_sentinel(self):
        r=record([(0,1,0,1,3),(12,3,100,24,3),(24,3,50,3,3),(36,1,0,2,0),(48,2,0,3,3)],[(12,0)])
        info,frames=t.schedule(r,repeat_policy='count-as-total')
        self.assertEqual(info['repeat_pairs'],[{'start':0,'end':3,'raw_count':3}])
        self.assertEqual([f['raster_id'] for f in frames],[0,None]*3)
        self.assertEqual(len(t.schedule(r)[1]),2)
    def test_ambiguous_counts(self):
        for n in (0,65535):
            r=record([(0,1,0,1,n),(12,3,100,24,3),(24,1,0,2,0),(36,2,0,3,3)],[(12,0)])
            self.assertEqual(len(t.schedule(r,repeat_policy='count-as-total')[1]),1)
    def test_backdrop_and_position(self):
        r=record([(0,3,100,60,3),(12,4,0,48,3),(24,1,2,4,1),(36,3,50,24,3),(48,2,0,3,3)],[(0,0),(12,0),(36,1)])
        info,frames=t.schedule(r)
        self.assertEqual(info['backdrop_raster_candidate'],0)
        self.assertEqual(frames[1]['xy'],[1,2])
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);Image.new('RGBA',(3,3),'white').save(p/'0000.png');Image.new('RGBA',(2,2),'red').save(p/'0001.png')
            images,clipped=t.compose(frames,info,p)
            self.assertEqual(clipped,1)
            self.assertEqual(images[1].getpixel((1,2)),(255,0,0,255))
            self.assertEqual(images[1].getpixel((1,1)),(255,255,255,255))
    def test_unknown_withheld(self):
        r=record([(0,1,2,6,5),(12,2,0,3,3)],[])
        self.assertEqual(t.inspect(r)['unknown_command_offsets'],[0])
        with self.assertRaises(ValueError):t.schedule(r)
    def test_unbalanced(self):
        r=record([(0,1,0,1,2),(12,2,0,3,3)],[])
        with self.assertRaises(ValueError):t.inspect(r)
    def test_terminal_not_timed(self):
        r=record([(0,3,100,24,3),(12,2,0,12,3)],[(0,0),(12,1)])
        info,frames=t.schedule(r)
        self.assertEqual(info['terminal_reference']['raster_id'],1)
        self.assertEqual([f['raster_id'] for f in frames],[0])

if __name__=='__main__':unittest.main()
