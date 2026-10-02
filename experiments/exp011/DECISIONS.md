# EXP011 design decisions — 2026-10-02

- Select the exact released MSG MIST checkpoint after verifying its checksum,
  release license, source revision and training-path metadata. Its executable
  compatibility and incremental value remain execution checks.
- Use candidate-derived formula hypotheses and preserve formula positions:
  upstream true-formula retrieval is not directly deployable on our queries.
- Extend the evidence window to 256 existing candidates. This can test recovery
  beyond the GLACIER top-32 window without changing the structural catalog.
- Use fixed .40/.60 group-rank fusion. Equal weights cannot reverse a two-item
  disagreement with incumbent tie-breaking; no blend search is authorized.
- Restrict initial MIST evidence to actual protonated views and neutral,
  single-component supported structures. This is a deliberate compatibility
  boundary, not a claim that hidden data share the visible fixture's composition.
- Use existing exposed diagnostics rather than a fresh confirmation ceremony.
  No fitting/selection occurs, and EXP010 showed why a strong local proxy gain
  should not delay obtaining a real competition score.
- Keep the optional review handoff separate and sequential; no delegation is
  launched. Design has used zero GPU-hours and started no experiment.
- Account for the full objective: .471 public leader versus G .357, as read
  October 2. A successful component must contribute to further improvement;
  neither a small win nor a null result settles catalog coverage, formula
  selection or broader representation alternatives.
- Execute on unique branch `exp/011-mist-execution-20261002`. The pinned 2022
  source imports retired Lightning and Ray training surfaces. Use a minimal
  inference-only import shim: the actual MIST model, state dictionary,
  subformula assignment, test featurizer, transformer forward pass and
  Morgan4096 implementation remain native at the pinned revision.
- Reuse the hashed EXP010 correction-v1 development identities and their saved
  R1/R2 parent captures. This preserves the corrected per-query masks and avoids
  a costly B/G recomputation; complete saved G order parity is an executable
  gate before MIST runs.
- The frozen M arm is substantially negative on the exposed 256-identity replay
  (R1 -0.1851, R2 -0.1303 MRR@25) but changes 368/512 rows and passes integrity,
  runtime and non-no-op gates. Do not tune or withhold it: submit exactly once
  under the preregistered early-score rule. The 0.9268 within-formula oracle is
  diagnostic headroom, not authorization for another scorer.
- Terminal decision: M scored 0.297 versus G 0.357 (submission 56778180).
  Retain G, close this H+-only candidate-formula MIST fusion, and do not tune its
  weight or formula window to the public score. Preserve the result as evidence
  that within-formula oracle headroom does not make this frozen representation
  an effective ranker in the current integration.
