import sys
import unittest
from pathlib import Path
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"scripts"))
from inverse_rendering import Model, render, evaluate, known_canvas


def fixture():
    im = Image.new("RGB", (9, 7), (230, 220, 190))
    d = ImageDraw.Draw(im)
    d.line((1, 5, 7, 1), fill=(20, 45, 90), width=1)
    d.point((2, 2), fill=(255, 0, 20))
    return im


class InverseRenderingTests(unittest.TestCase):
    def test_clean_competition(self):
        im = fixture()
        model = Model((36, 42))
        obs = render(im, model)
        bad = im.copy()
        bad.putpixel((2, 2), (0, 0, 0))
        report = evaluate(obs, [("bad", bad, model), ("truth", im, model)], margin=.01)
        self.assertEqual(report["status"], "preferred_candidate")
        self.assertEqual(report["best_trial"], "truth")
        self.assertEqual(report["trials"][0]["loss"], 0)

    def test_fractional_and_crop(self):
        im = fixture()
        model = Model((34, 31), "bilinear", (1, 2, 2, 1), blur=.4, jpeg_quality=70)
        obs = render(im, model)
        self.assertEqual(obs.size, (31, 28))
        wrong = Model((34, 31), "nearest", (1, 2, 2, 1))
        report = evaluate(obs, [("wrong", im, wrong), ("right", im, model)])
        self.assertEqual(report["best_trial"], "right")
        self.assertEqual(report["trials"][0]["loss"], 0)

    def test_lcd_phase_and_intersection(self):
        im = Image.new("RGB", (2, 2), (200, 200, 200))
        model = Model((8, 10), lcd_pitch=(4, 5), lcd_phase=(1, 2), lcd_gain=.5)
        obs = render(im, model)
        self.assertEqual(obs.getpixel((1, 2)), (100, 100, 100))
        self.assertEqual(obs.getpixel((0, 0)), (200, 200, 200))

    def test_native_pattern_indistinguishable_from_lcd(self):
        im = Image.new("RGB", (4, 4), (200, 200, 200))
        lcd = Model((16, 16), lcd_pitch=(4, 4), lcd_gain=.5)
        obs = render(im, lcd)
        report = evaluate(obs, [("optical", im, lcd), ("drawn", obs, Model(obs.size))])
        self.assertEqual(report["status"], "ambiguous_raster")
        self.assertTrue(report["model_ambiguity"])
        self.assertEqual([r["loss"] for r in report["trials"]], [0, 0])

    def test_model_ambiguity_without_raster_ambiguity(self):
        im = Image.new("RGB", (4, 4), "white")
        model = Model((20, 20))
        report = evaluate(render(im, model),
                          [("a", im, model), ("b", im, Model((20, 20), "bilinear"))])
        self.assertEqual(report["status"], "no_raster_competition")
        self.assertTrue(report["model_ambiguity"])

    def test_unsupported(self):
        im = fixture()
        model = Model((45, 35))
        report = evaluate(Image.new("RGB", model.extent, "black"), [("a", im, model)])
        self.assertEqual(report["status"], "unsupported")

    def test_extent_mismatch_and_alpha(self):
        im = fixture()
        with self.assertRaises(ValueError):
            evaluate(im, [("a", im, Model((10, 10)))])
        with self.assertRaises(ValueError):
            render(Image.new("RGBA", (4, 4)), Model((10, 10)))

    def test_invalid_model(self):
        im = fixture()
        for model in (Model((0, 8)), Model((8, 8), crop=(8, 0, 0, 0)),
                      Model((8, 8), lcd_pitch=(4, 4), lcd_phase=(4, 0)),
                      Model((8, 8), blur=float("nan"))):
            with self.subTest(model=model), self.assertRaises(ValueError):
                render(im, model)

    def test_known_canvas_clean_and_deterministic(self):
        im = fixture()
        obs = render(im, Model((45, 35)))
        trials = known_canvas(obs, im.size)
        a = evaluate(obs, trials)
        b = evaluate(obs, trials)
        self.assertEqual(a, b)
        self.assertEqual(a["trials"][0]["loss"], 0)
        self.assertIn(a["status"], ("preferred_candidate", "no_raster_competition"))

    def test_no_silent_alignment(self):
        im = fixture()
        obs = render(im, Model((36, 28), crop=(1, 0, 0, 0)))
        wrong = Model((36, 28), crop=(0, 0, 1, 0))
        right = Model((36, 28), crop=(1, 0, 0, 0))
        report = evaluate(obs, [("right", im, right), ("wrong", im, wrong)])
        self.assertEqual(report["best_trial"], "right")
        self.assertGreater(report["trials"][1]["loss"], 0)

    def test_synthetic_benchmark(self):
        from inverse_rendering_benchmark import benchmark
        import json
        report = benchmark()
        self.assertEqual(len(report["cases"]), 40)
        self.assertEqual(report["summary"]["clean"]["exact_best"], 8)
        print("E12 BENCHMARK " + json.dumps(report["summary"], sort_keys=True), flush=True)


if __name__ == "__main__":
    unittest.main()
