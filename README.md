# Retro Mobile Studio

*Modern tools. Classic devices. Authentic pixels.*

A modular agent plugin for authentic retro mobile graphics, pixel art, image reconstruction, bitmap typography, and WAP development. Initial target: Nokia 6610i (RM-37).

## Status
Version 0.3.0 — drawing-first integration candidate. Six skills share offline Python utilities. No hosted MCP server is required. The device-specific browser viewport and real handset compatibility still require verification. This public source version excludes private reference images and personal metadata.

## Start here

Read [Studio workflow](references/studio-workflow.md). The agent studies actual native samples, draws on the requested grid, adapts the composition deliberately, and performs visual QA. The full reconstruction engine is optional.

```sh
python scripts/studio_study.py --query folder --size 13 11 --focus shape --out-dir work/folder-study
```

Open the generated atlas and study report; use the examples as technique guidance, not replacement artwork. The portable package now contains the reviewed public library (1144 icons, six BDF fonts, two tilesheets). Private RM-37 resources and noncommercial research corpora remain separate.

## Skills
- Image Reconstruction — geometry, element maps and candidate pixel grids.
- Pixel Art — native pixel maps and indexed GIFs.
- Bitmap Typography — glyphs, spacing and legibility.
- Device Research — source-backed profiles and provenance.
- WAP Development — WML and download assets.
- Visual QA — exact comparisons and optional HTML mockups.

## Local development
Requires Python 3.10+.
```sh
python -m pip install -r requirements.txt
python scripts/retro.py --help
python -m unittest discover -s tests -v
```
Optional browser rendering: `python -m pip install -r requirements-browser.txt`, then `python -m playwright install chromium`. Set `RETRO_TEST_BROWSER=1` and run the tests. HTML is a mockup, not a WML emulator.

## Build a plugin archive
```sh
python scripts/build_plugin.py --output dist/retro-mobile-studio-0.3.0.zip
```
The builder validates manifest parity and uses an explicit public-file allowlist. ZIP entries are sorted, stored uncompressed, and have fixed timestamps and permissions; the same source bytes produce the same archive bytes. No local references, tests, caches, credentials, or arbitrary unlisted files are included. Public library files are included only from pinned reviewed indexes and checked byte hashes. An archive is a release candidate, not evidence of successful installation. See [build and CI](docs/build.md).

See [tooling](references/tooling.md), [architecture](docs/architecture.md), [roadmap](docs/roadmap.md), [quality contract](references/quality-contract.md) and [historical sources](references/sources.md). The portable plugin manifest is `plugin.json`; the compatibility manifest is `.codex-plugin/plugin.json`.

## Rights
No proprietary Nokia firmware is distributed. The reviewed historical graphics and fonts are distributed with original attribution and license evidence; noncommercial research is excluded from the portable package. Upstream projects are linked as methodological inspiration, not vendored. A public repository does not itself grant a license; licensing is pending maintainer selection.

## Experimental pixel-grid analysis
Run `python scripts/grid.py crop.png --output grid-report.json` to inspect candidate integer lattices on axis-aligned enlarged pixel art. See [scope and limitations](references/grid-analysis.md). This is not a native-resolution recovery guarantee.

## Structural reference digitization
The analysis stage preserves measured reference geometry, produces region crops and reports; the separate native composition stage assembles authored sprites without resampling. See [reference digitization](references/reference-digitization.md). The real WAP design remains a private acceptance case, not a distributed fixture.

## Historical knowledge (H01–H02)
The [source catalog](references/historical/sources.json) distinguishes period sources, later portfolios, modern supplements, and unavailable leads. [Technique cards](references/historical/techniques.md) and the [miniature icon recipe](references/historical/reconstruct-mini-icon.md) connect evidence to concrete reconstruction decisions. Query `python scripts/historical_sources.py --topic icons --topic folder`. Catalog links do not grant redistribution permission; the initial six attributed Silk PNGs are separately bundled. Automated geometry and visual QA remain future work.

## Historical raster atlas (H03–H05 initial slice)
`python scripts/historical_atlas.py --out-dir work/silk-atlas` materializes six unchanged historical PNGs and an attributed visual atlas. Use `--category folder --size 14 12` for a focused study. See [atlas documentation](references/historical/atlas.md). These are historical web icons, not original Nokia firmware graphics.

## Extended reference library
The optional [reference library](references/historical/library.md) builds complete pinned Silk and Mini collections, indexes native pixel metrics and creates focused contact sheets. The full reviewed public corpus is now included in the integration candidate; older builds used a separate data artifact. `references/historical/collections.json` distinguishes these packs from mobile research links with unresolved rights.

The permanent historical corpus lives in [`library/historical/`](library/historical/) (1144 unchanged original files, index, licenses and attribution); an Actions artifact is not its canonical storage. The integration candidate includes this corpus and retains the compact fallback.

## Extended typography and game-art reference families
See [extended library](references/historical/extended-library.md): six historical X11 bitmap font variants and two 2009 CC0 tilesheets, with a dedicated extended index once materialized in Git. Mobile research leads remain separate from distributable assets.

## Mobile research corpus
A separate [J2ME research collection](references/historical/mobile-research.md) preserves the pinned Lethal Metal open-release derivative under CC BY-NC-SA 4.0. Its permanent path is `library/historical/research-only/lethalmetal/` after verified materialization. It is not Nokia firmware, not confirmed original commercial artwork and not part of the runtime ZIP.

## Japanese mobile pictogram research
[Provider and pictogram catalog](references/historical/mobile-pictograms.md): 38 motif-level research leads and five collection records, including Openwave WAP browser charts. Offline metadata search and explicit local raster indexing preserve source identity and decoded frame timing without redistribution. No vendor image bytes are bundled.

## Nokia RM-37 offline research
[RM-37 source and tool register](references/historical/nokia-rm37.md) and `scripts/nokia_firmware_scan.py` provide read-only signature diagnostics and validated standard PNG/GIF carving. No firmware or device-specific assets are bundled; actual user-supplied RM-37 4.40 PPM has been inspected locally. The new `scripts/rm37_ppm.py` validates the observed section layout and identifies candidate bitmap planes; full color/glyph decoding is pending.

## Historical Graphics Analysis
[H06 empirical baseline](references/historical/graphics-analysis.md) compares 1516 real native raster resources and documents evidence-informed design rules. `scripts/graphics_analysis.py` computes descriptive metrics without modifying artwork or claiming automatic authenticity. Firmware-derived per-asset reports remain local.

[H06 geometry diagnostics](references/historical/geometry-analysis.md) adds native connectivity, silhouette symmetry, exact-color clusters and explicit-mask/landmark comparisons. No inferred segmentation, resizing or automatic authenticity claim.

[Component reconstruction E04](references/historical/component-reconstruction.md) compares three deterministic sampling methods and a separate explicit manual grid trace. The tool generates candidates rather than claiming automatic faithful pixel-art reconstruction.

[Structured reconstruction E04c](references/historical/structured-reconstruction.md) adds explicit nested curve, font-glyph and per-glyph outline rasterizers; annotated geometry and actual visual review remain required.

[Structural fitting E05](references/historical/structure-fitting.md) adds generic parallel line/circular band fitting, annotated contours and exact native periodic-pattern evidence. Unknown structures abstain; visual acceptance remains separate.

[Structural evidence E06](references/historical/structural-evidence.md) extracts observed color-pair edge samples and compares constant, affine RGB and periodic models with abstention. It is a diagnostic, not a finished reconstruction or automatic semantic segmenter.

[Spatial regions E07](references/historical/spatial-regions.md) extracts connected label regions, shared edges and reversible grid-boundary walks without filling unknown pixels or inferring semantic objects.

[Spatial label refinement E08](references/historical/spatial-refinement.md) proposes unknown opaque labels with two-scale consensus and fixed original anchors. Proposals and visual acceptance remain separate.

[Reconstruction benchmark E09](references/historical/reconstruction-benchmark.md) tests native sampling under six controlled degradations, separates raw RGB from privileged original-palette results, and measures exact pixels, rare colors and color-edge preservation. Known canvas only; no blind restoration claim.

[Adaptive reconstruction E10](references/historical/adaptive-reconstruction.md) integrates conservative integer-grid detection and generates raw and observed-palette candidates. Held-out tests document both successes and limitations; no automatic acceptance.

[Degradation analysis E11](references/historical/degradation-analysis.md) estimates separate periodic edge and dark-line hypotheses and records both improvements and counterexamples under corrupted observations. No automatic grid acceptance or final raster recovery.

[Inverse rendering E12](references/historical/inverse-rendering.md) compares explicit native and observation-model hypotheses with forward rendering, RGB/edge residuals and ambiguity gates. Known-canvas proposals and explicit manifests are supported; no automatic acceptance or native-grid proof.

[E13 joint optimization](references/historical/joint-optimization.md) fits native colors and bounded crop/LCD/blur/JPEG models, ranks on withheld observation pixels, and retains near-tied candidates. Known canvas only; historical-family benchmark uses committed X11 fonts and surt tile crops.

[E14 palette/detail recovery](references/historical/palette-detail-recovery.md) adds clipped-uniform-noise color interval inference and conservative palette proposals alongside E12/E13 candidates. No automatic acceptance.

[E15 unified reconstruction](references/historical/unified-reconstruction.md) combines E12–E14 proposals, strict/periodic grid diagnostics, explicit structural rasters, bounded local substitutions and native-pixel disagreement maps. No automatic visual acceptance.

[E16 spatial adaptive reconstruction](references/historical/spatial-adaptive-reconstruction.md) adds bounded optical-region partitioning, local degradation models, connected-component evidence, structural proposals and residual-bias diagnostics. No automatic semantic recognition or visual acceptance.

[E17 Agent Decision Protocol](references/agent-decision-protocol.md) exposes private evidence workspaces, region inspection, reversible explicit edits, justified mathematical overrides and mandatory whole-image artistic review. Algorithmic diagnostics are advisory; no automatic acceptance.

[E18 Agent Reconstruction Loop](references/agent-reconstruction-loop.md) provides a resumable bounded controller for an external visual agent, with revision-bound refreshed diagnostics, candidate patches, explicit artistic review and unaccepted stop states. The agent is the decision maker; no bundled model API or automatic acceptance.
