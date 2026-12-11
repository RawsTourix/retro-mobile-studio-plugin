# Historical raster atlas (H03-H05 initial slice)

The embedded corpus contains six unmodified PNG files from Silk icon set 1.3 by Mark James.
Original source and attribution: http://www.famfamfam.com/lab/icons/silk/
License: https://creativecommons.org/licenses/by/2.5/
Pinned mirror: https://github.com/legacy-icons/famfamfam-silk/tree/d6056f5c28e46c28403888ab7c013aced3928ec8
License evidence: https://github.com/legacy-icons/famfamfam-silk/blob/d6056f5c28e46c28403888ab7c013aced3928ec8/LICENSE.md

The PNG bytes are embedded as base64 in assets/historical/silk-1-3.json for portable text-based packaging; the Python loader decodes original files and checks Git blob identity. Each generated atlas includes attribution. These are historical web icons, not Nokia firmware resources. The exact original release date is not independently established here.

From plugin root:
```
python scripts/historical_atlas.py --out-dir work/silk-atlas
python scripts/historical_atlas.py --category folder --size 14 12 --out-dir work/folder-study
```

Outputs: originals/ (unchanged native files), atlas.png (integer zoom on light and dark backgrounds), index.json (provenance, hashes, visible bounds, RGB/RGBA counts, palette frequencies, alpha distribution), ATTRIBUTION.txt.

The selector filters by category and ranks by native-size distance. The target size is a query only: no image is resized to fit the target. All six current assets are 16x16, so size ranking becomes useful only when later corpora introduce multiple dimensions.

Study contour and interior color clusters from the actual native pixels, not from a smoothed preview. Do not use RGB color counts as an authenticity score. Silk can use partial alpha and many interior shades; those are valid historical web techniques, but GIF export needs an explicit alpha decision and palette limit. Never automatically thicken strokes. Use analogues for technique; match the user's source geometry, not Silk's geometry.

The corpus currently covers folder, games, music, chat, book and links. It contains no Nokia firmware icons, character sprites or bitmap fonts. Future imports require verified per-file provenance and rights. A user-provided reference stays local.
