# Historical Graphics Analysis — H06 baseline

## Reproducible evidence
The initial raster study used 372 distinct RM-37 4.40 raster/mask tuples from the real-file accepted CI52 display export (COMM scheme, explicit mask=1 opaque hypothesis) and 1144 original web icons from Actions artifact 16557923728 (1000 Silk PNG and 144 Mini GIF). All web file hashes match its index. The Nokia export was previously checked pixel-for-pixel against the independent decoder. The analyzer checks dimensions, inventory and reference consistency, not independent firmware provenance. The study does not include the separate BDF, tilesheet, J2ME or link-only corpora yet. No proprietary artwork or per-asset Nokia data is committed.

| Native group (max side) | n | Median visible RGB colors | Min–max colors | Median visible fraction | Partial alpha assets |
| --- | ---: | ---: | ---: | ---: | ---: |
| RM-37 mono <=24 | 71 | 2 | 1–2 | 45.1% | 0 |
| RM-37 indexed <=24 | 99 | 2 | 0–10 | 54.7% | 0 |
| RM-37 indexed 25–63 | 114 | 22.5 | 1–50 | 100% | 0 |
| RM-37 indexed >=64 | 78 | 9 | 1–62 | 99.7% | 0 |
| RM-37 mono >=64 | 10 | 2 | 2–2 | 100% | 0 |
| Mini | 144 | 31 | 11–127 | 92.6% | 0 |
| Silk | 1000 | 130 | 1–226 | 73.0% | 972 |

The small indexed group contains five fully transparent rasters under the mask hypothesis. Among the 94 nonempty rasters, 85 have <=4 visible RGB colors and 93 have <=8. All 367 nonempty Nokia rasters in the sample use only RGB444-representable colors in the selected preview. This is not a device limit for externally supplied GIFs. The 13 startup frames use 17–62 visible colors; exact alternating two-color opaque 2x2 blocks occur in 0.73–2.91% of eligible blocks. Such patterns are indicators, not proof of dithering; animation frames are correlated. Large groups include narrow/tall sprites and backgrounds, not exclusively fullscreen photos. A high or low metric is never an authenticity score.

## Practical rules, separated from evidence

- H06-01: prioritize same platform, native dimensions, semantic role, then era. For a small Nokia-inspired icon, start by examining native Nokia references; use web sources as supplementary examples. Preserve source geometry.
- H06-02: begin small-icon reconstruction with a few intentional shades (e.g. 2–4 as an initial candidate, not a limit). Add colors if required for faithful shape, semantics or the specific reference. Do not force a richly shaded banner or photo into an icon palette.
- H06-03: preserve actual native bitmap boundaries and alpha. For GIF export, choose an explicit binary transparency strategy; never erase white by color key when a mask is present. The absence of partial alpha in these Nokia exports reflects the assumed stored mask composition, not universal renderer capability. Silk's partial alpha requires explicit adaptation, never automatic thresholding of every image.
- H06-04: RGB444/PALE is a style candidate for RM-37-like system art, not a universal WAP requirement. Compare quantized alternatives to the reference; report lost detail. Preserve the selected scheme in provenance.
- H06-05: compare intentional small clusters, silhouette and one-pixel details at native scale and integer zoom. No automatic thickening, sharpening, smoothing, or mandatory dithering. Alternating 2x2 frequency is a diagnostic only. Native geometry and visual QA remain the acceptance gate.
- H06-06: retain separate measurements per role and collection; do not pool related animation frames as independent artistic examples or infer contour thickness from adjacency statistics. Use the native D4_FONT raster study for typography, not a substitute desktop font without checking.

## CLI

```bash
python scripts/graphics_analysis.py --nokia-display work/rm37/display --web-library-zip work/historical-library.zip --out-dir work/graphics-analysis
```

Writes summary.json and private-assets.json. Inputs can be selected separately. Metrics include visible RGB count, alpha bounds/coverage, partial alpha, RGB444 representability, proportion of differing fully opaque horizontal/vertical neighbor pairs, and exact alternating 2x2 opaque pattern fraction. Denominators are explicit, with null when no eligible pair/block exists. This measures local patterns, not stroke thickness or perceptual fidelity. Do not publish private per-asset reports, previews or firmware-derived resources. Source images remain unchanged.

Exact analysis script Git blob 73e1e3299336f658c4beeb421e38ae174b236934 ran on both real sources; seven synthetic regression tests passed locally. Next: landmark-aware geometry contracts, contour/cluster measurements and candidate comparisons on the original WAP reference. No visual reconstruction acceptance claimed yet.
