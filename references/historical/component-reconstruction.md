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

## E04b: three additional component trials (2026-12-11)

User explicitly approved cat comparison candidate 6 as a worthy result; this is artistic feedback on that isolated component, not full-page acceptance. The same verified original JPEG was cropped again. Three distinct component classes were tested on explicit aspect-preserving target canvases (width scale approximately 128/368, rounded). Folder source [40,298,79,326), 39x28 -> 14x10; rainbow/cloud [16,104,94,190), 78x86 -> 27x30; WAP lettering [152,139,251,174), 99x35 -> 34x12. Absolute aspect deviations 0.51%, 0.77%, 0.17% respectively. These are local crop-derived choices, not confirmed final page placements or recovered native grids.

Each trial compares center, area-vote, area-mean and manually specified trace with the same explicit palette. Folder and rainbow masks use approximate source-coordinate polygons. The WAP source mask uses a fixed blue selection (B-R >= 30, R <=155, G <=190) and is noisy; it is not glyph ground truth. Folder trace uses row maps, rainbow trace uses manually measured column limits and band assignment plus a one-pixel cloud outline, WAP uses explicit glyph spans (no font substitution). This is manual/agent artistic intervention, not automatic reconstruction. No automatic dilation, smoothing or stroke repair. Palette counts below refer to visible RGB colors.

| Component | Center IoU | Area vote/mean IoU | Trace IoU | Trace colors |
|---|---:|---:|---:|---:|
| Folder | 97.06% | 100% | 86.73% | 5 |
| Rainbow/cloud | 98.56% | 100% | 92.94% | 10 |
| WAP | 92.20% | 100% | 71.19% | 3 |

Area IoU is again by construction. Trace IoU is a diagnostic against approximate projected masks, not independent fidelity; WAP requires further shape review. Three trace PNGs were converted to GIF with explicit transparent index and palette; reopening verified every alpha value and all visible RGB pixels (hidden RGB irrelevant). Actual WML browser/device acceptance remains untested. Local ZIP contains the source crops, masks, candidate PNGs, trace maps, GIFs, report, comparison and reproducible Python driver. Private images and derived pixel maps remain local. User review of the three new traces remains pending. CI59 at cfc75542fdef862f635011ee306dae90e28f749d passed before this documentation-only update.


## E04b user review — 2026-12-12

The three new traces are NOT accepted as faithful reconstructions. User feedback: the folder is relatively acceptable but standardized and smaller; this may be appropriate as a separate 128x128 menu adaptation. Rainbow bands have crooked left edges; cloud side contour is crooked. WAP looks cartoonish; recognize the text first and reconstruct as typography. The previously accepted cat candidate 6 remains unchanged.

Reopened the actual E04b ZIP/report and comparison. Trace canvas/visible alpha bounds (exclusive end): folder 14x10 / [1,0,14,10), rainbow 27x30 / [0,0,27,29), WAP 34x12 / [0,0,33,11). Canvas aspect agreement alone does not establish object size fidelity. Existing width-derived sizing is an experiment decision, not ground truth. Do not infer the desired larger folder size from the feedback.

### Required routing before the next trial
1. Transcribe all readable lettering first, including custom wordmarks; label text vs bitmap lettering vs other graphic. Route WAP to bitmap-typography. Compare glyphs W, A, P separately, establish baseline, cap height, per-glyph width, counter shapes, stem weights, spacing and terminal shapes against source. Compare plausible bold rounded typefaces or construct source-constrained glyphs; no generic cartoon glyph substitution. Keep wordmark geometry and native browser text separate.
2. Distinguish regular object geometry, decorative curves and organic sprites. Folder: annotate tab position/height, corners, body edge lengths, outline width, tonal regions and actual visible bounds. Preserve source-relative footprint and individual character; a simplified menu-size icon must be separately named adaptation, not the faithful reconstruction.
3. Rainbow: fit a common measured curve family to source band boundaries, compare projected band spacing, thickness, end positions and pixel step continuity. Keep band boundaries ordered, avoid independent jagged column decisions; no forced perfect circle or equal bands unless evidence supports it. Cloud: model separate lobes and their junctions, preserve source silhouette and verify side contour; compose rainbow and cloud with an explicit overlap order. Rasterize once to the target grid with no final antialiasing, sharpening or thickening. Review any local cell corrections explicitly.
4. Record reconstruction vs adaptation, source and target object bounds (not just canvas), component role and target mapping before output. Review crop, overlay, native and integer-zoom render. Keep rejected candidates as failures; do not change approved cat. No overall page acceptance until component review.

These are procedural requirements, not implemented curve-fitting or glyph-recognition tools. Next experiment should isolate structural-curve and text-specific approaches, then seek visual review.
