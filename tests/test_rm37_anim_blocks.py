import struct
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import rm37_anim_blocks as ab

def block(w,h,k,f,payload):
    return struct.pack('>4H',w,h,k,f)+payload

def packed(bits):
    bits+='0'*(-len(bits)%8)
    return int(bits,2).to_bytes(len(bits)//8,'big')

class BlockTests(unittest.TestCase):
    def test_relative_commands(self):
        # Two commands point at the same raster from different origins.
        r=struct.pack('>HHII',3,100,24,3)+struct.pack('>HHII',2,0,12,3)
        r+=block(2,1,2,0x583,b'\x14\x02\0\0')
        refs=ab.raster_refs(r)
        self.assertEqual([x[3] for x in refs],[24,24])
        self.assertEqual([ab.decode_block(x[4])[1] for x in refs],[b'\x14\x14']*2)
    def test_bad_reference(self):
        r=struct.pack('>HHII',2,0,4,3)
        with self.assertRaises(ValueError):ab.raster_refs(r)
    def test_0e_width_selectors(self):
        # Synthetic runs exercise every count width, plus a singleton.
        counts=[(2,0,2),(17,1,6),(9,2,4),(129,3,8)]
        bits='000100100'
        expected=bytearray([0x12])
        for n,sel,width in counts:
            bits+=f'{sel+20:08b}1{sel:02b}{n-1:0{width}b}'
            expected.extend(bytes([sel+20])*n)
        raw=block(len(expected),1,len(expected),0xe83,packed(bits))
        self.assertEqual(ab.decode_block(raw)[1],expected)
    def test_0e_overflow_and_tail(self):
        raw=block(1,1,1,0xe83,packed('0000000010001'))
        with self.assertRaises(ValueError):ab.decode_block(raw)
        raw=block(1,1,1,0xe83,packed('0000000001'))
        with self.assertRaises(ValueError):ab.decode_block(raw)
    def test_0f(self):
        raw=block(5,1,5,0xf83,b'\x23\x11\x22\0')
        self.assertEqual(ab.decode_block(raw)[1],b'\x11\x11\x22\x22\x22')
    def test_0583(self):
        self.assertEqual(ab.decode_block(block(3,1,3,0x583,b'\x91\x03'))[1],b'\x91'*3)
        with self.assertRaises(ValueError):ab.decode_block(block(3,1,3,0x583,b'\x91\x04'))
    def test_0005_mask(self):
        raw=block(3,1,1,5,b'\xa0')
        self.assertEqual(ab.decode_block(raw,b'\xe0')[1],b'\xa0')
        with self.assertRaises(ValueError):ab.decode_block(raw,b'\x80')
    def test_0983(self):
        table=struct.pack('>HBBHBB',0,1,2,1,1,3)
        self.assertEqual(ab.decode_block(block(3,1,3,0x983,b'\x02\0\0\0'+table+b'\x40'))[1],b'\x02\x03\x02')
    def test_fixed_bit_runs(self):
        # 3 zero bits, 2 one bits, 3 zero bits.
        for flag,payload in [(0x105,b'\x03\x82\x03'),(0x205,b'\x3a\x30')]:
            self.assertEqual(ab.decode_block(block(8,1,1,flag,payload))[1],b'\x18')
    def test_variable_subbyte_runs(self):
        # Identical 0B/0C/0D/0E control syntax, different symbol width.
        for flag,width in [(0xb05,1),(0xc05,2),(0xd05,4)]:
            repeat=8//width
            value=(1<<width)-1
            bits=f'{0:0{width}b}1'+'00'+f'{repeat-1:02b}' if repeat<=4 else f'{0:0{width}b}1'+'10'+f'{repeat-1:04b}'
            bits+=f'{value:0{width}b}1'+('00'+f'{repeat-1:02b}' if repeat<=4 else '10'+f'{repeat-1:04b}')
            self.assertEqual(ab.decode_block(block(8,2,2,flag,packed(bits)))[1],b'\0\xff')
    def test_fixed_bit_overflow(self):
        with self.assertRaises(ValueError):ab.decode_block(block(8,1,1,0x105,b'\x09'))
    def test_unsupported(self):
        with self.assertRaises(NotImplementedError):ab.decode_block(block(1,1,1,0x0305,b'\0'))

if __name__=='__main__':unittest.main()
