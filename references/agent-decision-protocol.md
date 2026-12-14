# E17 — Agent Decision Protocol (v1)

The computational engine advises; the agent interprets source evidence;
an explicit whole-image artistic review determines acceptance. No numeric
threshold or diagnostic region can approve an image. The agent can edit
any explicitly authorized rectangle, including areas where all algorithms
agree. Historical analogues guide technique, not replacement of source.

## Authority and input

Hard constraints: supplied native dimensions (<=128 per axis), opaque
RGB in this protocol version, integer pixel edits, declared edit rectangle,
immutable user lock mask, pixel budget, revision integrity. Advisory:
E15/E16 model fit, disagreement, residual bias, structural hypotheses.
The lock mask protects the initial candidate's pixels after initialization;
it is not a constraint on its earlier algorithmic generation.

The input is an already aligned observation (>=2x per native axis).
Preserve the unmodified supplied input bytes. If rectification/cropping
was done earlier, keep the original reference and transform separately
with the earlier digitization workflow. E17 does not rectify a photo,
infer native dimensions, or export device-ready WML/GIF. For a generated
reference, exact original pixel recovery may be undefined.
Use a new private workspace outside the checkout or under work/.

## Evidence package

    python scripts/agent_decision_protocol.py init work/aligned.png --size 24 24 --workspace work/session --source-class generated_reference

Optional --components JSON array of {"label":"meaningful name","box":[x,y,X,Y]}
in native half-open coordinates, up to 16. Components are annotations, not
automatic semantic labels. Optional --lock-mask is a same-size binary L PNG.
The E15/E16 candidate bank, original supplied bytes, observation, reports,
maps and lock mask are saved with SHA-256. Initial native revision is the
E16 candidate; it is explicitly unreviewed. Diagnostic connected regions
are bounded suggestions, not probability, not an exclusive edit scope.
Maps describe the initial revision; flag stale after any selected edit.
The manifest exposes their provenance and authority. No map refresh in v1.

## Region inspection

    python scripts/agent_decision_protocol.py status --workspace work/session
    python scripts/agent_decision_protocol.py inspect --workspace work/session --box 2 3 12 14 --out-dir work/inspection-01

Inspect returns current revision, native and enclosing observation coordinates,
row-major RGBA pixels, local palette, candidate differences, overlapping
suggestions, stale-map flag and tool routing notes. Optional inspection
directory exports observation crop, native crop and nearest-neighbor 6x zoom,
map crops and up to four alternatives ordered by similarity to current.
Other alternatives remain in the candidate bank. Inspect source and full
composition as well as suggested regions. Use geometry_analysis,
structure_fitting, structural_evidence, bitmap-typography, or historical
library when relevant; no mandatory tool sequence.

## Propose and decide

    python scripts/agent_decision_protocol.py propose --workspace work/session --spec work/proposal.json

Example proposal (replace parent with current revision from status):
{
  "parent": "CURRENT_REVISION_HASH",
  "box": [2,3,12,14],
  "reason": "Source contour continues through this cell.",
  "evidence": ["source","observation","r000"],
  "max_changes": 2,
  "edits": [{"xy":[4,5],"rgb":[120,180,220]}]
}

Evidence IDs must exist in manifest: source, observation, e15, e16,
disagreement, residual_bias (when available), candidate hash or region/
component ID. References establish traceability, not correctness.
E04d revise/rollback enforces masks, locks, budget, exact outside-region
preservation, and restoration of parent. Save candidate, diff and full
edit log; do not change current until a decision is made. Report fixed
global E12 RGB/edge loss before and after; it may be misleading for
spatially heterogeneous observations.

    python scripts/agent_decision_protocol.py decide --workspace work/session --spec work/decision.json

Decision fields: id (proposal ID), decision (select/reject), reason,
evidence, and tradeoff (required only when selecting a worse-score candidate).
A justified artistic override is permitted. Selection changes current but
does not approve the result. Sibling pending proposals become stale.
Rejection leaves current unchanged. All previous native revisions retained.

## Whole-image artistic QA

    python scripts/agent_decision_protocol.py review --workspace work/session --spec work/review.json

Reviewer supplies current revision hash, reviewer role/identity,
whole_image_inspected: true, verdict: pass/revise/uncertain, overall reason,
criteria object and components object. Each criterion/component has status
(pass/fail/uncertain/not_applicable) and explicit reason. Criteria:
geometry, proportions, contours, details, palette, texture, legibility,
composition, historical_style. Every declared component must be reviewed.
Pass requires no failures or uncertainties, explicit pass on geometry,
proportions, composition and every declared component. Not applicable
requires rationale. A selected subsequent edit invalidates prior review.
Reviewer is agent or human; software validates the attestation structure,
not whether the reviewer genuinely saw the image. Do not manufacture a
passing review from tests or numerical scores. User rejection overrides
agent acceptance; record it as a new review of the same revision.

## Integrity and scope

Single-writer local workspace, exclusive artifacts, sequential hash-linked
event files, file hashes and reversible edits. Detect ordinary corruption,
stale parents and modified event content; not a signed or adversary-proof
ledger (tail deletion and complete rehash are not prevented). No transaction
recovery or concurrent writer support. Failed partial writes can require
a new workspace. Limit 128 events. All artifacts private by default.
No autonomous agent loop or release action in E17; E18 will implement
bounded orchestration using this protocol. E19 will test the original WAP
reference separately. No private reference used in E17 tests.
