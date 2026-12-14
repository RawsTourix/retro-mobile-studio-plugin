# E18 — Agent Reconstruction Loop

E18 is a bounded, resumable orchestration interface for a calling visual
agent (ChatGPT/Codex or another host with local file and Python access).
The Python code does not contain a vision-language model, call an API,
or make artistic decisions. The skill is the agent's operating procedure;
the controller is its deterministic tool interface. The optional run()
adapter accepts a caller-supplied policy, including a real model adapter,
but no model provider or API key is shipped.

## Start and resume

First use E17 to initialize an aligned observation and supplied canvas.
Keep the original source and rectification transform separately if needed.

    python scripts/agent_reconstruction_loop.py start --workspace work/session --goal "Faithfully reconstruct source" --max-steps 48 --max-revisions 12
    python scripts/agent_reconstruction_loop.py next --workspace work/session

Only one loop per workspace, single writer. During a loop use its step
interface rather than directly modifying E17 state. Budgets count committed
events after start (including direct E17 events), and selected revisions.
Defaults are 48 steps and 12 selections; caps 96 and 24, subject to E17's
128 total events. No background execution. The caller resumes with next
after a tool or context interruption. Do not edit any ledger files.
E17's hash chain, original files and revision integrity remain in force.

The packet exposes current revision and event head, remaining budgets,
pending proposals, previous review, components, candidate inventory,
inspection and diagnostic references, relevant tools, advisory regions
and a suggested next action. A suggested action is not mandatory.

## Execute one action

    python scripts/agent_reconstruction_loop.py step --workspace work/session --action work/action.json

Envelope:

    {"head":"HEAD_FROM_NEXT","revision":"REVISION_FROM_NEXT",
     "action":"inspect","spec":{"reason":"Compare whole composition."}}

Always use the latest head and revision. A stale action fails without
committing a decision. Action names:

- inspect: reason, optional native box. Exports actual observation crop,
  native crop/nearest zoom, original map crops and four close alternatives.
  No box means full canvas. A current-revision refresh adds separate map
  crops. The exported packet is NOT proof a visual inspection occurred;
  the agent must open the images, look and reason before proceeding.
- refresh: reason. Re-render current raster under the original global
  model, report loss, signed residual-bias map on integer grids, and
  maximum per-pixel distance to the original full candidate bank. Also
  recompute structural evidence. These are revision-bound diagnostics,
  not an optical model refit or new posterior probabilities. Original
  maps remain separately identified. With mixed distortion, fixed-model
  residuals can mislead. The refreshed regions are advisory.
- propose: E17 explicit edit spec, including parent, box, pixel budget,
  reason, evidence and edits. May cite an inspection or refresh ID and
  refreshed region ID in addition to E17 evidence references.
- candidate: candidate (initial bank raster hash), box, max_changes,
  reason, evidence. Convert only the differing pixels within box into
  an E17 explicit proposal; locks, limits and integrity still enforced.
  This does not select the proposal or copy an entire raster implicitly.
- decide: E17 select/reject spec. Select a worse mathematical score only
  with a reasoned tradeoff. Selecting a new revision invalidates old
  artistic review and marks original maps stale.
- review: E17 full review spec. Requires whole current-revision packet
  export during loop, actual visual inspection attested by caller,
  all criteria and declared components, explicit pass/revise/uncertain.
  A pass also requires resolving all pending proposals.
- stop: reason. End unaccepted if the evidence, capability or remaining
  budget is inadequate; do not fabricate a pass.

## Agent operating procedure

1. Read the goal, source evidence class, strict constraints and existing
   decisions. Open the actual observation and whole native image at 1:1
   and integer zoom. Review all composition elements, including areas not
   marked by diagnostics.
2. Identify concrete visual defects and choose tools relevant to them.
   The agent may inspect arbitrary native rectangles, measure geometry,
   study texture or glyphs, consult historical examples, and author
   explicit changes. Do not force a preset component taxonomy.
3. Form a source-supported local hypothesis. Compare the actual crop,
   alternative rasters and numeric evidence. Propose a bounded edit or
   candidate patch, then inspect the candidate/diff artifacts. Decide
   select/reject, explaining why; mathematically worse proposals can
   be better artistic hypotheses. Preserve user locks.
4. Refresh evidence when useful after selection. Inspect the current
   whole raster again; compare scale, stroke widths, landmarks, palette,
   texture, text, composition and period style. Do not use low loss
   or zero disagreement as a pass. If unresolved, investigate further.
5. Submit a genuine E17 artistic review on the exact current revision.
   A pass ends the loop; revise/uncertain continues if budget permits.
   Stop explicitly if additional evidence is required. Never equate
   budget exhaustion with successful reconstruction.

Use step's next packet or call next again; tool interruptions do not
require reinitialization. Read output artifacts from the workspace, not
from guessed paths. External geometry/typography tool results can inform
the agent's written rationale; this version does not register arbitrary
external tool outputs automatically. Do not assert an action occurred
unless a tool result confirms it.

## Terminal states

- review_pass_attested: current full artistic review explicitly passes,
  whole-image packet exported before that review, no pending proposals.
  This is an attestation; not independent artistic proof, physical Nokia
  acceptance, automatic release or export.
- budget_exhausted_unaccepted: committed action budget reached, no valid
  loop pass. Return best current candidate as unaccepted and describe
  unresolved findings.
- stopped_unaccepted: caller explicitly stopped with a reason.

Revision budget exhaustion still permits inspection, refresh, rejection,
review and stop; no more selections. A terminal loop does not accept
further step actions. E17 remains a lower-level interface; this is not
a sandbox or cryptographically enforced authorization boundary.

## Verification and scope

Synthetic protocol regression tests exercise start/resume/stale action,
whole-image gate, selected revision and refresh, candidate patch,
budgets, hard lock, pending proposals, uncertain stop, caller policy
adapter, and hash verification. Scripted test reviews are attestations
used only to verify the state machine; not real artistic review or a
vision-model benchmark. E19 is the first end-to-end practical agent
trial on the original RawsTourix WAP reference. No private image is used
in E18. E17's opaque aligned native canvas limit still applies.
