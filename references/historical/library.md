# Full historical reference library

**Integration update:** the reviewed public Silk/Mini corpus is included in the portable drawing-first candidate. Use `scripts/studio_study.py` as the main agent entry point. Statements below about the optional library describe older builds.

The small built-in Silk corpus remains usable offline. The extended library is a separate, optional data directory, not an automatic part of the plugin archive. It retains original PNG/GIF bytes, native resolution, source revisions, author credits, license notices, per-file SHA-256 and first-frame pixel metrics.

## Two whole collections

- Silk 1.3: approximately 1000 historical web PNGs, 16x16, Mark James, CC BY 2.5. The accepted count range accounts for archive variants.
- Mini: 144 historical web GIFs, varying native sizes, Mark James, original notice permits free use for any purpose. Preserve original terms rather than incorrectly calling Mini MIT.
- Both use pinned mirror revisions in collections.json. They are not original Nokia artwork.

```
python scripts/reference_library.py build --download-cache work/downloads --out-dir work/reference-library
python scripts/reference_library.py search --library work/reference-library --query files --size 14 12 --limit 24 --preview work/files.png
```

Alternatively provide the two pinned GitHub ZIPs explicitly with `--archives silk.zip mini.zip` (catalog order; `--pack silk` for one). No external code is executed. The importer validates the expected archive paths, license text marker, native format, permitted dimensions and counts. It records SHA-256 of the actual archive and each original file. A locally supplied ZIP is not independently authenticated merely by its filename, layout or license marker. Keep original provenance and obtain trusted copies. Only the download path obtains archives from the pinned codeload URLs.

Index search matches filename tokens and a small semantic alias vocabulary, ranks size distance, and optionally generates a nearest-neighbor contact sheet. This is not semantic image recognition. Use the original native sample when making a decision, and inspect animation frames separately where needed.

## Mobile-first research queue

collections.json also lists original Japanese mobile pictograms (DoCoMo's documented 176 12x12 symbols), J-Phone/SoftBank, J2ME portfolios, Nokia, WAP and bitmap typography leads. These are link-only, not imported or licensed for redistribution. A future local index for user-authorized resources must separate research-only samples from distributable files, preserve per-file provenance, and support animation, sprite sheets, typography, color profiles and multiple native dimensions. Do not publish private references or proprietary firmware. Do not classify modern releases as period work merely because the collection began during the 2000s.

## Acceptance

Synthetic tests verify importer, count/license checks, byte preservation, search, preview and no-overwrite behavior. A separate CI job downloads the pinned data and builds the actual corpus; inspect that job and its artifact before claiming an imported full collection. The runtime package intentionally retains only the small existing bundled sample and the library tools.

Native Mini GIF sizes vary; preserve each original logical screen, including 16x15. The first real import exposed the incorrect fixed-size assumption.

## Permanent repository snapshot
The canonical public data path is `library/historical/`, separate from runtime package files. The initial snapshot is committed at `977fd0f6a5bdeb2f0541430a6bb948f049389389`: 1000 Silk PNGs and 144 Mini GIFs. Search it directly with `python scripts/reference_library.py search --library library/historical --query folder --preview work/folders.png`. No download is needed in a full repository checkout. The materialization workflow is restricted to the development branch and generates `originals/silk/`, `originals/mini/`, `licenses/`, `index.json`, and `ATTRIBUTION.txt`. A snapshot is considered present only after its files are committed and independently checked in Git. GitHub Actions artifacts are temporary convenience copies, not canonical storage. Research-only sources remain catalog links and may not be copied here without rights review.
