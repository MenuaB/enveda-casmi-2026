# EXP030 — the network chain is the new base (N1b .492); our reranker R1 fails its rank-1 safety gate; the published reranker scores .099

**Verdict.**
- **N1b is the new base: public .492** (`exp030-n1b` v1, submission 58422208). It is F0 plus the public N-1c network cell at `LAM` .35, and it reproduces the
  mathleteutd page's ".492". N1 (`LAM` .25) scored **.488**, the source's own score. By Rule N both weights are eligible, and N1b is higher by exactly .004, which
  is not a tie. **F0 (.487) is the fallback, A0 (.477) the third.**
- **V1 scored .099.** V1 is the ".492" page run verbatim with its published logistic reranker. The strata predicted about .19. Rule V: the instrument's direction holds.
- **R1 is not built.** Our reranker improves every stratum out of fold (composite +.045 [+.034, +.057]). But it drops 6 of the 151 CAT2 rank-1 answers to rank 2,
  4.0 % against the 2 % bar, so gate G3 fails, and nothing was refitted.
- Ours moved from rank 957 (start) to **rank 384 of 5,386** (end). **Submissions: 3 of the 6 authorized.**

## Numbers

| Item | Reading | Receipt |
|---|---|---|
| Survey, start (11-16 07:23 UTC) | rank 1 .549; 27 teams ≥ .500, 356 ≥ .490, 1,051 ≥ .487; ours .487, rank 957 of 5,376 | `manifests/frontier_survey.json`, DECISIONS 1 |
| Host statements | across-test-spectra processing "allowed" (10-26); Enveda-180 "fine to use"; weights need their training code (11-16 00:52) | DECISIONS 2 |
| Twin-free network reading (A0 proxy lists) | `LAM` .25: Δ NPX +.0003, Δ CAT2 +.0094, `C_net` +.0030; `LAM` .35: −.0038 / +.0096 / +.0024; both eligible | `network_reading.json`, DECISIONS 4 |
| **N1** (F0 + N-1c, `LAM` .25) | **.488** (expected .488); hidden run ≤ 4.60 h | `score_n1.json` |
| **N1b** (`LAM` .35) | **.492** (expected .492); hidden run ≤ 4.85 h | `score_n1b.json` |
| **V1** (verbatim, pinned a6f28f9a) | **.099** (expected ~.19) | `score_v1.json`, DECISIONS 12 |
| Rule N / Rule V | base **N1b**, fallback F0 / instrument confirmed | `decision.json`, DECISIONS 10, 12 |
| R1 reading (out of fold) | NPX +.0169, CAT2 +.0700, NIT +.1597; C +.0452 [+.0340, +.0569] | `cv_report.json`, `gates.json`, DECISIONS 11 |
| Gates | G1 pass, G2 pass, **G3 fail (CAT2 6 / 151)**, G4 pass (0 ties), G5 pass | same |
| Survey, end (11-16 12:51 UTC) | rank 1 .549; 28 ≥ .500, 417 ≥ .490, 1,072 ≥ .487; **ours .492, rank 384 of 5,386** | `frontier_survey.json` "end" |

## What the numbers say and do not say

1. **The network cell is worth about half a public molecule.**
   - Twin-free on the proxies, `LAM` .25 is neutral on NPX and +.009 on CAT2; .35 costs NPX −.004.
   - On the public split .35 reads +.004 over .25. That is one rank-2-to-1 move (.0038), not evidence of a better weight. Rule N takes the higher score because the rule
     was fixed that way.
   - The twin-inflated planning reading had overstated the CAT2 gain at .35 by half.
2. **The instrument is right in direction and conservative.** The published reranker was fitted where the truth sits outside the list. It reads −.62 / −.70 on NPX / CAT2
   and −.39 on the hidden public split. Fitting on one stratum is a hazard on the others, as §0.3 of the plan argued.
3. **R1's gains do not show transfer even where they pass.**
   - The model leans on the chain's ranks and on its priors.
   - The priors separate the proxies' truths for reasons that come from how the proxies were built: NPX and CAT2 truths have deposited spectra (spectral-library flag 87 %
     against 2–6 % for other candidates); NIT truths are absent from the popularity table.
   - The failed gate is the rank-1 safety bar, the one that protects the hidden split's 91 % rank-1 credit.
4. **Two measurement defects found and fixed, both on receipts.**
   - The overlay's libraries contain the CAT2 query spectra (220 of 224 at cosine 1.0). Held-out identities were removed for the evaluation (DECISIONS 8).
   - The fragment check behaves differently under NumPy 2.5: a one-element `float()` raises there. A replay-only shim reproduces the NIT Kaggle run byte for byte
     (DECISIONS 9).

## Rules kept

- Rules A1, A2, N, V, R, the strata weights, the search space, the gates and the submission count were fixed before any score or reading.
  - `decide.py` was committed before the scores; the feature list before any fit; the gates were read once.
- One implementation repair per failure mode, on receipts: the NumPy shim (NIT kernel outputs) and the overlay record's evidence-file input.
- The overlay rule (DECISIONS 8) was fixed before any R1 fit.
- No score-based retry. `LAM` existed at .25 and .35 only. The published model was never a stage of ours.
- No visible test id or structure was used. Leak audits 0 / 0 / 0.
- Proxy and NIT labels stayed under the data tree. The NIT Kaggle dataset holds spectra and anonymous ids only.

**Resources:**
- Kaggle GPU quota: 10,680 of 21,600 s (the NIT kernel took 10,013 s; refresh 11-21).
- H100: 0 GPU-hours. CPU jobs on `research_cpu`.
- Disk: 1.3 GB.
- Competition submissions: 3 of 6 (N1, N1b, V1). The repair and reserve submissions were not needed.

## Recommendation, and what is the user's to decide

- **Picks (`docs/FINAL_CANDIDATES.md` addendum; I do not select):** robust = **N1b** (.492); second = **F0** (.487), since R1 is not a candidate and the base changed;
  A0 third. V1, C1 and C2 are never picks.
  - Kaggle's default selection would take the two best public scores, N1b (.492) and N1 (.488), and N1 is the same chain as N1b. **Select N1b and F0 by hand.**
- **Clean-second-pick trigger: unchanged.** R1 was not built, so there is no unique stage reading ≥ .490 by 11-28.
- **New host statement (11-16):** public weights need their training code. That reads on the chain's third-party weights: A0's, F0's and N1b's shared prize-review risk.
- **What follows.**
  - The chain's own candidate order is hard to improve safely.
  - A next reranker attempt would need strata whose truths do not carry the priors' construction artefacts. For example, CAT2 truths would need to be identities
    without deposited spectra, and NIT would need truths drawn from the popularity table's population. It would also need the rank-1 bar met by design (act only below
    rank 1, or only where the base's rank-1 margin is small).
  - That is a new plan, not part of EXP030.
