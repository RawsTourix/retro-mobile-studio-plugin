import copy
import io
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import reference_library as rl

class LibraryTests(unittest.TestCase):
    def setUp(self):
        self.t=tempfile.TemporaryDirectory()
        self.addCleanup(self.t.cleanup)
        self.p=Path(self.t.name)
        self.pack=copy.deepcopy(rl.config()["packs"][0])
        self.pack["expected_count"]=[2,2]
        self.raw=io.BytesIO()
        Image.new("RGBA",(16,16),(10,20,30,128)).save(self.raw,format="PNG")
        self.raw=self.raw.getvalue()
    def archive(self,wrong_license=False,missing=False):
        z=self.p/"data.zip"
        prefix=self.pack["repo"].split("/")[-1]+"-"+self.pack["revision"]+"/"
        with zipfile.ZipFile(z,"w") as a:
            a.writestr(prefix+"LICENSE.md","Wrong" if wrong_license else self.pack["license_marker"])
            a.writestr(prefix+"src/folder.png",self.raw)
            if not missing:a.writestr(prefix+"src/music.png",self.raw)
            a.writestr(prefix+"dist/png/folder.png",self.raw)
            a.writestr(prefix+"src/ignored.txt",b"not an asset")
        return z
    def test_build_originals_and_index(self):
        out=self.p/"lib"
        result=rl.build([self.pack],[self.archive()],out)
        self.assertEqual(len(result["assets"]),2)
        self.assertEqual((out/"originals/silk/folder.png").read_bytes(),self.raw)
        self.assertEqual(result["assets"][0]["metrics_first_frame"]["partial_alpha_pixels"],256)
        self.assertTrue((out/"licenses/silk.txt").is_file())
        self.assertTrue((out/"ATTRIBUTION.txt").is_file())
    def test_variable_native_gif_dimensions(self):
        pack=copy.deepcopy(rl.config()["packs"][1]);pack["expected_count"]=[2,2]
        prefix=pack["repo"].split("/")[-1]+"-"+pack["revision"]+"/"
        archive=self.p/"mini.zip"
        with zipfile.ZipFile(archive,"w") as z:
            z.writestr(prefix+"LICENSE.md",pack["license_marker"])
            for name,size in (("icon_alert.gif",(16,15)),("folder.gif",(12,12))):
                buf=io.BytesIO();Image.new("P",size).save(buf,format="GIF")
                z.writestr(prefix+"src/"+name,buf.getvalue())
        result=rl.build([pack],[archive],self.p/"mini")
        sizes={tuple(a["metrics_first_frame"]["native_size"]) for a in result["assets"]}
        self.assertEqual(sizes,{(16,15),(12,12)})
        rl.preview(self.p/"mini",result["assets"],self.p/"mini.png")
    def test_reject_wrong_license(self):
        with self.assertRaises(ValueError):rl.scan_archive(self.pack,self.archive(wrong_license=True))
    def test_reject_incomplete_archive(self):
        with self.assertRaises(ValueError):rl.scan_archive(self.pack,self.archive(missing=True))
    def test_search_preview(self):
        out=self.p/"lib";result=rl.build([self.pack],[self.archive()],out)
        hits=rl.search(result,"files",[14,12])
        self.assertEqual([a["id"] for a in hits],["silk:folder"])
        rl.preview(out,hits,self.p/"preview.png")
        self.assertTrue((self.p/"preview.png").exists())
        self.assertEqual(rl.search(result,"unmatched"),[])
    def test_no_overwrite(self):
        a=self.archive();out=self.p/"lib"
        rl.build([self.pack],[a],out)
        with self.assertRaises(FileExistsError):rl.build([self.pack],[a],out)
    def test_tampered_preview(self):
        out=self.p/"lib";result=rl.build([self.pack],[self.archive()],out)
        (out/"originals/silk/folder.png").write_bytes(b"wrong")
        with self.assertRaises(ValueError):rl.preview(out,rl.search(result,"folder"),self.p/"preview.png")

if __name__=="__main__":unittest.main()
