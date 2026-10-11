# EXP017 — Kaggle integration week: ICEBERG-off + V18 reaches .433; Mirror ties it at .434

**F1 scored .433 and F3 scored .434, against the .393 champion.** By the fixed rules F1 is
promoted (≥ .405) and F3 is adopted as the new base (F3 ≥ F1 − .005). The F3 − F1
difference is +.001, so the public split gives **no evidence that Mirror beats frozen
GLACIER**; F3 is adopted because it is not worse. Both are public-split values, rounded to
.001, with a standard error of about ±.016. Scores are single submissions.

## Results

| Arm | Submission | Kernel | Public score | Rule | Decision |
| --- | ---: | --- | ---: | --- | --- |
| EXP012 P / EXP013 P-control | 56813229 / 56856390 | — | .393 | — | previous champion |
| **F1** ICEBERG off, GLACIER [M+H]+, V18 promotion | 57047363 | exp017-f1 v1 | **.433** | ≥ .405 | **promote** |
| **F3** F1 with the EXP016 Mirror on trained adducts | 57055215 | exp017-f3 v2 | **.434** | ≥ .428 | **adopt** |
| EXP014 B, C, D, E | 57044308, 57044311, 57044527, 57045402 | exp014-probe-* v1 | none | — | rejected at scoring: RAM |

F1 is +.040 over the .393 champion (others measured .417–.425 for this recipe; ours is
higher). The champion comparison is the Oct 5 score, not a same-day rerun.

## What was built

- **Base:** the EXP013 P-control notebook (`f15716d2…`) with the E arm removed from the
  scientific path. Engine-2 lists matched the control on 400/400 molecules and PubChem
  lists on 400/400 apart from V18's new `S` and `top_pop` fields.
- **F1:** V18's logic ported verbatim and hashed (source `125f1850…`): `BASE_ICE=False`,
  `CELL19_ICE=False` (post-fusion re-rank is GLACIER alone), the `S`/`top_pop` plumbing
  and the promotion rule `(S>6 and pop_top≥5) or rel>250`. ICEBERG still runs, as in V18:
  it feeds the PubChem-list re-rank and the post-fusion gate. Not ported: V18's CLAW cp313
  pre-seed (our validated EXP013 repair stays), its health prints, and its DreaMS tail
  (dead code; dataset not attached).
- **F3:** F1 with the Mirror (`best.ckpt` 7dbf47c4…) in the GLACIER slot, weight 1.0, on the
  8 adducts EXP016 trained on: [M+H]+, [M+Na]+, [M+K]+, [M+NH4]+, [M-H2O+H]+, [M]+,
  [M-H]-, [M+Cl]-. The formate adduct [M+CH2O2-H]- (31 visible spectra) is unsupported
  and scores null. Packaged as private dataset `menoobedrosian/exp017-mirror-v1`.

## Health receipts (visible fixture, one H100 each)

| | F1 | F3 |
| --- | --- | --- |
| wall time | 6,135 s | 5,107 s |
| ICEBERG | 371 molecules, 24,417/26,214 scores | 371 molecules, 24,419/26,216 |
| forward model | GLACIER [M+H]+: 366/366 molecules, 24,053/24,053 | Mirror: 398/398 covered molecules, 26,091/26,091; positive 373 mol / 24,566, **negative 110 mol / 7,076** |
| ICEBERG switches | base off, post-fusion off | same |
| post-fusion re-rank | 363 lists reordered, 4 top-1 changes | 394 reordered, 23 top-1 changes |
| promotions | 0 | 0 |

The visible fixture is entirely library-protected, so **promotion and the PubChem merge
never ran on real data locally**. They are covered by replay tests that execute the built
cells on synthetic weak-library molecules (promoted by S/pop, by rel, by NaN pool, not
promoted, protected). Locally S had median 3.75 and never exceeded 6.

## Mirror parity

On 200 fixed candidate–spectrum pairs (101 negative-mode; list SHA `3f02a1a5…`), the
packaged scorer matches the EXP016 harness **bit for bit (200/200, max abs 0.0) only when
batch composition matches the harness's**, in both RDKit versions. With production
batching (T4-safe, atom-budgeted) it matches `score_mirror.py` on 169/200 (max abs 4.5e-3,
mean 3.7e-5) and the per-query `OnlineMirror` on 17/200 (max .26). The harness's own two
paths differ from each other equally (24/200): GLACIER output depends on batch padding.
This is not a byte-match under production batching, and I did not force it.

One finding changes how to read F3 against F1: the champion's GLACIER package ships a
LinSATNet **stand-in** that changes breakpoint selection (14 of 64 predictions differ from
real LinSATNet). The Mirror package uses real LinSATNet 0.1.3. F3 therefore differs from
F1 in weights, scoring pipeline, adduct coverage and this component; the +.001 cannot be
attributed to any one.

## Step 0: why A-TRAIN ran the full path, and the fix

The guard hashed a parquet file the notebook itself re-serialises; its bytes depend on
pandas/pyarrow versions. The same 400-molecule fixture hashed 22a25631 locally, 4f3ff5e0 on
Kaggle py3.12 and 2d6d0978 on py3.13, so it never matched. The rerun env var was absent at
commit and the guard ran at 331 s, so the other two suspects are ruled out. EXP014's later
guard edit dropped the env-var condition and kept the byte hash, so B and C also ran full.
The fix fingerprints mounted source bytes or decoded content and requires the rerun env var
to be absent (`experiments/exp014/fastpath.py`). Locally, on the real notebooks and a
simulated Kaggle layout: fixture and re-encoded fixture → fast; altered fixture and rerun env var →
full. On Kaggle: D-TOP1's first push took 6.5 min and billed 270.85 s, against about 9,700 s
per old full commit. Observation errors now fail closed to the full path.

## Step 1: EXP014 probes

A-TRAIN .126 (earlier). B, C, D and E committed correctly (B, C on the full path, D and E on
the fast path), validated and were submitted, then **all four were rejected at hidden scoring with "Your
notebook requested more memory (RAM) than is available."** F1, the same base without the E
arm, scored. The cause is not established, and a repair needs four new versions and four
submissions beyond the caps. See `experiments/exp014/reports/SHORT_REPORT.md`; the
attribution of the .393 is known only for training-identity answers (.126, so about .267 is
non-training).

## Resources and caps

| Resource | Cap | Used |
| --- | ---: | ---: |
| Local H100 | ~6 h, ≤ 2 at once | **5.00 h**, peak 2 (1.29 h lost to the failed first F3 rehearsal) |
| Kaggle GPU quota | 21,600 s | **1,092.7 s** (D 270.9, E 157.0, F1 182.0, F3 v1 244.8, F3 v2 238.1) |
| New Kaggle versions | 4 | 5: D, E, F1, F3 v1 (ERROR), F3 v2 (the repair) |
| Submissions | 6 over two days | 6 (5 on Oct 10, F3 after the UTC boundary) |
| Implementation repair | 1 | 1 (F3 v2) |

The repair: F3 v1's commit errored because my Mirror mount check included Kaggle's own
`dataset-metadata.json`, which differs on the mount. All 40 content files were bit-identical
to Kaggle's served copy; the check now excludes that file. Three further mistakes were
caught **locally before any push** and are not counted as repairs, but cost GPU time or
attempts: `find()` only routes the champion's datasets (the first F3 rehearsal failed after
1.29 h; a static check and a stage replay now guard this), the fast-path smoke cell used
`te`, which exists only on the full path, and a range check rejected `-8.9e-16`. A fast
commit of F3 also shows the Mirror stage on the real T4 under Python 3.13: 2 molecules,
both polarities, 36 s. Kaggle showed the F3 v2 session as running for about 3 hours while
accruing provisional quota (about 11,500 s) and settled to 238 s.

## What this does and does not support

- **Supported:** on our healthy stack, ICEBERG off on the base list and after fusion plus
  V18's promotion scores .433, +.040 over our previous best and above the .417–.425 others
  measured. The fast path works on Kaggle.
- **Not supported:** that Mirror adds anything on the public split (+.001), or how the .040
  splits between the ICEBERG change and the promotion rule: they were not run separately,
  and neither the visible fixture nor this week's probes can separate them.
- The runs share candidate lists, so F1 and F3 are highly correlated; the SE does not
  shrink the +.001 into evidence.

## Next

The adopted base is `exp017-f3` v2. Candidate single steps, in order of cheapness: the
PubChem join (+.011 claimed elsewhere, still unrun), then Mirror applied deeper than the
post-fusion re-rank. The latter is not supported by F3's score and should wait for a
local measurement on the EXP016 harness. Stage dumps for a CPU replay of fusion are listed in
`manifests/result.json`.
