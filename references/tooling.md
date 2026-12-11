# CLI
Run from plugin root with Python 3.10+ and Pillow. Optional render-html requires playwright and installed Chromium; do not claim successful rendering when absent. All tools are offline except browser loads from authored local HTML (external network requests blocked). Output paths must be new or explicitly approved.
```
python scripts/retro.py inspect image.png
python scripts/retro.py crop source.jpg cropped.png 10 20 100 120
python scripts/retro.py rectify source.jpg screen.png 10 20 110 22 112 124 9 122 --size 100 104
python scripts/retro.py sample-grid cropped.png candidate.png 16 16 --phase .5 .5
python scripts/retro.py pixel-map map.json icon.png
python scripts/retro.py gif icon.png icon.gif --colors 32
python scripts/retro.py zoom icon.gif preview.png --factor 8
python scripts/retro.py compare a.png b.png comparison.png --factor 4
python scripts/retro.py validate-wml assets/templates/index.wml
python scripts/retro.py render-html index.html render.png --size 128 128
```
Pixel map JSON uses {"palette":{".":null,"X":"#253548"},"rows":[".XX.","XXXX"]}. `sample-grid` is a manual candidate sampler, not automatic detection. `compare` requires equal dimensions and reports changed pixels. `validate-wml` checks XML and a limited subset only. Full device emulation and robust photographic grid recovery remain future work. An experimental integer-edge diagnostic is available: `python scripts/grid.py cropped.png --output grid-report.json`. See `grid-analysis.md`.

## Package tooling
`python scripts/build_plugin.py --output dist/retro-mobile-studio-0.3.0.zip` creates a public-safe runtime ZIP. It does not validate the full official plugin schema or install the plugin. See `docs/build.md` in the source repository.

## Reference digitization
`python scripts/digitize_reference.py --input work/reference.png --spec work/spec.json --out-dir work/analysis` prepares crops and reports. `python scripts/render_page.py --layout work/layout.json --out-dir work/composed` assembles native assets without resampling. See `reference-digitization.md` for both example manifests.

## Historical source catalog
`python scripts/historical_sources.py --topic icons --topic folder` lists relevant source metadata. `--period-only` restricts results to dated period publications; `--include-leads` includes unavailable items. This searches sources, not actual raster assets. See `historical/techniques.md` and `historical/reconstruct-mini-icon.md`.

## Historical raster samples
`python scripts/historical_atlas.py --out-dir work/silk-atlas` produces unchanged original PNGs, atlas, index and attribution. Add `--category folder --size 14 12` for focused retrieval without resizing. See `historical/atlas.md`.

## Japanese mobile pictograms
`python scripts/mobile_pictograms.py search --topic cat` searches curated metadata only. `python scripts/mobile_pictograms.py index-local --manifest work/mobile/manifest.json --output work/mobile/index.json` indexes explicit local research files, with per-frame metrics and no copying or publishing. See `historical/mobile-pictograms.md`.

## Nokia offline inspection
`python scripts/nokia_firmware_scan.py --input work/rm37/ppm.bin --out-dir work/rm37/scan` reports signatures and fully decoded standard PNG/GIF candidates. `--extract-local` writes exact carved bytes to ignored work only (or outside the checkout). No firmware decoding, modification, hardware access or public asset import. See `historical/nokia-rm37.md`.
