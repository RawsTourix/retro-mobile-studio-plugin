# H06 geometry and contour diagnostics

Measure native geometry before choosing stylistic adaptations. The analyzer does not find a semantic outline in an opaque image, resample, repair, thicken, sharpen or delete pixels. Foreground is an explicit alpha threshold (default >=1); an opaque image's silhouette is its entire canvas unless an independently annotated mask is supplied. Exact RGB clusters ignore alpha differences among selected pixels. Distinguish 4-neighbor and 8-neighbor connectivity; holes are enclosed 8-connected background components. Boundary length counts exposed 4-neighbor pixel edges, not stroke width. Symmetry is silhouette IoU under reflection around its bounding box, not visual symmetry of internal features.

## Measured baseline
The same 1516 raster files from the H06 baseline were re-read; each SHA-256 matched the prior local asset index. Same source groups and COMM mask hypothesis; web images use first frames. Counts below are descriptive, correlated animation frames are not independent designs.

| Group | Nonempty | Multiple 4-connected components | Multiple 8-connected components | Diagonal-only contacts present | Median same-RGB 4-connected clusters |
|---|---:|---:|---:|---:|---:|
| RM-37 mono <=24 |71|30|10|22|6|
| RM-37 indexed <=24 |94|6|5|2|8|
| RM-37 indexed 25–63 |114|13|13|4|187|
| RM-37 indexed >=64 |78|22|21|2|13|
| RM-37 mono >=64 |10|0|0|0|136.5|
| Mini |144|1|0|1|88|
| Silk |1000|43|37|29|160|

Five empty indexed small images excluded from nonempty statistics. The median per-image fraction of singleton exact-RGB clusters is 20% for small mono Nokia, 14.29% for small indexed Nokia, 58.48% Mini and 95.92% Silk. This is a cluster fraction, not a pixel fraction or a noise detector; exact colors and partial alpha conventions differ. In particular, do not remove singleton clusters or force orthogonal connection of diagonal strokes. Do not infer symmetry from a full rectangular alpha mask or measure contour thickness using boundary length. A legitimate small icon may contain separated elements.

## Geometry gate

```bash
python scripts/geometry_analysis.py measure icon.png
python scripts/geometry_analysis.py compare reference-mask.png candidate-mask.png --contract contract.json
```

Masks must be binary grayscale L PNG (0/255) on the same explicitly declared target canvas. No automatic alignment or scaling. The contract contains task-specific tolerances and manually annotated landmark pairs in target coordinates. Example (illustrative thresholds, not global defaults):

```json
{
  "min_iou": 0.85,
  "max_landmark_error": 1,
  "landmarks": [
    {"name": "left-eye", "reference_xy": [4, 6], "candidate_xy": [5, 6]}
  ]
}
```

IoU = intersection/union; missing/extra pixel counts and Euclidean landmark errors are reported separately. Empty masks do not pass. Even identical silhouettes may contain incorrect internal details: require landmark review and native-scale visual QA. A passing numerical gate is not visual acceptance. Do not claim an inferred mask is an original pixel grid. Record uncertain annotations and explicit target mapping before assessing candidates.

## Original RawsTourix WAP failure: verified prior experiment
The supplied previous experiment archive was reopened locally. The original generated JPEG SHA-256 matches element-map.json. The stored bounding rectangles are approximate annotations, not recovered native geometry. Using the rectified screen dimensions 368x426 as an approximate denominator for source-region sizes (raw source coordinates; proxy only) and the target 128x128, the cat changes from 76x61 source-region pixels to 16x12 target-region pixels: width share 20.65% to 12.50% (-39.47% relative), height share 14.32% to 9.38% (-34.53% relative). Rainbow/cloud relative width +0.81%, height -16.80%. The whole banner's width and height shares change by less than 1%. Thus a preserved banner envelope does not imply preserved sub-elements. This is a retrospective bounds audit, not a validated segmentation, strict expected target dimensions, or an IoU measurement. The source has no established coherent native grid; mapping a rectangular region to 128x128 necessarily involves an explicit layout decision. Do not copy the previous distortion. Use separately annotated geometry in a new candidate, with explicit aspect and layout decisions.

Eight synthetic tests passed locally. The exact analysis implementation was run across the full 1516-file corpus. The private input, crop comparison and per-asset measurements are not committed. The next phase must define the target mapping, annotate masks and landmarks from the actual reference, generate multiple candidates, and perform visual acceptance.
