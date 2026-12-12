# E05 — structure-specific fitting and native pattern evidence

This stage replaces object-specific assumptions with generic structural primitives. A region may contain several structures (bands, contours, text, repeating patterns, unclassified residuals). Object names do not determine the algorithm. Do not automatically classify a generated photo-like reference as a native bitmap. Preserve explicit source-to-target mapping and keep uncertain regions unclassified.

## Implemented primitives

- Parallel straight boundaries: estimate a common normal from within-group covariance and individual signed-distance levels.
- Concentric circular boundaries: solve a shared-center algebraic initialization and refine the geometric residual using bounded deterministic search. The radius of each boundary is fitted separately. This is a local optimization, not a proof of global optimality. Reject degenerate samples, unordered boundaries and fits above the stated maximum residual tolerance.
- Bands: render the region between adjacent fitted levels at target pixel centers. Width is constant in the continuous model (perpendicular distance or radius difference). Rasterized apparent widths can vary due to pixel quantization. Optional circle-sector clipping must be explicit. Do not assume all bands have equal widths, or replace arbitrary curves by circles.
- Closed annotated contour: even-odd fill at pixel centers; optional geometric-distance stroke or one inner edge pixel defined by exposed four-neighbor adjacency. This latter mode preserves the silhouette but can look thick at corners or narrow features; it is not an automatic repair rule. It neither fits splines nor guarantees a connected stroke for arbitrary shapes.
- Exact native pattern evidence: for a single opaque rectangular raster of at most 16384 pixels, search small repeating tiles, return a minimum-area exact tile, identify solid regions separately, otherwise abstain. Nonopaque regions abstain. At least two repeats along any varying dimension are required. This is not a general dither detector, and repeated colors do not establish intent. No native-grid recovery, noisy-image inference, gradient fitting or OCR is implemented.

## Reproduction

```bash
python scripts/structure_fitting.py bands --spec work/bands.json --out-dir work/bands-result
python scripts/structure_fitting.py contour --spec work/contour.json --out-dir work/contour-result
python scripts/structure_fitting.py pattern --image work/native-region.png
```

Band spec: target size, kind (line/circle), groups (ordered arrays of at least three [x,y] samples already in target coordinates for each boundary), tolerance in target pixels, optional min_width, one RGB color per interval, optional sector [start_deg,sweep_deg] in image coordinates. A fit that fails the residual gate writes a report but no raster. Invalid/degenerate inputs reject. Contour spec: size, explicitly closed points, fill, stroke, width, optional boundary_mode (distance/inner-edge). Use reviewed JSON only. No hidden alpha changes to approved components; use iterative_refinement.py for local revision acceptance.

## Real E05 trial

The earlier E04d candidate was rejected by the user because rainbow bands narrowed and the cloud remained distorted. Reopened original 78x86 rainbow crop and previous 27x30 raster. For this isolated experiment choose isotropic source-to-target scale 27/78 rather than independent horizontal/vertical stretch; canvas remains 27x30. Annotated seven outer and six inner boundary samples on the source crop. Circle fit in target coordinates: center (27.0202033,25.2889969), radii 24.2125509 and 15.3294057, total width 8.8831452 px, RMS residual 0.0957920 px, max 0.1978855 px on the same 13 samples, tolerance 1.25 px. These approximate manually selected annotations are not independent ground truth. The seven internal band widths use earlier relative fractions; no independent interior edge fit. Sector 180..270 degrees is explicit. The cloud uses manually sampled closed polygon, one-pixel inner-edge stroke, and prior colors, composited above the bands. Earlier distance-stroke candidate exhibited outline gaps; inner-edge mode removes uncolored exposed four-neighbor edges by definition but visual silhouette remains imperfect. No final artistic acceptance or exact native reconstruction claimed. Keep prior accepted cat unchanged.

Synthetic experiments exercised sloped bands, concentric rings and an exact checker tile; eight regression tests passed locally, including bad fit, unordered boundaries, degeneracy, nonperiodic and transparent negative controls. Exact local code/test Git blobs 51ad724f844b1255f23ca195b20bf06b32f1a9d9 and e0191fe4079d9c28a61332dc996c999fd9672989. Prior PR15 CI64 passed. Private annotations and source-derived artwork are excluded from Git.

## Next
Use multiple competing structural hypotheses rather than forcing one primitive. Add automatic region evidence extraction, independently measured inner boundaries, general offset curves and constrained contour fitting, approximate periodicity / dither versus smooth gradient discrimination, glyph recognition, and held-out shape evidence. Route unclassified structures to explicit pixel preservation, not invented geometry. Separate mathematical acceptance from native visual acceptance.
