"""Public synthetic end-to-end pixel and download-page fixture."""
import sys
import tempfile
import unittest
import os
from pathlib import Path
from PIL import Image
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import retro

class FixtureTests(unittest.TestCase):
    def test_pixel_to_wml(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td)
            im = retro.pixel_map(ROOT / "tests/fixtures/checker.json")
            self.assertEqual(im.size, (8, 8))
            retro.gif(im, p / "icon.gif", 8)
            actual = retro.load(p / "icon.gif")
            self.assertEqual(actual.tobytes(), im.tobytes())
            (p / "index.wml").write_text(
                '<wml><card id="home"><p><img src="icon.gif" alt="Icon"/>'
                '<a href="#home">Home</a></p></card></wml>', encoding="utf-8")
            self.assertTrue(retro.validate(p / "index.wml")["ok"])
    @unittest.skipUnless(os.environ.get("RETRO_TEST_BROWSER") == "1", "Optional browser test")
    def test_html_with_local_gif(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td)
            retro.gif(retro.pixel_map(ROOT / "tests/fixtures/checker.json"), p / "icon.gif", 8)
            (p / "index.html").write_text(
                '<!doctype html><html><body style="margin:0"><img src="icon.gif" '
                'style="display:block;image-rendering:pixelated"></body></html>', encoding="utf-8")
            metrics = retro.render(p / "index.html", str(p / "screen.png"), [128, 128])
            self.assertEqual(metrics["images"], [{"src": "icon.gif", "loaded": True}])
            self.assertEqual(metrics["scrollWidth"], 128)
            with Image.open(p / "screen.png") as im:
                self.assertEqual(im.size, (128, 128))
                self.assertEqual(im.convert("RGB").getpixel((1, 0)), (51, 68, 85))

if __name__ == "__main__":
    unittest.main()
