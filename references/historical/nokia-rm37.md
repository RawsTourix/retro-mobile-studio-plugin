# Nokia 6610i RM-37 offline firmware research

Scope: source acquisition and read-only inspection of a lawfully obtained distribution file, not handset access or a flashing tool. Do not run legacy installers, modify firmware or upload proprietary images. Keep any downloaded firmware, intermediate data, extracted rasters and reports in ignored work/ or outside the checkout.

## Source register

- [DCT4 archive](https://nbpfan.bs0dd.net/index.php?dir=intres%2Ffirm%2FOFP_DCT4&lang=eng&page=cfil): lists RM-37_DP_ver_7_0_mcusw_04_20.exe (45.01 MB), and two update packages. Archive listing only.
- [Flash files archive](https://firmware.center/firmware/Nokia/6610i%20%28RM-37%29/Flash%20Files/): lists RM-037 v.04.40 6610i.rar (7187 KB). Direct download attempt from chat runtime failed; no bytes or hashes verified.
- [Version register](https://www.unlockme.co.uk/softwareversions/): RM-37 4.40 dated 28 November 2005. Third-party reference, not a signed manufacturer release record.
- [2005 file naming evidence](https://www.elektroda.pl/rtvforum/topic317716.html): examples of RM-37 4.10 MCU/PPM/CNT naming. Do not confuse 6610 (NHL-4U) with 6610i (RM-37).

## Tool matrix

- [predeftool](https://github.com/gtrxAC/predeftool): author explicitly excludes S40v1 custom PPM filesystem; useful research lead for packaging but not a verified 6610i extractor.
- [PPModd public release](https://nokiafree.org/forums/archive/index.php/t-84111.html): period DCT4/TIKU resource tool. Model support, availability and binary safety not verified. Do not run unknown executable in host environment.
- [DCT4 firmware research](https://github.com/sp00nznet/nokia-recomp/blob/main/docs/FIRMWARE-FORMAT.md): Nokia 6100 container/descrambling work. Different model. No RM-37 acceptance.
- [DCT3 font exporter](https://github.com/PJMOR/export-dct3-font): documented DCT3 glyph export; DCT4 compatibility only a hypothesis for a decoded PPM.
- [NokiaPort 2002 PPM structure](https://nokiaport.de/RE/?p=ppm): DCT3 example with checksum, big-endian chunk length and four-byte name. Do not apply this layout to DCT4 without verifying actual decoded files.

## Read-only first pass

```
python scripts/nokia_firmware_scan.py --input work/rm37/ppm.bin --out-dir work/rm37/scan
```

An optional --extract-local writes byte-exact carved PNG/GIFs to the local output directory. The tool does not accept a device handle, execute packages, decrypt, decompress proprietary formats, parse Nokia font tables, identify glyphs or write back. It reports PPM/FONT/ANIM etc. signatures as candidates. A DCT3-length hypothesis is not a validated chunk boundary. It verifies PNG chunk CRCs and walks GIF block boundaries, then decodes each frame with Pillow before reporting a standard-image candidate. It does not search JPEG/WBMP, encrypted data or proprietary bitmaps. No hits is not evidence that the resource is absent.

## Acceptance gates

1. Obtain a specific RM-37 distribution file from a lawful source; record actual SHA-256 and exact version.
2. Inspect archive membership without running installer. Separate MCU, PPM and CNT; record hashes and locale evidence.
3. Test scanner on each offline input. If raw signatures absent, investigate documented container/descrambling separately, then re-scan.
4. Validate decoded PPM boundaries against independent tooling before interpreting FONT/ANIM. Identify formats and pixel/glyph metadata; never infer system role from a magic string.
5. Keep original images local until rights established. Publish only methodology, synthetic fixtures and appropriately reviewed non-proprietary metadata.

Current state: user supplied the 4.40 RAR; offline examination of its plaintext PPM succeeded (see measured results below). No device contact.

## Measured RM-37 4.40 results (2026-12-11)

User-supplied archive SHA-256: e956ef19e9ecfb62085a44cbe2f7a614a5f7dd27de1ac3a92e2efca233c19e05. Both RAR members passed CRC-32 validation. No separate CNT member.

- rm-3704.400: 6279213 bytes; SHA-256 bd15b129660750007db40672db914f577e87b3fd8a135d70d558617c965c105c.
- rm-3704.40e: 1295603 bytes; SHA-256 ca46ed173b8cf237cf06ff6897a0af7cafd38c9f87fd2a56edcde17ed3e6b9bb.
- Plaintext PPM recovered by removing 80 contiguous transport records at flash base 0x01800000, 1294600 payload bytes; SHA-256 6e9e69275fa57eec4ff94f1fe558f9c71e2ca68f3fbc178fa0759d37b7b9b982. No descrambling needed for this PPM. MCU not descrambled.
- PPM header: V 4.40, 28-10-05, RM-37. First section at payload offset 44. Section layout: checksum, size, 4-byte tag, 8-byte version, content. All 12 nonterminal sections have valid modulo-2^32 sums of big-endian 32-bit words after the checksum. Terminal DUMFILE has a separate zero checksum convention.
- ANIM: offset 0xc4144, 251356 bytes. Its observed COMM table has 247 sequential IDs 0x80000000..0x800000f6 and increasing offsets relative to the end of the table. Record boundaries verified as a structural observation. 40 records fit the tested two-plane row-packed hypothesis. Direct MSB-first local previews visibly resemble envelope, clock, headphones, music note, etc. This does not establish exact palette, transparency semantics, role, or pixel authenticity for unsupported encodings.
- FONT: offset 0x11597c, 136296 bytes, D4_FONT version; 32-bit field at section+36 equals 14, candidate count only. Glyph format not decoded.
- PALE: 5012 bytes; SCHM: 1500 bytes. Interpretations pending.
- Raw distribution inputs had no PNG/GIF signatures.

```
python scripts/rm37_ppm.py --input work/rm37/rm-3704.40e --out-dir work/rm37/ppm-study --render-local-planes
```

The parser is narrowly scoped to this observed plaintext variant, and the public tests use synthetic records. Real-file results above were obtained by independent local exploratory parsing, not yet by running the exact committed CLI. No firmware bytes, proprietary rasters or contact sheets are committed.

### Visual QA correction
The first 40 structural candidates included five visibly inconsistent records (decimal IDs 015, 022, 103, 121, 179). Their format fields are 0205, 0F05, 0B05, 0C05, 0B05 respectively, rather than 0005. All five have nonzero first-plane row padding and first-plane bits outside the second plane. All 35 remaining 0005 records pass both checks. Restrict the candidate renderer to exact 0005 with zero padding and first-plane subset of second. This is evidence for a black/white plus mask hypothesis, not proof of display colors or full ANIM decoding. Unsupported records remain in the inventory, not repaired by guessing. No proprietary previews committed.

### D4_FONT decoding (measured RM-37 4.40)
The complete FONT section SHA-256 is 8c6dd44322a62ac6a20b623453bbae7720b97bdb2632237dd8a6ae18cd592fc2. At section+36 the count is 14, followed by 32-byte records at +40. Each record has three leading relative offsets, the first targeting a shared matrix table (0x8cb0), the second a spacer record, the third a glyph-group table. The unsigned 16-bit group-count-minus-one at record+16 is followed by a default codepoint. Each group is >HBBI: starting codepoint, consecutive-count-minus-one, **zero-based matrix index** (not width), and packed row/height/baseline (row=word>>10, height=(word>>5)&31, baseline=word&31). The matrix table has 23 >IHHI descriptors: relative data offset, kind=1, width, row count. Data uses vertical 8-row pages, columns stored consecutively, LSB at the top, as described for DCT3 by PJMOR (https://pjmor.com/extract-nokia-dct3-fonts/); DCT4 record layout and matrix indexing were independently established on the supplied RM-37 section. All 3209 groups fit their respective matrices; 5017 codepoint mappings across 14 font records, not 5017 unique bitmaps. Seven records cover all printable ASCII and 66 Russian upper/lowercase letters including Yo; four limited sets contain digits; three contain a single U+E000 placeholder. Direct specimens are readable at native resolution and integer zoom. Cell widths are stored bitmap widths, not verified advance; exact system style names and rendering metrics are unknown. The local decoder was exercised on the real FONT section; no real device validation or full ANIM color decoding.

`python scripts/rm37_font.py --input work/rm37/rm-3704.40e --out-dir work/rm37/font-study` produces a local specimen atlas and metadata report. Input may also be a complete checksum-bearing FONT section. Keep outputs local. The public implementation has synthetic regression tests and does not bundle original glyphs.

### 0983 color image decoding (measured RM-37 4.40)

The 89 top-level records of format 0x0983 have width*height equal to the decoded pixel count at record+16. Header bytes +20..23 contain an 8-bit symbol count and three zero bytes. At +24 there are count entries of >HBB (right-aligned code, bit length, 8-bit palette index). Every table is a complete, prefix-free binary tree, every table symbol occurs, and MSB-first decoding of exactly width*height indices leaves only zero padding (at most 32 bits in this sample). No row padding in the compressed pixel stream. The second offset at +8 is either 3 (25 records, no separate mask) or the offset of a row-packed 1-bit plane (64 records, exact dimensions and zero padding verified). Its display polarity is not independently established; the color atlas does not composite it.

PALE contains eight 256-word RGB444 tables at section-relative offsets 132, 756, 1372, 1996, 2616, 3236, 3864, 4484. All eight have the same first 216 descending web-safe RGB colors and the same first 226 indices; later entries vary. Mapping nibble*17 yields an RGB888 preview. Palette index 0 was chosen for the initial atlas, not identified as the active device theme. The decoded images are readable and include hearts, flowers, crowns, music symbols and menu pictograms. Device rendering, theme binding and transparency remain unverified.

```
python scripts/rm37_anim_color.py --input work/rm37/rm-3704.40e --out-dir work/rm37/color-study --palette 0
```

The exploratory Python decoder processed all 89 real records. The committed CLI applies additional explicit bounds, prefix-tree, symbol coverage and padding checks; synthetic tests cover these constraints. Exact committed CLI real-file acceptance remains pending. The remaining top-level records, including the five previously misinterpreted 05 variants and 0e83/0f83 streams and nested animation structures, are not decoded by this tool. Do not add 89 records to the full ANIM total; they are a subset of 247. No proprietary images or palettes committed.

### Nested ANIM commands and RLE (RM-37 4.40, real-file experiment)

All 247 ANIM records can be traversed using 12-byte >HHII commands until opcode 2. For opcodes 2, 3 and 4, non-sentinel (not 3) raster/mask offsets are relative to the command start and must point beyond the command table. Opcode 1 operands are not raster offsets. The playback semantics of 1 and 4, looping, and exact time units are not established. There are 196 records starting with opcode 2 and 51 composed records. Across all records there are 656 raster references, including terminal and opcode 4 references; 454 distinct (record, raster offset) locations. The previous 458 composed-record reference count excluded 15 opcode 4 references (422 opcode 3 + 36 opcode 2). With opcode 4 there are 473 composed-record references.

Each referenced raster begins with >HHHH (width, height, decoded byte count, format). Low byte 05 means packed monochrome bytes (stride times height); 83 means byte indices (width times height). 0F uses triples (two nibble run lengths in high/low order, two byte values), 0583 uses one byte value and one byte count. 0E is MSB-first: read 8-bit value, one control bit; 0 means singleton; 1 means read two-bit selector and then 2/6/4/8-bit count-minus-one for selectors 0/1/2/3 respectively. Decode exact declared length, reject overflow, nonzero tail and inconsistent monochrome padding/mask subset. All 220 0E references (214 color, six monochrome) passed, representing 89 distinct compressed blocks. 0F and 0583 passed too. In total 626/656 references (95.43%) decode, 426 distinct record-relative raster offsets, 344 distinct decoded raster+mask pairs including dimensions and mode. Counts of unique blocks, references and frames are not interchangeable. Remaining 30 references: 0105 (1), 0205 (9), 0b05 (8), 0c05 (7), 0d05 (5). Previously flagged ID 022 (0f05) decodes as digit 1; four other flagged IDs remain unsupported. All 13 opcode 3 raster blocks of ANIM 000 decode at 128x128 and show the Nokia startup handshake sequence; raw command parameters are 100 except one 1800. This does not independently prove milliseconds or playback timing. Masks not applied and palette 0 selected explicitly. No proprietary output committed.

```
python scripts/rm37_anim_blocks.py --input work/rm37/rm-3704.40e --out-dir work/rm37/blocks --export-local
```

Core functions were exercised on the actual PPM using an independent local driver; exact repository CLI and synthetic CI acceptance remain pending. All proprietary input and output must stay local.

### Complete observed raster decoding (RM-37 4.40)

The remaining five formats are now decoded. 0105 is an MSB-first stream of one-bit values followed by 7-bit run counts; 0205 uses one-bit values followed by 3-bit run counts. Counts are literal, not count-minus-one. 0B05, 0C05, 0D05 use the same variable-length RLE control syntax as 0E, with symbol widths 1, 2, 4 bits respectively (0E uses 8). Pack decoded symbols MSB-first into the declared row bytes. Check decoded byte length, zero tail, row padding, and monochrome mask containment.

Independent local decoder acceptance on the actual PPM with SHA-256 ca46ed173b8cf237cf06ff6897a0af7cafd38c9f87fd2a56edcde17ed3e6b9bb: all 656/656 raster references in 247 records decoded, covering 454 distinct (record, raster offset) locations and 372 distinct (dimensions, mode, pixels, mask) tuples. Per format: 0005=55, 0105=1, 0205=9, 0583=28, 0983=318, 0B05=8, 0C05=7, 0D05=5, 0E05=6, 0E83=214, 0F05=1, 0F83=4. No unsupported raster references. All five previously rejected icons 015, 022, 103, 121, 179 now render coherently. 237 unique tuples have a stored mask. A private local export contains native PNG previews, decoded byte streams, separate packed mask bytes and reference-to-raster mapping; ZIP CRC, pixel/mask SHA-256 and PNG dimensions were checked. It is not committed.

This completes the observed raster compression formats for this particular PPM, not every Nokia firmware or the animation engine. Mask polarity, active theme selection, command playback behavior and timing remain unverified. The exact committed CLI still needs real-file acceptance; the independent local experiment established the decoding rules. Synthetic regression tests extend the existing decoder for all five newly supported formats. No firmware or proprietary graphics are published.

### Display and playback research

The supplied RM-37 4.40 PPM has eight named subchunks in each of PALE and SCHM: COMM, VIOL, RED_, ORAN, GRAY, GREE, TURQ, PINK, then a 16-byte terminator. Subchunk headers are >II4sI (identifier, length, name, flags). The RGB444 table offsets in PALE were established earlier. SCHM color words are RGB888 triples starting at subchunk+24: COMM stores 256 triples, every named variant stores 24 triples matching PALE indices 225..248 exactly. Both section checksums and every color correspondence pass. Nineteen indices vary across palettes: 226..242, 244, 245. 135 unique indexed raster/mask tuples use at least one varying index. The active device theme and other SCHM/PALE fields remain unidentified.

Mask evidence: among 237 masked tuples (71 mono, 166 indexed), all 5858 mono pixels and 53731 indexed pixels outside the mask have stored value zero, while inside are 1107 mono zero pixels and 4173 indexed zero pixels. This supports 1=opaque/0=transparent (not a color key), but exact handset blending/polarity remains unverified. RGBA previews applying that explicit hypothesis were generated at native resolution for all 372 tuples; their RGB bytes match the previous unmasked COMM previews exactly. Private ZIP CRC verified. No artwork published.

All 247 command sequences classify structurally as 196 single-terminal, 13 linear, 23 balanced repeat-like and 15 complex. Opcode 1 operand a=1/2 appears as paired brackets in repeat-like sequences; the repeat count and 65535 semantics are not independently verified. Opcode 4 and complex positioning/control remain unresolved. The startup record has 13 equal-size unmasked indexed opcode-3 frames; raw parameters 100 (12 occurrences) and 1800 (one occurrence). The local native 128x128 single-play GIF assumes 1 raw unit = 1 ms (total 3000 ms), and GIF round-trip verifies each RGB frame and assumed delay. This is not evidence of original timing.

The exact committed display core (Git blob 9efaaae991d3163a17dbb3d1ab6b8b5a8d803ed4) was exercised locally on the supplied archive's PALE/SCHM sections and saved decoded raster data; seven corresponding synthetic tests passed locally. The startup GIF reproduced byte-for-byte using the core. The full integrated repository CLI has not yet been run on the real file; CI remains separate.

```
python scripts/rm37_anim_blocks.py --input work/rm37/rm-3704.40e --out-dir work/rm37/display --scheme PINK --export-local --apply-mask-hypothesis --startup-preview-assume-ms
```

Both hypothesis flags are explicit opt-ins. Omitting them avoids assumed alpha/timing. No proprietary input, preview, palette dump or GIF belongs in the public repository or runtime ZIP.

### Packaged CLI acceptance and command timeline study

Acceptance performed against the exact GitHub Actions candidate artifact 16559253235, run 48853484443, head 92454cf2444fb93250d0482bd531bfb5b455baf7. The inner ZIP SHA-256 2a96c003a527410bae94e132e0a2ffc9f760148e61321fee2d387d7d67513932 matches its SHA256SUMS. The user-provided RAR was extracted locally with libarchive and both member CRCs verified. The PPM SHA-256 matches the previous study. The packaged rm37_ppm.py, rm37_font.py, rm37_anim_color.py and rm37_anim_blocks.py CLIs ran successfully on the real PPM: 12 validated sections, 35 exact-0005 candidates, 14 font records / 5017 mappings / 23 matrices, 89 top-level 0983 records, 656 decoded references / 372 raster-mask tuples with no errors. All 656 reference identities, offsets, decoded SHA-256 and raster IDs match the independent prior report. All 372 RGBA images match the earlier private export pixel-for-pixel (COMM, explicit mask hypothesis). The startup GIF is byte-identical. This establishes reproducibility of the packaged implementation for this input, not actual handset rendering or timing.

New structural command evidence: 432 opcode-3 commands (10 have sentinel a=b=3), 247 opcode-2 commands, 15 opcode-4 commands, 138 opcode-1 commands. The latter include 39 a=1 starts, 39 a=2 ends, 57 a=4 positioning candidates and three a=6 unknowns, all in record 216. Every opcode-4 command is the second command in a complex record, with parameter 0, mask sentinel 3, and the same raster reference as its initial opcode-3 command (122x66). This strongly suggests a registered static backdrop. Among 206 subsequent timed raster commands in the 15 complex records, applying a=4 operands as Y=parameter and X=b places 189 fully inside 122x66; reversing operands places only 78 inside. The 17 overflowing references (records 205, 213) exceed the bottom by one pixel using Y/X. This static check ignores dynamic a=6 effects and loop expansion. The six local previews use explicit hypotheses: reset to backdrop per frame, absolute Y/X coordinates, sentinel as empty overlay, finite raw counts as total passes, 0/65535 as one body, and no timed terminal frame. Record 216 preview is withheld due to unknown a=6 semantics. No original loop count, clipping behavior or time unit is claimed.

```
python scripts/rm37_timeline.py --display work/rm37/display --out-dir work/rm37/timeline --preview-record 200 --repeat-policy count-as-total
```

New timeline code exact blob 87cdfeafa7278f912ac555d904297a512f3dead9 was locally executed on the packaged export: 247 inspected records, 39 repeat pairs, 57 position commands, 15 backdrop candidates and six selected preview sequences, 98 candidate frames. Six synthetic regression tests passed locally; test import path adapted for repository layout. New package CI pending. No original artwork published. Preview results are local research, not faithful animation emulation.
