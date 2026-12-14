---
name: image-reconstruction
description: "Reconstruct a reference image, extract sprites or analyze geometry and candidate pixel grids."
---
# Image Reconstruction

Read ../../references/quality-contract.md before processing. Explicit user requirements take precedence. Use only requested assets and keep originals unchanged. Distinguish confirmed evidence, inference and artistic decisions. Never claim a physical-device test unless performed. Use the tool environment to run Python when available; otherwise provide the script and clearly mark unexecuted steps.

Read ../../references/reconstruction.md. Identify whether input is a native raster, screen photo, generated imitation or unknown. Preserve original dimensions and source hash. Mark screen corners and element bounding boxes using actual image evidence. If requested, rectify perspective with a documented transform; never treat resampling as recovery of true pixels. Use `scripts/retro.py inspect` then `crop` or `rectify`; evaluate plausible native dimensions with `sample-grid` and compare candidates at equal integer zoom. Record uncertainty in a JSON element map using ../../references/element-map.example.json. For exact hand reconstruction, edit explicit palette and integer pixel rows, use `pixel-map` to render, and revise only failed regions. Do not automatically thicken contours, sharpen or regenerate the whole image. For AI-generated references without coherent grid, say exact recovery cannot be guaranteed. Deliver map, crops, candidates and comparison; optionally hand off to pixel-art or bitmap-typography.

Run the shared CLI from the plugin root: `python scripts/retro.py --help`. See ../../references/tooling.md for commands and dependencies.

For axis-aligned integer-scaled element crops, optionally run `python scripts/grid.py crop.png --output grid-report.json`. Read ../../references/grid-analysis.md; treat candidate lattices as hypotheses, not proof of native resolution. Abstention is a valid result.

For structural reference digitization, read ../../references/reference-digitization.md. Use `scripts/digitize_reference.py` with explicit measured regions and separate target dimensions, then author native sprites and assemble them with `scripts/render_page.py`. Analysis crops are not finished assets. Preserve reference aspect ratio; a static raster page is not a WML emulator.

Before authoring reconstructed elements, read ../../references/historical/techniques.md (HIST-ICON-02, HIST-SPRITE-01, HIST-QA-01). For miniature icons follow ../../references/historical/reconstruct-mini-icon.md. Freeze measured target bounds and semantic landmarks before drawing, and keep failed visual candidates draft. Historical analogues guide technique, not replacement of reference geometry.

For a matching miniature-icon category, generate a historical sample atlas using `scripts/historical_atlas.py` as documented in ../../references/historical/atlas.md. Inspect source crop and native samples separately. A sample is a technique reference, not a replacement for measured geometry.

For additional reference samples, consult ../../references/historical/library.md and collections.json. Distinguish actual downloaded raster assets from link-only historical collections. If the extended library exists, select relevant samples with `scripts/reference_library.py search`; never replace the source's landmarks or proportions.

In a full repository checkout the canonical historical raster library is `library/historical/`; inspect its index and original images. The portable runtime still includes six offline samples; do not assume the full repository library is bundled in the plugin.

Use the measured H06 baseline in ../../references/historical/graphics-analysis.md to guide candidate selection; never let corpus statistics override the user's source proportions or detail. Separate historical style hypotheses from pixel reconstruction fidelity.

Use ../../references/historical/geometry-analysis.md and `scripts/geometry_analysis.py compare` with explicitly annotated binary masks on a common target canvas and task-specific landmark tolerances. Never automatically resize or align away differences. Audit sub-element bounds, not only the page/banner envelope; a generated photo-like source is not a native pixel grid.

For component-level candidates, see ../../references/historical/component-reconstruction.md and `scripts/reconstruct_component.py`. Use a manually annotated binary source mask, explicit target size and reviewed palette. Compare center, area vote and area mean; area methods share their mask by construction. Trace cells explicitly when sampling fails. Never call this recovery of an unknown native grid.

Before sampling or tracing, classify the component and route readable text/custom lettering to bitmap-typography; regular objects to source-constrained geometry; curved decoration to shared-curve/lobe modeling; organic sprites to explicit grid tracing when appropriate. Record visible bounds as well as canvas size. Maintain separate faithful reconstruction and layout adaptation candidates; never standardize a reference object without labeling the adaptation. See E04b user review in ../../references/historical/component-reconstruction.md.

For explicit curved-decoration or wordmark candidates, use `scripts/structured_reconstruction.py` after semantic classification and source annotation. See ../../references/historical/structured-reconstruction.md. The tool does not perform automatic OCR, curve fitting or exact source recovery. Preserve prior accepted components and iterate only rejected ones.

For local corrections, use `scripts/iterative_refinement.py` and ../../references/historical/iterative-refinement.md: freeze a specific parent and explicit edit/lock masks before proposing a candidate, limit changed pixels, reject any changes outside the permitted area, preserve a reversible revision log. This gate does not detect defects or generate candidates.

E05 structure-specific fitting: decompose regions into compatible structural hypotheses (straight bands, concentric curves, closed contours, text, exact repeating textures, unknown). A region may contain several layers. Fit annotated boundaries with `scripts/structure_fitting.py`; use explicit coordinate mapping and residual tolerances; do not force unsupported structures into a circle or line. See ../../references/historical/structure-fitting.md. Automatic segmentation is not yet implemented.

Before fitting geometric structures, use `scripts/structural_evidence.py` to extract observed color-pair edge samples under exact colors or explicit RGB prototypes with distance/margin gates. Keep unknown pixels unknown, and distinguish source coordinates from native target coordinates. It is not semantic segmentation. See ../../references/historical/structural-evidence.md.

Use `scripts/spatial_regions.py` on E06 color-label reports to extract exact four-connected regions, adjacency and closed pixel-cell boundary walks with lossless scanline checks. This is source-label geometry, not inferred semantic objects or native-grid recovery. Do not automatically fill unknowns or erase small components. See ../../references/historical/spatial-regions.md.

E08: use `scripts/spatial_refinement.py` to propose only unknown opaque color labels with fixed original seeds, two-scale spatial consensus and explicit color gates. Keep proposed labels distinct from confirmed evidence; no recursive propagation, automatic deletion or native-grid recovery. See ../../references/historical/spatial-refinement.md.

E09 controlled benchmark (`scripts/reconstruction_benchmark.py`) shows sampler choice depends on observation degradation. Center may preserve LCD-like cell interiors; area may help against independent noise but blend boundaries or dark grid lines. Do not select using unknown ground truth or filter finished pixel art. Known size/extent and oracle palette are privileged experimental inputs. See ../../references/historical/reconstruction-benchmark.md.

E10 `scripts/adaptive_reconstruction.py` generates raw and observed-palette candidates using a supplied canvas or the existing strict integer-grid diagnostic. Preserve both candidates. Do not assume a detected lattice is the art grid; abstain on unsupported evidence. The initial sampler heuristic underperforms the best fixed baselines in several corruptions; see ../../references/historical/adaptive-reconstruction.md.

E11: `scripts/degradation_analysis.py` reports separate periodic edge and dark-line hypotheses for axis-aligned integer grids under degradation. Do not infer a native grid solely from a dark valley or repeated art. Compare with the strict grid.py result; neither is universally reliable. Read ../../references/historical/degradation-analysis.md before using the diagnostic. No automatic recovery or model arbitration yet.

E12: use `scripts/inverse_rendering.py` to compare native candidates by forward-rendering them to the same observation extent. Read ../../references/historical/inverse-rendering.md. Preserve near-tied rasters and distinguish model ambiguity from native ambiguity. A low residual is not original-raster proof; keep semantic/geometry and visual review separate. E11 parameters and structural candidates require explicit manifest mapping.

E13: use `scripts/joint_optimization.py` for bounded color/model refinement with supplied canvas size. Read ../../references/historical/joint-optimization.md. Preserve near-tied rasters and treat held-out pixel error as conditional evidence, not proof of origin or statistical independence. Never replace structural/visual QA or infer LCD origin solely from a periodic fit.

E14: use `scripts/palette_detail_recovery.py` on a supplied full canvas to test clipped-noise color recovery and conservative palette hypotheses. Read ../../references/historical/palette-detail-recovery.md. Retain unpooled and raw alternatives; protect intentional gradients and isolated detail, and review uncertain colors visually. Do not force global quantization or claim original palette from a good observation fit.

E15: use `scripts/unified_reconstruction.py` for unified hypotheses and pixel disagreement maps. Read ../../references/historical/unified-reconstruction.md. Supply authored structural rasters explicitly, retain competing geometries, and review local edits. Dark-line phase is not art-grid evidence. Zero disagreement is not proof of correctness; lock masks constrain local edits only. Do not replace semantic and visual QA.

E16: use `scripts/spatial_adaptive_reconstruction.py` for supplied complete canvas and spatially heterogeneous observations. Read ../../references/historical/spatial-adaptive-reconstruction.md. Preserve E15 anchor and all optical region bounds. Distinguish optical partition from structural labels; inspect residual bias separately from candidate disagreement. Do not substitute geometric templates for actual contours or claim a diagnostic map establishes accuracy.

E17: read ../../references/agent-decision-protocol.md. Initialize the local evidence workspace only from an aligned observation and explicit canvas. Use inspect to choose tools and areas (including outside diagnostic suggestions), propose explicit pixel edits and decide with source evidence. A worse mathematical score may be selected with an explicit artistic tradeoff. Preserve locked pixels and prior revisions; require whole-image artistic review before acceptance. Do not claim map probabilities or genuine review from automated tests.

## E18: operate the agent reconstruction loop
Read ../../references/agent-reconstruction-loop.md and ../../references/agent-decision-protocol.md. You are the visual agent; the Python controller is your tool, not a model. For a requested reconstruction with aligned observation and supplied native dimensions, initialize E17 then start E18. Read `next`, open actual source/current/inspection images using available visual tools, select the necessary analysis tools, and submit one revision-bound action via `step`. Use arbitrary areas, not just advisory regions. Inspect proposed candidate and diff before select/reject; justify any tradeoff. Refresh diagnostics after changes when useful and re-inspect the whole current revision. Continue within budget until genuine artistic review passes or evidence/budget is insufficient. Report unaccepted candidate and reasons if stopped; never synthesize a pass from scores or test fixtures. Do not call the lower-level mutation commands while the loop is active. Resume via `next` after interruption, not a new workspace. A terminal loop is not physical device verification or release.
