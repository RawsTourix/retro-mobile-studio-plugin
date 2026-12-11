# J2ME research collection — Lethal Metal

This collection is deliberately separate from the permissive icon/font/tile library and portable plugin. It preserves raster files from a pinned archive of Lethal Metal, with **noncommercial** CC BY-NC-SA 4.0 artwork terms. The license notice identifies Stefan Dicu (2024); the repository credits Iulian Agapie for original Cyberninja artwork. Retain both notices. Do not automatically reuse research assets in deliverables, especially commercial work.

## Evidence and limits
- [Pinned repository](https://github.com/stefandee/lethalmetal/tree/e0483c7ef81c8a95fff1822264e0d335c79ab365): development began in 2003; playable version in 2004, open release in 2005. The master targets Nokia 3510i at 96x65, not 6610i.
- [Developer's 2020 retrospective](https://www.pirongames.com/nostalgia-cyber-ninja-mobile-j2me/) confirms that the released graphics were modified.
- [2005 announcement](https://gamedev.net/forums/topic/340628-lethal-metal-a-j2me-gpled-jumpnrun/) explains that original art was replaced by outlines.
- [Artwork license](https://github.com/stefandee/lethalmetal/blob/e0483c7ef81c8a95fff1822264e0d335c79ab365/LICENSE-CC-BY-NC-SA.txt) differs from the code license. Do not label the graphics GPL.
- [2005 SourceForge project](https://sourceforge.net/projects/lethalmetal/) corroborates the release history.

The imported files are evidence of a later mirror of a period project, not a verified original commercial 2003 sprite set. Individual files may be outline substitutes, tool graphics or later assets. No per-asset date or game-use claim is made. Study them for structure, native geometry and constraints; do not adopt an outline replacement as a historic color-palette standard.

## Storage and tools
```
library/historical/research-only/lethalmetal/
  originals/data/...
  originals/res/...
  index.json
  LICENSE.txt
  ATTRIBUTION.txt
```
The index retains source paths, SHA-256, native dimensions, first-frame alpha/color metrics, frames, and an inventory of non-raster entries (metadata only). Only PNG/GIF/BMP files in data/res are copied. No upstream executables, code, binaries or firmware are executed or redistributed by the importer. The inventory can guide later sprite/map format research.

```
python scripts/mobile_research.py import-reviewed --out-dir library/historical/research-only/lethalmetal
python scripts/mobile_research.py verify --library library/historical/research-only/lethalmetal
```
Run import only for the reviewed pinned collection. Local archive copies are not authenticated merely by their names. This separate research corpus is never in the runtime ZIP and is not returned by the permissive reference search. Keep attribution and license alongside any copied files; do not use the corpus for a commercial task. A local private reference is never published through this importer.

The initial snapshot was successfully committed to `dev/j2me-research-corpus`: 74 images (71 BMP, 3 PNG), 209 inventory records. Import and hash verification passed; the one-time write workflow is replaced by read-only verification. BMP opaque bounds describe file pixels, not necessarily the in-game silhouette: color-key transparency is not yet decoded. The indexed sheets are files, not automatically identified animation frames.
