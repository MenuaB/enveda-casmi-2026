# Kaggle Code Competition submission runbook

Current notebook: menoobedrosian/exp001-public-analogue-reproduction (version 2; running on 2026-09-17).

Exact commands after interactive Kaggle login:

.venv/bin/kaggle kernels push -p kaggle_submission --accelerator GPU -t 32400
.venv/bin/kaggle kernels status menoobedrosian/exp001-public-analogue-reproduction
.venv/bin/kaggle kernels logs menoobedrosian/exp001-public-analogue-reproduction

This is a Kaggle Code Competition: the committed notebook reads hidden test data, writes submission.csv, and Kaggle submits it. Direct CSV uploads are invalid.

Repairs: removed inherited foreign notebook id_no 134523031; replaced the mutable 31-feature author ranker input with private immutable dataset menoobedrosian/casmi-exp001-ranker-features-v1 version 1. Its verified rank_train.npz has 142762 rows x 25 columns and SHA-256 f90adc996857698b54219fba0979ac6a32b63b63926bbbd64088efe37f57f04d. No feature padding was used.

Submitted solution: author-derived public analogue-retrieval baseline reproduction, not a new local model. It converts precursor/adduct to neutral mass, retrieves public-train plus COCONUT candidates in a 10 ppm window (30 ppm fallback), scores direct and mass-shifted analog spectral similarity, applies supplied spectrum-to-fingerprint and optional RDKit fragmentation evidence, then fits HistGradientBoostingClassifier on supplied public 25-feature simulations to rank up to 25 SMILES per molecule.

We did not train a new reranker, generator, or fingerprint model. Any leaderboard score is a public-baseline compatibility result, not evidence of our own model development.

Actual submission: ID 56300153, created 2026-09-17T08:45:12Z from notebook version 2; status was PENDING when recorded.
