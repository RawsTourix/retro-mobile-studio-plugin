# E04d — bounded iterative refinement

A revision is a proposed full native RGBA raster compared with a specific parent raster. The revision gate is deterministic: it does not generate a candidate, detect a defect, or decide artistic quality. Supply two same-size single-frame RGBA PNGs with binary alpha, at most 128x128, and two same-size binary L masks (0/255): allowed edit area and locked area. The masks must not overlap. Every changed RGBA pixel, including hidden RGB under zero alpha, must be inside the permitted area. All others remain identical. The JSON spec binds both images by SHA-256 of the UTF-8 prefix "<width>x<height>:RGBA:" followed by raw RGBA bytes. It includes a nonempty reason and explicit maximum number of changed pixels. No-op, stale, out-of-region, partial-alpha and over-budget candidates fail.

```bash
python scripts/iterative_refinement.py --base base.png --candidate proposed.png --allowed allowed.png --locked locked.png --spec revision-spec.json --out-dir work/revision-01
```

The output directory must not exist. It contains base/result PNGs, both masks, a diagnostic diff (green: opacity added; red: opacity removed; amber: other RGBA change), and revision.json with before/after values, pixel hashes, mask hashes and counts. The gate tests reverse application of the log and verifies the parent hash. This checks raster bytes, not identical compressed PNG file bytes. For a subsequent iteration use the preceding result as the parent, recompute digests and create another directory. A review decision is separate from this integrity gate; all candidates are initially unreviewed. The approved cat remains unchanged. Do not publish private source or revisions.

## Real local trial

Reopened E04c private archive, extracted the source annotations and reproduced the previous 27x30 raster exactly using its own structured_reconstruction.py. Revised four lower-cloud Bezier segments after inspecting the source. The allowed rectangle x=0..18, y=25..29 contains 95 pixels; its complement locks 715 pixels. The limit was 16 changes. Nine pixels changed, 801 remained identical, zero changes outside allowed area or inside locks. Reverse log restored every RGBA byte. The native GIF round-trip preserved alpha and visible RGB. This is one controlled candidate with revised lower lobes, not independent proof of improved artistic fidelity. The archive has the source crop, original/new annotations, native PNGs, masks, diff, log and scripts. Private materials are not in Git.

Exact code blob 7489bd47f00dcf62534619af0dde3e4c384bc024 and test blob 8c3353c18cd49619b97163f696c83b2007983df9 were run locally; eight synthetic tests passed. Previous E04c CI63 passed. Future: semantic role contracts, automatic defect proposals and independent visual evaluation; no self-certification from pixel counts. Current tool checks candidate changes, not their desirability.
