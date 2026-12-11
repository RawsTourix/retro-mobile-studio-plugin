import struct
import sys
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import rm37_anim_color as ac

def record(mask=False):
    # 3x2 synthetic image with indices 0 and 2. Codes 0 and 1.
    table=struct.pack(">HBBHBB",0,1,0,1,1,2)
    stream=b"\x54\0\0\0"  # 010101, then padding
    end=24+len(table)+len(stream)
    return struct.pack(">HHIIHHHH",2,0,12,end if mask else 3,3,2,6,0x0983)+b"\x02\0\0\0"+table+stream+(b"\xe0\xa0\0\0" if mask else b"")

class RM37ColorTests(unittest.TestCase):
    def test_prefix_indices(self):
        meta,indices,mask=ac.decode0983(record())
        self.assertEqual(indices,bytes([0,2,0,2,0,2]))
        self.assertEqual(meta["size"],[3,2])
        self.assertEqual(meta["zero_tail_bits"],26)
        self.assertIsNone(mask)
    def test_mask_not_applied(self):
        meta,indices,mask=ac.decode0983(record(True))
        self.assertEqual(mask,b"\xe0\xa0")
        pal=[0xfff,0,0xf00]+[0]*253
        im=ac.render(meta,indices,pal,mask)
        self.assertEqual(im.size,(3,2))
        self.assertEqual(im.getpixel((1,0)),(255,0,0))
        self.assertEqual(im.getpixel((0,0)),(255,255,255))
    def test_bad_mask_padding(self):
        data=bytearray(record(True));data[-4]|=1
        with self.assertRaises(ValueError):ac.decode0983(data)
    def test_prefix_collision(self):
        data=bytearray(record());data[28:32]=struct.pack(">HBB",0,2,2)
        with self.assertRaisesRegex(ValueError,"Prefix collision"):ac.decode0983(data)
    def test_incomplete_tree(self):
        data=bytearray(record());data[28:32]=struct.pack(">HBB",2,2,2)
        with self.assertRaisesRegex(ValueError,"Incomplete"):ac.decode0983(data)
    def test_invalid_tail(self):
        data=bytearray(record());data[-1]=1
        with self.assertRaises(ValueError):ac.decode0983(data)
    def test_count(self):
        data=bytearray(record());data[17]=7
        with self.assertRaises(ValueError):ac.decode0983(data)
    def test_palette(self):
        section=bytearray(5012);section[8:12]=b"PALE"
        shared=[(r<<8)|(g<<4)|b for r in range(15,-1,-3) for g in range(15,-1,-3) for b in range(15,-1,-3)]+[0]*10
        for i,p in enumerate(ac.PALETTE_OFFSETS):
            struct.pack_into(">256H",section,p,*(shared+[i]*30))
        palettes=ac.palettes(section)
        self.assertEqual(len(palettes),8)
        self.assertEqual(palettes[0][225],palettes[7][225])
        self.assertNotEqual(palettes[0][226],palettes[7][226])
        self.assertEqual(ac.rgb444(0x3c9),(51,204,153))
        section[132]=0x80
        with self.assertRaises(ValueError):ac.palettes(section)

if __name__=="__main__":unittest.main()
