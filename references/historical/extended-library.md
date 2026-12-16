# Extended historical references: typography, tiles and mobile research

**Integration update:** six verified BDF fonts and two CC0 tilesheets are now bundled with the public corpus. `scripts/studio_study.py --focus type` provides specimens. The original notes below describe earlier phases; restricted research remains outside the portable bundle.

The existing 1144-icon index is retained unchanged. The additional asset families live in `library/historical/fonts/` and `library/historical/tiles/`, indexed by `extended-index.json`. The latter stores source, license, original SHA-256, dimensions or font coverage, and a separate mobile research queue. It is an extension, not a replacement for the icon index.

## Fonts
Six native X11 misc-fixed BDF fonts (4x6, 5x7, 5x8, 6x9, 6x10, 6x12) have dated 2002–2008 revision comments and embedded public-domain notices. They are preserved at their exact pinned Git blob identity. These are terminal fonts, not Nokia system fonts; the revisions are dated, not necessarily the first design. Use them for comparing pixel strokes, baseline, character spacing and native legibility, not as proof of Nokia typography.

```
python scripts/extended_references.py specimen --font library/historical/fonts/x11-misc-fixed/5x7.bdf --text "RawsTourix WAP" --output work/word.png --zoom 4
```
The renderer uses BDF bitmap rows, advance and bounding boxes, not a system font or anti-aliasing. Missing glyphs are errors. Original BDF files are never modified.

## Tiles
Town Tiles and Forest Tiles by surt, published June 2009 at OpenGameArt, CC0. Native PNG sheets are kept unchanged, with attribution and source URLs. Tile grids must be measured before cropping; do not mistake sheet size for individual tile size. These are game-art analogues, not phone resources.

## Mobile graphics
Lethal Metal/Cyberninja is a genuine Series 40 J2ME project developed in 2003–2004 and initially released as open source in 2005. The later mirror identifies Iulian Agapie as original artist and specifies CC BY-NC-SA 4.0 for graphics/audio. The 2005 forum announcement says original graphics were replaced by outlines in that release; determine which files belong to which version before any import. Keep this collection link-only for now, separate from permissive artwork. Super FX Ball (2007) is another research lead, not a cleared collection.

## Storage and acceptance
Import reviewed sources only using `python scripts/extended_references.py import-reviewed --library library/historical`. The script validates the six Git blob hashes and embedded licenses, parses BDF metrics, checks PNG format and records file hashes. It refuses overwrite. The materialization job commits only the two new directories and extended index. An actual committed snapshot is required before claiming that the resources exist locally. The portable plugin retains its existing small icon corpus; no third-party BDF or PNG assets added to its runtime ZIP in this phase.

The original eight files were committed at `3e4c66342a8155a095ce7600057ae2850157817c`. The materialization workflow has been replaced by read-only verification after the initial import. The extended index is now present in Git.
