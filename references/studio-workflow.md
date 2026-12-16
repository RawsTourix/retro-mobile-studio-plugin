# Studio workflow — drawing first

Retro Mobile Studio is a drawing assistant for the host visual agent.
A reference describes WHAT to draw; historical samples show HOW artists
handled native pixel constraints. The supplied target size is authoritative.
The agent authors pixels; the tools assist it. Neither sample similarity nor
forward-render loss determines artistic acceptance.

## Default workflow (most tasks)

1. Inspect the actual reference. Establish the target canvas, intended use
   (full-screen graphic, standalone sprite, or WAP content), important
   landmarks, and constraints. Preserve source proportions and original
   bytes; record deliberate adaptation separately. For a photo, optionally
   rectify/crop for analysis; never mistake it for a native grid.
2. Study actual relevant images from the library at the intended component
   size. Use one command for a useful group, not one command per pixel:
   
       python scripts/studio_study.py --query folder --size 13 11 --focus shape --out-dir work/folder-study

   Optional --reference work/crop.png puts the unscaled source crop in the
   packet. --focus shape/palette/texture/type/layout selects a practical
   study emphasis, not a compulsory object taxonomy. Use English motif
   tokens or omit query for technique examples. --text "Music" generates
   historical bitmap-font specimens; use the actual glyphs as a study.
   --nokia-display work/rm37/display adds an explicitly available private
   decoded resource collection, prioritized by native size. Never pretend
   those local resources exist if they do not.
3. OPEN atlas.png, native sample PNGs and reference crop. Select useful
   examples and articulate a few transferable techniques in concrete
   pixel terms: e.g., where the contour turns, how highlights occupy
   clusters, how a small font keeps counters open. Distinguish named web
   matches from generic technique and device-size analogues. A numerical
   ranking is not a semantic match. Avoid copying unrelated silhouettes.
4. Draw directly on the intended native grid using explicit pixel maps,
   Pillow, component rasterizers or authored glyphs. Begin with accurate
   silhouette/landmarks, then contours, internal clusters, palette and
   texture. Use as many colors as justified by the reference. Compare
   against the source at native and nearest-neighbor zoom; change the
   drawing rather than merely rationalizing a bad fit. Compare each edit
   against the previous candidate at equal native scale and zoom. Keep a
   better baseline even if it is algorithmically generated or less tidy;
   do not redraw a satisfactory element merely to simplify its palette,
   sharpen it or make it conform to a historical example. A local failure
   is not a reason to redraw the whole image. For simple work do not run
   the full E01–E18 reconstruction pipeline.
5. For a page or multi-element image, plan target boxes BEFORE drawing
   components. Keep a faithful master separately if needed. Preserve
   important relationships, relative visual weights, baselines, reading
   order and spacing. If a component cannot fit, deliberately redraw it
   at the new size; do not stretch or just pad the whole page. Compose
   native layers with scripts/render_page.py (explicit sizes, placements,
   alpha and overlap). A full-screen bitmap is not an actual WML layout.
6. Inspect the whole image and key components in context. Fix concrete
   defects; keep previous candidates. Check dimensions, legibility,
   clipping, alpha, indexed export and source deviations. Deliver the
   native image, nearest-neighbor preview and editable drawing source
   when appropriate. Mark unresolved artistic problems; never approve
   solely by mathematical score or claim a physical phone test.

## Choose the right amount of tooling

- Straightforward new drawing or adaptation: use study, native authoring,
  composition and visual QA. A single inspected study packet may serve
  many related components.
- Enlarged actual pixel art: optionally use grid.py, degradation_analysis.py
  and E12–E16 to generate diagnostic candidates. Accept abstention.
- Difficult photo/ambiguous structure: use source masks, annotated
  landmarks, structural evidence, candidate palettes, E15/E16 diagnostics.
  The photographic residual is not a fidelity score for intended art.
- Repeated local edits or complex audited restoration: optional E17/E18
  workspace and bounded loop; use its documented actions. Do not require
  an event ledger for an ordinary drawing. Artistic judgment remains yours.
- More detailed technique and evidence: historical/techniques.md and
  historical/graphics-analysis.md; specialist research notes in skills
  directories; historical source catalogs and the tooling reference.

## Library availability and scope

The default portable build contains the reviewed 1144 Silk/Mini images,
six BDF fonts and two game-art tilesheets, original bytes and provenance.
The small six-icon fallback remains usable if the full data is absent.
These are not original Nokia resources. Private RM-37 display exports
remain explicitly local and optional; derived mask/scheme assumptions
must be disclosed. Research-only Lethal Metal graphics are not packaged
or default reusable assets. Link-only entries are not available pixels.
An explicit --research-library library/historical/research-only/lethalmetal can be used for noncommercial local study only; do not reuse its assets as unrestricted output. Do not silently fetch network archives. Use actual samples, not just the
catalog metadata, and preserve attribution when reusing licensed artwork.

study.json describes availability, native measurements and sample roles.
The atlas is an integer-zoom visual study, not a proposed drawing; the
per-sample PNGs are first-frame RGBA study copies or font specimens.
The original library files remain byte-identical. Technique rankings are
limited heuristics within a bounded size-near pool, not a trained visual
search model. Missing analogues are normal: draw the reference yourself.

## Definition of completion

The result is useful at the requested native resolution and has been
visually compared with the source and, when relevant, historical samples.
Aesthetic and technical checks are separate. A documented technical pass
does not imply artistic acceptance; a user's rejection takes precedence.
No final work is accepted merely because the budget ran out.
