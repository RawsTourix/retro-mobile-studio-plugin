import json
import sys
import tempfile
import unittest
from pathlib import Path
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from studio_study import study,LIBRARY


class StudioStudyTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)

    def test_actual_named_samples_and_native_study(self):
        out=self.root/"study"
        report=study(out,query="folder",size=(13,11),limit=3)
        self.assertTrue(any(r["role"]=="named_web_match" and "folder" in r["id"] for r in report["samples"]))
        self.assertTrue((out/"atlas.png").is_file())
        for row in report["samples"]:
            with Image.open(out/row["file"]) as im:
                self.assertEqual(list(im.size),row["size"])
            self.assertTrue(row["license"])
        self.assertEqual(json.loads((out/"study.json").read_text(encoding="utf-8")),report)

    def test_unfamiliar_motif_has_only_technique_analogues(self):
        report=study(self.root/"study",query="qxznonsense",size=(14,12),focus="texture",limit=2)
        self.assertFalse(any(r["role"]=="named_web_match" for r in report["samples"]))
        self.assertTrue(any(r["role"]=="technique_example_not_semantic_match" for r in report["samples"]))
        self.assertTrue(any(r["role"]=="native_tilesheet_study" for r in report["samples"]))

    def test_type_specimens_native(self):
        report=study(self.root/"type",size=(5,7),focus="type",word="Music",limit=2)
        fonts=[r for r in report["samples"] if r["role"]=="native_bitmap_font_specimen"]
        self.assertTrue(fonts)
        self.assertEqual(fonts[0]["size"],[25,7])

    def test_fallback_and_availability_explicit(self):
        report=study(self.root/"fallback",library=self.root/"missing",query="folder",size=(12,12))
        self.assertIn("six Silk",report["available"][0])
        self.assertTrue(report["samples"])

    def test_reference_preserved_and_no_overwrite(self):
        ref=self.root/"ref.png"
        Image.new("RGB",(23,17),(10,20,30)).save(ref)
        raw=ref.read_bytes()
        out=self.root/"study"
        report=study(out,query="folder",size=(13,11),limit=2,reference=ref)
        self.assertEqual(report["reference"]["size"],[23,17])
        self.assertEqual(ref.read_bytes(),raw)
        with self.assertRaises(ValueError):
            study(out,size=(13,11))

    def test_invalid_inputs(self):
        with self.assertRaises(ValueError):
            study(self.root/"bad",size=(0,12))
        with self.assertRaises(ValueError):
            study(self.root/"bad",size=(12,12),focus="invented")

    def test_native_library_is_materialized(self):
        self.assertTrue((LIBRARY/"index.json").is_file())
        self.assertTrue((LIBRARY/"extended-index.json").is_file())


if __name__=="__main__":unittest.main()
