# Experiment 003 frozen protocol

This protocol operationalizes `docs/EXP003_EXECUTION_HANDOFF.md`. It was frozen
before any EXP003 predictive comparison, model fit, or Kaggle execution.

The experiment asks whether a project reranker improves when local training,
evaluation, and Kaggle use one hash-pinned inference implementation. It also
tests exact, output-preserving acceleration of analogue retrieval.

The fixed arms are raw fingerprint (`F`), frozen author model (`A`), frozen
EXP002 hard-negative (`H2`), frozen EXP002 uniform (`U2`), and one new uniform
refit (`U3`). U3 reuses the normalized EXP002 training assignment but regenerates
all features. Fresh development and confirmation identities exclude every known
prior query exposure. Confirmation remains sealed unless H2 or U3 passes all
development gates in `configs/exp003.yaml`.

Shared semantics filter invalid/empty views with their metadata, restrict fusion
to the primary view's polarity/adduct/instrument state, estimate mass from supported views, apply
source eligibility before deciding whether to use the 30 ppm fallback, and keep
all failed identities in metric denominators. R1 removes query-source and content
copies. R2 additionally removes all fresh evaluation identities; training R2
uses identity folds while both regimes exclude fresh evaluation identities.

All candidate-relative features are computed on complete lists before uniform
negative sampling. No encoder tuning, catalog expansion, generator, agreement
features, mass-window sweep, HGB search, approximate retrieval, candidate cap,
or score-driven cohort replenishment is allowed.

At most two scientific submissions are allowed: shared-path A and the selected
project model, preregistered together and submitted only after local integrity,
parity, development, and confirmation gates. The first score cannot alter the
second artifact or acceptance rules.
