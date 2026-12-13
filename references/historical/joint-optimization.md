# E13 — Joint Degradation & Raster Optimization

E13 fits native RGB values against candidate observation models without source
palette, structure templates, spatial smoothing or semantic assumptions.
Canvas dimensions are still supplied; do not interpret an inferred crop or
optical phase as a proof of source grid or LCD origin.

## Algorithm

* Split observation pixels with a deterministic seeded 75/25 random mask.
* For each candidate extent/crop and nearest or bilinear filter, construct a
  sparse pixel-to-native interpolation mapping and solve weighted initialization
  with a gain correction. Each native cell must have training support.
* Back-project training RGB residuals with a normalized approximate adjoint.
  Blur and JPEG are modeled in the forward pass, not differentiated exactly.
  Accept updates only on strictly lower training MAE; stop when no tested step
  improves it. Each pixel has independent color variables, no regularizer.
* Search crop allocations with total removal at most the supplied budget (0–2
  observation pixels). The pre-crop extent may have fractional ratios to the
  supplied native size. Shortlist two base geometries by training loss. Test
  blur/JPEG variants, and propose integer LCD pitch/phase from training-only
  brightness-ratio profiles. Test bounded gain and blur/JPEG combinations.
* Rank all fitted models by held-out pixel MAE. Retain near-tied distinct
  rasters, with default margin 0.5 RGB units. Report residual signed bias,
  median absolute deviation and nearest-neighbor correlations.
  No all-data refit and no automatic acceptance.

This is a bounded discrete search, not general continuous optimization.
The held-out pixels are used for model selection, not a final untouched
validation set. Neighboring pixels are correlated by blur, resizing and JPEG;
the split does not establish statistically independent validation.
Noise diagnostics are descriptive, not a calibrated likelihood or threshold.
The finite model bank can miss the true distortion; LCD gain, phase, blur
and JPEG quality may compensate for one another. Fractional extent is
supported but fractional optical pitch and unknown native size are not inferred.

NumPy is required for sparse vectorized accumulation. Limits: native canvas
128x128, observation at most 500k pixels, at least 2x per axis, bounded model
count and observation/model work budget. Larger problems may require
explicitly scoped crops; preserve their reference coordinates.

## Usage

    python scripts/joint_optimization.py work/reference.png --size 24 24 --crop-budget 2 --out-dir work/e13

Report all model hypotheses, monotonic training histories, held-out residuals,
and candidate hashes. Save the best-ranked raster and distinct near-tied
rasters. Keep results private under work/ or outside the repository.
A candidate is not a validated restoration. E05–E08 remain necessary
for semantic geometry and WAP review.

## New historical-family benchmark

    python scripts/joint_optimization_benchmark.py

Six historical X11 BDF specimens (WAP! rendered from original bitmap glyphs)
and four fixed 16x16 crops from two surt 2009 CC0 tile sheets; verify all
eight source SHA-256 values against the committed extended index.
These are distinct families from the documented E09–E11 Nokia/Silk/Mini
samples and E12 synthetic fixtures, but fonts and crops within a family
are related. Not ten independent sources; not original Nokia graphics.
Six corruptions per raster = 60 paired cases. Known canvas is supplied.
Only retrospective metrics use truth (native RGB MAE, exact pixels,
rare-color exact recall, edge F1). E12 baseline has no crop search;
best-ranked rasters are scored even when ambiguous. No physical LCD
measurements. Fixed settings, no claim of improvement until CI logs verified.

Next: compare against historical metrics; add robust noise-aware likelihood
and blind canvas-size competition; preserve ambiguous candidates; evaluate
the private WAP reference using measured element geometry and visual review.

## Recorded E13 result

Initial CI run 49155546138 (Ubuntu Python 3.12), all 9 E13 tests pass;
246 total, 2 skipped. All 60 cases paired. Mean per-raster native RGB MAE:

| Profile | Center | E12 | E13 |
|---|---:|---:|---:|
| clean | 0 | 0 | 0 |
| crop | 0 | 0 | 0 |
| LCD | 9.95620 | 11.31193 | 4.31553 |
| JPEG | 3.09685 | 2.05231 | 2.62783 |
| noise | 7.37352 | 2.93355 | 4.42901 |
| fractional | 9.74900 | 9.74900 | 10.30722 |

LCD exact-pixel mean increases from 7.469% to 14.072%, edge F1 from
0.54555 to 0.55582. Noise, JPEG and fractional MAE regress relative to
E12. Rare-color exact recall is zero for all four corrupted profiles
for both E12 and E13; preserve this failure rather than claim general
improvement. Clean/crop exact recovery is 100% for all three methods.
E13 returns 33 conditional candidates and 27 ambiguous results.
The initial Windows job correctly rejected the BDF bytes after Git
checkout line-ending conversion; preserve historical fonts with a
path-specific -text attribute rather than normalizing them during
verification. No benchmark settings tuned after observing these results.

E14 should retain both E12/E13 proposal families, consider censored
noise at RGB endpoints and spatially supported palette hypotheses.
Test new independent assets, not these same examples as a fresh holdout.
