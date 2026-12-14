---
name: visual-qa
description: "Render and compare legacy mobile graphics or WAP mockups and diagnose concrete visual regressions."
---
# Visual Qa

Read ../../references/quality-contract.md before processing. Explicit user requirements take precedence. Use only requested assets and keep originals unchanged. Distinguish confirmed evidence, inference and artistic decisions. Never claim a physical-device test unless performed. Use the tool environment to run Python when available; otherwise provide the script and clearly mark unexecuted steps.

Read ../../references/quality-contract.md. Use `inspect`, `zoom`, `compare` and `render-html` where applicable. Render the exact authored HTML at native viewport, device scale 1, screenshot without cropping away overflow; record resource loading and overflow. HTML is not a WML emulator. Compare aligned images at 1:1 and integer nearest-neighbor zoom; never compare different dimensions by silent resizing. Report per-element geometry, palette, legibility, clipping, original stroke thickness and changed pixels when meaningful; metrics alone cannot establish artistic quality. Retain previous revision and exact source; propose targeted fixes rather than redoing accepted elements. Distinguish local tests, emulator tests and physical-device tests. Deliver comparison PNG and concise reproducible QA report.

Run the shared CLI from the plugin root: `python scripts/retro.py --help`. See ../../references/tooling.md for commands and dependencies.

Read ../../references/historical/techniques.md (HIST-QA-01) for historical graphics review. Compare each candidate with its measured source crop before page assembly. Review semantic landmarks, contour character, relative scale, palette and native legibility. Report unresolved visual deviations separately from technical PASS; never label unreviewed elements accepted.

When historical analogues are available, use the attributed atlas to study actual pixels; compare at native scale and integer zoom. Do not treat its metrics as an automatic historical authenticity score.

`graphics_analysis.py` measures native bounds, color count, alpha coverage, adjacent opaque color changes and exact alternating 2x2 patterns. These are descriptive diagnostics only; no automated authenticity or contour-thickness inference. Review the actual source and candidates at native scale.

Use `geometry_analysis.py` to report foreground connectivity, holes, exposed pixel edges, reflection IoU and exact-RGB clusters. For opaque images alpha describes the canvas, not the semantic object. The explicit-mask comparison gate requires target-canvas agreement and user/agent annotated landmarks; passing does not replace visual QA.

The E04 component experiment shows that mask IoU 1 can coexist with poor internal details. Check eyes, ears, feet, whiskers and other landmarks visually at native size. Compare different candidate methods; explicitly distinguish artistic manual traces from automatic output.

Treat explicit user rejection as a failed visual acceptance gate regardless of IoU/GIF checks. Record actual visible bounds separately from canvas dimensions. For curved bands inspect pixel stair-step continuity, width and ordered boundaries; for text inspect individual letterforms, baseline and spacing. Preserve accepted components and revise only rejected ones. See E04b user review in ../../references/historical/component-reconstruction.md.

E04c uses mean per-letter mask IoU within explicit boxes, not whole-word IoU. Do not compare those metrics directly. Inspect glyph counters, alignment and weight, and assess curve/cloud contours visually; retain user rejection until reviewed. See ../../references/historical/structured-reconstruction.md.

Use the E04d revision gate to prove exact RGBA preservation outside the edit mask and verify rollback. A technically valid revision remains visually unreviewed. Compare source, previous candidate, revised candidate and diff; do not accept a revision solely because few pixels changed.

E05 fit residuals measure agreement with annotated boundary samples, not whole-image fidelity. Check apparent widths at native raster scale, internal band boundaries and contour shape independently. Reject high-residual or degenerate fits. Never claim a low training residual proves accurate reconstruction.

E06 color labels may be unknown; diagnostic alpha is not reconstructed transparency. Check edge coverage and sample provenance before fitting; a handful of noisy or correlated samples cannot validate an entire contour. Validation used for model selection is not an independent final test.

E07 contour round-trip validates the observed label map, not source classification or artistic fidelity. Treat pseudocolors as diagnostics. Preserve unknowns, holes and diagonal detail; compare source evidence before fitting or merging fragmented regions. See ../../references/historical/spatial-regions.md.

E08 withheld-label tests retain RGB, so their scores measure label consistency rather than restoration of missing pixels. Newly proposed ambiguous labels are unverified; fewer connected components does not prove fidelity. Inspect source evidence, preserve true small details and never treat unknowns as inferred transparency.

E09 benchmark reports exact RGB, pooled and per-image accuracy, MAE, rare-color exact recall and observed color-edge F1. These are distinct diagnostics on known-original synthetic corruption, not semantic fidelity. Separate raw and oracle-palette results; use independent held-out assets and conditions for subsequent algorithm selection. See ../../references/historical/reconstruction-benchmark.md.

E10 held-out real asset IDs separate known-size results from blind grid coverage. No original palette provided. Palette clustering may lower MAE while worsening exact RGB and detail; do not rank candidates on one metric. Report abstentions and failed hypotheses, not only successful cases. See ../../references/historical/adaptive-reconstruction.md.

E11 tests pitch and phase jointly on disjoint asset IDs with changed corruption parameters. The new periodic detector improves noisy/LCD coverage but produces wrong hypotheses; native periodic art can mimic an optical grid. Preserve abstention and alternatives. Cross-cycle validation selects the period and is not independent final validation. See ../../references/historical/degradation-analysis.md.

E17: use the explicit review schema in ../../references/agent-decision-protocol.md. Inspect actual source, current native raster and enlarged nearest-neighbor preview; cover all declared components and all criteria. Record pass/revise/uncertain and reasons. Algorithmic metrics are advisory; never pass because of low loss alone. Selecting another revision invalidates the review. User rejection supersedes an agent verdict.

E18: read ../../references/agent-reconstruction-loop.md. The loop's whole-image packet export is not proof that the reviewer saw it. Open actual images, evaluate at native and integer zoom, and record a specific justified review for the current revision. If unresolved, use revise/uncertain; budget exhaustion is unaccepted. Do not silently equate artistic review attestation with a Nokia device test.
