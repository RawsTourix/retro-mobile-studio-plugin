import struct
import sys
import tempfile
import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import rm37_font as rf

def checksum(data):
    struct.pack_into(">I",data,0,sum(v[0] for v in struct.iter_unpack(">I",data[4:]))&0xffffffff)
    return bytes(data)

def fixture():
    # Two 2x8 glyphs; synthetic bitmap bytes, not Nokia artwork.
    data=bytearray(104)
    struct.pack_into(">I",data,4,len(data))
    data[8:20]=b"FONTD4_FONT\0"
    struct.pack_into(">I",data,36,1)
    struct.pack_into(">IIIIHH",data,40,48,40,32,2,0,0xe000)
    struct.pack_into(">HBBI",data,72,65,1,0,(8<<5)|7)
    struct.pack_into(">IHHI",data,88,12,1,2,16)
    data[100:104]=bytes([0x81,0x42,0x24,0x18])
    return checksum(data)

class RM37FontTests(unittest.TestCase):
    def test_native_glyph(self):
        data=fixture();fonts,mats=rf.parse_font(data)
        self.assertEqual(mats,[(100,2,16)])
        self.assertEqual(sorted(fonts[0]),[65,66])
        self.assertEqual(fonts[0][66],(100,2,8,8,7))
        a=rf.glyph(data,fonts[0][65])
        self.assertEqual(a.size,(2,8))
        self.assertEqual([bool(a.getpixel((0,y))) for y in range(8)],[False,True,True,True,True,True,True,False])
        self.assertEqual([bool(a.getpixel((1,y))) for y in range(8)],[True,False,True,True,True,True,False,True])
    def test_specimen(self):
        data=fixture();fonts,_=rf.parse_font(data)
        im=rf.specimen(data,fonts[0],"AB")
        self.assertEqual(im.size,(4,8))
        self.assertEqual(im.crop((2,0,4,8)).tobytes(),rf.glyph(data,fonts[0][66]).tobytes())
        with self.assertRaises(KeyError):rf.specimen(data,fonts[0],"C")
    def test_checksum(self):
        data=bytearray(fixture());data[-1]^=1
        with self.assertRaises(ValueError):rf.parse_font(data)
    def test_out_of_bounds(self):
        data=bytearray(fixture());struct.pack_into(">I",data,76,(8<<10)|(8<<5)|7)
        with self.assertRaises(ValueError):rf.parse_font(checksum(data))
    def test_bad_matrix_index(self):
        data=bytearray(fixture());data[75]=1
        with self.assertRaises(ValueError):rf.parse_font(checksum(data))
    def test_atlas(self):
        data=fixture();fonts,_=rf.parse_font(data)
        with tempfile.TemporaryDirectory() as td:
            out=Path(td)/"atlas"
            r=rf.build_atlas(data,fonts,out)
            self.assertEqual(r[0]["mapped_codepoints"],2)
            self.assertTrue((out/"font-atlas.png").is_file())
            with self.assertRaises(FileExistsError):rf.build_atlas(data,fonts,out)

if __name__=="__main__":unittest.main()
