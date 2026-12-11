import struct
import sys
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import rm37_ppm as rp

def section(tag,version,body):
    tail=struct.pack(">I4s8s",20+len(body),tag,version)+body
    checksum=sum(v[0] for v in struct.iter_unpack(">I",tail))&0xffffffff
    return struct.pack(">I",checksum)+tail

def fixture():
    record=struct.pack(">HHIIHHHH",2,0,12,24,3,2,2,5)+b"\xa0\x40\0\0"+b"\xe0\x40\0\0"
    anim_body=b"\0"*8+b"COMM"+b"\0"*4+struct.pack(">III",1,0x80000000,0)+record
    # All bitmap content is synthetic. Reproduce measured framing, not original artwork.
    anim=section(b"ANIM",b"\0"*8,anim_body)
    font=section(b"FONT",b"D4_FONT\0",b"\0"*16+struct.pack(">I",1))
    prefix=b"PPM\0V 4.40\n28-10-05\nRM-37\n"
    payload=prefix.ljust(44,b"\0")+anim+font+struct.pack(">II4s8s",0,36,b"\0"*4,b"DUMFILE\0")+b"\0"*16
    header=b"DCT4 ALGORITHM"
    transport=b"\xa2"+struct.pack(">I",len(header))+header
    for offset in range(0,len(payload),64):
        chunk=payload[offset:offset+64]
        transport+=b"\x14"+struct.pack(">I",0x1800000+offset)+b"\0"+len(chunk).to_bytes(3,"big")+b"\0"+chunk
    return transport

class RM37Tests(unittest.TestCase):
    def test_synthetic_parse(self):
        data=fixture()
        report,candidates=rp.analyze(data)
        self.assertEqual([s["name"] for s in report["sections"]],["ANIM","FONT"])
        self.assertEqual(report["anim_record_count"],1)
        self.assertEqual(report["font_count_field_candidate"],1)
        self.assertEqual(candidates[0][0]["size"],[3,2])
        self.assertEqual(candidates[0][1],b"\xa0\x40")
    def test_checksum_corruption(self):
        payload,_,_=rp.unpack_transport(fixture())
        damaged=bytearray(payload);damaged[64]^=1
        with self.assertRaises(ValueError):rp.parse_sections(bytes(damaged))
    def test_truncated_transport(self):
        with self.assertRaises(ValueError):rp.unpack_transport(fixture()[:-1])
    def test_discontinuous_transport(self):
        data=bytearray(fixture())
        pos=5+rp.u32(data,1)
        data[pos+4]^=1
        with self.assertRaises(ValueError):rp.unpack_transport(bytes(data))
    def test_render_exact_bit_order(self):
        im=rp.render_plane(b"\xa0\x40",3,2)
        self.assertEqual(im.size,(3,2))
        self.assertEqual([bool(im.getpixel((x,y))) for y in range(2) for x in range(3)],[False,True,False,True,False,True])
    def test_invalid_plane(self):
        with self.assertRaises(ValueError):rp.render_plane(b"\xa0",3,2)
    def test_reject_nonzero_high_flag(self):
        record=struct.pack(">HHIIHHHH",2,0,12,24,3,2,2,0x0205)+b"\xa0\x40\0\0"+b"\xe0\x40\0\0"
        self.assertIsNone(rp.bitplanes(record))
    def test_reject_nonzero_padding(self):
        record=struct.pack(">HHIIHHHH",2,0,12,24,3,2,2,5)+b"\xa1\x40\0\0"+b"\xe1\x40\0\0"
        self.assertIsNone(rp.bitplanes(record))
    def test_reject_ink_outside_candidate_mask(self):
        record=struct.pack(">HHIIHHHH",2,0,12,24,3,2,2,5)+b"\xa0\x40\0\0"+b"\x80\x40\0\0"
        self.assertIsNone(rp.bitplanes(record))
    def test_unsupported_record(self):
        self.assertIsNone(rp.bitplanes(b"\0"*32))

if __name__=="__main__":unittest.main()
