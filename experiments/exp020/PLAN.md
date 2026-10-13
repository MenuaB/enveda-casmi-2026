# EXP020 — Mirror-first retrieval over the whole same-formula candidate set

Designed 2026-10-13. Base: **R** (`exp019-r` v1, public .439) = G1 minus the
library gate.

## Why

EXP019's BENCH (1,135 molecules, leak-free, stratified) found where the
headroom is:

| Stratum | R MRR | n |
|---|---|---|
| LIB | ~.80 | 83 |
| POOL | ~.82 | 112 |
| **PUBCHEM** | **~.21** | 881 |
| ABSENT | 0 | 59 |

For PUBCHEM, the PubChem channel's ranking holds the truth:

| Position | Share |
|---|---|
| top 25 | 44% |
| ranks 26–200 | 8% |
| **not in the top 200** | **48%** |

So reranking deeper (EXP019 U2) has a small ceiling, and the
**fingerprint-based first-stage score is the bottleneck**. EXP013 already
showed that scoring more rows with the same fingerprint doesn't help.

Our strongest proven signal is a forward model. On hard same-formula panels,
Mirror top-1 is .61–.72 on HOST, and the frozen GLACIER .58–.70. Every
public pipeline uses forward models only to rerank the top ~40 of a
fingerprint shortlist. **Nobody uses them for retrieval.** That is the
unique bet: let the forward model choose the candidates.

Recorded host facts: the hidden set has ~400 molecules; masses
157–1,159 Da; formula is reported >95% recoverable from timsTOF precursors
(CI-029).

## Principle (unchanged from EXP019)

- Select locally, per stratum, on BENCH half T. Confirm once on half C with
  the robustness rule.
- Public scores are a guard against large regressions, not a selector.
  Submissions are **not capped**: use up to 5 per day whenever there is
  something informative to submit (see Part E).

## Part A — formula hypotheses

For each molecule, list the formulas present among universe structures
(PubChem + COCONUT + pool, from the EXP015 universe) inside the 10 ppm
window(s) of its spectra. Rank them with a cheap, label-free formula score
that you design and fix on half T. Ingredients to consider:

- formula votes from R's fused list, engine-2 list and PubChem channel;
- subformula explanation of peaks (fraction of intensity explained by
  subformulas of the hypothesis);
- isotope M+1 where usable;
- adduct consistency across spectra.

Report **truth-formula recall@k** per stratum for k = 1, 2, 3, 5, and pick k
(on T) for ≥ 95% recall where feasible. Report the cost, i.e. the
candidates per molecule.

## Part B — candidate set and Mirror scoring

- **Candidates:** every universe structure with one of the top-k formulas
  inside the window, deduplicated by official key. If a molecule has more
  than `N_max` candidates, preselect `N_max` by a fixed prior + fingerprint
  score and record the truth-loss that causes. Try `N_max` ∈ {1k, 3k, 10k}
  on T.
- **Scoring:** each candidate against every spectrum of the molecule.
  - Mirror for all adducts it supports.
  - Frozen GLACIER as an alternative on [M+H]+.
  - Also the routing from EXP019 U1.
  - Aggregate per candidate across spectra: mean z-score, plus a max
    variant.
- **Final score:** `z(forward) + a·z(prior) + b·z(fingerprint)`, with a and
  b chosen on half T by a small grid.
  - prior = the B1-style PubChem count prior (mind the SID bias found in
    EXP016);
  - fingerprint = the champion's PubChem-channel score where available.
- **Report on half T, per stratum:**
  - truth-in-candidate-set;
  - recall@25 / @100;
  - MRR of the Mirror-first list alone;
  - comparison with the champion's PubChem channel on the same molecules.

Local runs are fold-free. Mirror is the EXP016 checkpoint. Analyse it only
on Mirror-clean molecules, as in EXP018/019, and report Mirror-seen
molecules separately.

## Part C — integration into R (replay where possible)

Generate the Mirror-first list as a new stage dump on BENCH, then test on
half T:

- **I1:** replace R's PubChem-channel list with the Mirror-first list,
  using the same merge and promotion code.
- **I2:** add the Mirror-first list as a third engine in the reciprocal-rank
  fusion. Choose its weight on T.
- **I3:** use the Mirror-first list only for molecules with no confident
  pool candidate. Define the confidence rule on T.
- **I4:** the best of I1–I3 with U2's guardrails (at most k insertions, a
  forward-model margin).

## Part D — runtime engineering

- Measure throughput on H100 and extrapolate to T4. Use the R+U2 hidden run
  as the calibration point: ~6.4 h total, against R's ~4.0 h.
- Determine the competition's hidden-run time limit from Kaggle
  documentation or the competition page, and record it.
- Budget the Mirror-first stage so the whole hidden run stays at least 1 h
  under the limit at p90 candidate counts.
  - Options: cap `N_max`; drop components with no local evidence; cache
    featurisation; batch across molecules; run fp16.
- **Fail open:** if the stage budget runs out, the remaining molecules keep
  R's lists. Count those in a receipt. Never crash.

## Acceptance rule (fixed now; half C, read once per candidate)

1. PUBCHEM MRR gain over R ≥ +.02 with CI lower bound > 0, and
   recall@25 higher.
2. No stratum significantly worse than R (CI upper bound < 0 fails).
3. LIB point estimate ≥ R − .005.
4. A written mechanism.

Log every half-C read in `manifests/c_ledger.jsonl`.

## Part E — submissions (no fixed cap; up to 5/day)

Use the daily submissions, but keep the selection honest:

- **Primary:** every candidate that passes the acceptance rule, as soon as
  it's packaged.
- **Informative variants** (allowed even if they don't pass, labelled
  "variant" in the submission description), for example:
  - the integration options I1–I3 side by side;
  - `N_max` levels;
  - Mirror vs GLACIER retrieval;
  - a timing-safety variant with a smaller `N_max`.
  Their public scores are recorded as extra evidence and never override
  the local rule on their own.
- **Public guard:** a candidate is rejected if public < R − .02.
- **New base:** the acceptable candidate with the strongest half-C
  evidence that passes the guard. If none is acceptable, R stays.
- Every version uses the fast path. Read the live quota before each push;
  if a GPU version is refused, record the error and wait for the refresh.
- Update `docs/FINAL_CANDIDATES.md` with each candidate's per-stratum
  evidence and public score.

## Budget

| Resource | Amount |
|---|---|
| Local H100 | ~30–40 GPU-hours (Mirror scoring of ~1,000 molecules × up to 10k candidates × ~3 spectra, integration runs, rehearsals); at most 4 GPUs at once on the shared cluster; release GPUs when idle |
| CPU | formula ranking, featurisation cache, replay, bootstrap |
| Disk | ≤ 150 GB under `CASMI_Experiment_020/` (prediction caches) |
| Duration | may span several days; keep `STATUS.md` current |

## Out of scope

Retraining Mirror or engines; class-3 generation; the visible test IDs or
structures as predictions.
