# H06: component reconstruction experiment E04

This is an explicit source-mask and target-canvas experiment, not native grid recovery. The input was the user's original generated handset JPEG (409x545, SHA-256 b1a0cfe3b9a34101f47e5c9ccffd8f51fbe539d1ce719fb57c5eed4fa3dbde08). The previous experiment metadata was reopened. The cat region [309,146,385,207) is 76x61. Its previous 16x12 target region changed aspect ratio by +7.02%. Choose 26x21 for the new isolated component: round(76*128/368)=26, round(61*26/76)=21. This is a width-derived, aspect-preserving design decision, not a recovered original grid or final page placement. The new canvas ratio differs by -0.63%.

The local binary source mask is manually annotated using visible ears, face, whiskers and feet; the face is not separated from background by a color key. The source mask is approximate, not ground truth. The palette is explicitly chosen from visible color families and mapped to RGB444-representable colors. The three automatic candidates use identical target dimensions and input palette. Center takes the source pixel at each target cell center. Area vote counts nearest-palette labels with exact integer overlap weights. Area mean averages RGB inside the source mask with exact overlap weights, then maps to the nearest palette color. Both area methods use >=50% mask coverage, therefore their IoU against that same projected mask is 1 by construction; do not rank them as validated reconstructions. All final pixels have binary alpha and explicit palette colors, with no interpolation at preview time. Mean-color sampling is a comparison candidate, not recommended smoothing of finished pixel art.

| Candidate | Mask IoU | Missing | Extra |
|---|---:|---:|---:|
| center | 0.9812834225 | 3 | 4 |
| area-vote | 1 | 0 | 0 |
| area-mean | 1 | 0 | 0 |
| manual grid trace | 0.9293193717 | 15 | 12 |

In the direct-sampling candidates the right ear/feet/eyes lose structure. The additional local manual grid trace uses explicit palette-index spans based on visual inspection of the source overlaid by the target grid. It retains two ears, two feet, three whiskers on each side and two eyes; it chooses a different pink shade from the automatic candidate palette. It is a human/agent-annotated artistic candidate, not an algorithmic recovery. Its silhouette differs from the approximate projected mask. It appears cleaner in the contact sheet, but user acceptance and final WML page placement are pending. Do not treat the metric or one example as proof of general fidelity. No automatic stroke thickening or connected-component cleanup. The private experiment archive retains source crop, mask, spec, candidate PNGs, script, traced pixel map and comparison. None of the user's artwork or source-derived bitmaps are committed.

## Reproduction

Provide an explicit binary L source mask and a JSON spec with target_size [width,height] and palette [[r,g,b],...]. Source and mask must share dimensions. Output directory must not exist.

```bash
python scripts/reconstruct_component.py --source crop.png --mask source-mask.png --spec spec.json --out-dir work/component
```

Compare candidates at native size and integer zoom. Record explicit source-to-target mapping and inspect key internal details. Where sampling fails, trace individual cells using an explicit pixel map, preserve edit provenance, and compare independently annotated landmarks. Do not silently alter target geometry. This CLI generates the three sampling variants only; the local trace is a separate explicit artistic step. It is not a complete automatic reconstruction engine.
