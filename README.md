# Retro Mobile Studio

*Modern tools. Classic devices. Authentic pixels.*

A modular agent plugin for authentic retro mobile graphics, pixel art, image reconstruction, bitmap typography, and WAP development. Initial target: Nokia 6610i (RM-37).

## Status
Version 0.2.0 — experimental grid-analysis development candidate. Six skills share offline Python utilities. No hosted MCP server is required. The device-specific browser viewport and real handset compatibility still require verification. This public source version excludes private reference images and personal metadata.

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
python scripts/build_plugin.py --output dist/retro-mobile-studio-0.2.0.zip
```
The builder validates manifest parity and uses an explicit public-file allowlist. ZIP entries are sorted, stored uncompressed, and have fixed timestamps and permissions; the same source bytes produce the same archive bytes. No local references, tests, caches, credentials, or arbitrary unlisted files are included. An archive is a release candidate, not evidence of successful installation. See [build and CI](docs/build.md).

See [tooling](references/tooling.md), [architecture](docs/architecture.md), [roadmap](docs/roadmap.md), [quality contract](references/quality-contract.md) and [historical sources](references/sources.md). The portable plugin manifest is `plugin.json`; the compatibility manifest is `.codex-plugin/plugin.json`.

## Rights
No proprietary Nokia firmware or third-party graphics are distributed here. Upstream projects are linked as methodological inspiration, not vendored. A public repository does not itself grant a license; licensing is pending maintainer selection.

## Experimental pixel-grid analysis
Run `python scripts/grid.py crop.png --output grid-report.json` to inspect candidate integer lattices on axis-aligned enlarged pixel art. See [scope and limitations](references/grid-analysis.md). This is not a native-resolution recovery guarantee.

## Structural reference digitization
The analysis stage preserves measured reference geometry, produces region crops and reports; the separate native composition stage assembles authored sprites without resampling. See [reference digitization](references/reference-digitization.md). The real WAP design remains a private acceptance case, not a distributed fixture.
