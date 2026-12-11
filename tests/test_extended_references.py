import hashlib
import sys
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import extended_references as er

BDF=b"""STARTFONT 2.1
FONTBOUNDINGBOX 5 7 0 -1
COPYRIGHT "Public domain font."
CHARS 1
STARTCHAR A
ENCODING 65
DWIDTH 5 0
BBX 3 3 1 0
BITMAP
40
A0
E0
ENDCHAR
ENDFONT
"""

class ExtendedTests(unittest.TestCase):
    def test_font_metrics(self):
        sha=hashlib.sha1(b"blob "+str(len(BDF)).encode()+b"\0"+BDF).hexdigest()
        m=er.verify_font({"git_blob_sha1":sha,"cell":[5,7]},BDF)
        self.assertEqual(m["glyph_count"],1)
        self.assertEqual(m["ascii_printable"],1)
    def test_native_specimen(self):
        im=er.specimen(BDF,"AA")
        self.assertEqual(im.size,(10,7))
        self.assertEqual(im.getpixel((2,3)),(0,0,0))
        self.assertEqual(im.getpixel((1,3)),(255,255,255))
        self.assertEqual(im.getpixel((6,5)),(0,0,0))
    def test_missing_glyph(self):
        with self.assertRaises(ValueError):er.specimen(BDF,"B")
    def test_invalid_rows(self):
        with self.assertRaises(ValueError):er.bdf_parse(BDF.replace(b"40\n",b"4000\n"))
    def test_wrong_hash(self):
        with self.assertRaises(ValueError):er.verify_font({"git_blob_sha1":"0"*40,"cell":[5,7]},BDF)

if __name__=="__main__":unittest.main()
