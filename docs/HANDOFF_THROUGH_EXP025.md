# CASMI 2026 — full research handoff through EXP025

Written 2026-10-30 for the next agent. It covers the goal, the resources and
limits, every experiment (EXP001–EXP025) and why each worked or didn't, what
the public notebooks taught us, what we know about the hidden test set, the
measurement tools and how far to trust them, the engineering pitfalls, and
what to do next.

**Read this first, then the per-experiment reports it links.** Numbers are
copied from those reports; where something is inference rather than
measurement, it says so.

---

## 0. TL;DR

- **Goal:** win the Kaggle code competition *Enveda CASMI 2026 – Molecule ID
  From Mass Spectra* (`enveda-CASMI26-molecule-id-mass-spectra`).
  - Final submission deadline: **2026-12-14 23:59 UTC**.
  - Team-merge deadline: **2026-12-07**.
  - You pick **two** final submissions.
- **Current base: A0** — kernel `menoobedrosian/exp025-a0` v2, submission
  57773927, **public .477**. It's a faithful reproduction of the public
  notebook `busyaprime/lb-0-477-two-0-472-fixes-merged-the-right-way`, with
  packaging-only changes.
  - Fallbacks: B0 .463 (`exp024-b0` v1), R .439 (`exp019-r` v1).
  - Best list of options: `docs/FINAL_CANDIDATES.md` on branch
    `exp/025-sync-and-noh-retrieval-20261029`.
- **Leaderboard, 2026-10-30:**

  | | Public score |
  |---|---|
  | #1 Oleksandr Parfionov | .517 |
  | #2 Savko | .513 |
  | Rank 10 | .484 |
  | Rank 25 | .480 |
  | Ranks 50–300 | .477 (426 teams tied, the public-notebook cluster) |
  | **Us** | **.477**, rank ~375 of 4,373 (49 teams strictly above) |

  We've made 77 submissions so far.
- **Every public-score gain we've had came from reproducing stronger public
  pipelines on our own robust packaging:** .296 → .341 → .393 → .433/.439 →
  .463 → .477. **None of our own model ideas has moved the public score
  measurably.** Attempts that inject new candidates have lost publicly every
  time (4 experiments, 9 submissions), even when our local benchmark said
  they'd win.
- **What we know about the hidden set** (masked probes, EXP021/022/025):
  - ~33% of R's credit comes from training-set identities, ~55% from
    catalogue structures without training spectra, ~8% PubChem-only, ~3%
    generated.
  - 91% of the credit is at rank 1.
  - About 60 of ~130 public molecules earn nothing, and their answers are not
    in our deeper lists.
  - Small-edit generation reaches only ~1–2 of them.
  - Molecules without an [M+H]+ spectrum carry .075 (16%) of the score.
- **The user's goal for the next stage is a unique approach** that moves
  beyond the public chain. The steps below are the previous agent's
  conservative baseline plan; see the note in §10.
- **Recommended next steps (conservative baseline):**
  1. Keep the base synced to the best public notebook (cheap and reliable).
  2. Only try changes that **reorder** the base's existing lists (no new
     candidates), judged by paired public deltas plus local sign.
  3. Prepare the two final picks.
  4. Settle the licence/eligibility question if winning a **prize** matters
     (see §9).
  5. The user may consider a team merge before Dec 7.

---

## 1. The competition (facts we rely on)

**Task.** Given one or more MS/MS spectra of a molecule (precursor m/z,
adduct, polarity, instrument, collision energy, peak list), return up to 25
ranked SMILES per `molecule_id`.

**Metric: MRR@25.**
- Each molecule scores 1/rank of the first correct guess, 0 if absent.
- Identity = InChIKey first block after **stereo-stripping** and RDKit
  2026.03.3 `TautomerEnumerator().Canonicalize` (host-confirmed, thread
  744556; scorer = published `metric/casmi-mean-reciprocal-rank` v13).
- Empty entries are removed before ranking.
- Unparseable guesses still occupy a rank.
- A participant reported that whole submissions with "junk" fillers scored
  0.000, so use ordinary valid small molecules as fillers (we use 24
  molecules under 143 Da).

**Code competition.**
- The notebook reruns on a hidden test set. Internet is off, a T4 GPU is
  used, and there's a **9 h run limit** for GPU notebooks.
- The output must be literally `submission.csv`.
- 5 submissions per day.
- The visible `test.parquet` (1,213 spectra, 400 molecules) is a placeholder
  made of byte-identical `enveda-180` training spectra. It's
  **not representative**: all 400 are perfect library matches.
- Both `test.parquet` and `sample_submission.csv` are replaced at rerun.

**Hidden set.**
- About 400 molecules (one molecule ≈ .0025 of the total). The public split
  is ~130–132 molecules (one public molecule ≈ .0077); the private split is
  ~270 and decides the final ranking.
- Enveda's launch article: ~2,500 spectra from ~400 unpublished "real or
  potential natural molecules and their analogs", measured on Enveda's
  timsTOF platform.
- The data page gives neutral mass 157–1,159 Da, ten adduct types
  (including `[M-2H2O+H]+` and `[M-H2O-H]-`), and 1–16 spectra per molecule.
- **Classes:** class 1 has library spectra; class 2 is in PubChem or
  COCONUT; class 3 is absent from both. The host won't give the breakdown,
  but says there are "enough novel structures to make it worth working on
  them".

**Training data.** `train.parquet` has 2,539,608 spectra and ~274k
identities from 11 libraries (enveda-180 1.15M timsTOF spectra, pluskal,
riken, gnps, massbank, mona, spectraverse, msdial, drug_plus,
enveda-np-examples, masaryk). The shipped `inchikey14` disagrees with the
official key on 71,341 rows, so always recompute keys.

**Host rulings** (CI-031 and later):
- **Allowed:** PubChem, COCONUT, MassSpecGym and models trained on it
  (GLACIER/ICEBERG MSG weights), DreaMS SSL weights, CFM-ID 4,
  ChEBI/LIPID MAPS, newer GNPS/MassBank/MoNA releases (CC BY-SA ok),
  Enveda-180 Zenodo, any model trained on `train.parquet`, private cloud
  compute.
- **NIST** (and anything trained on it) disqualifies. The host said the
  final compliance check **can remove teams from the leaderboard entirely**.
- **Unanswered:** public Kaggle datasets labelled non-commercial ("Other",
  CC-BY-NC-SA) whose training code is unpublished. Our base depends on them
  (§9).

**Kaggle re-scored everything on Oct 7** (stereo ignored, a rerun data fix);
all scores are on one footing.

**Leak (CI-026).** Visible `molecule_id`s reportedly map to hidden answers
for some molecules. A public notebook hard-coded them (.402 → .417). There
was no host reply as of our last check. **We never use visible IDs or
structures as predictions, and we reject any public source that does.**

---

## 2. Resources and limits

**Local cluster (shared with other people).**
- H100 nodes, 8 GPUs per node, Slurm.
- **Partition rule (user, strict):**
  - GPU jobs → `research` only, requesting H100s explicitly
    (`--gres=gpu:h100:N`);
  - **never** `research8`;
  - **never** RTX A6000 GPUs;
  - CPU-only jobs → `research_cpu`.
- Norms: at most 4 H100s at once per experiment, release when idle, and
  never cancel other people's jobs. Other `mbedrosi` jobs may belong to other
  sessions.
- Queues can be long when the H100s are busy.
- Bash `sleep` chains are blocked; use a Monitor with an until-loop.
- `/tmp` is node-local, so Slurm scripts must live in the repo.

**Disk.**
- `/mnt/weka` is **97% full (13 TB free) and shared**.
- Our data tree, `/mnt/weka/mbedrosian/data/enveda-casmi-2026/`, is about
  235 GB.
- Keep each experiment under ~60 GB and delete intermediates.

**Kaggle account `menoobedrosian`.**
- **GPU quota is 21,600 s (6 h) a week**, refreshed Saturday 00:00 UTC.
  The standard is 30 h; the reason is unknown, so ask the user to check
  account verification. Hidden reruns don't count against it; version
  commits do.
- With the **fast path** (§8), a commit costs ~200–820 s, so ~20+ versions
  a week fit.
- At most **two batch GPU sessions at once** (queued ones count).
- 5 submissions a day.
- A hidden rerun of A0 takes ~4.5 h from submission to score.
- `kaggle kernels pull owner/slug/VERSION` returns 403: only the latest
  version of a public notebook can be pulled.

**Software.**
- Kaggle CLI: `CASMI_Experiment_001/.venv/bin/kaggle` (credentials
  configured; never print them).
- CPU / harness Python: `/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_015/venv/bin/python`
  (RDKit 2026.03.3).
- Notebook / forward-model runs:
  `/home/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001/.uv-analogue/bin/python`
  (use the venv path, not the resolved symlink).
- `kaggle_ops.py` (quota | push | wait | submit | submissions) exists in
  several experiment `scripts/` folders, e.g. `experiments/exp021/scripts/`.

**Time.** Six and a half weeks to the deadline. The user wants agents to work
autonomously and **never idle waiting for input** (EXP023 lost a whole
submission day to an idle session). If something truly needs the user, write
it in the experiment's `STATUS.md` and keep working.

---

## 3. Repository map

- **Git root:** `/mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001`.
  Local git only; no remote backup exists. The main checkout is on
  `exp/014-attribution-probes-20261006` and holds untracked plan files for
  EXP015–025 in `experiments/expNNN/` (each experiment's worktree has the
  committed copies).
- **Worktrees**, one per experiment, in
  `/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp0NN` on branch
  `exp/0NN-...`. Each experiment branches from the previous one, so
  **`exp/025-sync-and-noh-retrieval-20261029` (`wt-exp025`, c7a3912) holds
  the most complete tree.** Branch from it.
- **Per experiment:** `experiments/expNNN/{PLAN,START_AGENT,STATUS,DECISIONS}.md`,
  `reports/SHORT_REPORT.md`, `manifests/result.json`, `scripts/`, `tests/`.
- **Large data:** `/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_0NN/`
  (assets, packages, runs, stage dumps, logs) and `external_v2/` (all
  downloads with `SOURCE.json`, licence ledger in EXP015).
- **Key project docs** (latest versions on the exp/025 branch):
  - `AGENTS.md`: working rules;
  - `docs/FINAL_CANDIDATES.md`: submission options and evidence;
  - `docs/COMMUNITY_INSIGHTS.md`: forum and notebook register, CI-001…CI-041+;
  - `docs/CHAPTER2_STRATEGY.md`, `docs/CHAPTER2_ROADMAP.md`: early chapter-2
    plans, partly superseded by results;
  - `docs/LITERATURE_SURVEY_20261006.md`, `docs/NOTEBOOK_SURVEY_20261006.md`;
  - `docs/RESEARCH_HANDOFF_THROUGH_EXP013.md`: chapter-1 detail.
- **Reusable tools:**
  - `casmi_harness/` (EXP015, tags v0.9–v1.2): official identity, spectra
    store, 94.5M-structure universe, folds, regimes, scorer wrapper, edit
    sets. **Never use its global `has_spectra` column** (leak, §8).
  - EXP017/018: fast-path commit, packaging, `fusion_replay.py`.
  - EXP019: BENCH v1 builder and runs, replay.
  - EXP020: formula hypotheses, Mirror v2 runner.
  - EXP021/022: masked-probe machinery.
  - EXP023: generation stage (`genlib.py`).
  - EXP024/025: frontier-reproduction builders (`build_b0.py`,
    `build_a0.py`, `audit_sources.py`), multi-arm replay
    (`replay_overlay.py`), part-C stats.
- **Models:**
  - Mirror (EXP016): MSG-GLACIER fine-tuned on ~0.5M of our spectra, both
    polarities, 8 adducts. Checkpoint
    `CASMI_Experiment_016/models/mirror/best.ckpt` (sha 7dbf47c4…). Kaggle
    packages `exp017-mirror-v1` and `exp020-mirror-v2` (v2 runner:
    parallel featurisation, bit-identical at batch 32).
  - Frozen MSG GLACIER: `CASMI_Experiment_009/models/`.

---

## 4. Score history (public, ~130 molecules, rounded to .001)

| Date | System | Public | Note |
|---|---|---:|---|
| Sep 17 | EXP001 public author pipeline | .296 | own reproduction |
| Sep 26 | EXP008 Denpugovkin two-ranker reproduction | .341 | |
| Sep 29 | EXP009 + frozen MSG GLACIER | .357 | |
| Oct 4 | EXP012 Wang v29 reproduction | .393 | |
| Oct 11 | EXP017 F1 / F3 (ICEBERG off + V18 promotion; F3 = Mirror re-rank) | .433 / .434 | |
| Oct 12 | EXP018 G1 (public frontier delta on F3) | .439 | |
| Oct 13 | EXP019 R (G1 minus library gate) | .439 | base until Oct 26 |
| Oct 26 | EXP024 B0 (ahmedberatozer v22 reproduction) | .463 | |
| Oct 27 | EXP024 B1W20 (Mirror weight 2 on B0, variant) | .471 | not adopted |
| Oct 29 | **EXP025 A0 (busyaprime .477 reproduction)** | **.477** | **current base** |

---

## 5. Every experiment: what we tried, what happened, why

### Chapter 1 (EXP001–013)

These were mostly reproductions plus small local rankers. Detail:
`docs/RESEARCH_HANDOFF_THROUGH_EXP013.md`.

| Exp | Tried | Result | Why / lesson |
|---|---|---|---|
| 001 | Data and identity audit; public author pipeline; COCONUT and analogue ablations | .296; without COCONUT .153; without analogue search .280 | Candidate supply (COCONUT) was the biggest lever then. Shipped keys ≠ official keys (71k rows). |
| 002 | Identity-disjoint 25-feature GBDT ranker | local +.039, **public .265** | First "local gain, public loss". Its validation cohort wasn't like the test. |
| 003 | Unified inference, exact indexed retrieval, A vs H2 | .278 / .271 | Engineering fixes kept; ranker closed. |
| 004–005 | Same-formula negative mining, agreement features, routers | no gain locally | Closed. |
| 006 | Audit of the historical .296 vs .278 gap | not reproducible | Unseeded fits and runtime differences; reconstruction abandoned. |
| 007 | Planned multiview experiment | never run | — |
| 008 | Public two-ranker reproduction | .341 | Reproducing a stronger public system beat our own work. |
| 009 | + frozen MSG GLACIER over top 32 (G); adapted GLACIER (T) | .357 / .353 | Frozen forward model helped; adaptation on 3.8k spectra didn't. |
| 010 | Learned candidate scorer on GLACIER evidence | .285 / .294 | Local +.05/+.08 didn't transfer. |
| 011 | Frozen MIST formula reranking | .297 | Displaced 114 of 315 correct first answers. |
| 012 | Faithful Wang v29 reproduction | .393 | Healthy packaging: receipts, fail-closed stages, canonical order. |
| 013 | Exhaustive PubChem full-fingerprint search | .393 (= control) | More candidates within the same score: no gain. |

### Chapter 2 (EXP014–025)

Own models, measurement of the hidden set, frontier syncs.

**EXP014 — attribution probes on the .393 system.**
- *Idea:* mask the champion's lists by candidate class to split its score.
- *Result:* A-TRAIN .126 (only a third from training identities). The other
  four probes died at hidden scoring on RAM (the exhaustive E arm).
- *Lesson:* masked probes work. The fast-path guard hashed a re-serialised
  parquet and never fired (fixed in EXP017).

**EXP015 — data foundation and local harness** (no submissions).
- **Built:**
  - spectra store (train + licence-clean MassBank 2026.03 + Enveda-180
    Zenodo);
  - universe of 94.5M structures by official key, with first PubChem CID,
    PMID/patent/SID counts and source flags;
  - 5 scaffold-grouped folds; regimes C1 / C2 / C3-time / C3-del; HOST/EXT
    panels; leakage tests.
- **Baselines** (C2 = spectra of the truth removed): prior-only .12 HOST /
  .22 EXT; a minimal fingerprint model .08 / .23; frozen GLACIER on an
  isomer panel: top-1 .34 / .47.
- **Reachability:** only 9–11% of genuinely new natural products are within
  1–2 biosynthetic edits of a known NP structure. Simulating novelty by
  deleting known answers overstates reach by 2–6×.

**EXP016 — local model sprint** (no submissions).
- **Mirror** (GLACIER fine-tuned on 0.5M spectra): isomer-panel top-1 .61/.72
  vs frozen .58/.70. Gate failed (+.03); it adds negative mode.
- **Judge** (DreaMS-initialised contrastive inverse model): fails, below the
  popularity prior.
- **Learned prior:** collapsed to .004 once a leak was found.
- **The original fusion "pass" (.628) was a leak:** the harness's global
  `has_spectra` flag is true for every held-out truth. Corrected fusion:
  .024.
- *Lesson:* our own inverse models are weak; forward models are our only
  strong signal; leak-check every feature.

**EXP017 — Kaggle integration.**
- Fixed the fast path (it now hashes the mounted source bytes; a commit
  takes minutes instead of ~2.4 GPU-hours).
- **F1** = ICEBERG off on the base list and after fusion, GLACIER [M+H]+
  only, plus V18's PubChem promotion: **.433** (+.040).
- **F3** = F1 with Mirror in GLACIER's slot: .434 (no measurable
  difference).
- *Why F1 worked:* a working ICEBERG re-rank after two-engine fusion was
  hurting (public lineage evidence, CI-035).

**EXP018 — SHADOW test plus public frontier port.**
- **SHADOW:** 1,200 leak-free molecules not in train (mostly Enveda-180
  Zenodo timsTOF drug-like compounds). It **failed calibration**: F1−P only
  +.0055 locally vs +.040 publicly.
- **G1** (frontier delta: window 80, ICEBERG fallback, metric fusion, safe
  tail): **.439**.
- **G2** (+ PubChem join): SHADOW +.035, **public .423**. First
  candidate-injection failure in chapter 2.
- *Built:* an exact CPU replay of the fusion stage from stage dumps.

**EXP019 — stratified BENCH v1, robustness audit, own components.**
- **BENCH:** 1,135 molecules (LIB 83, POOL 112, PUBCHEM 881, ABSENT 59).
  Strata are confounded with instrument (LIB/POOL: public Orbitrap/QTOF;
  PUBCHEM/ABSENT: Enveda timsTOF drug-like).
- **The audit found:** fallback, metric fusion and safe tail are exact
  no-ops locally; the library gate is harmful → **R = G1 minus the gate**,
  public .439 (tie).
- **U1** (Mirror routing): failed locally.
- **U2** (deeper gated PubChem channel): mixed locally, public .439, +2.4 h
  of runtime.
- *Fact:* 61% of the Enveda-180 Zenodo spectra have a ≥ .99-similar twin in
  train under a *different* structure. Library confidence is misleading on
  this instrument.

**EXP020 — Mirror-first retrieval** (forward model chooses candidates
inside formula hypotheses).
- **Formula hypotheses** are reliable: recall .98 with k ≤ 3.
- **The local gain came mostly from the fingerprint + prior list,** not the
  forward model.
- **Locally:** the third-engine list (FP / MF / GF) passed BENCH half C
  (PUBCHEM +.039 to +.059).
- **Publicly:** FP1 .417 / MF1 .415 / GF1 .416 vs R .439. Second
  candidate-injection failure.

**EXP021 — hidden-set profile:** a control plus 8 masked probes on R.
- **Control .439:** packaging is neutral.
- **R's .439 decomposes as:**
  - by source: TRAIN .146, OTHER (pool/COCONUT/engine-2 catalogue) .241,
    PUBCHEM .036, GEN .015;
  - by rank: top-1 .401;
  - by library match: ≥ .9 → .023, .7–.9 → .122, < .7 → .294;
  - by adduct: core-adduct molecules .435.
- **Lessons:**
  - The hidden set is weak-library: almost no molecules are confident
    library matches.
  - BENCH over-weighted PubChem-only molecules 5–7×.
  - About 60 public molecules earn 0.

**EXP022 — deep probes** (candidates below R's 25 only).
- Catalogue 1–25: .001; catalogue 26–50: 0; generated: 0; PubChem: .002.
- *Lesson:* the missing answers aren't in our deeper lists. Re-ranking or
  deepening can't reach them.

**EXP023 — class-3 generation scored by hidden probes.**
- Biosynthetic-edit generators reach **1–2 public molecules** (best .010),
  and only through generic edits (hydroxyl, methyl, ±2H).
- Integration (tail or gated slot 1): .440 vs .439.
- First-round probes failed silently (out of memory → R's lists submitted);
  fixed.
- Dev sets built from train-library molecules overstated reach badly; the
  hidden set behaved like BENCH ABSENT (≈ 0).
- *Lesson:* stop class-3 generation.

**EXP024 — frontier sync** (B0) **plus Mirror adduct coverage.**
- **B0** = faithful reproduction of `ahmedberatozer/casmi26-v22-n1-challenger`:
  **.463** (exactly the source's score).
- **Mirror arms** on molecules without [M+H]+:
  - B1 .466, B2 .467;
  - weight variants .464 (×0.5) / .471 (×2.0).
  - Public rises with the Mirror weight, but BENCH POOL is harmed (5
    negative-mode molecules) → not adopted.
- **Finding:** for molecules without [M+H]+, the truth is in the
  forward-scored candidate set for only 13% (NH4/water-loss: 5%). The limit
  is retrieval, not re-ranking.

**EXP025 — frontier sync** (A0) **plus a retrieval fix for molecules without
[M+H]+.**
- **A0 = .477** (exact).
- **Taxonomy of the lost answers** (molecules without [M+H]+):
  - adduct arithmetic: 0;
  - answer absent from all sources: 7.8%;
  - formula wrong: 2.4%;
  - **engines rank it out of the candidate set: 78%.**
- For NH4/water-loss spectra the fingerprint model ranks the truth around
  2,800th of ~10,700. It isn't adduct-blind, and relabelling makes it worse.
  The ceiling of a perfect list there is +.002. Negative mode is more
  tractable.
- **The NOH third-engine list:**
  - BENCH half C +.019 (CI > 0);
  - **publicly:** A0N .468, A0M .464; weight sweep .477 / .471 / .468 / .461
    (monotone loss).
  - **NOH probe:** these molecules already earn .075 (16%), so changes there
    can lose.
  - Third and fourth candidate-injection failures. BENCH can't model A0's
    neural re-scorer, whose checkpoint was trained on all train identities,
    BENCH truths included.

---

## 6. What we learned (the core)

### 6.1 What reliably moved the public score

1. **Reproducing the best public notebook faithfully on our packaging.**
   EXP008, 012, 017 (recipe), 018, 024, 025. Each time we matched the
   source's score exactly. What "faithful" means:
   - pinned private snapshots of every dataset (public ones change under
     you);
   - fail-closed stages with coverage receipts;
   - canonical input order;
   - a fast-path commit;
   - no scientific edits.
2. **Removing a harmful component, guided by public lineage evidence:**
   ICEBERG re-rank off after fusion (+.040, EXP017).

### 6.2 What never moved it, and why

- **Injecting new candidates into the final lists** fails publicly however
  strong the local evidence:
  - PubChem join (EXP018);
  - third-engine formula lists (EXP020, EXP025);
  - generated structures (EXP023);
  - deeper PubChem (EXP019 U2).

  Reasons, measured or strongly indicated:
  1. The molecules these lists act on already earn credit on the hidden set
     (NOH .075; weak-band .294), so additions displace right answers.
  2. Our benchmarks' versions of those strata aren't like the hidden ones
     (commercial screening compounds, public-library NPs).
  3. The base's final neural re-scorer and fragment check can't be
     evaluated locally.
- **Own inverse models** (fingerprint models, the DreaMS contrastive Judge,
  learned priors) never beat simple popularity priors on full PubChem
  windows locally, and were never strong enough to submit.
- **Class-3 generation:** about 1–2 hidden molecules at best. Literature
  (2–10% top-1 when absent from databases) and public attempts (more
  analogue parents −.008; a C3 pass −.001) agree.
- **Small rerankers, weight sweeps and routers** (chapter 1): local gains,
  public losses.

### 6.3 What was neutral but has a consistent sign

- **Mirror as a forward re-scorer inside existing lists:**
  - on F1: +.001;
  - on B0: +.003 / +.004, with a weight dose-response .464 → .466 → .471.
  - BENCH flags small POOL harm on negative-mode library molecules.
- This is the only own-model idea whose public sign has been positive, but
  each step is about one molecule. Treat it as a candidate for the
  "aggressive" final pick, not as proven.

### 6.4 Structural facts about the problem

- **Ranking happens almost entirely at rank 1** (91% of credit). In-list
  reordering headroom is ≤ ~.04.
- **Formula determination is easy** for timsTOF precursors (recall .98 at
  k ≤ 3). The hard part is same-formula isomers: on held-out NPs, 95% of the
  lost MRR is a same-formula, different-scaffold decoy (forum, CI-029).
- **Library matching is unreliable on this instrument.** 61% of Enveda-180
  spectra have a near-identical twin under another structure.
- **Forward models** (GLACIER/ICEBERG/Mirror) are the strongest isomer
  signal: top-1 .58–.72 on isomer panels vs a prior's .12–.24. Their effect
  is capped by what's in the candidate list.
- **Spectra other than [M+H]+:**
  - NH4/water-loss spectra carry little retrievable information for our
    fingerprint models;
  - negative mode is better;
  - the public N1/N1A step (GLACIER proxies for those spectra) gave the
    largest late public gain (+.006 to +.008).
- **The ~55 unexplained zero-credit public molecules:** the evidence says
  they aren't deep in our lists, aren't one or two edits from known
  structures, and are mostly not formula errors. They're some mix of
  far-novel structures and catalogue structures our engines can't surface.
  No cheap lever is known.

---

## 7. What the public notebooks taught us

**Lineage.** Almost all public notebooks near the top are one chain. A
participant's tracker
(`dariushafshar/casmi26-the-public-chain-version-by-version`) reads every
scored version.

| Stage | Score |
|---|---|
| prvsiyan analog-propagation baseline / Ahmed Berat Özer's v4n engine | .33–.36 |
| Wang v29 (two engines + PubChem tier + popularity + ICEBERG + GLACIER [M+H]+) | .393–.415 |
| ICEBERG off after fusion + V18 promotion | .417–.425 |
| E006 (window 40, ICEBERG where GLACIER is blind) | .440 |
| + rank-2 hedge (engine 2's top at rank 2) + promotion `rel > 150` | .446 |
| + CC BY ChEBI/LIPID MAPS 98k pool + PubChemLite CC0 in engine 2 | .451–.455 |
| + N1A (GLACIER proxies from [M+NH4]+ / water-loss spectra) | .455–.456 |
| + N1 challenger (keep proxies where ICEBERG scores, joint re-rank) | .462–.464 |
| + Gluzdov "Data Behind" priors (NP bonus, LOTUS, synonyms, fold-safe FPNet, PubChem supplements) | .465 |
| + neural reciprocal-rank layer (`sanpier/casmi-spectrum-model-v1`, a transformer trained on train.parquet; rank 1 at weight .25, ranks 2–25 at .75) | .472 |
| + fragment check (Tamrazov), merged keeping only the leader moves | **.477 (our A0)** |

The layers are detailed in
`experiments/exp025/reports/A0_DIFF_VS_B0.md`.

**What the public chain found didn't work:**
- class-3 generation (wider generators −.024; more analogue parents −.008);
- DreaMS (−.004 to −.013);
- MIST (−.008);
- larger candidate pools (−.016);
- PubChemLite in engine 2 initially (−.015, later +);
- extra external libraries (0);
- pure popularity promotion (0).

**How to read public scores.**
- The public split is ~130 molecules; one molecule ≈ .0077; the SE of one
  score difference ≈ .016.
- Many single steps in the chain are ±1 molecule and tuned on the same
  public split. **Don't port threshold tweaks** (`rel` 150 vs 250,
  popularity weights). Port structural steps.
- Clusters of identical scores (e.g. 426 teams at .477) mean forks of one
  notebook.
- The top teams (.484–.517) publish no code. Some top scores may include the
  ID leak (CI-026); unknown.

**Other notes.**
- `kaggle kernels pull` only fetches the latest version, so a notebook's
  scored version may be unavailable (403). Pick sources whose scored version
  is the latest.
- Public notebooks often **fail open**: missing assets or simulators
  silently skipped. Our reproductions make those stages fail closed with
  receipts.

---

## 8. Measurement tools and engineering pitfalls

### Instruments, and how much to trust them

| Instrument | Use it for | Don't use it for |
|---|---|---|
| **Masked probes** on the hidden set (EXP021/022/023/025) | Exact partitions of a submission's credit; "new credit" of a candidate source; displacement bounds. Resolution ~1 public molecule. | Counting molecules (MRR gives credit, not counts) |
| **Paired public submissions** (same notebook ± one change) | Sign of a change, if repeated or dose-response (EXP024/025 sweeps) | Single small differences (±.016 SE) |
| **BENCH v1** (EXP019) | Mechanism checks; per-stratum / per-adduct sign of **reorder-only** changes; leak-free diagnostics | Selecting candidate-injection changes (wrong 4 of 4 times) |
| **SHADOW v1** (EXP018) | — | Calibration (failed) |
| **EXP015 harness** (C1/C2/C3) | Training and evaluating our own models fold-disjoint | Evaluating the public engines: they were trained on every train identity, so it leaks |

### Pitfalls (each cost us time once)

**Fast path.**
- Detect the visible fixture by hashing the **mounted** `test.parquet` +
  `sample_submission.csv` bytes (or decoded content) and checking that
  `KAGGLE_IS_COMPETITION_RERUN` is unset.
- Never hash a file the notebook re-serialises (pandas/pyarrow versions
  differ).
- The commit output is never scored.

**Memory.** Kaggle T4 notebooks have ~29 GB RAM.
- An out-of-memory hidden run can silently fall back to the base's lists
  (EXP023 round 1: four probes scored exactly the base).
- Write placeholders first in probe cells.
- Use runner groups of 8 and 2 workers for Mirror stages.
- Check file sizes of hidden outputs when a score looks like the base's.

**Kaggle datasets.**
- Kaggle **decompresses `*.gz` uploads**; ship `.bin`.
- Listings are paged at 200 files (EXP025 found 37 missing files).
- A single-folder dataset is flattened on upload.
- Public datasets change: pin private snapshots.
- A refused push can leave a ghost kernel that returns 409: set the kernel
  id equal to the title slug.

**`has_spectra` leak.** The harness/universe flag `has_spectra` (and the
pool filter built from it) is true for every held-out truth. It inflated
EXP016's fusion from .024 to .628 and nearly leaked in EXP020. Only use
view-relative availability (`universe_idx/flags2.npy` in EXP020).

**PubChem SID bias.** Structures with public spectra have ~1.8× more
depositor records at matched PMID/patent counts (EXP016). Any prior using
SIDs looks better on harness C2 than on real class 2.

**Python images.** Python 3.13 broke the cp312 RDKit wheel inside the
forward-model packages (EXP013). Many public "reproductions" at .393 ran
with dead simulators. Check forward-model receipts, i.e. non-null coverage
counts.

**Score dicts keyed by SMILES strings.** Universe SMILES differ from
PubChem-store strings; alias scores by official key.

**Runtime and machinery.**
- `chem.score_key` is uncached: ~17 ms per SMILES, so overlay passes cost
  ~25 min per 1,135 molecules.
- Tautomer canonicalisation can hang uninterruptibly on N-chain or
  hydrazine molecules: pre-screen keys and use `imap_unordered` with
  timeouts.
- `pkill -f` in a Bash call can match your own shell; kill by PID.
- cgroup `memory.peak` includes page cache; use a process-tree PSS sampler.
- Local BENCH runs: lift notebook run caps meant for Kaggle, and set Slurm
  time limits once (don't lower them while queued).

---

## 9. Final submission and eligibility (decide early)

- **Two final picks.** The current record (`docs/FINAL_CANDIDATES.md`) says:
  - robust = A0 (.477);
  - no aggressive option above it;
  - B1W20-style Mirror weight is the only own idea with a positive public
    sign (on B0, not yet tested on A0).
  - The private split (~270 molecules) decides, so prefer systems whose
    every component has a mechanism and a consistent sign, not the last
    +.001.
- **Prize eligibility risk.** A0 depends on public assets with
  non-commercial or unclear licences:
  - the v4g bundle (CC-BY-NC-SA-4.0), which repackages prvsiyan's,
    ahmedberatozer's and dmitriigluzdov's datasets;
  - dmitriigluzdov's popularity prior, fold-safe FPNet, NP knowledge table
    and NP panel ("other").
  - The neural checkpoint is Apache-2.0 but its provenance is only as
    stated by the author.
  - The host's ruling on such assets is pending (threads 745072, 745615).
    The host has said winners must open-source their solutions, and that
    non-compliant teams can be removed from the leaderboard.
  - **If the goal is a prize, at least one final pick may need a stack built
    only from clearly licensed assets** (our own trained models, CC0/CC BY
    data, MSG-trained weights), or a direct host answer. Ask the user how
    much weight to put on prize eligibility vs leaderboard rank.
- **Team merge** (deadline Dec 7). Our infrastructure (faithful
  reproduction, probes, harness, Mirror) is unusual. Merging with a team at
  .48–.50 is a strategic option only the user can decide.

---

## 10. Recommended next steps (ranked)

> **Read this list as the previous agent's conservative view, not as the
> plan.** The user's goal is to move **beyond the public solutions** with
> something unique that can beat the public cluster and hold up on the
> private split. Syncing to the frontier keeps us level; it can't win. The
> "don't" list is evidence about what failed *as we built it*. A
> genuinely different design for a failed idea is fair game if you explain
> why it escapes the measured failure mode.

1. **Frontier watcher (low cost, high reliability).** Every 2–4 days:
   - list the top public notebooks;
   - audit them (no leak, pinnable assets, latest version = scored
     version);
   - faithfully reproduce any that clearly beat the base (≥ +.005 claimed)
     with the EXP024/025 builders;
   - submit; adopt if public ≥ claimed − .005.
2. **Reorder-only improvements on A0** (never add candidates). One change
   per submission, paired with A0. Judge by public paired deltas, ideally
   with a dose-response, plus BENCH reorder-sign checks per stratum. Ideas,
   by evidence:
   - **(a)** Mirror as an additional re-scorer inside A0's joint forward
     re-rank (B1/B2 analogue). On B0 it gave +.003/+.004, and +.008 at
     weight 2. Guard library-backed negative-mode molecules.
   - **(b)** A list-level rank fusion that only reorders A0's own 25 using a
     second strong lineage's ranks as a second opinion. Let candidates
     outside A0's 25 in only if they're in the other pipeline's top 3. That
     needs a probe first.
   - **(c)** Revisit the neural layer's weights only if there's a mechanism.
     No public-threshold retuning.
3. **Final-pick preparation:** keep `docs/FINAL_CANDIDATES.md` current with
   per-component evidence; and if prize eligibility matters, build and score
   a clean-licence stack early (§9).
4. **Don't:**
   - inject candidates (PubChem joins, third engines, generation);
   - retrain inverse models from scratch;
   - trust BENCH or SHADOW for candidate-injection decisions;
   - port public threshold tweaks;
   - use visible test IDs or structures;
   - submit Slurm jobs outside `research` / `research_cpu`.

---

## 11. Report index

| Exp | Branch / worktree | Main report |
|---|---|---|
| 001–013 | main checkout | `docs/RESEARCH_HANDOFF_THROUGH_EXP013.md`, `reports/PROJECT_SUMMARY_THROUGH_EXP013.md` |
| 014 | `exp/014-attribution-probes-20261006` (main checkout) | `experiments/exp014/reports/SHORT_REPORT.md` |
| 015 | `wt-exp015` | `experiments/exp015/reports/SHORT_REPORT.md`, `HARNESS_READY.md`, `casmi_harness/README.md` |
| 016 | `wt-exp016` | `reports/SHORT_REPORT.md`, `CORRECTION_REPORT.md`, `RESULT_REVIEW_20261009.md` |
| 017 | `wt-exp017` | `reports/SHORT_REPORT.md` |
| 018 | `wt-exp018` | `reports/SHORT_REPORT.md`, `B1_PUBLIC_DIFF.md`, `SHADOW_V1.md` |
| 019 | `wt-exp019` | `reports/SHORT_REPORT.md`, `BENCH_V1.md`, `PREREG.md` |
| 020 | `wt-exp020` | `reports/SHORT_REPORT.md` |
| 021 | `wt-exp021` | `reports/SHORT_REPORT.md`, `HIDDEN_PROFILE.md` |
| 022 | `wt-exp022` | `reports/SHORT_REPORT.md`, `DEEP_PROFILE.md`, `PART_B_BENCH.md` |
| 023 | `wt-exp023` | `reports/SHORT_REPORT.md`, `CLASS3_PROFILE.md`, `PART_B_DEV_TABLE.md` |
| 024 | `wt-exp024` | `reports/SHORT_REPORT.md`, `part_c/`, `fwd_discrimination/` |
| 025 | `wt-exp025` (most complete tree) | `reports/SHORT_REPORT.md`, `NOH_TAXONOMY.md`, `A0_DIFF_VS_B0.md` |

Cross-cutting: `docs/COMMUNITY_INSIGHTS.md`, `docs/FINAL_CANDIDATES.md` and
`docs/STATUS.md`, latest versions on the exp/025 branch.
