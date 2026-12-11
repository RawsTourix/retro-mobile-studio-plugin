# Build and CI

Version 0.2.0 is a development candidate, not an installed release.

## Local checks

From the repository root:

```sh
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python scripts/build_plugin.py --output dist/retro-mobile-studio-0.2.0.zip
```

Run the same build to a different output path and compare SHA-256. Identical source bytes are the reproducibility boundary; use a consistent checkout (the repository pins LF for text). The archive stores files without compression, sorted names, fixed DOS timestamps and Unix regular-file permissions. It refuses to overwrite files and rejects symlinks on allowed source paths. The allowlist is deliberately explicit; adding a runtime file requires updating it and tests. This is not a scanner for secrets embedded in approved files. Review source changes before release.

The package includes the two existing manifests and their referenced assets; the internal checks are not full official schema or installation validation.

## CI policy

- Linux Python 3.10, 3.12, 3.13 and Windows Python 3.12 run core tests.
- A separate Linux browser job installs Playwright Chromium and runs the optional browser tests.
- A package job runs after both pass, builds twice, verifies identical bytes, and uploads the candidate and checksum.
- Pull requests do not publish releases, update the installed plugin, or require private references. Workflow permissions are read-only.

The synthetic pixel fixture is authored for this project and contains no personal material. HTML rendering verifies only the HTML fixture, not the behavior of a real WML browser.

Acceptance: inspect runs for the exact PR head SHA. Keep device tests, actual plugin installation, and licensing decisions separate.
