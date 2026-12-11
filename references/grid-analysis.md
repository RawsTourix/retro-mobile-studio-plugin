# Integer edge lattice analysis (experimental)

Run `python scripts/grid.py crop.png --output grid-report.json` from plugin root.
This read-only diagnostic estimates observed lattices in axis-aligned integer-scaled crops. It does not recover original artwork or assert native dimensions.

Compute mean premultiplied RGBA edge magnitudes along each axis. Search integer pitches 2..32 (configurable up to 64) and group edge energy by coordinate modulo pitch. Require at least four supported boundaries, span >=40% of the axis, at least 85% of energy in one phase, normalized concentration >=0.70, and observed GCD of supported gaps equal to pitch. Abstain if both axes do not qualify or competing eligible candidates have scores within 0.05.

Phase is the boundary-coordinate residue, not the intra-cell sample phase of sample-grid. Complete-cell bounds exclude partial outer cells. Scores are heuristic, not probabilities. Repeating designs or LCD subpixels can mimic an art grid. Native 1x, sparse icons, JPEG, perspective, moire and generated imagery may cause false candidates or abstention. These cases are not validated. Never infer the original screen resolution from an entire phone photograph.

Review cropped candidates at integer zoom; use explicit sampling and targeted pixel-map corrections. Keep reconstruction and device adaptation separate. No automatic outline thickening or sharpening.

Ten synthetic tests cover anisotropic scaling, cropped phase, harmonic rejection, blank/noise/gradient/one-axis negatives, hidden RGB, input limits and CLI source preservation. Photo and JPEG tests remain future work.
