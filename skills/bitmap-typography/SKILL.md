---
name: bitmap-typography
description: "Recover reference lettering, design bitmap glyphs and check readable text on small screens."
---
# Bitmap Typography

Read ../../references/quality-contract.md before processing. Explicit user requirements take precedence. Use only requested assets and keep originals unchanged. Distinguish confirmed evidence, inference and artistic decisions. Never claim a physical-device test unless performed. Use the tool environment to run Python when available; otherwise provide the script and clearly mark unexecuted steps.

Read ../../references/pixel-art.md. Transcribe visible text with uncertainty for ambiguous characters; preserve spelling and case. Distinguish system-rendered text from custom bitmap banners. Measure glyph height, baseline, spacing and width from source; compare plausible pixel grids. For custom text use a native bitmap glyph map or licensed pixel font; never claim a system font match without evidence. Use `pixel-map` for hand-authored glyph strips. Keep system text as text in WML unless the user asks for an image. Use integer placement and nearest-neighbor zoom. Report width and clipping, and preserve user-approved wording. Do not make blurry photo edges darker as a substitute for shape recovery.

Run the shared CLI from the plugin root: `python scripts/retro.py --help`. See ../../references/tooling.md for commands and dependencies.

Read ../../references/historical/techniques.md (HIST-TYPE-01). Treat custom lettering and browser text separately; measure glyph bounds and stroke weight before authoring. Historical font tutorials are not evidence for exact Nokia system glyphs.

In a full repository checkout, inspect `library/historical/fonts/x11-misc-fixed/` and `library/historical/extended-index.json` when present. See ../../references/historical/extended-library.md; use `scripts/extended_references.py specimen` for native BDF comparisons. These are historical X11 fonts, not Nokia glyphs. Do not substitute one for a custom wordmark without checking reference geometry.

For explicitly supplied Nokia RM-37 4.40 PPM research, see ../../references/historical/nokia-rm37.md and `scripts/rm37_font.py`. The measured native bitmap decoder covers 14 font records; use local specimens to study authentic glyph geometry. Do not claim system font names, exact advance or LCD rendering without independent verification, or publish proprietary glyph files.

Readable wordmarks must be recognized as text before raster reconstruction. Transcribe first; measure cap height, baseline, individual glyph widths, counter shapes, stroke weights, terminals and spacing. Compare source-compatible typeface candidates or construct measured glyphs on a shared baseline; avoid cartoon-like generic pixel lettering. A custom wordmark does not automatically use the Nokia system font. Review each letter against the source before composition. See E04b user review in ../../references/historical/component-reconstruction.md.

For glyph-specific candidates, use `scripts/structured_reconstruction.py --kind text` with a supplied font and reviewed glyph boxes or `--kind outline-text` with explicit per-letter contours and counters. These are candidate rasterizers, not automatic font recognition. See ../../references/historical/structured-reconstruction.md.
