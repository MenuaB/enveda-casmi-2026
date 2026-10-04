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
