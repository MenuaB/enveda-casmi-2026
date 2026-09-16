# Required reports

Create `reports/EXP001_DECISION.md` first as a 1–2 page decision memo, then link the detailed report. Do not fill this template with expected numbers.

## Decision memo

1. **Verdict:** what to do next, in one paragraph, with confidence and scope.
2. **Actual evidence:** data version/mode, query identities, reference index size, candidate sources, official-scorer fidelity, baseline fidelity and exposure limitations.
3. **Five numbers that drove the decision:** full-pool and shortlist coverage; R2 MRR; conditional ranking performance; paired multiview delta; generator incremental exact hits if measured. Include denominators/intervals and explain missing values.
4. **Supported initial premise:** “On [cohort/regime], [failure] explains [measured amount], so [intervention] is worth testing.” Distinguish conjecture from observation.
5. **What does not follow:** hidden-set composition, winning probability, family-level diffusion-versus-flow conclusions, or a claim of scientific novelty without evidence.
6. **Next experiment:** hypothesis, dataset/split, baseline/control, intervention, primary endpoint, minimal meaningful effect, stopping rule, compute and estimated implementation effort.
7. **If we are wrong:** observation that would falsify the premise and the fallback.
8. **Execution handoff:** commit, environment, data manifest, exact reproduce/resume command, total resource use and blockers.

## Detailed report: `reports/EXP001_FULL_REPORT.md`

### Scope and provenance

Dates, file hashes, corrected-release status, full/sample/proxy scope, row and identity counts, excluded data, licenses, hardware, code and asset versions. Clearly state what was not accessible.

### Data and chemistry audit

Schema differences; source distribution; scored-identity overlap; peak validity; duplicate definitions; mass/adduct residuals with rounding considerations; individual/merged-energy counts; representative case cards.

### Evaluation contract

Official scorer fidelity, split construction, cohort IDs/hashes, R1/R2/R3 definitions, natural membership of candidate pools, fitting exclusions, checkpoint exposure, identity integrity tests and their outputs.

### Baseline matrix

| Method | Cohort | Regime | N molecules | Pool/shortlist coverage | MRR@25 | Hit@1/25 | Seconds/molecule | Failures |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |

Add paired intervals and supported-subset results as separate tables. Use `not run`, not zero, when no experiment ran. Preserve zero for measured failures/missing predictions under the metric contract.

### Candidate expansion and error attribution

Full-pool versus filtering versus pruning losses; conditional ranks; common-answer subset; hard-candidate counts; stage-level failure bars. Explain whether ranking and coverage moved in opposite directions.

### Multiview evidence

Eligibility denominators, fixed candidate universe, score calibration, chosen single-view rule, mean/max fusion, individual versus merged versus union, positive/negative conditions, oracle headroom and paired confidence intervals.

### Generative compatibility and results

Actual ion/formula/mass/vocabulary support; checkpoint execution status; raw-proposal budget; support/rejection counts; deployable versus oracle formulas; incremental exact hits; runtime. Give precise reasons for skipped models.

### Conclusions and limitations

Evaluate H1–H4 separately as supported/weakened/inconclusive, cite measured tables, and state the most consequential uncertainty. Discuss the small NP bridge, sample/domain shift, unknown pretrained exposure and confirmation reuse.

### Reproduction and resources

Exact commands from a clean environment; repository revision; manifest locations; resource totals including failures; stage runner/resume semantics; optional pending stages and expected cost.
