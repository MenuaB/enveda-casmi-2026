# CASMI 2026 — agent instructions

The goal is to win the Enveda CASMI 2026 Kaggle competition (deadline
2026-12-14 23:59 UTC). These instructions replace the accumulated log used
through EXP013, archived verbatim at `docs/archive/AGENTS_THROUGH_EXP013.md`.
Read that archive for history, not as current rules.

## Where things stand (2026-10-06)

- **Chapter 1 (EXP001–013) is closed.** Champion: EXP012 P, public .393
  (submission 56813229). Leader on Oct 4: .471. Full history:
  `docs/RESEARCH_HANDOFF_THROUGH_EXP013.md`.
- **EXP014** (`experiments/exp014/`) is the last chapter-1 experiment: five
  masked submissions that split the .393 by answer class, top-1 accuracy and
  library gate. Execute from its `START_AGENT.md` when asked.
- **Chapter 2** starts after EXP014's scores. Its direction, unless EXP014
  points elsewhere: build our own spectrum→structure retrieval model, trained
  identity-disjoint so we finally have a local validation we can trust, and
  add it to the champion as another engine.

## How we work now

Chapter 1 was too slow and leaned on public notebooks. Every gain came from
adopting someone else's system; every model we built ourselves failed to
transfer, and we had no local measurement of the champion. Change that:

- **Own the core model.** Public notebooks are baselines and components, not
  the strategy. The best public sources report .409–.415.
- **Local validation first.** Every model we train is evaluated on
  identity-disjoint folds (split by official InChIKey14), scored with the
  official metric against realistic candidate pools (PubChem/COCONUT at
  10 ppm), with held-out identities removed from the spectral library.
  Check the harness against public scores of systems we can evaluate cleanly
  before trusting it.
- **Several arms per experiment.** Compare 3–5 variants locally; submit only
  the best one or two. No single-arm experiments, no strict-tie promotion
  ceremony.
- **Public submissions are scarce.** About 2 full-pipeline versions a week fit
  the GPU quota (see below). Use them for decisions local validation can't
  make, and for ablation-style probes like EXP014.
- **Proportionate paperwork.** Per experiment: a short `PLAN.md`, a
  `START_AGENT.md` when another agent will execute it, `manifests/result.json`
  and a one-page `reports/SHORT_REPORT.md`. Skip the rest unless it earns its
  keep.
- The EXP004 confirmation cohort is no longer sealed; treat it as ordinary
  exposed development data.

## Rules that still apply

- **No label leakage in deployable predictions.** Labels, answer structures
  and held-out memberships are for training, splitting and scoring only.
- **Identity-disjoint evaluation.** No held-out identity in training data,
  spectral library or fitted calibrators. Keep a deliberate-overlap test that
  proves the leakage check fails when it should.
- **Official identity.** Use the official tautomer-canonical InChIKey14 under
  RDKit 2026.03.3 for scoring, deduplication and exclusion. Shipped identity
  columns disagree for about 71k training rows.
- **Deployment integrity.** These caught real silent failures in chapter 1;
  keep them:
  - pin and hash assets; mutable public datasets can change underneath you
  - fail closed on missing assets, CPU fallback or all-null model stages
  - check per-stage coverage counts
  - canonicalize input order
  - write a machine-readable receipt
  - always run dynamic full-input inference on hidden data
  - the output file must be named `submission.csv`
- **Compute.** Use our local GPUs/CPUs for development, testing and full
  rehearsals, through the server scheduler. At most 8 workers per job, cap
  numerical-library threads, and don't take every GPU or kill others' jobs.
  Kaggle is only for submission versions and hidden inference.
- **Kaggle quota.** Version creation counts against the weekly GPU quota and
  hidden scoring does not. On Oct 5 the quota stood at 64,835 s used of
  21,600 s, refreshing Oct 10 00:00 UTC. Read the live quota before pushing.
  Never buy quota or switch accounts.
- **Records.** Report full denominators, including unsupported and missing
  cases. Never erase a negative result. Public scores are rounded,
  public-split measurements; differences under about .005 are not evidence.
  Record community findings in `docs/COMMUNITY_INSIGHTS.md` with source,
  date and evidence strength.
- **Licences and eligibility.** Check the provenance of any new
  checkpoint or dataset (see CI-011/018/020). NIST and other restricted data
  are not allowed.

## Authority

- Proceed without asking on reversible local work: code, environments,
  downloads from intended sources, local training, local commits.
- Private Kaggle notebooks and datasets for our own submissions are fine.
  Competition submissions only within the count the user authorized for the
  current experiment.
- Ask first for: public uploads, messages or posts to others, accepting new
  terms, purchases, account changes, deleting files you didn't create.
- Never print or commit credentials, signed URLs or environment dumps.

## Repository and Git

- Git root: this directory. Local Git only; no remote backup exists.
- One branch per experiment (`exp/NNN-short-name-YYYYMMDD`). Stage files
  explicitly; don't commit raw data, row-level predictions, model weights or
  credentials. Large private artifacts live under
  `/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_NNN/` and are
  referenced by path and hash.
- Commit before a scored run, record the commit and runtime in the result, and
  don't rewrite a historical run's SHA.
- New experiments live in `experiments/expNNN/`. Index them in
  `EXPERIMENTS.md`. Keep `docs/STATUS.md` short and current: stage, running
  jobs, blockers, next command.
- Long jobs: scheduler job IDs, persisted logs, resumable stages. Don't call
  an experiment complete while its jobs are still running.
