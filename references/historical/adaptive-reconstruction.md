# E10 — adaptive sampling and observed palette candidates

This experimental tool works with single-frame opaque observations (up to two million pixels) and target canvases up to 128x128. It does not infer alpha, perspective, semantics, missing pixels or a fractional lattice.

Without a supplied size it calls the existing conservative integer-grid diagnostic (grid.py, unchanged blob ebd3f038fd055627ba1ff343c6cfbb48a7033fa4), crops to complete cells only, and abstains if either axis is unsupported. A grid candidate is not proof of original dimensions; partial outer cells are excluded, not recovered. With --size W H the entire supplied observation is assumed to correspond to that canvas, without automatic alignment. Observations smaller than the target in either dimension abstain.

The sampling heuristic uses the minimum observation-to-target pitch, median difference of area vs five interior samples, and median range among the five samples. For pitch <4 choose center; otherwise choose BOX area if median area/core difference <=3 RGB units per channel, core mean otherwise. This is an initial heuristic, not a validated corruption classifier. A separate palette candidate groups observed sampled RGB colors by deterministic frequency-ordered seeds and radius min(12, median core range). The representative is an observed member nearest the frequency-weighted mean. Nearby colors can collapse; a far isolated color remains distinct. The radius constrains distances from the seed, not every pairwise distance. No true palette or Nokia palette prior is supplied. Both raw and clustered candidates are saved; neither is automatically accepted. No mandatory recoloring of native art.

```bash
python scripts/adaptive_reconstruction.py work/observation.png --out-dir work/adaptive-blind
python scripts/adaptive_reconstruction.py work/observation.png --size 24 24 --out-dir work/adaptive-known-size
```

Output raw.png, palette-candidate.png and report.json when a candidate exists; only report on abstention. Report records source hash, grid/complete-cell information, chosen sampler, heuristic diagnostics, cluster contents and color counts. Preserve unknown and reviewed components separately. Source and output stay local.

## E10 held-out asset-ID baseline

Exclude all 64 real asset IDs from E09. Select up to four remaining assets per original Nokia mode/size stratum and Mini/Silk collection by ascending SHA256 of E10-heldout-v1:<ID>. Two remaining large mono Nokia assets available; total 18 Nokia and 8 web assets. Source ZIP CRC checked, web SHA-256 checked against index, Nokia dimensions checked. Asset IDs do not overlap E09, but related animation frames may still be correlated. Reuse E09 corruption families with new deterministic noise seeds; white RGB composite and known canvas for sampler benchmark. No oracle palette. This is not independent unseen corruption-family validation. Private driver and source identifiers remain local.

Blind grid trial: 26 each for clean5, noise5, jpeg5, lcd5, fractional. Clean: 22 candidates, all correct complete canvas and exact raw RGB, four abstain. JPEG: three candidates, all correct canvas, no exact full-image recovery, 23 abstain. Noise, LCD and fractional: all abstain. Fractional has no correct integer grid in this experiment. No wrong candidates on this sample; coverage low, not general false-positive assurance.

Known target size: 26 x 5 profiles x 6 methods =780 scored cases (four E09 baselines plus adaptive raw and inferred palette). All 26 undersampled inputs abstain and are excluded from paired comparison. Adaptive method selected area in all clean/noise/JPEG cases, core in 25 LCD cases and area in one, center in all fractional cases.

| Profile | Raw adaptive mean asset exact % | Clustered exact % | Raw pooled MAE | Clustered pooled MAE | Best fixed baseline MAE |
|---|---:|---:|---:|---:|---:|
| clean5 |100|100|0|0|0|
| noise5 |0.51|11.16|2.465|2.096|2.024 (median-center)|
| jpeg5 |27.97|26.50|2.767|2.652|1.960 (median-center)|
| lcd5 |1.96|0.29|6.896|6.693|4.808 (center)|
| fractional |25.75|15.19|6.325|6.235|6.325 (center)|

The adaptive heuristic does not beat best fixed baseline across this sample. Palette clustering improves pooled MAE for four corrupted profiles, but improves exact RGB only for noise. Rare-color recall on noise rises from 1.27% to 39.32%; this is still low. On LCD the chosen method loses to center, and estimated palette reduces exact accuracy. Do not claim adaptive reconstruction solved. The earlier E09 oracle-palette numbers cannot be compared directly to E10 raw numbers. Nine synthetic tests pass locally, including exact clean identity, cropped integer lattice, flat and undersampled abstention, alpha rejection, isolated colors and determinism. Exact code/test blobs b56afc67f351d35e744ecbd513b31220374a3e0c and f19b129352383f2dcb35288c060181dae24443a1. Previous CI69 succeeded. Next: robust phase/pitch evidence under corruption, explicit LCD/blur/noise model competition, palette estimation with spatial support and protection of gradients, independent corruption holdout. Do not tune against the held-out E10 set and then report it as independent. The rejected WAP components remain unresolved.
