# Reference digitization and native page assembly

Two separate operations: reference analysis and explicit native-pixel assembly.
Never use a rectified photo or a resampled full-screen image as a finished master.

## 1. Prepare the reference

Keep user-provided inputs outside version control (work/ or assets/references/local/).
Measure source dimensions, screen corners, and local element boxes on the actual image.
Use the source or a rectified analysis frame with its measured aspect ratio.
Do not force a generated tall screen to a square. Rectification is optional and uses
the existing projective transform; the supplied corners are UL, UR, LR, LL.
All boxes are half-open [left, top, right, bottom] in the analysis frame.

Copy references/digitization.example.json, replace synthetic coordinates with measured
ones, and run:
```
python scripts/digitize_reference.py --input work/reference.png --spec work/spec.json --out-dir work/analysis
```
Outputs: reference-frame.png, individual crops, analysis.json with source hash,
transform, target dimensions and a per-region integer-grid diagnostic.
The detector is experimental; candidate grids are not proof of original pixel
dimensions. Abstention is valid. No auto-corner detection or segmentation.

## 2. Reconstruct individual elements

Use the crops, manual pixel maps, intentional palette choices and region-specific
analysis. Keep source geometry separate from target geometry. Record which pixels
or shapes are uncertain. Never automatically thicken outlines, sharpen, or apply
final-image interpolation. Text and icons should be separate where feasible.

## 3. Assemble a target page

Copy references/page-layout.example.json. Supply native-sized authored assets beside
the manifest. The example references an illustrative sprite path, not a bundled asset.
```
python scripts/render_page.py --layout work/layout.json --out-dir work/composed
```
Layer order is explicit; opaque-pixel overlap requires allow_overlap: true on the
later layer. Reject clipping, size mismatch, fractional placement, partial alpha,
absolute paths, traversal and symlinks. Native output and 4x nearest-neighbor preview
are separate. Background is opaque. Draft layers keep the result in draft status;
reviewed status is user/author-declared, not an automated aesthetic judgment.
The output is a static raster composition, not an HTML or WML emulator.

## Acceptance of the real reference

Private case: RawsTourix WAP, target 128 x 128. Measure screen proportions, header,
banner, rainbow, wordmarks, stars, heart, cat, subtitle, each of six menu icons and
labels, and footer. Use crops at their actual analysis sizes before adapting them.
Evaluate each component for silhouette, stroke width, relative placement, palette,
and native legibility; compare at 1x and integer zoom to earlier iterations.
The full page must be 128 x 128; actual WML content region is a distinct constraint.
No visual acceptance or real device compatibility is claimed by synthetic tests.
