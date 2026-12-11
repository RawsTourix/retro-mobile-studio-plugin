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
`references/historical/` separates source metadata (access and rights), operational technique cards, and a task recipe. Six existing skills read the relevant cards; the offline `historical_sources.py` query exposes source leads by topic. No downloaded artwork is shipped at this stage. Future licensed atlas assets must carry native dimensions, per-file provenance and attribution; source links do not grant redistribution rights.
