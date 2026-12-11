# Retro Mobile Studio

*Modern tools. Classic devices. Authentic pixels.*

A modular agent plugin for authentic retro mobile graphics, pixel art, image reconstruction, bitmap typography, and WAP development. Initial target: Nokia 6610i (RM-37).

## Status
Version 0.1.0 — initial development baseline. Six skills share offline Python utilities. No hosted MCP server is required. The device-specific browser viewport and real handset compatibility still require verification. This public source version excludes private reference images and personal metadata.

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
Optional browser rendering: install Playwright and Chromium; run the optional browser test with `RETRO_TEST_BROWSER=1`. HTML is a mockup, not a WML emulator.

See [tooling](references/tooling.md), [architecture](docs/architecture.md), [roadmap](docs/roadmap.md), [quality contract](references/quality-contract.md) and [historical sources](references/sources.md). The portable plugin manifest is `plugin.json`; the compatibility manifest is `.codex-plugin/plugin.json`.

## Rights
No proprietary Nokia firmware or third-party graphics are distributed here. Upstream projects are linked as methodological inspiration, not vendored. A public repository does not itself grant a license; licensing is pending maintainer selection.
