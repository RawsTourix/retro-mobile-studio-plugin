---
name: pixel-art
description: "Draw or refine native-resolution icons, sprites, banners and GIFs for legacy phones."
---
# Pixel Art

Read ../../references/quality-contract.md before processing. Explicit user requirements take precedence. Use only requested assets and keep originals unchanged. Distinguish confirmed evidence, inference and artistic decisions. Never claim a physical-device test unless performed. Use the tool environment to run Python when available; otherwise provide the script and clearly mark unexecuted steps.

Read ../../references/pixel-art.md and the selected device profile. Determine target dimensions from layout budget, not invented native resolution. Create explicit palette and rows with one symbol per pixel; use `pixel-map` to generate PNG and `gif` for indexed GIF. Use transparency only when intended and keep opaque colors distinct from transparent index. For icons, prioritize silhouette, original stroke width, local clusters and purposeful intermediate colors. Never globally dilate outlines or smooth previews. Compare each icon separately and in context. Deliver native PNG/GIF, nearest-neighbor preview and source pixel maps or Python generator. For adaptation from a larger source, preserve a reconstruction master separately.

Run the shared CLI from the plugin root: `python scripts/retro.py --help`. See ../../references/tooling.md for commands and dependencies.

For miniature icons, read ../../references/historical/techniques.md (HIST-ICON-01, HIST-ICON-02, HIST-COLOR-01) and follow ../../references/historical/reconstruct-mini-icon.md. Use `python scripts/historical_sources.py --topic icons` from plugin root for source leads. Six attributed Silk web icons are bundled. Read ../../references/historical/atlas.md and generate a native sample atlas for the relevant category before drawing; do not claim to have inspected an unavailable sample.

For larger historical studies, see ../../references/historical/library.md. In a full repository checkout, prefer `library/historical`; in the portable plugin use an available external library. Search it with `scripts/reference_library.py search --library library/historical --query folder --size 14 12 --preview work/folder.png`. Do not download archives without user authorization; use the small bundled corpus if the optional library is unavailable. Web icons are not Nokia-native artwork.

Mobile research analogues with restricted rights are separate from reusable historical art. Consult ../../references/historical/mobile-research.md; never use noncommercial artwork as a default component or infer period palette authenticity from outline substitutes.

For small mobile pictograms and decorations, consult ../../references/historical/mobile-pictograms.md. Use `scripts/mobile_pictograms.py search --topic cat` or another relevant topic; results are links, not inspected graphics. Prefer actual lawfully available raster evidence for technique, and do not substitute vendor designs or assume their dates from archive names.

Read ../../references/historical/graphics-analysis.md for measured H06 baseline: select same-platform and native-size analogues before general historical web icons. Low color count is an initial candidate for tiny Nokia-style art, not an enforced limit. No automatic thickening or dithering. Quantitative metrics are diagnostics, not authenticity scores.

The measured geometry study finds diagonal-only contacts and singleton same-color clusters in genuine small Nokia resources. Preserve intentional details; do not use component filtering, contour thickening or forced orthogonal connectivity as default repair. See ../../references/historical/geometry-analysis.md.

For multi-band curves, measure a shared curve family and relative band thickness/order/endpoints before rasterization; do not draw each band independently by arbitrary column steps. For cloud-like objects, preserve observed lobe shapes and junctions, with explicit layer order. No forced symmetry, contour thickening, or automatic smoothing. Separate faithful reconstruction from simplified native-menu adaptation. See E04b user review in ../../references/historical/component-reconstruction.md.

`structured_reconstruction.py --kind rainbow` rasterizes a reviewed nested ellipse family and closed Bezier cloud path directly to a native binary-alpha grid. Inspect visible shape and band widths; a nested curve model is not evidence of exact source geometry. See ../../references/historical/structured-reconstruction.md.

Use `scripts/structure_fitting.py pattern` on verified native opaque regions to detect exact small repeating tiles or solid regions. Unknown/no exact repeat is a valid outcome. This is not automatic dither or gradient recognition. For parallel bands use distance-based levels; for closed shapes review inner-edge versus distance strokes. See ../../references/historical/structure-fitting.md.

For opaque rectangular regions, E06 compares constant, affine RGB and small repeated-tile hypotheses using training and validation pixel errors. Validation also selects the tile; periodicity is not proof of intentional dithering. See ../../references/historical/structural-evidence.md. Do not flatten complex color structures into one model when no fit passes.
