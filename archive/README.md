# Project archive — CASMI 2026 (Kaggle `enveda-CASMI26-molecule-id-mass-spectra`)

Snapshot taken 2026-12-02, refreshed 2026-12-04. The task is to rank candidate molecules for each MS/MS spectrum (metric: public-leaderboard score, MRR-style). This folder collects the record that is not in the code:

| Where | What |
|---|---|
| [KAGGLE_SUBMISSIONS.md](KAGGLE_SUBMISSIONS.md) | All 171 Kaggle submissions with public score and the submit message (experiment, idea, commit). [kaggle_submissions.json](kaggle_submissions.json) is the raw API pull. |
| [transcripts/](transcripts/README.md) | The 17 Claude Code working sessions as Markdown: every user instruction, every assistant reply, one line per tool call. The long planning/EXP031 session is [2026-10-30_13106f2d.md](transcripts/2026-10-30_13106f2d.md) (Oct 30 → Dec 2, still running at export). |
| [memory/](memory/MEMORY.md) | The agent's running state notes per experiment, plus the user's standing steers (feedback-*.md). |
| `docs/DECISIONS.md`, `docs/STATUS.md`, `experiments/expNNN/` | Decisions log, status, and per-experiment code, configs, reports. EXP031's full reading log is `experiments/exp031/LEDGER.md`. |

Each experiment lives on its own branch `exp/NNN-…`. This branch is EXP031's tip plus this archive.

## Public score path

| Date | Exp | Public | What moved it |
|---|---|---|---|
| 09-17 | EXP001 | .314 | Reproduced the public analogue baseline, 25-feature ranker |
| 09-26 | EXP008 | .346 | Frozen public v1, submission sprint |
| 09-29 | EXP009 | .355 | Learned fragmentation (G v4) |
| 10-04 | EXP012 | .394 | Full reproduction of the public Wang v29 chain |
| 10-11 | EXP017 | .434 | ICEBERG off + V18 + **Mirror** (our own spectrum model, EXP016) |
| 10-11 | EXP018 | .439 | Public frontier delta (window 80, ICE fallback, metric fusion, safe tail) |
| 10-25 | EXP023 | .440 | I-TAIL: generated novel candidates in slots 16–25 |
| 10-26 | EXP024 | .463 → .471 | B0 public reproduction; Mirror added for molecules with no [M+H]+ spectrum (B1 .466, B2 .467, B1W20 .471) |
| 10-29 | EXP025 | .477 | A0: public .477 notebook reproduced |
| 11-02 | EXP027 | .478 | MIRROR-W2 (Mirror weight 2 in the overlay) |
| 11-12 | EXP029 | .487 | F0: public .487 chain on A0 packaging |
| 11-16 | EXP030 | .492 | N1b: F0 + network cell (λ .35) |
| 11-24 | EXP031 | .505 | Public .505 chain ported; NIST-named rows dropped (N2X) |
| 11-26 | EXP031 | .509 | N2M2: Mirror weight 2.0 in the final joint re-rank — first own change above base |
| 11-29 | EXP031 | .513 | N2VM2: + virtual-tier cell |
| 12-01 | EXP031 | .515 | N2VEM2: + the public .512 chain's tier cell (parent-spectrum evidence) |
| 12-02 | EXP031 | .517 | N2VEFM2: + forward ICEBERG/GLACIER re-rank. Best own-library build N2WQEC8FM2 .515 |
| 12-03 | EXP031 | .518 | N2VEDFM2: + public documentation re-rank (doc_port.py); N2VEAWDFM2 repeats .518 on 12-04 |

## What worked

- **Mirror** (own spectrum-similarity model, EXP016) is the one own component that adds score on every base it has been put on: +.003–.004 on .505 at weight 2.0; dose peaks at 2.0 (1.0 .505, 1.5/2.5 .505, 3.0 .501).
- **Own library + own prior** (EXP031 OWN track): own library rebuilt from public rows; prior v2 (no PubChem flag, fingerprint) brought the fully own build to .512–.515, within .002 of the public-library twin.
- Porting public chain cells verbatim, then stacking Mirror on top (FRANK track) gave the best readings.

## What failed (and what it taught)

- **EXP014 attribution probes** (.126): probes of a single component read only that component's credit.
- **EXP020 Mirror-first retrieval** (.415–.417): Mirror as the retriever loses to Mirror as a re-ranker.
- **EXP021/022 hidden-set profiling and deep probes** (.000–.015 probes): deep candidates earn ~0; hidden set is 33% TRAIN / 55% OTHER / 8% PUBCHEM / 3% GEN.
- **EXP023 class-3 generation**: generators reach 1–2 hidden molecules (V2 .010); de novo is not worth the slots.
- **EXP025 NOH fix**: passed the local bench, lost publicly (.468/.464), and the loss grew with the weight. Local bench ≠ public.
- **EXP026 SIB gate / DISTINCT**: no gain; A0 stayed base.
- **EXP027 credited half-matcher**: failed both gates (−.162 vs R, −.189 vs Mirror); logged val MRR was tie-inflated (honest .410).
- **EXP028 de novo generator**: P-GEN .000; honest reach 3/59 after a circular 0-of-59 audit was corrected; line closed.
- **EXP030 V1 verbatim** (.099): a public notebook run verbatim without its private inputs collapses.
- **EXP031 scorer training** (KK4 .474, X16E4R .478) and own-only scorers (N2OWN .484) stayed below the ported chain; merge-ceiling probe PA .013 showed a larger library would add little.

Standing rules from the user that came out of these: CPU preflight before GPU, watch every job, gated submits; run the defining measurement first; a public claim counts only after our own verbatim run; ties with the base are worth keeping when the variant is our own.
