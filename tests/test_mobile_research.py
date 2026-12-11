import io
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import mobile_research as mr

class MobileResearchTests(unittest.TestCase):
    def archive(self,license_ok=True,unsafe=False):
        spec=mr.read_spec()
        prefix="lethalmetal-"+spec["revision"]+"/"
        img=io.BytesIO()
        Image.new("RGB",(12,7),"#123456").save(img,format="PNG")
        raw=io.BytesIO()
        with zipfile.ZipFile(raw,"w") as z:
            z.writestr(prefix+spec["license_file"],spec["copyright"]+"\nAttribution-NonCommercial-ShareAlike 4.0 International" if license_ok else "GPL")
            z.writestr(prefix+"data/sprites/player.png",img.getvalue())
            z.writestr(prefix+"data/map.bin",b"map")
            z.writestr(prefix+"src/ignored.png",img.getvalue())
            if unsafe:z.writestr(prefix+"data/../escape.png",img.getvalue())
        return spec,raw.getvalue(),img.getvalue()
    def test_preserves_native_file(self):
        spec,raw,img=self.archive()
        with tempfile.TemporaryDirectory() as td:
            out=Path(td)/"mobile"
            index=mr.build(spec,raw,out)
            self.assertEqual(len(index["assets"]),1)
            self.assertEqual(index["assets"][0]["metrics_first_frame"]["native_size"],[12,7])
            self.assertEqual((out/"originals/data/sprites/player.png").read_bytes(),img)
            self.assertEqual(mr.verify(out),index)
            self.assertEqual(len(index["inventory"]),2)
            with self.assertRaises(FileExistsError):mr.build(spec,raw,out)
            (out/"originals/data/sprites/player.png").write_bytes(b"bad")
            with self.assertRaises(ValueError):mr.verify(out)
    def test_wrong_license(self):
        spec,raw,_=self.archive(license_ok=False)
        with self.assertRaises(ValueError):mr.scan(spec,raw)
    def test_unsafe_path(self):
        spec,raw,_=self.archive(unsafe=True)
        with self.assertRaises(ValueError):mr.scan(spec,raw)

if __name__=="__main__":unittest.main()
