# EXP017 — Kaggle integration week: base fix + our Mirror in the champion

Designed 2026-10-10, the day the Kaggle GPU quota refreshes. This is the one
active experiment. It also finishes EXP014's remaining probes, because they
share the same packaging and quota.

## What we know now

- **EXP014 probe A-TRAIN = .126** (submission 56893243). Only .126 of the
  champion's .393 comes from answers that are training-set structures.
  **~.267 comes from catalog molecules with no training spectra**
  (class-2-like). That's where the score is, and where the leader's extra
  ~.08 most likely is.
- **EXP016 (corrected):**
  - Our own retrievers (fingerprint model, DreaMS Judge, learned prior) are
    weak on full PubChem windows. The learned prior collapsed to .004 once
    the `has_spectra` leak was removed. Nothing we trained beats a simple
    popularity prior on full windows.
  - Forward models are strong given a decent shortlist. On the unbiased
    same-formula panel, frozen MSG GLACIER gets HOST top-1 .58/.70, and our
    fine-tuned **Mirror .61/.72 (EXT .40/.42 vs .32/.37)**. Mirror also
    scores negative mode (HOST .34/.38), which the champion's GLACIER can't.
  - The champion's public engines already produce good shortlists. So the
    cheapest way to use our best model is **inside the champion**: swap
    frozen GLACIER for Mirror and extend it to negative mode.
- **Public measurements (CI-035):** a healthy ICEBERG re-rank after fusion
  costs ~.02 (lszlst: .393 → .417 with ICEBERG off); V18's promotion added
  .008. Our .393 runs had healthy ICEBERG.
- **Quota is the binding constraint.** This account allows 21,600 GPU-s
  (6 h) a week. EXP014's A-TRAIN commit ran the **full** path (receipt
  `"path": "full"`), not the fast path, and the quota hit 77,618 s. Hidden
  scoring doesn't count; version commits do. A full commit is ~2–2.4 h, so
  without a working fast path we get only ~2 versions a week.

## Step 0 — fix the fast path (before any new version)

Diagnose why A-TRAIN's commit took the full path. Pull its kernel output
and log (`kaggle kernels output menoobedrosian/exp014-probe-a-train`) and
compare the canonical test SHA and molecule-ID SHA it computed with the
expected constants. Likely suspects:

- the hash computed on a different file or ordering on Kaggle;
- the rerun environment variable present at commit time;
- the guard evaluated after the heavy stages.

Fix it, and prove it locally under a simulated Kaggle layout:

- fixture → fast;
- altered fixture → full;
- rerun env var → full.

Then **verify on Kaggle with the first new version**: the fast commit
should take minutes. Record its GPU-seconds from the quota endpoint before
and after.

## Step 1 — finish EXP014 (up to 4 submissions)

- B-PUBCHEM and C-GEN v1 kernels are **COMPLETE**. Validate their outputs
  against the local probe files and submit both. No new GPU needed.
- D-TOP1 and E-LIBGATE: push only once Step 0 is verified (fast path).
  Otherwise skip them; A-TRAIN already answered the main question.
- Report all scores and the derived quantities per `experiments/exp014/PLAN.md`
  in EXP014's own report.

## Step 2 — two arms on the champion (2 submissions)

Base: the EXP013 P-control path (healthy, Python 3.13, cp313 forward
wheel, immutable popularity snapshot), with the E arm removed.

- **F1 — base fix:**
  - ICEBERG off on the engine-1 base list and after fusion;
  - post-fusion re-rank `z(RRF) + 1.0·z(GLACIER)` on [M+H]+;
  - V18's promotion, `(S > 6 and pop_top ≥ 5) or rel > 250` when
    lib_max < 0.9.
  Port from `bobthebot369/enveda-casmi-2026-v18-sovereign-zenith`
  verbatim and hash the source. Handle ICEBERG on the PubChem list exactly
  as V18 does.
- **F3 — F1 with our Mirror:** replace frozen GLACIER in the post-fusion
  re-rank with the EXP016 Mirror checkpoint (`models/mirror/best.ckpt`,
  SHA `7dbf47c4…`). Apply it to **[M+H]+ and [M−H]−** (and any other test
  adduct Mirror was trained on), with the same weight 1.0. Same GPU budget
  as GLACIER had; ICEBERG's freed time covers the negative-mode spectra.
  Package the Mirror code and checkpoint as a private Kaggle dataset.
  Verify locally that Mirror scores byte-match EXP016's harness scorer on a
  fixed sample of 200 candidate–spectrum pairs.

The PubChem join (another +.011 claim) waits for next week's quota.

### Local validation

- One full H100 rehearsal per arm on the visible fixture, with full health
  receipts:
  - GLACIER or Mirror coverage by polarity, with non-null counts;
  - ICEBERG skipped or used exactly as V18 does;
  - promotion counts.
- The fixture is all library-protected, so expect few visible changes;
  that isn't a veto.

### Submission rules and decisions (fixed now)

- Order: Step-1 probes first, then F1 and F3, within 5 per day.
- Promote **F1** if F1 ≥ .405. Others measured .417–.425 for this recipe.
  If F1 < .395, check the health receipts before concluding anything.
- Adopt **F3** over F1 if F3 ≥ F1 − .005. The ISO evidence favours Mirror
  (+.03–.08 top-1 and negative-mode coverage), and the public SE is about
  ±.016. Otherwise keep F1.

## Budget

| Resource | Amount |
|---|---|
| Local H100 | ~6 GPU-hours (2 rehearsals, Mirror parity and runtime test); at most 2 GPUs at once |
| Disk | ~20 GB under `CASMI_Experiment_017/` |
| Kaggle GPU | at most 4 new versions (D-TOP1, E-LIBGATE, F1, F3) if the fast path works; otherwise only F1 and F3 |
| Submissions | ≤ 6 over two days: B, C, (D, E), F1, F3 |
| Repairs | 1 implementation repair allowed, no score-based retries |

## After this

Next week's single step will be chosen from the F1/F3 scores and the EXP014
splits. Candidates:

- the PubChem join on the adopted base;
- Mirror applied deeper: more of the fused list and the PubChem proposals;
- a Mirror-scored pass over the class-2 shortlist.
