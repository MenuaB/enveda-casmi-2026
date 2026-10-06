# CASMI research handoff through EXP013

Prepared **2026-10-06, Asia/Yerevan**, from repository evidence through execution
commit `e39ee52`. This is a retrospective for an independent reviewing agent,
not a new experiment plan. No training, inference, submission or new forum survey
was performed for this handoff. Historical sources and access dates are preserved
in [COMMUNITY_INSIGHTS.md](COMMUNITY_INSIGHTS.md) and [SOURCE_LOG.md](SOURCE_LOG.md).
This review's [checks and source hashes](../manifests/project_review_20261006.json)
are recorded separately from execution manifests.

**Current best: EXP012 P, public MRR@25 .393. EXP013 E and P-control both .393;
retain EXP012.** EXP013's terminal receipt is October 5 at 20:32 UTC, October 6
at 00:32 Yerevan. Public scores are rounded measurements, not private-test results.

## Problem and data

Identify a molecule's 2D structure from one or more tandem mass spectra (MS/MS)
and acquisition metadata. Return up to 25 ranked SMILES per molecule. MRR@25
averages the reciprocal rank of the first correct normalized identity; an absent
answer receives zero. Identity uses the official tautomer/InChIKey14 procedure,
not stereochemical exact matching or the unmodified supplied identity column.
Main scoring chemistry uses RDKit 2026.03.3. The pinned official metric was
executed on synthetic acceptance/rejection fixtures in EXP004; earlier notes
saying the executable scorer was unavailable are historical. See the
[scorer receipt](../experiments/exp004/manifests/preflight.json).

This is a code competition: Kaggle reruns the inference notebook on hidden data.
The visible test file is an interface fixture, not a labelled accuracy benchmark
or evidence of hidden chemistry, instruments, library support or novelty shares.
The output filename must be `submission.csv` (confirmed again in EXP013).
Recorded host guidance says Class 3 structures are absent from both PubChem and
COCONUT; catalog retrieval alone cannot recover those identities. Their hidden
frequency is unknown, and no isolated de novo recovery gain has been measured
by this project. Generation inside EXP012 was part of the full-system bundle.

| Pinned resource | Measured contents and role |
| --- | --- |
| Official `train.parquet` | 2,539,608 spectra; 274,195 normalized identities in the initial local audit; 3,033,286,496 bytes. Labels include SMILES/formula; acquisition fields include source, adduct, polarity, precursor m/z, instrument, peak m/z/intensities and collision energy. |
| Visible `test.parquet` | 1,213 spectra grouped into 400 molecule IDs; no answer labels. Use for dynamic-input/schema/runtime checks only. |
| `enveda-np-examples` within training | 1,184 spectra / 250 identities. Repeatedly exposed diagnostic cohort; not fresh confirmation. |
| Historical COCONUT key asset | 738,827 rows; 476,438 distinct scorer identities. These counts refer to this asset, not every later merged pool. |
| EXP012/013 candidate assets | 105,875,489 PubChem-tier rows; 710,701 pool rows. Rows are not necessarily unique normalized identities. Public popularity arrays must align exactly to these rows. |
| EXP012 frozen dependency bundle | 216 files, 15,370,477,622 bytes, including models, candidate arrays and popularity. Reused by EXP013. |

Train SHA-256: `9423f90ec08b941a9646b535bf0606183e86ff0c5a297978f5a70693d41bcd98`.
Exact paths, schemas and hashes: [data manifest](../manifests/data_manifest.json),
[train schema](../manifests/schema_train.json),
[initial audit report](../reports/EXP001_FULL_REPORT.md),
[EXP012 asset manifest](../experiments/exp012/manifests/asset_runtime.json).
The audit found **71,341/2,539,608** supplied row identity keys disagreed with the
local documented-rule normalization. Recompute score/exclusion identities;
do not equate those differences with erroneous structure labels.

Training sources and row counts: enveda-180 1,153,785; pluskal_ms2 527,581;
riken 347,171; gnps 220,849; massbank 101,727; mona 92,416; spectraverse 50,933;
msdial 40,765; drug_plus 2,545; enveda-np-examples 1,184; masaryk 652.
Source identities overlap, so their unique-identity counts cannot be summed.
There is no reliable acquisition ID in the initial release audit; multiview
physical-state grouping depends on recorded metadata and is not proof of
independent repeated acquisitions.

## Evaluation vocabulary and important limitations

- **R1:** exclude held-out query-source spectra and copied/duplicate spectra;
  independent spectra of the same identity from other sources may remain.
- **R2:** additionally exclude held-out identities from spectral references.
  Candidate structure eligibility is a separate policy, not automatically the
  same as spectral exclusion. Earlier local source-excluded catalogs and later
  full deployment catalogs are different evaluation conditions.
- **R3:** deliberately remove answer structures from retrieval candidates to test
  recovery. It is a constructed diagnostic, not a hidden-class prevalence estimate.
- **Broad / NP:** heterogeneous-source cohorts versus the exposed NP250 panel.
  Cohort, source exclusions and number of views must accompany local metrics.
  The same 256 identities in R1 and R2 are 512 query-regime records, not 512
  independent molecules.
- **A/H2:** historical shared parent/trained ranker; **B/G/T:** EXP008 parent,
  frozen GLACIER addition, adapted GLACIER; **P/E:** EXP012 parent and EXP013
  exhaustive retrieval. Baselines changed across experiments.
- EXP004 confirmation remains sealed. Older exposed diagnostics cannot become
  independent confirmation by renaming or resampling them. Hidden novelty-class
  proportions and pretraining overlap remain unknown.

## Complete experiment ledger

Public scores below are measured submissions. Local numbers are explicitly
labelled and must not be compared directly with public scores.

| Experiment | What actually ran | Result and retained conclusion |
| --- | --- | --- |
| [001](../reports/EXP001_FULL_REPORT.md) | Data/identity audit; full public-author pipeline; COCONUT and analogue ablations; local catalog expansion, four-feature bridge ranker and simple multiview fusion. | **Public .296 full, .153 without COCONUT, .280 without analogue search.** Local catalog membership rose 116/256 to 173/256. Bridge delta −.00252; multiview confirmation delta −.0098, neither demonstrated gain. Catalog/analogue evidence mattered in this system. Its exact fitted .296 ranker and prediction bytes were not retained; do not reconstruct them as an exact replay. |
| [002](../reports/EXP002_REPORT.md) | Identity-disjoint 25-feature gradient-boosted ranker; hard versus uniform negatives; compiled deployment check. | Local R2 A .35165 → trained .39011, but **public .265**, also .265 for the compiled equivalent. Only 232/512 confirmation answers survived construction. Hard-negative selection had no reliable advantage. Local gain did not transfer. |
| [003](../reports/EXP003_SHORT_REPORT.md) | Unified local/deployed inference; corrected 31 semantic mismatches, dynamic hidden inputs and exact indexed retrieval; A versus H2. | Local R2 A/H2 .35175/.38484; **public .278/.271**. Retain A and engineering fixes; close H2. The 43.61× speedup was for a narrow retrieval control, not the whole pipeline. |
| [004](../experiments/exp004/reports/SHORT_REPORT.md) | Matched 2×2 test of same-formula negative mining and three agreement features; count/source diagnostics. | On 256 fresh development identities, five-draw three-view R2: matched B00 .31445; B10 .31266; B01 .31400; B11 .31208. No challenger passed. **No confirmation or public submission.** Corrected 142 supposed mass misses to candidate-source exclusions; six true mass misses and 14 encoder/view failures remained. |
| [005](../experiments/exp005/reports/SHORT_REPORT.md) | Two frozen A/H2 routers using direct-library evidence; cached retrospective evaluation only. | G_any broad R2 delta .00000 / NP R2 −.00140. G_top broad +.01143 but NP R1 −.01315 / NP R2 −.04672. Both failed. **No fresh cohorts, fit or public submission.** |
| [006](../experiments/exp006/reports/SHORT_REPORT.md) | Historical .296 versus .278 audit; legacy state/view/fusion adapter. | There was no historical checkpoint ensemble. Adapter broad R2 delta −.01683 versus NP R2 +.06463. Exact historical replay was impossible. **No submission in EXP006**; this adapter was later scored at .293 in EXP008. |
| [007](../experiments/exp007/README.md) | Planned fixed-candidate state-group/evidence-view factorial. | **Never executed. No result, fit or submission.** Superseded; preserve as an untested idea, not a failed experiment. |
| [008](../experiments/exp008/reports/SHORT_REPORT.md) | Scored shared A, legacy adapter and a complete dynamic public two-ranker reproduction. | **Public .278 / .293 / .341.** Promote .341. The complete system used single/merged-view encoders and multiple rankers; individual component gains were not isolated. |
| [009](../experiments/exp009/reports/SHORT_REPORT.md) | Add pretrained MassSpecGym GLACIER over the parent's top 32; fixed 75/25 reciprocal-rank fusion; compare competition-adapted checkpoint. | **Public B .341, frozen G .357, adapted T .353.** Frozen fragmentation helped; the tested full-model adaptation did not beat it. No labelled broad/NP B/G/T accuracy study was produced in this experiment. |
| [010](../experiments/exp010/correction_v1/REPORT.md) | Learned candidate scorer using frozen GLACIER evidence; original run followed by ordering/exclusion corrections and refit. | **Public original .285, corrected .294**, both below G .357. Corrected fresh 512-identity local R1 delta +.0545, R2 +.0787 still failed to transfer. Preserve both original and correction; close this recipe. |
| [011](../experiments/exp011/reports/RESULT_REVIEW_20261003.md) | Frozen MSG MIST formula-group reranking, fixed .40 G/.60 MIST integration over top 256. | **Public .297** versus G .357. Exposed local R1/R2 deltas −.1851/−.1303; displaced 114/315 correct first choices. Reject this integration, not every possible MIST model. The .9268 structural oracle includes unsupported moves; H+-constrained bound is .8497 and still optimistic. |
| [012](../experiments/exp012/reports/SHORT_REPORT.md) | Complete public Wang v29 reproduction: two engines, broad PubChem, popularity, ICEBERG, H+-only GLACIER and gated fusion. | **Public .393**, +.036 over G; current champion. All required stages healthy. Author's .415 used private popularity arrays; our public copy is not an exact reproduction of that score. No component-level causal attribution. |
| [013](../experiments/exp013/reports/SHORT_REPORT.md) | Expand full-fingerprint scoring from coarse top-5,000 plus popularity shortlist to every supported row in the same 10-ppm window; freeze calibration, models and fusion; parent control. | **Public E .393 / P-control .393.** Feasible expansion, no measured uplift; retain EXP012. Separate packaging versions were needed for the required output filename. Details below. |

The retained-best public sequence is **.296 → .341 → .357 → .393**.
This is a sequence of systems, not a controlled additive decomposition. No
experiment after EXP012 has established a higher public score.

## What EXP013 established

The independent 32-query profile full-scored **673,833/673,839** rows, including
**511,585 outside the original shortlist**; six native fingerprint failures were
explicit. Twelve external top-25 lists changed and 40 identities entered.
Runtime was 122.777 seconds wall / 812 child CPU-seconds. A test-only weak-library
replay exercised new candidates through ICEBERG and GLACIER. These demonstrate
implementation and feasibility, not correct-answer recovery.

All 400 visible queries have genuine strong-library support and were protected
from E's changes. Thus identical visible outputs were expected and supplied no
accuracy evidence for the weak-library branch. Public E .393 (submission
**56839183**, v4) and control .393 (**56856390**, control v2) are the scientific
outcomes. A rounded tie does not prove identical hidden predictions or show
whether hidden weak-library cases changed. Close this specific search expansion;
it does not rule out every new catalog, generator or retrieval model.

The intended same-version paired scoring failed because Kaggle rejected the
alternate control filename. A packaging-only control twin pinned the same
scientific notebook and aliased P-control to `submission.csv`. A mutable public
popularity asset then changed; the control used a private immutable snapshot of
the frozen bytes. Scientific source was shared, but exact same-version pairing
was not achieved. Preserve that limitation.

Saved receipts: [result](../experiments/exp013/manifests/result.json),
[E terminal state](../experiments/exp013/manifests/live_pair.json),
[control terminal state](../experiments/exp013/manifests/live_control.json),
[resource accounting](../experiments/exp013/manifests/resource_accounting.json).
This review checked both COMPLETE/.393 receipts and rehashed E, control and
EXP012 notebooks successfully. Executor-recorded validation was 18 focused tests
and 197 owned-suite tests, one skip, ten subtests; this documentation review did
not rerun model inference or those tests.

**Compute accounting:** 8.3247 local H100 allocation-hours; 11.2591 Kaggle GPU-hours
for six version executions (four failed, two complete); approximately 8.697 hours
from submission to terminal scores combined. The last number is elapsed scoring
wall time, not precise metered GPU use. The report calls the 11.2591 hours
“release execution” and records zero “routine rehearsal” hours: actual Kaggle
usage was still 11.2591 hours before hidden scoring. This remains an operational
cost to address, not evidence that the local-compute policy eliminated Kaggle
consumption. Saved receipts show successful versions/scores before October 10
despite the quota counter; do not repeat the earlier asserted mandatory wait or
assume future over-quota execution is guaranteed.

## Community findings, with evidence strength preserved

These summarize the existing dated [CI register](COMMUNITY_INSIGHTS.md), not a
fresh survey or a current leaderboard/rules check. Follow each CI entry for
exact discussion links, access dates, source claims and limitations.

| Topic / CI references | What is useful now; what is not established |
| --- | --- |
| Official identity/metric — CI-001/002 | Host supplied the metric; normalized keys can differ from shipped keys. EXP004 pinned/executed scorer fixtures. Earlier “scorer unavailable” notes are superseded. |
| Offline/public mismatch — CI-003/010/016 | Participants reported local gains reversing publicly; our EXP002/003/010 independently show that risk. No universal leaderboard noise floor or hidden-class weighting is established. Severe local regressions remain meaningful, as EXP011 shows. |
| View counts and domain — CI-004/025 | Count matching can change effect sizes. Our broad/NP and R1/R2 reversals confirm sensitivity. Visible timsTOF proportions do not establish hidden composition. |
| Same-formula ranking and agreement — CI-005/008/024 | Participant oracles/ranker screenshots motivate diagnostics, not transferable gains. EXP004 mining/agreement failed; EXP005 simple routing failed; EXP011 reranking harmed correct first answers. |
| Chemistry and fragmentation — CI-006/014/016/021 | Hand-crafted features had mixed/negative reported effects. Frozen GLACIER helped us at .357; adaptation .353 did not improve it. MIST's tested integration lost. ICEBERG occurs in the .393 bundle, without an isolated marginal-gain measurement. |
| Candidate expansion — CI-009/023 | More candidates can displace correct hits. Historical COCONUT ablation was strongly positive; EXP013 exhaustive same-window expansion tied. PubChemLite remains an untested selection policy, but the current system already has broad PubChem. |
| Data quality — CI-007/017 | Adduct inconsistencies and a possible ~0.5-mDa positive-mode offset are participant leads with unresolved explanations. They are not verified reasons to relabel training data or alter hidden masses. |
| Model/data eligibility — CI-011/018/020 | Recorded host guidance permits MSG and permissively released models trained on it, and public Enveda-180; exact asset provenance still matters. NIST/commercial restrictions are not removed by a model code license. Host says hidden inputs lack CCS, so CCS cannot be a query-time feature. |
| Deployment and source reproduction — CI-012/013/019 | Private external compute is permitted in recorded host guidance. Dynamic inference, native ABI/runtime, exact asset bytes and complete model health matter. Public titles/claimed scores are not our measured scores. |
| Unexecuted leads — CI-015/022/023 | Harmonized MassBank incremental coverage, FIORA-OS transfer/instrument support and PubChemLite remain unverified/deferred. Do not count advertised rows as new identities or mislabel an instrument to make a model run. |

## What the next reviewer should take away

1. **Whole-system upgrades and frozen fragmentation delivered the measured
   gains.** Small rankers, simple routes and the tested adaptation/expansion
   recipes did not improve the current champion. These are bounded negative
   results, not proof that entire model families are useless.
2. **The remaining bottleneck is not established for hidden data.** Distinguish
   catalog absence, source-policy exclusion, mass filtering, shortlist loss and
   ranking error. High coverage on exposed NP cohorts and protected visible
   queries cannot settle hidden coverage or novelty.
3. **Local validation needs explicit scope.** Positive proxy gains can fail
   publicly; source/reference/view-count reversals recur. Do not pool regimes
   with guessed hidden weights or treat oracle headroom as deployable performance.
4. **The .393 system needs attribution before strong causal claims.** PubChem,
   popularity, generation, engine blending and simulators were adopted together.
   No result here identifies which is the dominant remaining source of error.
5. **Runtime and assets are part of reproducibility.** Historical unseeded fits,
   ABI changes, mutable datasets, all-null forward stages and cross-runtime
   ranking differences have all caused problems. Preserve complete frozen
   artifacts and verify the exact deployed path locally.

## Repository handoff and review prompt

The Git root is `/mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001`;
its historical name contains the whole project. Start here, then use
[EXPERIMENTS.md](../EXPERIMENTS.md), experiment reports/manifests and the CI register.
Current champion pins: [EXP012 champion](../experiments/exp012/manifests/champion.json),
[deployment](../experiments/exp012/manifests/deployment_build.json),
[semantics](../experiments/exp012/manifests/semantic_contract.json).
Earlier reusable code lives in `casmi_exp001/`, `casmi_exp002/`, `casmi_exp003/`;
later work is contained in `experiments/expNNN/`. Private data/models/predictions
live under `/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_NNN/` and
are referenced by manifests, not checked into Git. No remote backup is configured.

User preference: use our GPUs/CPUs for development, profiling, testing and full
rehearsals; minimize Kaggle to the required submission lifecycle/hidden inference.
This summary authorizes no new run, submission, reopening of sealed confirmation
or EXP014. Historical “next experiment” instructions are not the current task.

Copyable prompt:

```text
Review the CASMI project independently. Work in
/mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001.

Read AGENTS.md and docs/RESEARCH_HANDOFF_THROUGH_EXP013.md first, then follow
its source links to experiment reports, result manifests and community insights.
We want to win the competition. Current champion is EXP012 .393; EXP013
exhaustive retrieval and its control both scored .393. Consider the entire
EXP001–013 history, including failed approaches and EXP007 never being run.

Assess what the evidence establishes, what remains uncertain, and whether our
current validation and pipeline address the main competition bottlenecks.
Distinguish public scores, local diagnostics, implementation defects, community
claims and untested ideas. Preserve the paired-version caveat and actual Kaggle
compute cost. Recommend the highest-value research direction with a rationale;
do not default to another small weight sweep or repeat a closed recipe.

This is a review, not execution. Do not launch training, jobs, submissions or
EXP014, and do not open EXP004 confirmation. Any future development should use
our local GPUs/CPUs. Cite the existing evidence and identify missing evidence
without inventing measurements.
```
