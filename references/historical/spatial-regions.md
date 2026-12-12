# E07 — spatial regions and lossless grid boundaries

Consumes the E06 JSON color-label map (source coordinates, not recovered native coordinates). Partition into four-connected equal-label components including unknown (-1). Preserve every label, assign stable row-major region IDs, measure half-open bounds, area, canvas contact, shared four-neighbor edge counts. Record adjacent known labels for unknown components; do not fill or merge them. Unknown conflates uncertain and nonopaque input in E06, so never infer transparency or occlusion from this label.

For each component construct directed unit pixel-cell edges with foreground on the right in image coordinates. Traverse closed boundary walks with deterministic right-turn priority at corner contacts. Walks may touch or revisit vertices; they are not necessarily simple polygons. Record signed doubled area, check the sum equals twice the pixel count, and independently scan-convert with even-odd crossings at cell centers. Reject if reconstructed cell set differs. This preserves holes and narrow features without smoothing, thickening or deleting pixels. The graph captures observed adjacency, not semantic containment, depth, layer order or object identity.

```bash
python scripts/structural_evidence.py work/region.png --palette work/palette.json --out-dir work/evidence
python scripts/spatial_regions.py --evidence work/evidence/report.json --out-dir work/regions
```

Output regions.json includes input evidence SHA-256, label palette, region ID map, boundaries, adjacency counts and unknown count. regions.png uses pseudocolors per known region and gray for all unknowns. It is not reconstructed art. No automatic merge, denoising, semantic segmentation, inferred hidden contours or OCR. Keep source-derived files local.

## Real and synthetic acceptance

Reopened the exact E06 experiment-report.json (SHA-256 46e4155dc3c15b208e1760b1da1ad556e82c3707a500dff4a3744e1b2f43a073), replayed both source-scale label maps unchanged.

| Crop | Total regions | Known | Unknown | Unknown pixels | Adjacency pairs | Single-pixel known |
|---|---:|---:|---:|---:|---:|---:|
| Rainbow/cloud |1600|1016|584|2429|3408|602|
| WAP |252|17|235|716|410|3|

All contours round-trip. The severe fragmentation of the rainbow palette labels is evidence that a direct contour fit is not justified yet. There are 70 enclosed unknown regions touching only one known label (118 pixels) in the rainbow map and 95 (243 pixels) in WAP. These are possible review candidates only; enclosure does not prove the intended color. No pixels are filled. No new artistic candidate was generated. Previous rejected cloud remains rejected, approved cat unchanged.

Native corpus check: re-read 372 PNGs from prior private RM-37 display ZIP, exact E06 labeling, then E07 segmentation. All 621692 labels round-trip, 99789 regions (98936 known / 853 unknown), 214320 adjacency pairs, 100928 closed boundary walks, zero failures. This tests grid representation under the prior mask hypothesis, not artistic classification or real handset presentation. Eight local regression tests include ring, diagonal separation, unknown gap, pinched contour, deterministic output and 100 seeded random ternary maps. Exact Git blobs fc483428ca2a151a79d65b57e05f526749651f8d (module) and 027342c84a80b512aa29513271ec609a6c580e90 (tests) match local tested files. Previous CI66 succeeded. Private art and reports excluded.

Next: source-aware spatial label refinement with explicit uncertainty, preserve real small details, compare independently held-out boundary evidence, and support competing local structure hypotheses. Do not equate connected regions with objects or automatically reconstruct arbitrary unseen shapes. No source-native grid recovery or visual acceptance claimed.
