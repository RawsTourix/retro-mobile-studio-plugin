import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import nokia_firmware_scan as ns

def raster(fmt):
    b=io.BytesIO()
    a=Image.new("RGB",(12,9),"red")
    if fmt=="GIF":
        a.save(b,format="GIF",save_all=True,append_images=[Image.new("RGB",(12,9),"blue")],duration=[100,200],loop=0)
    else:a.save(b,format=fmt)
    return b.getvalue()

class NokiaScanTests(unittest.TestCase):
    def test_exact_png_and_gif(self):
        png=raster("PNG");gif=raster("GIF")
        data=b"PPM\0"+png+b"padding"+gif+b"tail"
        report,images=ns.scan(data)
        self.assertEqual([raw for _,raw in images],[png,gif])
        self.assertEqual(report["image_candidates"][0]["offset"],4)
        self.assertEqual(report["image_candidates"][1]["frames"],2)
        self.assertEqual(report["image_candidates"][1]["frame_duration_ms"],[100,200])
        self.assertEqual(report["image_candidates"][0]["native_size"],[12,9])
    def test_truncated_and_corrupt(self):
        png=bytearray(raster("PNG"));png[29]^=1
        report,images=ns.scan(bytes(png)+raster("GIF")[:-1])
        self.assertEqual(images,[])
        self.assertEqual(report["rejected_image_signatures"],2)
    def test_marker_not_resource(self):
        report,images=ns.scan(b"\0"*4+(24).to_bytes(4,"big")+b"FONT"+b"\0"*32)
        self.assertEqual(images,[])
        self.assertEqual(report["tag_candidates"][0]["evidence"],"signature only")
        self.assertIn("dct3_layout_hypothesis",report["tag_candidates"][0])
    def test_plain_data(self):
        report,images=ns.scan(b"unrecognized data")
        self.assertEqual(report["tag_candidates"],[])
        self.assertEqual(images,[])
    def test_local_extract_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td);src=p/"input.bin";data=b"abc"+raster("PNG")
            src.write_bytes(data)
            r=ns.inspect_file(src,p/"scan",True)
            self.assertEqual(src.read_bytes(),data)
            self.assertEqual((p/"scan"/r["image_candidates"][0]["local_file"]).read_bytes(),data[3:])
            self.assertEqual(json.loads((p/"scan/report.json").read_text()),r)
            with self.assertRaises(FileExistsError):ns.inspect_file(src,p/"scan")
    def test_report_only(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td);src=p/"input.bin";src.write_bytes(raster("GIF"))
            r=ns.inspect_file(src,p/"report")
            self.assertEqual(len(r["image_candidates"]),1)
            self.assertFalse((p/"report/carved").exists())

if __name__=="__main__":unittest.main()
