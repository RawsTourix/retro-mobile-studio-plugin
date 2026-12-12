# E09 — known-original reconstruction benchmark

This benchmark evaluates pixel sampling baselines, not automatic scene recognition or blind restoration. It explicitly supplies the native target size and complete axis-aligned observation extent. All images are composited on white RGB before generating observations, including partial alpha web icons and the RM-37 mask-hypothesis export. Alpha recovery is not evaluated. No reference image is modified in place. Synthetic LCD lines are not a measured optical model of any particular handset.

## Corruption profiles

- clean5: exact nearest-neighbor 5x enlargement (identity control).
- noise5: same 5x enlargement; independent seeded integer channel jitter +/-12, clipped to RGB.
- jpeg5: 5x enlargement then JPEG quality 55, 4:2:0.
- lcd5: 5x enlargement, every fifth row or column darkened by multiplying by 0.72, Gaussian blur sigma 0.65, JPEG quality 60, 4:2:0.
- fractional: 3.4x rounded output extent with bilinear interpolation and JPEG quality 60.
- undersampled: 0.75x rounded extent, box resampling, irreversible loss of information.

Noise seeds derive from SHA-256 of asset ID and profile. Pillow encoder/resampler versions can affect exact reproduction across environments. Four candidates: center nearest neighbor, BOX area resampling, 3x3 median filter on observation followed by center sampling, and core-mean (five nearest samples at cell center and +/-0.2 cell pitch along x/y, averaged and rounded). These are baselines, not instructions to filter final pixel art. If the observation has fewer pixels than native output, sampling cannot create missing information; sample footprints may mix source cells.

Compare raw RGB (no supplied palette) and oracle palette (all actual original composited RGB colors, <=256). Oracle is privileged information, not a discovered palette and not a theoretical upper bound on all possible reconstruction methods. Exact RGB nearest-palette projection preserves already exact colors and resolves ties in lexicographic RGB order. An initial experiment using Pillow's generic fixed-palette quantization did not preserve all exact source colors even in the clean control; it was replaced by exact nearest RGB search and all results rerun. The original quantizer results are not the final benchmark. This is a correctness fix, not candidate tuning.

Metrics: exact RGB per target pixel, mean of per-image exact fractions (equal image weight), pooled exact fraction, per-channel mean absolute error in RGB units, exact recall on rare-color pixels (source colors with count <= max(1, 2% of image pixels)), and F1 of observed horizontal/vertical unequal-RGB edges. Rare color is a proxy for some small details, not a semantic detail detector. Edge F1 treats any color change as an edge and does not establish outline accuracy or perceptual quality. No automatic alignment is permitted. Aggregate counts retain denominators; missing denominators yield null. Large images dominate pooled metrics; use equal-image and per-stratum results too.

## Measured baseline

72 assets, 3456 combinations (6 profiles x 4 samplers x 2 palette modes per asset). Fixed deterministic selection by ascending SHA-256 of "E09-fixed-v1:"+ID, 8 from each of five RM-37 mode/size strata (40 of 372 total), 12 each of Mini and Silk (24 of 1144 total), and eight independent synthetic fixtures. Nokia IDs used for selection are rgba/NNNN.png paths from prior private display ZIP; web IDs from the historical-library-ci52 index. Size groups: max side <=24, 25..63, >=64; mode 05 or 83. Both ZIP CRCs and selected dimensions checked; web source bytes also checked against index SHA-256. This is a small stratified convenience sample, not the full corpus; related animation frames may be correlated. All 72 composited images have <=256 colors. Real source IDs, per-asset reports and artwork remain local.

Mean per-asset exact RGB (%) with privileged original palette:

| Profile | Center | Area | Median-center | Core-mean |
|---|---:|---:|---:|---:|
| clean5 |100|100|100|100|
| noise5 |83.09|91.90|89.00|88.08|
| jpeg5 |84.64|85.34|86.73|86.76|
| lcd5 |80.75|58.77|72.72|77.06|
| fractional |76.84|71.26|74.12|74.28|
| undersampled |74.53|74.53|62.60|74.51|

No-palette mean exact RGB for the best corresponding oracle method: clean 100%; noise/area 0.49%; jpeg/core-mean 31.37%; lcd/center 19.43%; fractional/center 26.68%; undersampled/area 66.80%. The raw RGB error can still be small when exact matches are rare (noise/area pooled MAE 2.59). Do not equate an inexact color with a destroyed silhouette. LCD/center oracle pooled rare-color recall 69.25%, edge F1 87.92%; undersampled/area oracle rare-color recall 41.94%, edge F1 69.28%. Median-center undersampled rare-color recall only 18.43%. These results do not justify universal filtering, forcing the original palette, or choosing a sampler using unavailable ground truth. Profile-dependent selection and unknown palette/grid estimation must be evaluated on separate held-out assets and perturbations. This benchmark has not tested E06/E08 semantic or spatial refinement end to end.

## Running

```bash
python scripts/reconstruction_benchmark.py --out-dir work/benchmark-synthetic
python scripts/reconstruction_benchmark.py --input-dir work/native-pngs --out-dir work/benchmark-local
```

No input directory is required for eight synthetic fixtures (thin diagonal and rare pixel, ring, bands, checker, Bayer-like varying density, glyphs, gradient, mixed). Optional native PNG directory, each single-frame and <=128x128. Output JSON reports all cases and aggregates. For the measured 72-asset experiment a separate private driver selects the two local archives and calls the same evaluate/aggregate functions; it is included in the local experiment ZIP. The generic CLI does not claim automatic corpus acquisition. Nine local regression tests passed, exact module/test blobs 8211ee5e261acec978f3555fb625a92ba5c355fc and 883675609b31e757cf990d744f4605950801c8b2. Prior E08 CI68 success. No proprietary artwork or private reports in public Git. Next: blind grid/palette hypotheses, source corruption diagnostics and model selection, including unknown extent, phase and uncertainty; evaluate on independent held-out mixed structures before retrying the rejected real WAP components.
