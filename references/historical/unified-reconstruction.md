# E15 — Unified Reconstruction & Hypothesis Arbitration

This stage exposes one interface for E10–E14 and explicit native raster
hypotheses authored with E05–E08. It does not implement automatic semantic
segmentation or reinterpret uncertain geometry as a verified native grid.

## Geometry

With a supplied native canvas, compare full, uncropped observations. Otherwise
report strict and periodic-edge lattice proposals, deduplicated by complete-cell
crop and size. Run reconstruction separately for each supported geometry.
Do not rank cropped candidates by raw error against different observation
extents. The optical dark-line lattice is reported separately, never directly
converted to an art grid. Periodic art may still fool the edge detector.
If no geometry is supported, abstain. Even a single candidate is unverified.
No fractional blind grid or missing outer-cell recovery.

## Arbitration on a common canvas

Collect E12 samples/models, E13 best and near candidates, and E14 general
near proposals. Deduplicate exact raster/model pairs and retain aliases.
Accept up to eight explicitly authored native rasters (e.g. an E05–E08
structural proposal), compared under the standard E12 models plus the best
E13 model. All candidates must have the same supplied native dimensions.
Rank general hypotheses by E12 RGB+edge loss, with 0.5 units near-tie margin.
This is an observation fit, not an independent validation.

If E14 finds a feasible clipped-uniform-noise hypothesis, keep that family
provisionally and retain all its feasible alternatives. Do not compare its
negative log likelihood numerically to a general RGB/edge loss. Preserve the
best general candidate and report cross-family disagreement separately.
The E14 classifier is heuristic; it does not identify mixed distortions
or establish the original noise distribution.

## Local fusion

On the general family only, fix the best observation model and evaluate
alternative rasters under that model. For 8x8 native blocks, propose exact
substitutions using local RGB residual estimates, up to 12 trials and six
distinct alternatives. Re-render the entire candidate and accept an edit
only if global E12 loss strictly decreases. Never interpolate or smooth
native pixels. Optional native lock mask prevents local substitutions that
would change locked pixels relative to the initial anchor (not a constraint
on the earlier global ranking). Store each accepted edit rectangle, source
raster hash, and before/after loss. This is bounded block arbitration, not
object-aware segmentation or a spatially varying corruption model. Do not
assume lower observation loss implies lower native reconstruction error.

## Disagreement maps

For each native pixel, compute the largest RGB channel range over the declared
near candidate set (including the edited result if applicable). Output an
8-bit grayscale map, 0 = identical candidate RGB, 255 = maximal possible
channel range. Separate cross-family map includes the best general raster
when the noise route wins. Report count of nonzero pixels and 8x8 tile bounds.
A zero map is NOT a guarantee of correctness: all candidates may share the
same error. Maps do not compare different geometries and are not probabilities.
Save evaluated distinct rasters, reports and near alternatives locally.
The final status is unreviewed_candidate, never a visual acceptance verdict.

## Usage

    python scripts/unified_reconstruction.py work/reference.png --size 24 24 --out-dir work/e15
    python scripts/unified_reconstruction.py work/reference.png --out-dir work/e15-blind
    python scripts/unified_reconstruction.py work/reference.png --size 24 24 --candidate work/structure.png --lock-mask work/lock.png --out-dir work/e15-structure

Optional --no-fusion disables local substitutions. Native lock mask nonzero
pixels protect against local substitutions only. Output directories are
exclusive and source-derived artifacts stay outside the repository or in work/.
Use supplied size and scoped crops when the bounded work budget rejects an input.

## Benchmark

Six new Lethal Metal raster IDs selected by fixed SHA-256 ordering from three
palette-size strata; exclude E14 IDs and exact composited-raster duplicates,
verify source hashes. Four new synthetic patterns: dither/ramp, thin shapes,
rare accents, mixed structure. Six profiles per raster: clean, clipped noise,
JPEG, LCD, fractional resize/JPEG, and spatially mixed noise/LCD. Compare E12,
E13, E14 and E15 on the same observations with known canvas; report MAE, exact
pixels, rare-color recall, edge F1, number of accepted local edits and coverage
of actual wrong pixels by the disagreement map. Truth used only for evaluation.
The mixed profile intentionally exceeds the single-global-model assumption.
Historical IDs are new but source family is shared with E14; not an independent
provenance holdout. Lethal Metal is the later mirror of modified 2005 release,
not verified original commercial sprites. Noncommercial research only:
CC BY-NC-SA 4.0, Stefan Dicu (2024), original Cyberninja art credited to Iulian
Agapie. No derived images distributed. Benchmark requires repository data.
