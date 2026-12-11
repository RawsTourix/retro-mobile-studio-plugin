---
name: device-research
description: "Research legacy mobile screen, browser, firmware resources, SDKs and original UI references."
---
# Device Research

Read ../../references/quality-contract.md before processing. Explicit user requirements take precedence. Use only requested assets and keep originals unchanged. Distinguish confirmed evidence, inference and artistic decisions. Never claim a physical-device test unless performed. Use the tool environment to run Python when available; otherwise provide the script and clearly mark unexecuted steps.

Read ../../references/sources.md and ../../references/devices/nokia-6610i.json as an initial profile, not universal Nokia facts. Verify claims with exact model, firmware and source; mark family-level information as provisional. Read original documentation where available; log URL, edition, pages, access date, evidence and conflicts. For firmware, use offline copies only, hash input, inspect containers without executing untrusted installers; do not flash or modify user's phone. Extract only with permission and compatible tools; retain provenance and rights. If local reference photographs are provided, label them as display photographs, not firmware dumps. See ../../assets/references/README.md. Keep screenshots containing private messages out of reference datasets. Deliver updated device profile, source inventory and extraction report; leave unknown fields unknown.

Run the shared CLI from the plugin root: `python scripts/retro.py --help`. See ../../references/tooling.md for commands and dependencies.

Use ../../references/historical/sources.json and `python scripts/historical_sources.py --topic device` for curated evidence. Preserve evidence class, access status and uncertainty. Conditional asset import requires per-file provenance and rights review; do not copy link-only artwork into the public package.

Consult ../../references/historical/collections.json for the mobile-first research queue and pinned redistributable collections. Do not import link-only or user-private artwork into a public release.

See ../../references/historical/extended-collections.json for genuine J2ME research leads and license restrictions, notably Lethal Metal. Do not confuse the code license with graphics rights or assume the current mirror contains only period-original artwork.

Read ../../references/historical/mobile-research.md for the restricted Lethal Metal corpus. In a repository checkout, inspect `library/historical/research-only/lethalmetal/` if present. Distinguish the later mirror, the 2005 modified art release and the original commercial artwork. Research-only files are not default export candidates and must not enter the runtime ZIP.

Read ../../references/historical/mobile-pictograms.md for Japanese carrier and Openwave WAP pictogram research. Use `scripts/mobile_pictograms.py search` for identifier-level leads. Vendor artwork is not included and rights remain unverified. Local user-supplied files may be indexed with the research-only manifest, never published automatically.

For Nokia 6610i RM-37 offline firmware research, read ../../references/historical/nokia-rm37.md. Use `scripts/nokia_firmware_scan.py` only on explicitly supplied offline distribution files. A marker is not a verified chunk and a decoded PNG/GIF does not establish system role. Do not run installers, flash devices, write back or publish firmware-derived proprietary artwork.

RM-37 4.40 plaintext PPM: `scripts/rm37_ppm.py` parses the measured transport and validates section checksums. ANIM row-packed planes remain candidate interpretations; FONT glyphs not decoded. Keep derived previews local; see measured source hashes in nokia-rm37.md.

For RM-37 4.40 color ANIM research, `scripts/rm37_anim_color.py` decodes observed top-level 0983 prefix-coded indices and reads PALE RGB444 tables. Keep the selected palette explicit. Mask semantics and actual device theme are unverified; unsupported records are never fabricated. Local outputs only.

The measured nested ANIM reader `scripts/rm37_anim_blocks.py` supports 0005, 0583, 0983, 0e05/83, and 0f05/83. Preserve the distinction between repeated references, unique decoded raster/mask pairs and actual animation frames. Never infer playback control or apply unverified mask polarity. See ../../references/historical/nokia-rm37.md.

All twelve observed RM-37 4.40 ANIM raster formats are now covered by `rm37_anim_blocks.py`: the remaining 0105/0205 use literal run lengths and 0B/0C/0D use the 0E control syntax with 1/2/4-bit symbols. Independent local real-file decoding reached 656/656 references. Keep mask polarity, actual theme and playback as separate acceptance gates; private raster exports must not enter Git or the runtime ZIP.

`rm37_display.py` verifies the PALE/SCHM scheme correspondence and offers opt-in mask=1 opaque composition and lossless indexed GIF previews with explicitly assumed delay units. The integrated raster CLI accepts --scheme, --apply-mask-hypothesis and --startup-preview-assume-ms. Do not equate the verified stored palette tables or GIF round-trip with verified on-device presentation. All firmware-derived images stay local.

The exact CI52 runtime package passed real RM-37 PPM acceptance (656 reference hashes and 372 RGBA previews match prior independent study). `rm37_timeline.py` inspects all commands and creates bounded candidate frame sequences from a local explicit-mask display export. Opcode 4 backdrop and opcode 1/4 Y/X placement have strong data support; repeat counts, terminal behavior, clipping and timing are unverified. Refuse preview of record 216's unknown opcode 1/6 rather than guessing.
