# Reconstruction workflow
1. Register source hash, pixel dimensions, provenance and whether a coherent grid is plausible. Identify screen content separately from chrome and bezel.
2. Mark bounding boxes in source coordinates; when needed mark four corners clockwise starting upper-left. Save original and rectified version separately. Avoid interpolation in native final art, but use documented sampling during analysis.
3. Isolate each element; estimate candidate grid pitches using repetitive edges and alignment. Test plausible widths/heights separately, record manual choices. A physical LCD subpixel mesh or camera moire is not necessarily the art grid. Generated reference may contain incompatible local grids.
4. Sample candidates at explicit phase and dimensions; compare silhouettes and glyphs. Treat result as a hypothesis. Use pixel maps for targeted correction. Preserve ambiguous elements rather than fabricate certainty.
5. Only after reconstruction, adapt to device content region. Keep target and master separate. Review at native scale and integer enlarged scale.
Inspired by public Image Reconstruction (element map/constraints), Scaling Images (fragment consistency), Image Text Restore (separation of repair, inference and verification). No upstream code or prompts copied.
