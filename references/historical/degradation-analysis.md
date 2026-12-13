# E11 — degradation analysis: periodic edge and dark-line evidence

This diagnostic is separate from the strict E10 integer edge-lattice detector. It reports possible periods and phases, not native image dimensions or accepted reconstruction. It does not alter observations. Single-frame opaque input, at most two million pixels; integer axis-aligned periods 2..32 by default, maximum 64. Fractional scale, perspective, optical point-spread function estimation, actual noise inversion and source alpha are not implemented.

## Evidence and model selection

For each axis use two different one-dimensional profiles:
- Edge evidence: mean max-channel distance between adjacent pixels (existing grid.edge_profiles). Index i is the edge between i-1 and i.
- Dark-line evidence: mean positive luminance valley, max(0, min(left,right)-center), along each axis. Index i refers to a sampled pixel, not an edge. This can respond to display gaps, but also to intentional dark lines in artwork.

For each integer period p with at least six nominal cycles, divide profile samples by alternating cycle parity and phase. Require at least two observations of every phase in both folds. Estimate phase means from one fold, then predict the other; evaluate both directions. Score is the smaller relative squared-error reduction over a constant predictor. Both folds must have the same peak phase, minimum peak-minus-mean contrast (2 RGB units for edge or 0.8 luminance units for dark), and score >=0.30. Consider periods within 0.08 of the best score, prefer the shortest if near alternatives are compatible multiples with matching phase, otherwise abstain as ambiguous. These fixed thresholds are heuristic, not calibrated probabilities. Fold results also choose the period, so they are not independent final validation. The peak can identify a harmonic or artwork structure rather than the source grid. Return joint x/y candidates only when both corresponding axis estimates exist; report the alternatives independently. No automatic grid-based downsampling is performed.

```bash
python scripts/degradation_analysis.py work/observation.png --max-pitch 32 --output work/degradation.json
```

The JSON stores both joint hypotheses, axis candidates, scores, contrasts, alternatives and source SHA-256. Missing hypotheses are null. Do not replace grid.py or adaptive_reconstruction.py automatically, infer a native size from a dark-line period, or interpret disagreement as a defect that should be smoothed away.

## E11 held-out evaluation

Exclude all 90 distinct real asset IDs of E09/E10. Select three remaining IDs from each available mode/size stratum or web collection by SHA-256 of E11-independent-v1:<ID>. 12 Nokia and six web assets (three each Mini and Silk); no remaining large mono Nokia assets. ZIP CRC checks, Nokia dimensions and web indexed SHA-256 checks pass. Original images composited on white; some Nokia rasters are narrow or nearly uniform. Asset IDs are disjoint, but related animation frames may be correlated. Same broad corruption families as E09/E10 with changed parameters; not a new independent family or a measured physical LCD.

For each of 18 assets, enlarge nearest-neighbor by x4/y6 and crop (left=1, top=2, right=1, bottom=1 observation pixels) after distortion. True pitch [4,6], phase [3,4]. Profiles: clean crop, noise crop (seeded independent RGB channel jitter +/-18), JPEG crop (quality 48, 4:2:0), LCD crop (multiply each fourth column/sixth row by 0.68, blur radius 0.5, JPEG quality 70, 4:2:0). Additional fractional profile: x3.7/y4.4 rounded extent bilinear and JPEG quality 65; no exact integer pitch expected. Report any non-null nonmatching candidate as other, not correct. No parameters tuned on these 18 IDs after evaluation. The new thresholds were developed using separate synthetic examples.

| Profile | Strict correct / other / abstain | Periodic edge correct / other / abstain | Dark line matching / other / abstain |
|---|---:|---:|---:|
| clean-crop |15/1/2|12/3/3|0/0/18|
| noise-crop |0/0/18|12/3/3|0/0/18|
| jpeg-crop |2/0/16|10/3/5|0/0/18|
| lcd-crop |0/0/18|13/2/3|15/2/1|
| fractional |0/0/18|0/0/18|0/0/18|

On LCD, both new hypotheses agree with true pitch/phase in 12 cases, with no incorrect exact agreement on this limited sample. This is retrospective observation, not validation of an automatic arbitration rule. On clean crops the strict detector is better, and the relaxed detector increases false hypotheses. Dark-line evidence is not proof of native art grid even when it matches an artificial corruption's coordinates.

Additional negative controls: four constant-color variants, four runs of the same affine gradient, four seeded independent RGB-noise images: neither joint model emitted a candidate (12/12 runs). Four runs of the same intentionally periodic native pattern (dark rows/columns every six pixels) yielded both joint hypotheses (4/4). Repetition alone cannot distinguish native artwork from a simulated LCD. The duplicate gradient/pattern runs are not independent samples. This is a critical counterexample, not an error-free benchmark. No final raster comparison, recovered palette, semantic recognition or WAP artistic acceptance claimed.

Nine unit tests pass locally, exact module/test Git blobs 29840d8df6d4fbb617cd330aaf32087c1d666ea4 and e7622deadf5664234ab70d0958ed88a1704a7901. Previous CI70 succeeded. Private source graphics, reports and atlas excluded from Git.

Next: use competing observation models (art edges, optical grid, compression, fractional sampling), forward-render candidate native images to observation space, evaluate withheld observations and native pattern negative controls; arbitrate only with sufficient evidence. Do not choose a model using the unknown original. Keep a structural-reconstruction branch for generated references with no established source grid.
