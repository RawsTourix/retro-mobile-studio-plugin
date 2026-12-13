"""E12: compare explicit native-raster hypotheses in observation space.

No inverse uniqueness claim, no source modification, no automatic acceptance.
"""
import argparse
import hashlib
import io
import json
import math
from dataclasses import dataclass
from pathlib import Path
from PIL import Image, ImageChops, ImageFilter, ImageStat

MAX_PIXELS = 2_000_000
MAX_TRIALS = 128
RESAMPLERS = {"nearest": Image.Resampling.NEAREST,
              "bilinear": Image.Resampling.BILINEAR,
              "box": Image.Resampling.BOX}


def opaque(image, native=False):
    if getattr(image, "n_frames", 1) != 1:
        raise ValueError("Single frame required")
    w, h = image.size
    if not 1 <= w*h <= MAX_PIXELS or (native and max(w, h) > 128):
        raise ValueError("Image exceeds budget")
    rgba = image.convert("RGBA")
    if rgba.getchannel("A").getextrema() != (255, 255):
        raise ValueError("Opaque RGB required; no inferred alpha")
    return rgba.convert("RGB")


def ints(values, n, low, high):
    return len(values) == n and all(type(v) is int and low <= v <= high for v in values)


@dataclass(frozen=True)
class Model:
    # Size before clipping; crop removes (left, top, right, bottom).
    extent: tuple
    resample: str = "nearest"
    crop: tuple = (0, 0, 0, 0)
    lcd_pitch: tuple = (0, 0)
    lcd_phase: tuple = (0, 0)
    lcd_gain: float = 1.0
    blur: float = 0.0
    jpeg_quality: int = 0
    # JPEG is applied before crop, matching a cropped compressed reference.
    def validate(self):
        if not ints(self.extent, 2, 1, MAX_PIXELS) or math.prod(self.extent) > MAX_PIXELS:
            raise ValueError("Invalid extent")
        if self.resample not in RESAMPLERS or not ints(self.crop, 4, 0, MAX_PIXELS):
            raise ValueError("Invalid resampler/crop")
        if self.crop[0]+self.crop[2] >= self.extent[0] or self.crop[1]+self.crop[3] >= self.extent[1]:
            raise ValueError("Empty crop")
        if not ints(self.lcd_pitch, 2, 0, 64) or not ints(self.lcd_phase, 2, 0, 63):
            raise ValueError("Invalid LCD parameters")
        if any(p == 1 or q >= max(p, 1) for p, q in zip(self.lcd_pitch, self.lcd_phase)):
            raise ValueError("Invalid LCD pitch/phase")
        if not math.isfinite(self.lcd_gain) or not 0.4 <= self.lcd_gain <= 1:
            raise ValueError("Invalid LCD gain")
        if not math.isfinite(self.blur) or not 0 <= self.blur <= 3:
            raise ValueError("Invalid blur")
        if type(self.jpeg_quality) is not int or not (self.jpeg_quality == 0 or 20 <= self.jpeg_quality <= 100):
            raise ValueError("Invalid JPEG quality")

    def as_dict(self):
        return {k: getattr(self, k) for k in self.__dataclass_fields__}


def render(native, model):
    native = opaque(native, native=True)
    model.validate()
    im = native.resize(model.extent, RESAMPLERS[model.resample])
    px, py = model.lcd_pitch
    qx, qy = model.lcd_phase
    if model.lcd_gain < 1 and (px or py):
        # A dark-line intersection is attenuated once, not twice.
        w, h = im.size
        mask = Image.new("L", im.size)
        mask.putdata([255 if (px and x % px == qx) or (py and y % py == qy)
                      else 0 for y in range(h) for x in range(w)])
        lut = [round(i*model.lcd_gain) for i in range(256)]*3
        im = Image.composite(im.point(lut), im, mask)
    if model.blur:
        im = im.filter(ImageFilter.GaussianBlur(model.blur))
    if model.jpeg_quality:
        buf = io.BytesIO()
        im.save(buf, format="JPEG", quality=model.jpeg_quality, subsampling=2)
        buf.seek(0)
        with Image.open(buf) as decoded:
            im = decoded.convert("RGB")
    l, t, r, b = model.crop
    return im.crop((l, t, im.width-r, im.height-b))


def mae(a, b):
    return sum(ImageStat.Stat(ImageChops.difference(a, b)).mean)/3


def edge_mae(a, b):
    w, h = a.size
    total = count = 0
    for dx, dy in ((1, 0), (0, 1)):
        n = (w-dx)*(h-dy)
        if n:
            def edges(im):
                return ImageChops.difference(im.crop((0, 0, w-dx, h-dy)),
                                             im.crop((dx, dy, w, h)))
            total += n*mae(edges(a), edges(b))
            count += n
    return total/count if count else 0.0


def compare(observation, predicted):
    if observation.size != predicted.size:
        raise ValueError("Observation extent mismatch; no implicit alignment")
    color = mae(observation, predicted)
    edge = edge_mae(observation, predicted)
    return {"rgb_mae": color, "edge_mae": edge, "loss": color + 0.5*edge}


def raster_id(im):
    return hashlib.sha256(f"{im.width}x{im.height}:".encode()+im.tobytes()).hexdigest()


def evaluate(observation, hypotheses, *, margin=0.5, max_loss=8.0):
    """hypotheses: iterable of (unique label, native PIL image, Model).
    Thresholds are heuristic gates, not calibrated confidence estimates.
    """
    obs = opaque(observation)
    if not math.isfinite(margin) or margin <= 0 or not math.isfinite(max_loss) or max_loss < 0:
        raise ValueError("Invalid decision thresholds")
    rows = []
    names = set()
    for name, native, model in hypotheses:
        if len(rows) >= MAX_TRIALS or not isinstance(name, str) or not name or name in names:
            raise ValueError("Too many trials or duplicate/invalid label")
        names.add(name)
        native = opaque(native, native=True)
        prediction = render(native, model)
        rows.append(dict(name=name, raster_sha256=raster_id(native),
                         native_size=list(native.size), model=model.as_dict(),
                         **compare(obs, prediction)))
    if not rows:
        raise ValueError("No hypotheses")
    rows.sort(key=lambda r: (r["loss"], r["name"]))
    best = rows[0]
    near = [r for r in rows if r["loss"] - best["loss"] <= margin]
    distinct = {r["raster_sha256"] for r in near}
    if best["loss"] > max_loss:
        status = "unsupported"
    elif len(distinct) > 1:
        status = "ambiguous_raster"
    elif len({r["raster_sha256"] for r in rows}) < 2:
        status = "no_raster_competition"
    else:
        status = "preferred_candidate"
    return dict(status=status, best_trial=best["name"], near_trials=[r["name"] for r in near],
                model_ambiguity=len({json.dumps(r["model"], sort_keys=True) for r in near}) > 1,
                margin=margin, max_loss=max_loss, trials=rows,
                notice="Conditional fit among supplied hypotheses; no proof of original raster, "
                       "model origin, calibrated probability, or visual acceptance.")


def known_canvas(observation, size):
    """Generate proposals without original palette; assume full uncropped canvas."""
    from adaptive_reconstruction import reconstruct
    from reconstruction_benchmark import recover, METHODS
    obs = opaque(observation)
    if not ints(size, 2, 1, 128) or any(a < b for a, b in zip(obs.size, size)):
        raise ValueError("Unsupported known canvas")
    raw, clustered, _ = reconstruct(obs, size)
    proposals = [(method, recover(obs, size, method)) for method in METHODS]
    proposals += [("adaptive", raw), ("observed-palette", clustered)]
    models = [Model(obs.size), Model(obs.size, resample="bilinear"),
              Model(obs.size, blur=.5), Model(obs.size, jpeg_quality=55),
              Model(obs.size, resample="bilinear", jpeg_quality=65)]
    if all(a % b == 0 and 2 <= a//b <= 64 for a, b in zip(obs.size, size)):
        pitch = tuple(a//b for a, b in zip(obs.size, size))
        models.append(Model(obs.size, lcd_pitch=pitch, lcd_gain=.72, blur=.65, jpeg_quality=60))
    return [(f"{name}:{i}", im, model) for name, im in proposals for i, model in enumerate(models)]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("observation", type=Path)
    mode = p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--size", nargs=2, type=int)
    mode.add_argument("--manifest", type=Path, help="JSON array of name, raster path, and model")
    p.add_argument("--output", required=True, type=Path)
    args = p.parse_args()
    with Image.open(args.observation) as im:
        obs = opaque(im)
    if args.size:
        trials = known_canvas(obs, tuple(args.size))
    else:
        entries = json.loads(args.manifest.read_text(encoding="utf-8"))
        if not isinstance(entries, list) or not 1 <= len(entries) <= MAX_TRIALS:
            raise ValueError("Invalid manifest length")
        trials = []
        for entry in entries:
            with Image.open(args.manifest.parent / entry["raster"]) as im:
                native = opaque(im, native=True)
            trials.append((entry["name"], native, Model(**entry["model"])))
    report = evaluate(obs, trials)
    report["source_sha256"] = hashlib.sha256(args.observation.read_bytes()).hexdigest()
    output = args.output.resolve()
    root = Path(__file__).resolve().parents[1]
    if (root/"plugin.json").exists() and output.is_relative_to(root) and not output.is_relative_to(root/"work"):
        raise ValueError("Keep source-derived reports local")
    with output.open("x", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
        f.write("\n")
    print(json.dumps({k:v for k,v in report.items() if k != "trials"}, indent=2))


if __name__ == "__main__":
    main()
