# E12 — Inverse Rendering Engine

Experimental conditional model comparison, not proof of original raster. E10 supplies
native proposals (center, area, median-center, core-mean, adaptive, observed-palette);
E11 supplies possible grid parameters, which may be translated explicitly to models
in a manifest. E05–E08 structural candidates can be supplied as native PNGs. No
automatic conversion of E11 evidence into accepted geometry is implemented.

## Forward model

Native RGB (max 128x128) -> explicit resampled extent (nearest, bilinear or BOX) ->
optional periodic dark lines (pitch, phase and gain independently specified for both
axes; crossings attenuated once) -> optional Gaussian blur -> optional JPEG 4:2:0 ->
explicit four-side crop. The extent may be noninteger relative to the native size;
this is a rounded discrete rendering extent, not continuous phase estimation.
No perspective, sensor response, measured LCD optics or noise likelihood. Noise is
treated as residual. Every prediction must match observation dimensions exactly.

## Comparison and abstention

Loss = mean absolute RGB residual + 0.5 * mean absolute residual between adjacent
pixel difference magnitudes (both axes, weighted by edge count). This edge term
helps detect structural changes but is not a semantic or perceptual fidelity metric.
Rank trials deterministically by loss/name. Group near trials (default loss margin
0.5 RGB units) by native dimensions and exact RGB SHA-256. If best loss >8,
unsupported; if multiple distinct native rasters are near, ambiguous_raster;
if only one raster was tested, no_raster_competition; otherwise preferred_candidate.
Report model ambiguity separately. Neither thresholds nor scores are probabilities.
The best trial is reported even on abstention and must not be silently accepted.
The finite model set may miss the truth; candidates produced from the observation
are not independently validated by comparison against the same observation.

Explicit negative control: a uniformly colored 4x4 native raster rendered with LCD
lines and a native 16x16 raster containing the same drawn lines can produce
identical observation bytes. Both must remain plausible even with zero loss.

## Usage

Known full canvas (no crop, no phase fitting; candidate/model search uses fixed
settings, not the true palette or corruption parameters):

    python scripts/inverse_rendering.py work/observation.png --size 24 24 --output work/inverse.json

Explicit hypotheses (crop, fractional extent, E11 optical/edge evidence, structural
raster alternatives, independently specified models):

    python scripts/inverse_rendering.py work/observation.png --manifest work/hypotheses.json --output work/inverse.json

Manifest array example for an observation of 95x94 pixels:

    [
      {"name":"art-grid","raster":"art.png","model":{"extent":[96,96],"crop":[1,2,0,0]}},
      {"name":"lcd-grid","raster":"lcd.png","model":{"extent":[96,96],"crop":[1,2,0,0],"lcd_pitch":[4,4],"lcd_phase":[0,1],"lcd_gain":0.68,"blur":0.5}}
    ]

LCD phase is in pre-crop coordinates, not observed coordinates. For an observed
valley phase q and left/top crop c, a compatible pre-crop line phase is (q+c) mod p
if that optical model is justified. Edge phase is not interchangeable with LCD phase.

Source rasters are immutable. JSON report includes source-file hash, raster hashes,
all model parameters, RGB/edge residuals, ambiguity and thresholds. No PNG is
automatically chosen or installed. Keep local reports under work/ or outside repo.

## Synthetic benchmark

Run python scripts/inverse_rendering_benchmark.py for 40 known-canvas trials: eight
new procedural raster fixtures x clean/noise/JPEG/LCD/fractional profiles. Truth is
used only for retrospective native MAE and exact-pixel scoring. The oracle candidate
metric is the best native MAE among available proposals, not used to select.
The best ranked trial is scored even when the gate abstains. This benchmark is
not historical holdout validation; parameters are illustrative and corruption
families overlap previous stages. No performance improvement is assumed.

Next: evaluate genuinely disjoint historical assets, compare paired native metrics
and coverage against fixed samplers; search competing crop/phase/fractional
parameters under explicit bounds; use independently held-out evidence when possible;
evaluate localized residuals, rare features, and semantic landmarks on WAP.
