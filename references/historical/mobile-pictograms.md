# Japanese mobile pictogram research

The catalog [mobile-pictograms.json](mobile-pictograms.json) contains 38 selected identifier-level leads in DoCoMo, KDDI and SoftBank, plus five provider/browser collection records. It is based on the pinned archive [Crissov/original-emoji](https://github.com/Crissov/original-emoji/tree/fc6e3685e8ee16bd4e1fb4e0956f5e33e22cc521). Only identifiers, historical URLs and original topic annotations are included. No vendor artwork is redistributed.

## Historical distinctions

- DoCoMo's initial 176-symbol 1999 release is documented by [MoMA](https://www.moma.org/calendar/exhibitions/3639). Its historical significance does not establish a license for copying the images. The archive's later basic GIFs cannot all be dated to 1999.
- [Emojipedia's correction](https://blog.emojipedia.org/correcting-the-record-on-the-first-emoji-set/) identifies a 1997 SoftBank predecessor set. The archived SoftBank carrier GIF identifiers do not establish that a design is the same as the 1997 set. In particular, the archive mentions changes in 2008.
- The KDDI archive describes several separate collections A/B/C/D, beginning with 175 monochrome and colorful symbols. Keep variants distinct.
- The J-Phone archive links to a 2002 developer chart.
- Openwave is a particularly useful WAP source: the archive points to browser SDK 3.3.1, Universal Edition 1.1 and 6.2K pictogram charts. These are not Nokia-specific.

Historical URLs are recorded as evidence from the archive; direct availability and native raster identity have not been verified. No exact dates or sizes are inferred from filenames or archive labels. Rights remain unverified.

## Find leads
```
python scripts/mobile_pictograms.py search --topic cat
python scripts/mobile_pictograms.py search --topic rainbow
python scripts/mobile_pictograms.py search --topic animation --collection softbank
```
Topics include heart, cloud, star, sparkle, music, folder, games, chat, book, links. Search yields metadata, not local assets. For a historical sample compare the actual raster at native scale; don't reconstruct its pixels from the identifier.

## Index user-supplied local research material

Keep lawful local copies outside the public repository or under ignored `work/`. Never publish this material or report automatically. Write a manifest beside the local files:
```json
{
  "schema_version": 1,
  "research_only": true,
  "assets": [
    {
      "id": "my-cat-sample",
      "lead_id": "docomo-basic-101",
      "file": "cat.gif",
      "provenance_note": "Record actual acquisition source, version evidence and whether this is a native file or derived image."
    }
  ]
}
```
```
python scripts/mobile_pictograms.py index-local --manifest work/mobile/manifest.json --output work/mobile/index.json
```
No download, no copy, no auto-crop, no upload. The tool records native dimensions, hashes, decoded frame delays and visible RGB/alpha metrics for each frame. Decoded display frames are not equivalent to GIF encoded subrectangles or original color indices. A local file linked to a historical identifier does not prove that it contains the corresponding authentic artwork. The report always sets export_allowed=false. This is a research control, not a legal determination.

Use these sources to study silhouette, internal detail, decorative clusters and animation cadence. Keep historical analogues distinct from the user's design. Do not substitute carrier emoji for the requested cat or banner. When files cannot be inspected, report the gap and use only the available licensed corpus.
