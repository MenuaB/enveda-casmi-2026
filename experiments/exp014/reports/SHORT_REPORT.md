# EXP014 — attribution probes: A-TRAIN measured; B–E errored at scoring

**Only one of the five probes produced a score.** A-TRAIN scored **.126**; B-PUBCHEM,
C-GEN, D-TOP1 and E-LIBGATE were all rejected at hidden scoring with Kaggle's
"Your notebook requested more memory (RAM) than is available." and produced no
score. EXP014's attribution is therefore incomplete: the class split of the
champion's .393 is known only for training-identity answers.

## Results

| Probe | Submission | Kernel / version | Commit path | Public score |
| --- | ---: | --- | --- | --- |
| A-TRAIN | 56893243 | exp014-probe-a-train v1 | full (old guard) | **.126** |
| B-PUBCHEM | 57044308 | exp014-probe-b-pubchem v1 | full (guard still never fast) | error: RAM |
| C-GEN | 57044311 | exp014-probe-c-gen v1 | full (guard still never fast) | error: RAM |
| D-TOP1 | 57044527 | exp014-probe-d-top1 v1 | **fast**, 270.85 s billed | error: RAM |
| E-LIBGATE | 57045402 | exp014-probe-e-libgate v1 | **fast**, 156.96 s billed | error: RAM |

The four failed submissions have `totalBytes: 0` and status COMPLETE with a null score.
Public scores are rounded public-split values.

## What the one measurement says

Under the pre-registered reading (PLAN.md), **A-TRAIN ≤ .20 applies**: A-TRAIN is .126,
32% of the .393 champion, so about **.267 comes from answers that are not training
identities** (catalog molecules without training spectra, generated structures and the
PubChem tier together). That is consistent with EXP016's finding that the score is in
class-2-like molecules. Which of those three sources carries it (B, C, OTHER), how much
sits below rank 1 (D) and how much the weak-library branch earns (E) is **not measured**.
Derived quantities in `manifests/result.json` are null for that reason.

## Why B–E errored

- Observed: all four hidden reruns were rejected with the same RAM error; F1 (EXP017),
  the same base with the E arm removed, ran to a score (.433) on the same day, and
  A-TRAIN (same probe code, E arm present) scored on Oct 7.
- Not established: the cause. Untested hypotheses: the E arm's exhaustive retrieval is
  memory-heavy at hidden scale and four reruns were submitted within an hour;
  the probe cell's key sets add memory on top of the E arm. Nothing was changed or retried.
- No repair was possible inside EXP017's caps (4 new versions plus 1 repair, 6
  submissions): a repair needs four new probe versions and four more submissions, and the
  single repair was spent on a commit-time error in F3.

## Fast-path failure and fix (found while resuming this experiment)

A-TRAIN, B and C ran the full path at commit (about 9,700 s each) because the guard hashed a
parquet file the notebook re-serialises, whose bytes depend on pandas/pyarrow versions
(same fixture: 22a25631 local, 4f3ff5e0 Kaggle py3.12, 2d6d0978 Kaggle py3.13). The
rerun env var was absent and the guard ran at 331 s, so those two suspects are ruled out.
The fix (`experiments/exp014/fastpath.py`) fingerprints mounted source bytes or decoded
content, is proven locally (fixture/re-encoded → fast; altered fixture/rerun env → full) and
was verified on Kaggle: D-TOP1 committed in 6.5 minutes, 270.85 s billed. Evidence:
`manifests/fastpath_diagnosis.json`, `manifests/fastpath_proof.json`.

## Other measurements

- B and C committed outputs validated against the local probe files (400 rows, valid
  SMILES, no duplicate identities; B 396/400 rows identical to the local rehearsal, C
  197/400 with 2,116/2,594 real candidates at identical positions). D and E fast-path
  outputs were byte-identical to their fixtures.
- The champion path is nearly reproducible across Kaggle runs: the unmasked P-control of
  the A, B and C commits agrees on top-1 for 100% of molecules and on 99–99.8% of rows,
  while the local H100 control differs from Kaggle in 95% of rows (top-1 99.5% equal,
  Jaccard .96). Sums over separately scored probes should therefore add up closely.

## Decision

No promotion was ever at stake. EXP012 P `.393` stood as champion and is superseded by
EXP017 F1 `.433`. B–E would need a new probe version each (E arm removed) and four
submissions; propose them for a later week only if the class split is still wanted.
