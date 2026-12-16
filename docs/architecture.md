# Architecture

## Boundaries
- `skills/`: six independently invoked workflows; shared quality contract controls invariants.
- `scripts/retro.py`: deterministic offline CLI; no network service or device writes.
- `references/`: device profiles, source inventory, methodology and shared schemas/examples.
- `assets/`: public-safe fixtures/templates; private research assets remain local.
- `tests/`: synthetic fixtures and reproducible checks.

## Data flow
Original reference → provenance and element geometry → candidate grids → explicit native pixel maps → indexed GIF → device adaptation → WML + optional HTML mock → QA report. Preserve originals, reconstruction master and target assets separately. Keep inferred and confirmed facts distinct. No automatic outline dilation, sharpening or smoothing of final pixel assets. Preview zoom is nearest-neighbor only.

## Extension points
Device profiles must record source and uncertainty; additional renderers must identify real emulator vs mock. Future MCP/editor integrations should wrap stable CLI operations rather than duplicate algorithms. No hosted service until a concrete need is demonstrated.

## Release discipline
Repository is the development source; private installed plugin is a separate release target. Build portable packages from reviewed source. Private reference overlays require explicit inclusion and must not be committed publicly. Verify version parity, manifests, six skills, unit tests and asset references before release. Do not claim device compatibility from HTML alone.

## Reproducible packaging
`scripts/build_plugin.py` defines the public runtime payload explicitly. Unknown files are excluded rather than discovered recursively. Manifest parity, skill paths, symlinks and archive byte identity are tested independently of optional browser execution. CI tests the checkout before producing candidate artifacts; publishing and private-plugin updates are separate manual operations.

## Historical evidence layer
`references/historical/` separates source metadata (access and rights), operational technique cards, and a task recipe. Six existing skills read the relevant cards; the offline `historical_sources.py` query exposes source leads by topic. Six attributed Silk PNGs are stored as portable base64 and materialized with Git blob identity checks; no proprietary firmware artwork is shipped. Future licensed atlas assets must carry native dimensions, per-file provenance and attribution; source links do not grant redistribution rights.

The initial historical raster corpus is indexed in `assets/historical/silk-1-3.json`; `scripts/historical_atlas.py` provides native asset selection, alpha/palette metrics and attributed nearest-neighbor contact sheets. It is a research corpus, not a renderer or a geometry constraint solver.

## Agent decision layer (E17)
The agent receives versioned diagnostic evidence, native pixel coordinates and competing candidates. It may investigate any region and select a worse-scoring reconstruction with an explicit source-based tradeoff. Hard constraints apply to native dimensions, edit masks, user locks and revision integrity, not heuristic rankings. Artistic review covers the whole image and declared components; a later selected revision invalidates that review. See ../references/agent-decision-protocol.md. E18 orchestration and E19 practical acceptance remain separate.

## Agent reconstruction cycle (E18)
The host visual agent drives `scripts/agent_reconstruction_loop.py` with revision- and event-head-bound actions. The controller provides advisory routing, exact inspection packets, bounded edits, updated fixed-model diagnostics, and explicit terminal outcomes. It resumes from the E17 event chain and never invents artistic judgments. No embedded LLM or network service. See ../references/agent-reconstruction-loop.md; E19 practical acceptance remains pending.

## Drawing-first integration candidate
Default path: inspect reference and target canvas → native historical study packet → agent-authored pixels and deliberate target layout → visual and technical QA. E01–E18 are optional specialist tools. The portable package contains a pinned public library; private RM-37 and noncommercial research are opt-in local evidence, not redistributed. See ../references/studio-workflow.md.
