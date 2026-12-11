# Historical graphics technique cards (H02)

Read [sources.json](sources.json) for source IDs, locations, evidence classes and rights.
These are original operational adaptations, not reproductions of tutorials. Historical observations, studio rules and technical checks are separate. Never let a historical sample override the user's reference geometry.

## HIST-ICON-01 — miniature outline workflow
Evidence: mini-icons-2007, steps 1–8 (period tutorial).
Observation: author constructs a 14x14 page icon with a one-pixel pencil, interior tone, inner highlights/shadows and reusable layers. 14x14 is the example, not a Nokia requirement.
Studio procedure: lock target box from measured layout; outline the reference silhouette on that integer grid; inspect it before adding interior features. Reserve colors for identifiable details. Keep highlights and shadows inside the silhouette unless the reference says otherwise. Build a shared palette across related icons. Preserve thin strokes; do not auto-dilate. Compare isolated icon at 1x and integer zoom.
Check: actual asset size, opaque bounds, required landmarks, palette consistency; human/model visual review of shape and outline width.

## HIST-ICON-02 — silhouette and detail ordering
Evidence: mini-icons-2007 (outline before fill); yu-basics-modern (later supplementary technique, outline cleanup).
Studio procedure: identify semantic features (folder tab, gamepad buttons, book spine, cat ears/eyes). Lock anchor positions and proportions. Start with silhouette and outer contour; use explicit pixel runs for diagonals and curves; then internal features. Check for unwanted stray pixels, but never remove intentional isolated eyes or highlights merely because they are isolated.
Check: compare candidate against the crop, assess each landmark, log any necessary compromise. No automated score certifies recognition.

## HIST-COLOR-01 — controlled tone
Evidence: mini-icons-2007 (shared swatches, interior gradient or fill, inner light/dark border); yu-basics-modern (later supplementary shading).
Studio procedure: sample representative color clusters from source, exclude simulated LCD mesh as a hypothesis rather than a fixed filter. Choose palette entries deliberately; preserve color roles across the set. Interior tonal transitions are allowed when evidenced by the reference. No automatic global sharpening, dithering, outline thickening or interpolated final resizing.
Check: indexed GIF export, explicit transparency, visible color count and palette audit. Palette budgets are author decisions, not universal era limits.

## HIST-SPRITE-01 — separate size variants
Evidence: tietze-softgames, artist's later account of period J2ME graphics, Stealth Tank and Lands of Gore.
Observation: distinct target splash-screen sizes were required, including 128x128; artist describes organizing sprites on larger sheets.
Studio procedure: maintain reconstruction master separate from per-device adaptation. Build variants deliberately, using native pixel maps or components. Use contact sheets for study; record source/cell boundaries. Do not stretch a tall reference into a square without an explicit design decision.
Check: native dimensions, clip/overlap checks, compare relative size and position before/after adaptation.

## HIST-TYPE-01 — bitmap typography
Evidence: henderson-pixel-font, part 1 (date unverified, auxiliary); no confirmed Nokia glyph corpus.
Studio procedure: distinguish custom logo lettering from browser text. Measure cap height, baseline, glyph widths, spacing and distinctive strokes. Reconstruct each custom glyph; compare word width and line weight. Do not substitute a generic 5x7 font and bold it as a shortcut. Real WML labels should remain text unless explicitly requested otherwise.
Check: exact text, glyph and word bounds, visual review; font match unverified without genuine reference.

## HIST-WAP-01 — early Series 40 image behavior
Evidence: nokia-wap-2002, p.17, section 4.3.
Observation: the documented browser supports WBMP and GIF, gives a maximum visible graphic area of 122x96, allows images in tables and as links, and starts images on a separate line rather than beside ordinary text. Alternative text is recommended.
Studio procedure: test a simple table-based icon menu as a candidate, not a guarantee of 6610i behavior. Supply alt text. Keep chrome/browser selection outside authored graphics where possible. Treat 122x96 as provisional family-level budget. Don't use a full 128x128 raster as a claim of feasible WML page layout.
Check: static XML/asset validation plus actual emulator or handset test. HTML is an approximation only.

## HIST-QA-01 — release gate (studio rule)
Evidence: project's prior reconstruction failures and quality contract; not a rule quoted from a historical artist.
For each element record source crop, locked target bounds and landmarks, candidate pixel map, comparison, visual decision and deviations. Failed visual checks block automatic integration; draft comparisons are allowed but must stay draft. Geometry, palette and GIF validity are necessary, never sufficient to certify historical authenticity. Do not certify unknown artwork as Nokia-native.
