# E16 — Spatially Adaptive Reconstruction & Structural Reasoning

E16 extends E15 with a provisional spatially varying corruption hypothesis.
It separates optical regions from native-art connected components. It does
not infer object names, replace shapes with templates, or prove geometry.

## Optical regions

Only complete integer-scaled supplied canvases (at least 3x per axis) are
eligible for spatial partition. Other observations fall back to E15 unchanged.
Within each native cell subtract its mean RGB; normalize by the mean with
a floor of 40. Average the signed phase residual over sufficiently bright
cells (at least 12). Compare adjacent rectangular regions by maximum
difference of phase signatures. Recursively test quarter, half and
three-quarter axis splits; threshold .075, minimum side 6 cells, depth 3,
maximum 8 leaves. Report all chosen splits. This is a deliberately limited
axis-aligned optical partition, not arbitrary-region segmentation.
Artwork, JPEG ringing and other effects can imitate phase contrasts.

No split means the E15 candidate is returned unchanged. With a split,
reconstruct each crop via E14, using its E12/E13 general model bank and
noise screening. For a general local family, compare the global anchor
crop and local candidate under the same selected local forward model.
Only choose the local raster if the local forward loss decreases. If a
feasible clipped-noise family is selected, retain its provisional
likelihood-ranked candidate rather than mixing incompatible loss scales.
The E15 anchor is always saved. JPEG block phase and blur interactions across
crop boundaries are not modeled; local observations are reused for scoring.
No whole-image objective comparing heterogeneous models has been calibrated.

## Structural reasoning

Reuse E06 structural_evidence and E07 spatial_regions to produce connected
components, exact contour roundtrip, bounds, adjacency and area. Exact
labels when <=256 colors; otherwise use up to 32 observed frequent colors,
leaving poorly matched/ambiguous pixels unknown. This is a partition of
provisional raster labels, not verified semantic objects. E05 exact_pattern
reports native repetition without imposing a repeating tile.

For local optical crops, E06 tests constant/affine/periodic models on
candidate pixels; passing hypotheses are rendered as separate native
proposals. E08 spatial_refinement supplies optional unknown-only labels
when there are <=1024 unknowns. Compare each proposal with the current
local raster under the same observation model. Protect isolated colors and
ramps using E14 detail_mask; keep noise-family result rather than applying
general loss to it. The structural tests fit the candidate, not independent
ground truth; gradients and fine details can still be ambiguous.
No automatic contour fitting to circles/lines, no object recognition,
no inferred dimensions, no geometry deformation.

## Diagnostic maps

Retain E15 disagreement and augment it by the channel difference between
the global anchor and the spatial candidate. Independently compute the
absolute signed mean residual per native cell/channel; max over channels
gives residual-bias.png. Persistent brightness or color discrepancy can
remain even when candidates agree. Clipping, compression and wrong models
can all contribute. This is not calibrated error probability. Fractional
grids omit the bias map; mixed-region model boundaries are approximate.
Threshold 4 in the benchmark is diagnostic only.

## Usage

    python scripts/spatial_adaptive_reconstruction.py work/input.png --size 24 24 --out-dir work/e16

Outputs provisional spatial-candidate.png, original global.png, local
crops, disagreement.png, residual-bias.png where applicable, and report.json.
New exclusive local directory; private images never added to runtime or Git.
The output remains an unreviewed candidate; inspect regions and global anchor.

## Benchmark

Four J2ME raster IDs selected by deterministic SHA-256 ordering excluding
E14/E15 IDs and exact composited-raster duplicates, source bytes verified.
Same noncommercial research-only source family, not independent provenance.
Four new procedural patterns: diagonal contours, low-contrast dither,
isolated marks, nonlinear ramp. Six profiles each: clean, clipped uniform
noise, JPEG, LCD, vertical half noise/LCD, horizontal quarter-offset
noise/LCD. Known dimensions. Compare E15 and E16, report actual native MAE,
exact/rare pixels, color-edge F1, changes, splits, wrong-pixel coverage by
disagreement and residual bias. No private WAP reference used in development.
Lethal Metal later mirror of modified 2005 release, CC BY-NC-SA 4.0,
Stefan Dicu (2024), original Cyberninja art credited to Iulian Agapie;
no derived images distributed.
