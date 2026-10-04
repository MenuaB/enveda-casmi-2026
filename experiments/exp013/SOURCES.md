# EXP013 evidence and source scope — 2026-10-04

The exact EXP012 scored notebook and its embedded `CORE`, `V17_PATCH` and
`RUNNER` definitions are the primary executable sources. Their origin is
[public Wang v29](https://www.kaggle.com/code/wangpenghua/casmi26-v29-fusion-pop-glmh).
The frozen source/deployment/assets are documented under EXP012; do not refresh
them to a new public revision or reinterpret the author's .415 as our score.

Verified during design:
- numeric EXP012 .393 receipt, notebook/output/receipt SHA-256;
- ten focused EXP012 tests pass;
- live leaderboard .471/.441/.440 and exhausted GPU quota, reset October 10;
- source's partial ECFP4 top-5,000 union top-200-popularity prefilter, followed
  by full fingerprints and native pool exclusion/metric-key dedup;
- 400-query unlabeled mass-window census using the already pinned PubChem mass
  array and saved parent-computed target masses. No answer labels or model run.

The [PubChem tier](https://www.kaggle.com/datasets/ahmedberatozer/casmi26-pubchem-tier)
and [public popularity arrays](https://www.kaggle.com/datasets/dmitriigluzdov/casmi26-pubchem-popularity-prior)
are already acquired and manifest-verified by EXP012. No new external corpus is
needed. Existing asset notices and host guidance remain applicable.

Exhaustive retrieval is an engineering/scientific hypothesis derived from this
code, not a published CASMI gain claim. The anchored S0 calibration prevents an
unrelated rescaling of the parent's spectral/popularity tradeoff. It is explicitly
part of this experiment, not a claim that the source already behaves this way.

The source's mass window contains rows, not unique metric identities. Complete
enumeration and official-compatible deduplication are separate obligations.
Neither array connectivity keys nor source-supplied NP flags establish truth or
hidden-set composition. This experiment uses no additional biological prior.

The newly surfaced public notebook titles in the October 4 score-sorted listing
were not independently reproduced or chosen as a replacement. No new source
notebook hunt or reconstruction of the author's private .415 asset is authorized.

## Compute-policy correction — 2026-10-04

The user requires our GPUs for development and validation. EXP012's execution
report records 9.102 local GPU-hours and 6.751 Kaggle notebook GPU-hours across
four versions, three of which failed deployment. The earlier mandatory full
Kaggle rehearsal and inferred October 10 scoring wait are superseded.

Primary platform documentation: [Kaggle rerun pipeline](https://www.kaggle.com/code-competition-debugging)
explains that submitted code executes against substituted hidden data.
[Kaggle staff on Quick Save](https://www.kaggle.com/discussions/product-feedback/440750)
reported that a Quick Save could leave hidden execution without GPU; this is
historical evidence against assuming that route works today, not a current
account eligibility test. [Kaggle staff quota explanation for AIMO](https://www.kaggle.com/competitions/ai-mathematical-olympiad-progress-prize-3/discussion/635859)
distinguishes submission time from weekly notebook quota in that competition;
it does not establish CASMI account/version-creation eligibility.
The installed Kaggle API `kernels_push` uses SaveKernel and exposes no no-run
option. No save, push, submission, or quota-bypass experiment was made during
this policy correction. Local readiness is independent of notebook quota.

## Runtime dependency repair — 2026-10-04

Kaggle version 1 exposed a base-runtime change from CPython 3.12 to 3.13 after
all local validation. The frozen ICEBERG dependency bundle contains RDKit
2025.03.6 only for the `cp312` ABI, so both isolated forward runners rejected
that wheel and the component-health gate stopped the notebook before any
submission. The failure is deployment evidence, not a scientific result.

The one permitted implementation repair uses the official PyPI binary for the
same RDKit 2025.03.6 release, file
`rdkit-2025.3.6-cp313-cp313-manylinux_2_28_x86_64.whl`, SHA-256
`8bb52f5fc9f1a93817264dffc0ac8b20cea71091f9b8a253ebd288aeae26032f`.
It is mounted privately as
`menoobedrosian/exp013-rdkit-2025-3-6-cp313`. The notebook verifies that hash,
installs it with the unchanged pure-Python forward dependencies into the same
isolated site, and subprocess-probes RDKit `2025.03.6` before model inference.
CPython 3.12 continues to use the original frozen wheel path. This changes no
model, candidate, score, gate, prior, fusion setting, or chemistry version.
