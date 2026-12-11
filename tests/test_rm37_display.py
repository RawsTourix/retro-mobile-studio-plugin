import struct
import tempfile
import unittest
import sys
from pathlib import Path
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import rm37_display as d


def checksum(section):
    struct.pack_into('>I',section,4,len(section))
    struct.pack_into('>I',section,0,sum(x[0] for x in struct.iter_unpack('>I',section[4:]))&0xffffffff)
    return bytes(section)


def fixture():
    # Invented colors only; reproduce the observed section framing.
    pale=bytearray(5012);pale[8:12]=b'PALE'
    schm=bytearray(1500);schm[8:12]=b'SCHM'
    p=q=20
    for i,(name,n) in enumerate(zip(d.NAMES,(624,624,616,624,620,620,628,620))):
        m=792 if i==0 else 96
        struct.pack_into('>II4sI',pale,p,1,n,name.encode(),0)
        struct.pack_into('>II4sI',schm,q,1,m,name.encode(),0)
        colors=[0xabc]*256;colors[226]=i
        struct.pack_into('>256H',pale,d.PALE_OFFSETS[i],*colors)
        rgb=colors if i==0 else colors[225:249]
        schm[q+24:q+m]=bytes(v for c in rgb for v in d.rgb444(c))
        p+=n;q+=m
    struct.pack_into('>II4sI',pale,p,0,16,b'\0'*4,0)
    struct.pack_into('>II4sI',schm,q,0,16,b'\0'*4,0)
    return checksum(pale),checksum(schm)

class DisplayTests(unittest.TestCase):
    def test_schemes(self):
        p,s=fixture();t=d.themes(p,s)
        self.assertEqual(tuple(t),d.NAMES)
        self.assertEqual(t['PINK'][226],7)
    def test_crosscheck(self):
        p,s=fixture();s=bytearray(s);s[44]^=0x11
        with self.assertRaises(ValueError):d.themes(p,checksum(s))
    def test_checksum(self):
        p,s=fixture();p=bytearray(p);p[132]^=1
        with self.assertRaises(ValueError):d.themes(p,s)
    def test_mask_preserves_white_inside(self):
        p=[0xfff,0xf00]+[0]*254
        im,stats=d.render(3,1,0x83,b'\0\1\0',b'\xc0',p,apply_mask=True)
        self.assertEqual(list(im.getdata()),[(255,255,255,255),(255,0,0,255),(255,255,255,0)])
        self.assertEqual(stats,{'outside_zero':1,'inside_zero':1})
        self.assertEqual(d.render(3,1,0x83,b'\0\1\0',b'\xc0',p)[0].getpixel((2,0))[3],255)
    def test_mono_and_invalid_mask(self):
        im,_=d.render(3,1,5,b'\x80',b'\xc0',[],apply_mask=True)
        self.assertEqual(list(im.getdata()),[(0,0,0,255),(255,255,255,255),(255,255,255,0)])
        for mask in (b'\x40',b'\x81'):
            with self.assertRaises(ValueError):d.render(3,1,5,b'\x80',mask,[])
    def test_classify(self):
        end=(24,2,0,3,3);frame=(12,3,100,24,3)
        self.assertEqual(d.classify([end]),'single_terminal')
        self.assertEqual(d.classify([frame,end]),'linear')
        self.assertEqual(d.classify([(0,1,0,1,2),frame,(24,1,0,2,0),end]),'repeat_like')
        self.assertEqual(d.classify([(0,4,0,12,3),end]),'complex')
        with self.assertRaises(ValueError):d.classify([(0,1,0,1,2),end])
    def test_gif_roundtrip(self):
        p=[0xfff,0xf00]+[0]*254
        frames=[(2,1,0x83,b'\0\1',None),(2,1,0x83,b'\1\0',None)]
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/'preview.gif';d.write_indexed_gif(frames,[100,1800],p,path)
            with Image.open(path) as im:self.assertEqual(im.n_frames,2)
            with self.assertRaises(ValueError):d.write_indexed_gif(frames,[101,1800],p,path)
            with self.assertRaises(FileExistsError):d.write_indexed_gif(frames,[100,1800],p,path)

if __name__=='__main__':unittest.main()
