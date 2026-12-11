# Validation of 0.1.0
- Package manifest JSON and six skill YAML frontmatters: parsed and checked.
- Seven deterministic unit tests: passed (pixel map, transparent GIF roundtrip, exact comparison and mismatch rejection, manual grid sampling, projective identity transform, WML local link check, JAD/JAR size check).
- Additional CLI smoke checks: crop and integer zoom passed.
- Optional HTML renderer: not validated in this environment. The bundled browser executable is absent; system Chromium starts but navigation is blocked by the environment administrator. Do not claim rendered results until tested in an authorized runtime.
- No physical Nokia, WML emulator, firmware extraction, or end-to-end skill invocation tests performed.

## Public repository import
Historical results above refer to the private package baseline. Re-run tests from this repository before treating them as current CI evidence. Public manifest and documentation were adapted; private visual assets are excluded.

## 0.1.1 development candidate
The 0.1.0 results above are historical. New package and synthetic fixture tests must be run on the candidate commit. See GitHub Actions for observed results; no handset or installed-plugin test is implied.
