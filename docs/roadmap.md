# Roadmap

## 0.1.x — baseline and reproducibility
- [x] Six skills and shared Python CLI.
- [x] Initial device profile and quality contract.
- [ ] CI on supported Python versions; browser integration test separate from unit tests (configured in 0.1.1 candidate; verify results on exact commit before closing).
- [ ] Reproducible plugin packaging and public-safe synthetic fixtures (implemented in 0.1.1 candidate; CI acceptance pending).
- [ ] Define licensing and contribution policy with maintainer.

## 0.2 — grid reconstruction
- [ ] Estimate independent horizontal/vertical pitches, phase and confidence (experimental integer-raster diagnostic added; CI and broader acceptance pending).
- [ ] Distinguish art grid from LCD subpixels, compression and moire; abstain on incoherent grids.
- [ ] Synthetic fixtures with known grids, perspective, JPEG, noise and non-grid negative controls (integer-grid and basic negative controls added; photo/JPEG pending).
- [ ] Per-element reconstruction master separate from 128×128 adaptation (analysis and composition pipeline implemented in candidate; real reference acceptance pending).
- [ ] RawsTourix WAP V3 acceptance: thin contours, proportions, cat/banner/icons, native GIFs and nearest-neighbor comparisons. Private input stays local.

## Later milestones (proposed)
- 0.3: read-only firmware resource research; verify extraction format and rights.
- 0.4: sourced palette, glyph and sprite reference catalog.
- 0.5: original browser SDK/emulator integration and handset verification.
- 0.6: optional interactive pixel editor; evaluate MCP Apps only after stable core.

Do not treat roadmap items as implemented or promise release dates.

## 0.3 — Historical Graphics & Reconstruction (revised priority)
- [ ] H01: source catalog, access and rights evidence (implemented in candidate; CI pending).
- [ ] H02: technique cards and miniature-icon recipe wired into all six skills (implemented in candidate; CI pending).
- [ ] H03: initial six attributed Silk PNGs imported; exact-head CI pending; Nokia-native corpus remains pending.
- [ ] H04: initial native metrics and atlas construction implemented; CI pending.
- [ ] H05: category and size-distance selection implemented for first corpus; multi-era and multi-size corpus pending.
- [ ] H06: geometry constraints, per-element iterative visual QA and component exports.
- [ ] H07: RawsTourix WAP reconstruction acceptance, using private local input.
Firmware extraction remains a separate research milestone; original assets are not assumed available or licensed.

### Extended library before H06
- [x] Complete Silk and Mini corpus import: 1144 original files materialized in Git commit 977fd0f6a5bdeb2f0541430a6bb948f049389389; all per-file hashes checked during materialization.
- [ ] Original mobile, J2ME, WAP, type and decoration corpora with per-file provenance; link-only until rights and actual resources are established.
- [ ] Local research import and multi-format, multi-size sample indexing.

- [x] Extended historical BDF typography and tilesheets: six original BDF files and two PNG tilesheets committed at 3e4c66342a8155a095ce7600057ae2850157817c; materialization and native specimens passed.
- [ ] Review actual Lethal Metal asset provenance and noncommercial graphics license before local research import.

- [x] Import and verify a separate noncommercial Lethal Metal raster snapshot: 74 images (71 BMP, 3 PNG), 209 inventory records; per-file period originality remains unverified.
- [ ] Inspect sprite sheets, animation metadata and per-file versions; do not assert original 2003 color graphics without evidence.

- [ ] Japanese mobile pictogram catalog and local research index: 38 motif-level leads across three providers, five collection records; CI pending. Original artwork and per-file date/rights verification remain pending.

- [x] Acquire and inspect user-supplied RM-37 4.40 archive offline; validate 12 PPM section checksums. New narrow parser and synthetic tests added; exact-CLI real-file acceptance pending.
- [ ] Full ANIM palette/compositing and FONT glyph decoding; 247 structural ANIM records and 40 candidate bitplanes identified offline.

- [x] Decode observed RM-37 D4_FONT glyph-group structure and 23 vertical bitmap matrices; 5017 codepoint mappings across 14 records. Real FONT section specimens generated locally; synthetic CI pending.
- [ ] Confirm font advance and style assignments against device screenshots; decode remaining ANIM formats without guessing colors.

- [x] Exploratory decode of all 89 top-level 0983 images with complete prefix tables and exact pixel counts; 8 PALE tables located. Production candidate CLI and eight synthetic tests added; CI and exact CLI real-file acceptance pending.
- [ ] Decode other compression methods (including high-byte variants of 05, 0e83 and 0f83), nested animations, and confirm theme/mask semantics.

- [x] Traverse all 247 RM-37 ANIM command tables; experimentally decode 626/656 raster references including 0E, 0F and 0583. All 13 startup raster blocks recovered. Candidate core and nine synthetic regression tests committed; exact CLI acceptance and CI pending.
- [ ] Decode the remaining 30 raster references (0105/0205/0b05/0c05/0d05), verify playback and palette/mask semantics.

- [x] Experimentally decode all 656/656 RM-37 4.40 ANIM raster references across 12 observed formats; 372 distinct raster/mask tuples. Private organized export verified. Decoder changes and synthetic tests committed; exact repository CLI acceptance and final CI pending.
- [ ] Verify mask compositing, palette/theme selection and playback control/timing; do not equate complete raster decoding with complete ANIM playback.

- [x] Cross-check PALE/SCHM mapping of COMM and seven schemes, identify 19 varying palette indices and 135 affected assets; validate all 237 masks against stored pixel values. Exact display core passed local acceptance; private 372 RGBA previews generated under stated hypothesis.
- [x] Classify all 247 command sequences and generate round-trip-verified single-play startup GIF under explicit ms hypothesis.
- [ ] Independently verify active theme, mask semantics and original timing, repeat semantics and 15 complex command sequences. Full integrated repository CLI real-file acceptance and final CI pending.

- [x] Real-file acceptance of the CI52 packaged RM-37 parsers: 656/656 references, 372/372 RGBA matches, 5017 font mappings, byte-identical startup GIF.
- [x] Inspect all 247 timelines; 39 repeat-like pairs, 15 backdrop candidates, 57 Y/X candidates; six local candidate previews. Timeline code and six tests committed, final CI pending.
- [ ] Playback semantics require independent evidence (especially record 216 opcode 1/6, repeat counts, clipping and active theme). Do not block the pixel-art reconstruction module on full animation emulation.

### H06 empirical analysis
- [x] Measure 1516 real raster resources (372 RM-37, 1144 web icons), stratify by platform/native dimensions, establish six evidence-informed reconstruction recommendations; exact analysis script tested locally and seven synthetic tests passed.
- [ ] Extend to typography, tiles, J2ME and semantic role labels; quantify geometry/contour and color-cluster characteristics.
- [ ] Candidate reconstruction geometry contracts, visual QA and original WAP reference acceptance.

- [x] H06 geometry baseline on the same 1516 actual rasters, explicit silhouette/landmark gate, eight local synthetic tests. Reopen original WAP experiment and confirm cat shrink via approximate region metadata. CI pending.
- [ ] H06 target-canvas mapping and explicit annotated semantic masks/landmarks, candidate reconstruction and visual comparison. True stroke-width/contour-role analysis still pending.

- [x] E04 first component trial on original generated WAP cat: 26x21 isolated target, explicit source mask, three sampling variants and local manual trace. Aspect error 0.63%; visual review pending. Generic sampler and seven regression tests added; CI pending.
- [ ] Refine explicit role/landmark contracts, test multiple component classes and integrate native WML export after visual acceptance.

- [x] E04c structured curve and glyph candidate rasterizers, nine font trials and explicit glyph master, seven synthetic tests passed locally; real component visual review pending.
- [ ] Automatic/assisted semantic routing, constrained source fitting and localized revision gate; correct folder footprint and verify all revised components before page assembly.

- [x] E04d bounded reversible revision gate; real cloud trial 9/810 changed pixels, 715 locked unchanged, 8 synthetic tests passed locally. CI pending; candidate artistic review pending.
- [ ] Semantic component routing, constrained candidate fitting, localized defect proposal and independent visual review across multiple component classes.

- [x] E05 generic shared line/circle fitting, native band rasterization, closed polygon candidate and exact periodic tile evidence; real rainbow outer/inner trial, eight synthetic tests passed locally. CI pending; cloud/inner bands visual fidelity unresolved.
- [ ] Region evidence extraction and multi-hypothesis structural routing; general offset curves, independent contour constraints, approximate patterns and text recognition. Avoid object-specific assumptions.

- [x] E06 exact/approximate color labeling, observed edge samples and competing constant/affine/periodic hypotheses; 9 local regression tests, 372 native assets preserve all opaque RGB values, real rainbow/WAP evidence extracted. Prior CI65 passed; new CI pending.
- [ ] Spatially coherent segmentation, independent fitting and local structural classification; fix real cloud/band geometry and text recognition before artistic acceptance.

- [x] E07 spatial component partition, adjacency graph and exact closed grid-edge contours; real E06 maps and 372 RM-37 assets round-trip; eight local tests including 100 random maps. CI pending.
- [ ] Source-aware spatial refinement of uncertain labels with independent boundary checks, local structural hypotheses, text routing and visual reconstruction acceptance. No automatic semantic segmentation or occlusion inference yet.

- [x] E08 conservative unknown-label proposals, fixed seeds and two-scale agreement; nine local tests, real crop trials and 372 native-asset label-withholding checks. No new art accepted; CI pending.
- [ ] Reference-scale sampling and boundary evidence under actual RGB corruption, local model selection, then integrated reconstruction trials; validate on mixed shapes/patterns/text with known ground truth.

- [x] E09 known-canvas reconstruction benchmark: 72 assets (40 RM-37, 24 historical web, 8 synthetic), 3456 cases, six corruptions, four samplers and raw/oracle palette distinction. Nine local tests passed. Prior CI68 success; new CI pending. No blind restoration or real-reference visual acceptance claimed.
- [ ] Blind grid/palette and degradation hypotheses, integrate prior structural/refinement modules; test held-out corruption families and assets before new real WAP reconstruction.

- [x] E10 initial adaptive sampling/observed palette candidates and strict integer-grid integration, 26 held-out asset IDs, 130 blind trials and 780 known-size scores, nine local tests. Negative results recorded; CI pending.
- [ ] Robust degradation and phase/pitch hypotheses, spatially supported palette estimation, independent corruption-family tests. Current heuristic not accepted as universal reconstruction; WAP art remains unaccepted.

- [x] E11 separate periodic edge/dark-line diagnostics; 90 new-asset corruption trials, negative controls, nine local tests. Improved noisy coverage but wrong hypotheses and periodic-art ambiguity remain. Prior CI70 success; new CI pending.
- [ ] Forward-render candidate observation models, test arbitration on independent assets/conditions including native patterns, fractional lattice and unknown crop. Keep structural reconstruction separate when no original lattice exists.

### Agent-driven reconstruction
- [x] E17: evidence workspace, explicit decisions and artistic review protocol (CI passed).
- [ ] E18: bounded host-agent controller, refreshed diagnostics and review/stop gates implemented in candidate; verify exact-head CI.
- [ ] E19: practical WAP reference trial with real visual inspection; private input stays local.

### Convergence (drawing-first integration)
- [ ] Validate the packaged public library, compact agent instructions and unified study entry point in exact-head CI.
- [ ] Exercise library-guided drawing and target layout with the host agent; compare native results and workflow friction.
- [ ] User artistic acceptance and installation/release verification. Do not start further research by default; investigate only concrete blockers.
