---
name: wap-development
description: "Build WML pages and static download sites for WAP-era handsets and validate associated GIF, JAD and JAR resources."
---
# Wap Development

Read ../../references/quality-contract.md before processing. Explicit user requirements take precedence. Use only requested assets and keep originals unchanged. Distinguish confirmed evidence, inference and artistic decisions. Never claim a physical-device test unless performed. Use the tool environment to run Python when available; otherwise provide the script and clearly mark unexecuted steps.

Read ../../references/wap.md and device profile. Prefer WML for Nokia work unless user explicitly selects HTML. Start from ../../assets/templates/index.wml. Keep links relative and file names simple; use actual image formats and MIME types. Use `validate-wml` for XML structure, relative file links, basic WML tags and target graphic sizes; this is not full DTD or browser compatibility validation. Check JAD declared JAR size against actual bytes, if applicable. Preserve an optional HTML mock solely for comparison, clearly label it. Use `render-html` if Playwright and Chromium are available. Do not invent CSS support in WML or promise an exact layout; confirm with emulator or handset. Don't publish, send credentials or modify external hosting unless authorized. Deliver WML, assets, deployment/MIME notes and validation results.

Run the shared CLI from the plugin root: `python scripts/retro.py --help`. See ../../references/tooling.md for commands and dependencies.

Read ../../references/historical/techniques.md (HIST-WAP-01) before generating an early Series 40 image menu. Ordinary inline icon/text layout is not guaranteed; investigate table-based markup on the target browser. Preserve alt text and leave system chrome to the browser. Do not claim a full raster is feasible WML.

For historical browser pictograms, see the Openwave and KDDI records in ../../references/historical/mobile-pictograms.json. These are research leads, not Nokia-supported glyphs or cleared WML assets.
