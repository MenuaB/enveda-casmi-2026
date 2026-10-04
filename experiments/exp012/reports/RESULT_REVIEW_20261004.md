# EXP012 review and next investment — 2026-10-04

**Promote P .393, submission 56813229: +.036 over G .357.** Numeric receipt,
notebook, interface output and execution-receipt hashes match their manifests.
All ten focused EXP012 tests passed during this review. All seven execution
stages report healthy completion; the .393 result is not a partial pipeline.
No new inference, fit, job or submission was launched by this review/design.

The full bundle earned the improvement. This experiment does not isolate the
contributions of PubChem, popularity, either engine, generation or simulators.
The author's .415 used different popularity assets; we cannot assign the entire
.022 reproduction gap to that difference. Runtime/platform differences and other
unmeasured details remain possible contributors. Do not restart historical
artifact reconstruction or the unused .409 fallback to chase a target score.

The local H100 and Kaggle T4 interface CSVs differ in 380/400 ranked SMILES lists,
but only two first-position SMILES; 225 lists contain the same raw SMILES set.
Thus output-hash differences are not 380 top-1 disagreements. The comparison is
unlabeled and does not measure accuracy or isolate Torch as the cause. Future
comparisons should share a runtime and emit a contemporaneous parent control.

## Concrete remaining search limitation

The pinned PubChem worker scores the existing 10-ppm mass window with only the
ECFP4 block of the predicted fingerprint. It then computes the full selected-bit
fingerprint score for top 5,000 partial-score rows union top 200 popularity rows.
Only afterward does it normalize the full score, combine popularity, remove
pool/duplicate identities and retain 25 PubChem candidates.

An unlabeled CPU audit of the existing 400 interface targets found:

- 365 windows contain more than 5,000 PubChem rows;
- median window 12,801.5 rows, 90th percentile 23,435, maximum 39,377;
- minimum window 1,160 rows.

This proves the coarse shortlist is active, not that it loses hidden answers.
The available candidate corpus is already broad; a new download or a biological
class prior is not necessary to test this particular limitation.

Both local and Kaggle interface merge receipts report **400/400 strong-library
queries, zero gentle/aggressive PubChem insertions**. A challenger that preserves
strong-library answers can equal P on this entire fixture and still change hidden
weak-library queries. Do not use this equality as a no-op veto or call the fixture
a candidate-recall benchmark. Test the new retrieval worker separately and the
weak-library route with clearly labelled counterfactual test inputs.

**EXP013 recommendation:** compute the full fingerprint score for every valid
row in the same mass window. Preserve parent calibration for existing rows,
the models, library gates, popularity weights and downstream fusion. This tests
candidate loss from the coarse prefilter while avoiding another unvalidated
scorer replacing good first-place predictions, as happened in EXP010/011.

Use a shared-runtime parent control and an exhaustive-search challenger. Do not
infer candidate recall from the unlabeled fixture. No guarantee that exhaustive
search improves MRR: additional candidates can also displace correct structures.

## Resource reality

Live quota read October 4: 24,302.169 seconds used against 21,600 seconds allowed,
zero reserved; next refresh October 10 at 00:00 UTC (04:00 Asia/Yerevan).
Finish local implementation/profile while quota is unavailable; never rely on
the previous overrun being allowed again. Do not buy quota or switch accounts.

The live leaderboard still starts .471/.441/.440; the gap from .393 is .078.
The full history favors preserving the new strong system and testing a concrete
candidate-search limitation next, rather than another small learned reranker.
See `../../exp013/PLAN.md` and the new execution handoff. Design is not execution.
