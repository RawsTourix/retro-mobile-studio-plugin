import json
import sys
import unittest
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"scripts"))
from inverse_rendering import Model, render
from joint_optimization import optimize, fit, split_pixels, rgb_array, crop_models
from joint_optimization_benchmark import benchmark, ROOT


def fixture():
    im = Image.new("RGB", (11, 9), (210, 230, 190))
    d = ImageDraw.Draw(im)
    d.line((1, 7, 9, 1), fill=(40, 55, 120))
    d.point((1, 1), fill=(255, 10, 30))
    d.rectangle((5, 4, 8, 6), fill=(90, 170, 200))
    return im


class JointOptimizationTests(unittest.TestCase):
    def test_clean_exact(self):
        im = fixture()
        obs = render(im, Model((44, 45)))
        best, near, report = optimize(obs, im.size)
        self.assertEqual(best.tobytes(), im.tobytes())
        self.assertEqual(report["best"]["heldout_mae"], 0)
        self.assertTrue(near)

    def test_holdout_does_not_change_fixed_model_fit(self):
        im = fixture()
        model = Model((44, 45), blur=.5)
        obs = render(im, model)
        train, test = split_pixels((obs.height, obs.width))
        altered = np.array(obs)
        altered[test] = 0
        a = fit(obs, im.size, model, train)
        b = fit(Image.fromarray(altered), im.size, model, train)
        self.assertEqual(a[0].tobytes(), b[0].tobytes())
        self.assertEqual(a[2], b[2])

    def test_monotonic_training(self):
        im = fixture()
        model = Model((41, 37), "bilinear", blur=.5)
        obs = render(im, model)
        train, _ = split_pixels((obs.height, obs.width))
        _, _, history = fit(obs, im.size, model, train)
        self.assertTrue(all(a > b for a, b in zip(history, history[1:])))

    def test_lcd_gain_inversion(self):
        im = fixture()
        model = Model((44, 45), lcd_pitch=(4, 5), lcd_phase=(1, 3), lcd_gain=.6)
        obs = render(im, model)
        train, _ = split_pixels((obs.height, obs.width))
        fitted, _, _ = fit(obs, im.size, model, train)
        self.assertLess(np.abs(rgb_array(im)-rgb_array(fitted)).mean(), 1)

    def test_crop_search(self):
        im = fixture()
        model = Model((44, 45), crop=(1, 1, 0, 0))
        obs = render(im, model)
        best, _, report = optimize(obs, im.size, crop_budget=2)
        self.assertEqual(best.tobytes(), im.tobytes())
        self.assertEqual(tuple(report["best"]["model"]["crop"]), model.crop)
        self.assertEqual(len(list(crop_models(obs.size, 2))), 30)

    def test_deterministic(self):
        im = fixture()
        obs = render(im, Model((44, 45), jpeg_quality=63))
        a = optimize(obs, im.size)
        b = optimize(obs, im.size)
        self.assertEqual(a[0].tobytes(), b[0].tobytes())
        self.assertEqual(a[2], b[2])

    def test_unobserved_cell_abstains(self):
        im = fixture()
        obs = render(im, Model((44, 45)))
        train = np.ones((45, 44), dtype=bool)
        train[:5, :4] = False
        self.assertIsNone(fit(obs, im.size, Model(obs.size), train))

    def test_invalid_budgets(self):
        im = fixture()
        with self.assertRaises(ValueError):
            optimize(im, im.size)
        with self.assertRaises(ValueError):
            optimize(im, (2, 2), crop_budget=3)

    @unittest.skipUnless((ROOT/"extended-index.json").is_file(), "Historical data not bundled")
    def test_historical_benchmark(self):
        report = benchmark()
        self.assertEqual(len(report["cases"]), 60)
        self.assertEqual(report["summary"]["clean"]["e13"]["exact"], 1)
        print("E13 BENCHMARK "+json.dumps(report["summary"], sort_keys=True), flush=True)


if __name__ == "__main__":
    unittest.main()
