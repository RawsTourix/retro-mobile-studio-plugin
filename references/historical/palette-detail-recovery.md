# E14 — Palette & Detail Recovery

E14 introduces two kinds of proposals, not a mandatory post-processing filter.
The native canvas and full uncropped observation are supplied. Neither source
palette nor semantic labels are given to the algorithm.

## Bounded independent channel noise

For integer nearest-neighbor enlargement, group observation samples by native
cell. Screen within-cell amplitude, phase bias and nearest-neighbor residual
correlation. These are heuristic tests, not a validated noise classifier.
Estimate a candidate amplitude A from interior RGB sample ranges (clipped
ranges only when insufficient interior samples exist). Test nearby amplitudes.

For uniformly distributed integer jitter in [-A,A] followed by RGB clipping,
each native channel c must satisfy:

    max(0, max(samples)-A) <= c <= min(255, min(samples)+A)

An infeasible candidate is rejected rather than silently clipping its residual.
For feasible c, zero and 255 have censored probabilities
(A-c+1)/(2A+1) and (A+c-254)/(2A+1), respectively. Unclipped samples
have probability 1/(2A+1). A channel's maximum-likelihood estimate uses
the appropriate endpoint of its feasible interval or its midpoint.

Pool cells only if their RGB interval boxes have a nonempty common intersection,
using deterministic frequency-ordered seeds; preserve a separate unpooled
candidate. Distinct feasible intervals cannot be merged. Close distinct
colors with overlapping intervals can remain ambiguous or be merged by a
proposal, so preserve unpooled alternatives. No fixed palette size. Score
noise proposals using negative log likelihood + 3 times distinct color count,
a heuristic description penalty, not a calibrated information criterion.
When noise screening and feasibility both pass, select this family provisionally;
otherwise use the general forward comparison family. This gate is imperfect.

## General palette hypotheses

Use a bounded bank of E12 sampling and E13 model-fitting candidates. For each,
create a separate conservative palette proposal using frequent colors from that
candidate only. Protect corroborated isolated pixels and local monotonic ramps;
require agreement from a second sampler before snapping nearby colors. Keep
the raw raster in the comparison bank. No neighborhood averaging or contour
replacement. These protection rules are incomplete: low-contrast detail and
unusual gradients can evade them. The second sampler sees the same observation.

Rank the general bank by E12 RGB+edge loss, keep near ties. The noise and
general families are not compared on a common calibrated likelihood. All
proposals use the full observation; scores are not independent validation.
No automatic acceptance. No proof of original colors or LCD origin.
No unknown-canvas, crop or continuous phase inference in this stage.

## CLI

    python scripts/palette_detail_recovery.py work/input.png --size 24 24 --out-dir work/e14

Outputs best-ranked and distinct candidate PNGs and a JSON report with all
scores, protected and changed pixel counts, hashes and noise diagnostics.
Private outputs remain local. Work budget follows E13; pooling is bounded.

## New J2ME benchmark (noncommercial research only)

Twelve native raster files from the separately licensed Lethal Metal snapshot.
Choose four each from three color-count strata (2–3, 4–12, >12), by fixed
SHA-256 ordering; verify source hashes and reject duplicate composited raster
bytes. Restrict dimensions to 6–48 per axis. Five observation profiles per
asset: clean, independent clipped jitter, JPEG, simulated LCD, fractional
bilinear/JPEG. Use known dimensions only, no original palette. Compare E12,
E13 and E14 on identical observations; assess native MAE, exact pixel fraction,
rare-color exact recall and color-edge F1, even for unreviewed proposals.

The collection is a later mirror of a modified 2005 open release, not verified
original commercial artwork. CC BY-NC-SA 4.0, Stefan Dicu (2024); original
Cyberninja artwork credited to Iulian Agapie. See mobile-research.md.
Benchmark code is generic, but this corpus is noncommercial research only.
No derived images or corpus bytes are added to the portable plugin. The
numerical benchmark requires the full repository checkout.
