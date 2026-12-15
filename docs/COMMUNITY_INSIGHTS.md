# Community insights and research backlog

Last consolidated: **2026-10-06**, including a full review of all 81 forum
threads, a survey of all 417 public notebooks plus the leaderboard, and a
2023–2026 literature survey (CI-026–036; [notebook survey](NOTEBOOK_SURVEY_20261006.md),
[literature survey](LITERATURE_SURVEY_20261006.md)). External source access dates remain entry-specific. This register belongs to the project, not to one
experiment. Keep useful off-track ideas and negative results here. An entry is
not an instruction to change the active experiment or evidence of reproduction.

## Maintenance

- Use stable `CI-NNN` IDs. Record the source, publication/comment date, access
  date, evidence type, claim, limitation, relevance, and smallest useful check.
- Separate host clarification, participant measurement, participant hypothesis,
  local verification, and our proposed inference. Scores in titles are historical
  author claims, not verified current leaderboard positions.
- Preserve entries after rejection or deferral. Append dated updates, linking the
  experiment/artifact that tested them; do not silently replace negative results.
- Status vocabulary: `actionable`, `diagnostic`, `backlog`, `already addressed`,
  `unverified lead`, `superseded`. Off-track does not mean unimportant.
- Before designing another experiment, review this file. Promote a claim into a
  frozen protocol only with explicit measurements, controls, and scope.
- Store concise paraphrases, not copies of entire discussions. Link exact
  comments where possible. Public discussion access does not authorize posting.

Initial entries were accessed on 2026-09-24; later dated entries record their own access dates. The main discussion bodies and
comments were read through Kaggle's public discussion read endpoints where the
web text extractor returned empty pages. Coverage is a targeted review, not a
claim to have read every forum or Discord message.

## Index

| ID | Topic | Status | Current use |
| --- | --- | --- | --- |
| CI-001 | Official scorer and empty-entry ranks | locally checked | EXP004 pinned/executed scorer fixtures |
| CI-002 | Canonical identities differ from shipped keys | already addressed | Verify against official scorer |
| CI-003 | Offline gains can reverse publicly | diagnostic | Validation design |
| CI-004 | Spectra-per-molecule sensitivity | diagnostic | EXP004–006 count/domain results |
| CI-005 | Same-formula ranking failures | tested recipe negative | EXP004 mining failed; no general rejection |
| CI-006 | Weak marginal gains from chemistry features | backlog | Avoid repeating uninformative tests |
| CI-007 | Library adduct/precursor quality | diagnostic | EXP004 failure taxonomy; later training cleanup |
| CI-008 | Four-channel ensemble and agreement features | mixed local outcomes | EXP004 agreement failed; EXP008 full system .341 |
| CI-009 | Candidate expansion can dilute ranking | measured bounded test | EXP013 exhaustive retrieval .393 ties control |
| CI-010 | Unknown novelty-class shares | diagnostic | No guessed validation weights |
| CI-011 | Open weights and upstream data licenses | clarified for MSG; see CI-020 | Check exact checkpoint provenance |
| CI-012 | Private external compute | backlog | Future infrastructure choice |
| CI-013 | Hidden inputs and submission failures | already addressed | Preserve dynamic deployment gate |
| CI-014 | MIST/ICEBERG and DreaMS leads | partially tested | EXP011 MIST .297; ICEBERG in unablated EXP012 bundle |
| CI-015 | Harmonized MassBank resource | unverified lead | Future reference-library inventory |
| CI-016 | Submission and fragmentation lessons | locally supported | Structure-dependent ranking; conflicting proxies |
| CI-017 | Possible fragment calibration offset | unverified lead | Future tight-tolerance scoring |
| CI-018 | Enveda-180 eligibility and mobility | host clarified | Enveda-180 allowed; CCS unavailable |
| CI-019 | Public notebook reproducibility | measured .341 / .393 | EXP008 / EXP012 complete-system reproductions |
| CI-020 | Host permits open MSG-trained models | actionable; exact checkpoint question pending | EXP009 checkpoint selection |
| CI-021 | GLACIER MSG model and adaptation | measured G .357 / T .353 | G preserved fallback; EXP012 .393 current champion |
| CI-022 | FIORA-OS instrument limitations | deferred | Later complementary evidence |
| CI-023 | PubChemLite bounded catalog | deferred | Candidate-absent recovery |
| CI-024 | Ranker-first error visualization | diagnostic | Candidate-present failure analysis |
| CI-025 | Visible-test metadata shift | diagnostic only | Do not infer hidden composition |
| CI-026 | Visible molecule_id leak contaminates public LB | critical, unconfirmed by host | Never use; discount .41–.42 cluster |
| CI-027 | Public LB ≈ 130 molecules; SE of a diff ≈ .016 | participant estimate | Select locally; LB only for big changes |
| CI-028 | LB probes, class shares, filler-poisoning warning | diagnostic | EXP014 placeholder design |
| CI-029 | Class-2 bottleneck is same-formula isomers | strong, two pipelines | Chapter-2 model target |
| CI-030 | Harness practices reported to track LB | actionable | P0 harness design |
| CI-031 | Host eligibility rulings to Oct 5 | host clarified; some pending | Asset choices; champion asset risk |
| CI-032 | Test/data facts (mass range, calibration offset, quota) | mixed | Harness, Mirror, quota check |
| CI-033 | Generation hasn't paid publicly | negative reports | Gate class 3 hard |
| CI-034 | Forum idea leads (forward model, subformulas) | untested | P1/P2/P3 inputs |
| CI-035 | Public notebooks: ICEBERG after fusion costs ~.02 | measured by others; fits our receipts | Immediate ICEBERG-off + join base |
| CI-036 | Literature: sim-augmented training, forward models, priors | literature | Chapter-2 strategy |

## CI-001 — official scoring implementation is available

- Source: [host reply, September 23](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/742274#3527095);
  [linked official metric notebook](https://www.kaggle.com/code/metric/casmi-mean-reciprocal-rank).
- Evidence: host clarification. Empty list entries are removed before ranks are
  assigned; the host links evaluation code. Class 3 is absent from both PubChem
  and COCONUT, resolving an ambiguity in the data-page wording.
- Limitation: the notebook implementation/version has not yet been downloaded
  and executed in this review. This is not a local scorer-parity result.
- Check/use: pin and run the official scorer against our normalizer and list
  parser, including duplicate/invalid SMILES and tautomer cases. EXP004 stage S0.
- Update: the September 16–17 entries in `SOURCE_LOG.md` saying executable scorer
  parity was blocked describe that earlier inspection; they are now superseded
  as a statement of source availability, not as a historical record.

## CI-002 — shipped identity keys are not necessarily scorer identities

- Source: [participant comment, September 24](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/742042#3527520).
- Claim: among 66,490 source-distinct NP-library structures, 2,904 keys changed
  after tautomer canonicalization and the set collapsed to 63,449 identities.
- Evidence/limit: participant measurement; its cohort and counts are not locally
  reproduced. This affects exclusion, candidate deduplication, and scoring.
- Local context: we already use canonicalized InChIKey14. The earlier local audit
  recorded 71,341/2,539,608 row-key differences (`docs/SOURCE_LOG.md`); that is a
  different denominator, not verification of the participant's numbers.
- Check/use: scorer parity plus deliberate tautomer-overlap leakage fixtures.

## CI-003 — stronger offline fingerprint prediction did not transfer

- Source: [plateau thread, September 19](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/742055),
  [fine-tuning update, September 22](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/742055#3526728).
- Claim: timsTOF fine-tuning improved held-out hard-negative top-1 for both
  encoders, but public MRR fell from 0.337 to 0.328.
- Evidence/limit: participant measurement, not a controlled replication here.
  Instrument matching also changes chemistry exposure because enveda-180
  dominates timsTOF training rows. It does not identify the cause of EXP003.
- Check/use: separate source/instrument, candidate survival, and view-count
  effects before encoder fine-tuning. Keep fingerprint accuracy secondary to MRR.

## CI-004 — spectrum-count matching changes aggregation effect sizes

- Source: [participant reply, September 19](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/742055#3525963).
- Claim: an aggregation gain decreased from +0.019 to +0.0065 after view-count
  matching; one resampling draw was unstable. The author recommends at least
  five draws and reporting realized counts after clipping to available spectra.
- Evidence/limit: participant measurement. Their target came from the dummy
  fixture; its exact histogram is not a verified hidden-test distribution.
- Check/use: EXP004 uses fixed 1/3/all-available count stress tests and five
  paired draws. Recompute every spectrum-dependent feature, not just logits.
  Separate candidate/mass effects from fixed-candidate ranking effects.

## CI-005 — same-formula blockers can dominate in-domain ranking errors

- Source: [September 19 reply](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/742055#3525963),
  [independent participant analysis, September 21](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/742055#3526586).
- Claim: one 250-NP cohort had only four candidate-recall failures; another
  oracle removed same-formula blockers and moved MRR from 0.7315 to 0.9869.
  Many blockers had a different scaffold, despite sharing molecular formula.
- Evidence/limit: participant measurements and explicitly oracle analyses;
  highly covered common-NP cohorts do not represent hidden novelty proportions.
  Our EXP003 candidate survival was 231/512, so their bottleneck cannot simply
  be assumed for our broader cohort.
- Check/use: local failure taxonomy first; test same-formula negative mining
  against a matched ordinary-hard-negative refit. Answer formulas are permitted
  only in training/post-hoc diagnostics, never query-time candidate filtering.

## CI-006 — standalone chemical separation often adds little to the ranker

- Source: [September 21 negative results](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/742055#3526586),
  [September 22 fragmentation check](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/742055#3526728).
- Claim: connectivity, formula gates, collision-energy depth, neutral-loss,
  ring-cut, and lightweight fragmentation signals often had negligible or
  negative marginal MRR despite apparently useful selected-pair discrimination.
  A halogen-isotope negative control also failed to mimic the background peaks.
- Evidence/limit: participant results, some small selected cohorts. They do not
  rule out all fragmentation models or establish an immutable retrieval ceiling.
- Future use: require an incremental comparison against the deployed ranker,
  coverage denominators, and a plausible negative control. Do not prioritize
  another broad hand-crafted chemistry-feature sweep without a new hypothesis.

## CI-007 — external-library adduct quality may be a training issue

- Source: [September 19 analysis and September 24 question](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/742087).
- Claim: many external-library mass inconsistencies could be reconciled with
  another adduct, frequently formate; all 250 enveda-np-examples molecules
  survived under their labeled adducts. A later commenter asks how much reflects
  low-resolution measurements instead of mislabeling.
- Evidence/limit: participant measurement; competing explanation unresolved.
  Zero failures on those 250 does not guarantee clean hidden labels.
- Check/use: stratify mass-filter misses by source, adduct, and instrument.
  Defer relabeling/down-weighting training rows and alternative-adduct expansion
  to a separate experiment; a ppm discrepancy alone is not proof of bad labels.

## CI-008 — ensemble and evidence agreement are candidates, not reproduced gains

- Source: [author method, September 17](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/741745).
- Claim: four evidence channels, fingerprint models, a 31-feature ranker ensemble,
  and altered retrieval settings; title reports 0.339 at the time of posting.
- Local source inspection already recorded in `docs/EXP002_WRAPUP_HANDOFF.md`:
  six agreement features, encoder ensemble, four seeds/two regime weights,
  8.5 ppm, 100 analogues, power four, candidate cap 80. Some prose claims were
  not implemented in the inspected notebook; it was not reproduced here.
- Check/use: EXP004 tests only three precisely specified pairwise agreement
  features, with a matched refit and unchanged candidate/retrieval semantics.
  This is our ablation, not a reproduction of that author's complete system.

## CI-009 — broader catalogs and generated candidates can displace correct hits

- Source: [author's negative results, September 17](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/741745),
  [derivative-candidate trial, September 19](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/742055).
- Claim: indiscriminate PubChem expansion harmed ranking; derivative generation
  did not improve one participant's public result. More candidates are not
  automatically a better top-25 list.
- Evidence/limit: participant experiments without a reproduced controlled
  comparison here; no conclusion about all generators or all catalog extensions.
- Future use: score added-answer coverage separately from displacement of
  previously correct hits, recomputing all candidate-relative features.

## CI-010 — neither novelty proportions nor a universal score noise floor are known

- Source: [CV/LB discussion, September 16](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/741597),
  [plateau discussion, September 19–22](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/742055).
- Claim: proposed class shares are inferred from leaderboard behavior; one
  comment's simple Class-2 calculation does not produce its claimed proportion.
  Other authors attribute roughly 0.006 variability to refitting/random seeds.
- Evidence/limit: speculative mixture estimates and participant variability.
  These do not estimate grader noise for our frozen deterministic models.
- Use: report R1/R2 separately, never choose weights from guessed hidden shares,
  and do not dismiss EXP003's -0.007 as noise. Mixing the two positive local
  H2-minus-A point estimates alone cannot yield a negative expected difference.

## CI-011 — public model weights do not settle upstream license compatibility

- Source: [host clarification, September 20](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/742193#3526290),
  [related September 23 participant reply](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/742275#3527137).
- Evidence: host says open weights are not blanket-approved; distribution must
  comply with training-data licenses. The later reply repeats this guidance.
- Future use: when choosing new MIST/ICEBERG/other weights, inspect provenance and
  applicable terms rather than treating an MIT/Apache label as a complete audit.
  No checkpoint has been approved or rejected by this register.
- September 26 update: see CI-020 for the host's specific MassSpecGym clarification;
  the general requirement to check exact checkpoint provenance remains.

## CI-012 — private third-party compute has host clarification

- Source: [host discussion, September 18–19](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/741876).
- Evidence: host permits private cloud processing/training of competition data;
  the discussion includes a private Hugging Face storage/compute example.
- Future use: infrastructure option if local scheduling becomes limiting.
  This is competition guidance, not authorization to create accounts, spend
  money, or upload the user's files. Recheck current terms when applicable.

## CI-013 — successful visible execution does not validate hidden execution

- Source: [September 22 failure report and September 23 staff reply](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/742463).
- Claim: a participant's full pipeline failed hidden reruns despite interactive
  success; staff linked general debugging guidance, not a diagnosed grader bug.
- Local verification: EXP003 independently exposed fixture-only logits caches;
  the dynamic repair scored. Preserve `docs/EXP003_DEPLOYMENT_LESSONS.md` gates.
- Future use: synthetic new IDs/row counts, dynamic features, pinned assets,
  exact local parity, completed notebook, and a recorded nonblank score.

## CI-014 — alternative learned representations remain an open lead

- Source: [DreaMS/ICEBERG tests, September 21](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/742055#3526586),
  [MIST suggestion, September 22](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/742055#3526994).
- Claim: one author found DreaMS weak on their actual blocked pairs and small
  ICEBERG marginal gain; another reports limited MIST traction without a measured
  ablation. A pairwise result is not an upper bound on every learned adaptation.
- Status: backlog, not ruled out. Require checkpoint/source provenance, input
  compatibility (including whether a formula is required), and a paired local
  reranking evaluation before investing in a new representation pipeline.

## CI-015 — harmonized MassBank spectra resource

- Source: [discussion listing](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion?sort=undefined)
  surfaced a Samar Talwar post titled “139K harmonized MassBank spectra + fingerprints”.
- Evidence: listing-only lead; exact posting date, thread body, asset revision,
  licenses, and extra identity coverage were not verified in this review.
- Future use: locate the underlying release, deduplicate against our full
  training/reference assets, and measure genuinely added spectra/identities.
  Do not count 139K advertised rows as 139K new reference observations.

## Update log

- 2026-09-24: created a cross-experiment register from the targeted community
  review. CI-001/003/004/005/008 inform EXP004; other leads remain available for
  later work. No community model or scientific claim was reproduced in this
  documentation task.
- 2026-09-24: EXP004 local update to CI-004/005/008. On 256 fresh broad-cohort
  identities, five three-view draws gave B00 R2 MRR@25 0.31445 versus B10
  0.31266, B01 0.31400, and B11 0.31208; no factorial challenger met the
  preregistered gain-over-B00 gate. Fresh all-view A had 142/256 actual
  mass-window answer absences. This is a pinned local broad-cohort result, not
  verification of the community NP claims or evidence about public scores; see
  `experiments/exp004/manifests/core_results.json`.
- 2026-09-24 correction: the preceding “142/256 actual mass-window” wording was
  false because it omitted frozen candidate-source eligibility. The corrected
  local taxonomy is 142 candidate-source exclusions, 6 true mass-window misses,
  and 14 true encoder/view failures. Separately, all 250 `enveda-np-examples`
  canonical identities were prior-exposed but outside project fitting and were
  scored only as a sealed frozen-model diagnostic. Neither result changes the
  failed local selection or validates community/public-score claims; see
  `experiments/exp004/tables/wrapup/`.
- 2026-09-24 EXP005 design review of CI-003/004/008: completed NP diagnostics
  reveal a large regime-specific reversal. All-view NP R1 MRR is A .84263,
  H2 .56108 and B00 .63516; H2-minus-A descriptive paired 95% interval is
  [−.32639, −.23798]. NP R2 H2-minus-A changes from +.00961 with three views
  to −.00543 with all views; both intervals include zero. These are 250
  previously exposed, non-project-fit identities, not new independent NP
  confirmation or evidence of hidden-class proportions. Broad-source validation
  alone missed a substantial reference-rich NP failure. EXP005 tests two fixed
  label-free routes between A/H2 using direct evidence, with all-view primary
  and NP vetoes; no router has yet been evaluated. See
  [review and paired evidence](../experiments/exp005/reports/EXP004_REVIEW.md).
- 2026-09-24 EXP005 local routing result for CI-008: on verified exposed caches,
  a fixed G_any route (A if any admitted candidate has positive raw direct
  evidence) retained NP safety but produced exactly zero broad all-view R2 lift
  over A; G_top (A only when A's top candidate had positive direct evidence)
  gained +.01143 on broad all-view R2 but failed all four NP loss vetoes
  (all-view R1/R2 −.01315/−.04672; three-view −.01509/−.03474). These are
  exploratory exposed cohorts, not a hidden-score result or evidence that
  direct support identifies a regime. The preregistered S1 gate therefore
  stopped EXP005 before fresh development, confirmation, or submission; see
  [EXP005 report](../experiments/exp005/reports/REPORT.md).
- 2026-09-24 source-policy clarification for CI-003/009: our pinned pool always
  admits COCONUT structures subject to mass filtering; extra training-derived
  structures require a source other than the local query source. Hidden
  deployment uses a sentinel query source. Therefore the 142 local source
  exclusions are not evidence that deployment can gain 142 answers by removing
  a filter. Doing so locally can expose held-out-source-only training structures.
  Keep spectral exclusion and structure-catalog availability distinct in future
  studies. EXP005 preserves the scored policy and audits provenance separately.
- 2026-09-25 synthesis of completed EXP005 (local evidence for CI-003/008):
  all-view answer admission was 93/256 broad versus 249/250 NP. An explicitly
  answer-aware A/H2 oracle reached NP R2 .75974 versus A .66728; on broad R2
  it exceeded H2 by only .00358. Thus complementarity depends on the cohort,
  and the failed direct-support routes do not exhaust NP ranking headroom.
  This is an exposed-cohort diagnostic ceiling, not a deployable gain or
  evidence validating a community method. See
  [project summary](../reports/PROJECT_SUMMARY_THROUGH_EXP005.md) and
  [saved metrics](../experiments/exp005/tables/retrospective_metrics.csv).
- 2026-09-25 baseline-audit lead for CI-008: historical EXP001 v2 discovers
  `fp_model_*.pt` and averages the loaded networks, whereas the shared EXP003
  config pins s2. Actual historical checkpoint count/membership is still
  unverified; this is source inspection, not evidence an ensemble ran or caused
  the .296 versus .278 public-score difference. EXP006 first recovers immutable
  runtime assets and then tests only verified differences. Do not interpret
  this lead as reproduction of the community ensemble claim. See
  [EXP006 protocol](../experiments/exp006/EXECUTION_HANDOFF.md).
- 2026-09-25 EXP006 closure for CI-004/008: the original v2 checkpoint dataset
  has one version containing only `fp_model_s2.pt`, so no checkpoint ensemble
  ran. Under fixed shared-A ranker bytes and leakage controls, legacy all-view
  state handling was strongly positive on exposed NP R2 (+.04909) but negative
  on broad R2 (−.01687); the combined L adapter was +.06463 NP R2 and −.01683
  broad R2. Five three-view draws preserved the domain reversal. This does not
  explain the historical public +.018 because L's fitted ranker/output parity is
  unrecovered. The matched replay gate failed and no submission ran; see
  [EXP006 report](../experiments/exp006/reports/REPORT.md).
- 2026-09-26 review of CI-004/008: both shared and legacy encoders already use
  the same half-per-view/half-merged logit formula. EXP006's encoder restoration
  also changes admitted views and merged collision-energy/polarity metadata;
  its +.02735 NP R2 effect is not an isolated averaging-method gain. The view
  restoration changes mass and candidates as well as evidence. EXP007 will test
  encoder and spectral view coverage separately with fixed candidates and
  per-group metadata, plus a non-selectable constant-25-eV diagnostic.
  Separately, EXP006's auxiliary three-view Hit/survival columns use only the
  first draw; corrected summaries preserve its correctly averaged MRR. One NP
  identity also had 17 raw views despite the planned cap16. See the
  [review and corrected auxiliary metrics](../experiments/exp007/reports/EXP006_REVIEW.md).

## CI-016 — submission lessons: connectivity, parsimony and conflicting proxies

- Source: [Lessons from ~30 submissions](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/743254), Udam Liyanage, posted September 25, accessed September 26 via Kaggle API.
- Evidence: participant measurements, not independently reproduced. Reports that most candidate-present mistakes are same-formula isomers; suggests a focused isomer panel and structure-dependent fragmentation. Broad-library and timsTOF NP proxies predicted different improvements. Tautomer-aware deduplication recovered wasted slots in their pool.
- Caveats: their percentages, seed variation and claimed per-molecule score increment are not universal constants or confirmed hidden-set composition. Their generated-candidate gains did not transfer publicly; deleting known answers overstated recovery of genuinely absent structures.
- Status: actionable/backlog. EXP008 obtains actual scores now. A later targeted improvement should test connectivity-sensitive evidence on candidate-present NP isomers; retain both proxies without requiring every domain to improve. Do not infer efficacy from the visible placeholder.

- September 29 update: a [participant ablation and author reply](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/743254#3530027)
  report that, on a 241-molecule same-formula panel, down-weighting two-bond
  cleavages, linear rather than square-root intensity, a tighter 0.005-Da
  tolerance and a wider hydrogen-shift range combined for +.065 panel MRR.
  Three-bond cleavages, hand-written bond propensities and path-multiplicity
  penalties were neutral or harmful. The thread author says parsimony mattered
  more than hand-written cleavage chemistry and that only large fragmentation
  gains replicated on multiple held-out panels were visible publicly.
- Evidence/limit: participant measurements on a selected isomer panel. The
  reporter's corresponding public submission moved from .341 to .336, so the
  +.065 panel gain did not transfer for that pipeline. The thread author's
  transfer claim has no disclosed submission IDs or exact effect size. Treat
  the individual heuristic settings as leads, not established improvements.
- Local update: EXP009's competition-adapted GLACIER arm changed 388/400
  visible-fixture top-25 rows and scored **.353**, +.012 over the frozen .341
  EXP008 baseline (T submission 56672232). This independently supports the broad
  connectivity-sensitive learned-fragmentation direction, not the participant's
  specific hand-crafted ablation or any claimed universal offline threshold.

## CI-017 — possible sub-millidalton positive-mode calibration offset

- Source: [Possible one-electron offset](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/743395), September 25, accessed September 26.
- Evidence: participant hypothesis and measurement, pointing to Enveda-180 calibration source. Reports roughly +0.5 mDa in positive-mode fragments and asks whether hidden spectra share that calibration. No host reply was present at access.
- Limitation/status: unverified lead; immaterial to our 0.01-Da matcher, potentially useful for tight fragment-formula scoring. Do not adjust EXP008 masses. Future check: independently quantify polarity offsets on public calibrants before changing tight-tolerance chemistry features.

## CI-018 — Enveda-180 is allowed and hidden inputs have no CCS

- Sources: [Enveda-180 reply](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/743569#3529232)
  and [CCS reply](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/743368#3529239),
  posted September 27 and accessed September 29.
- Evidence: the host says the public Enveda-180 Zenodo release may be used and
  separately says ion mobility/CCS was deliberately excluded; the test set has
  no CCS values.
- Use: do not invest in a query-time CCS tie-breaker. Before importing the
  Zenodo release, measure its exact overlap with the enveda-180 source already
  present in `train.parquet`; permission does not imply added spectra or
  identities. The reply permits use but does not establish that a second copy
  improves retrieval or model fitting.

## CI-019 — public notebook ranking does not establish reproducibility

- September 26 source review: [Ahmed's v3](https://www.kaggle.com/code/ahmedberatozer/casmi26-v3-inference) ranked first in the score-descending notebook API listing, but four dataset references were inaccessible/blank in downloaded metadata. Numeric notebook score was not returned. [Denpugovkin's notebook](https://www.kaggle.com/code/denpugovkin/casmi-2026-protected-bio-db-tail), fourth in that listing, had accessible dynamic source and public dependencies.
- Verified source fact: the latter's current executable code is a two-ranker blend with weak-direct-evidence routing, despite a title suggesting a biological-database tail. EXP008 reproduces that exact executable source, with a worker cap and provenance receipt only. Do not describe its title or another author's claimed score as our result.
- Historical status resolved: EXP008 completed the reproduction at .341. Private
  source hashes and the exact derivative are in EXP008 manifests. The .425
  leaderboard leader observed during source review was not this notebook's
  verified score.

- 2026-09-26 EXP008 measured update for CI-008/019: the privately reproduced
  Denpugovkin dynamic two-ranker source scored **.341** (submission 56576504),
  versus a fresh shared-A **.278** and our previous project best **.296**.
  Runtime verified one single-view plus one merged-view fingerprint encoder,
  four 51-feature rankers and eight 31-feature rankers. This is a combined
  pipeline result, not an isolated encoder/ensemble/route effect. The earlier
  EXP001 dataset still contained only s2; the EXP006 finding remains intact.
  The accessible modern pipeline is now a demonstrated stronger baseline.
  Source, exact version, integrity checks and scores are recorded in EXP008.

- 2026-09-26 EXP008 closure for CI-003/004/008: submitting the frozen EXP006
  legacy adapter produced **.293**, versus matched shared-A **.278**. Its exposed
  NP gain transferred directionally despite a broad-source local regression,
  but it stayed below the old .296 best and the new public reproduction .341.
  Keep broad/NP disagreements as diagnostics rather than treating a universal
  improvement requirement as established science. No isolated causal effect or
  private-score guarantee follows. All three frozen entries scored; see
  [EXP008 report](../experiments/exp008/reports/SHORT_REPORT.md).

## CI-020 — organizer permits MassSpecGym-trained open models

- Accessed September 26 via authenticated discussion API. In the
  [MassSpecGym thread](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/742991#3527946),
  the host explicitly permits MassSpecGym and permissively released models trained
  on it. Restricted NIST/METLIN/commercial instrument data are counterexamples.
- Evidence type: organizer clarification, superseding CI-011's unresolved MSG
  question specifically. It does not license every downloadable checkpoint.
  Exact training lineage and redistribution terms still identify the usable asset.
- Related host reply: [competition training models may be open-sourced](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/743236#3528347).
  This makes competition adaptation a practical path to a reproducible component.
- Status: used for EXP009 acquisition; exact source, checkpoint and license
  provenance were pinned. This general permission does not resolve every
  checkpoint-specific question.
- September 29 update: a new [checkpoint-specific GLACIER eligibility question](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/744338)
  identifies the official repository's MassSpecGym weights as distinct from its
  NIST checkpoints. It had no organizer reply when accessed. CI-020 remains the
  applicable general host guidance, but retain the exact-checkpoint question as
  pending rather than presenting the unanswered thread as new permission.

## CI-021 — adapted GLACIER produced a measured public gain

- [Official ms-pred repository](https://github.com/coleygroup/ms-pred), accessed
  September 26 at `708148c2a8eb0c32120644436fefd2fe90cd2214`, provides MIT code
  and explicitly links open MassSpecGym GLACIER weights alongside ICEBERG weights.
  [GLACIER paper](https://arxiv.org/abs/2606.29161) describes a single-stage learned
  fragment-level spectrum predictor. Performance/speed claims are the authors',
  not our CASMI measurements.
- Verified from source: single-device inference, cached molecular featurization,
  MSG training/contrastive configurations. Dangerous integration defaults include
  NIST checkpoint paths, high worker counts and unknown-instrument→Orbitrap fallback.
  The CE parser does not itself convert energy units.
- September 29 final result: EXP009 pinned the official MSG checkpoint and
  source, then trained a competition-adapted T checkpoint on 3,823 spectra from
  1,949 identities after excluding exposed diagnostic/confirmation identities.
  Pretrained G scored **.357** (submission 56675553), +.016 over the frozen .341
  baseline. Competition-adapted T scored **.353** (submission 56672232), +.012
  over baseline but −.004 versus G. Both clear the preregistered +.010
  baseline-gain target; G is the measured champion and this adaptation recipe
  did not add to direct pretrained transfer.
- Attribution limit: G adds learned graph fragmentation plus adduct, instrument
  and energy conditioning together. T−G isolates the adapted checkpoint under
  the same integration, but the small public difference does not prove
  adaptation is universally harmful or guarantee private-set ordering.
- Deployment lesson: six workers each holding an effectively unbounded graph
  cache caused two code-grader RAM failures. A single worker with a bounded
  512-structure cache completed and scored. A diagnostic bug also compared two
  baseline controls and falsely reported zero changed rows; the corrected T
  comparison is 387 changed rows/six changed top candidates for G and 388/six
  for T.
- Counterevidence: [NP diagnostics discussion](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/742055)
  contains a participant's small ICEBERG feature gain and offline/public reversal
  for a fingerprint fine-tune. Their result motivates full-list marginal MRR
  and early submissions rather than isolated-pair accuracy. GLACIER and task-
  adapted GLACIER are different hypotheses, not proven fixes.

## CI-022 — FIORA-OS is open, but exact instrument support matters

- [Official FIORA repository](https://github.com/BAMeScience/fiora), September 26
  revision `e19ef82c9a6cb9dbac92bce23e914008f1aeb44e`. Packaged OS v1.0.0 parameters
  identify MSnLib v7 as training data, HCD as the sole training instrument category,
  and [M+H]+/[M-H]-/[M]+/[M]- as supported precursor types.
- Evidence: source/model metadata inspection, no inference. Generic encoder
  support for Q-TOF is not proof these checkpoint weights learned that domain.
  Earlier FIORA versions/paper models may have different data provenance.
- Status: deferred complementary model; investigate genuine transfer or supported
  HCD strata later. Do not label timsTOF spectra HCD to force this checkpoint to run.

## CI-023 — bounded PubChemLite expansion remains available

- [August 28, 2026 release](https://zenodo.org/records/22143400), inspected
  September 26, provides a public exposomics-oriented structure table. It is a
  much smaller acquisition than full PubChem. Public Kaggle fingerprint mirrors
  also exist, but their completeness and selection policy need inspection.
- Evidence: source availability, not improved coverage or competition score.
  A visible-test-filtered mirror cannot serve arbitrary hidden mass queries.
- Status: backlog for candidate-absent failures. NP249/250 admission makes this
  lower priority for EXP009; that diagnostic does not settle hidden coverage.
  Keep the lead even though this experiment changes ranking only.

## CI-024 — ranker-first visualization is a useful diagnostic, not a general bottleneck result

- Source: [All you need is a good ranker](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/743974),
  posted September 28 and accessed September 29.
- Claim/evidence: a participant reports CV MRR@25 of .846 in their regime A and
  .584 in regime B, says few answers are absent from their top 25, and shares an
  early interactive ranker for inspecting close structural mistakes. This is a
  participant report; the screenshots do not provide a machine-readable cohort,
  denominator, candidate policy or public ablation.
- Use/limit: molecule-level inspection can reveal whether errors are absent
  candidates, same-formula isomers or lower-rank ordering failures. Do not
  generalize “the bottleneck is the ranker” to our broader cohorts: EXP002 had
  only 232/512 confirmation answers survive, while the exposed NP cohort had
  249/250 admission. Coverage versus ranking remains cohort-dependent.

## CI-025 — visible-test timsTOF metadata must not be treated as hidden-test composition

- Source: [visible-test metadata checklist](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/744011),
  posted September 28 and accessed September 29.
- Participant measurement: `train.parquet` is reported as 46% timsTOF while the
  400-molecule visible fixture is 100% timsTOF; the post also reports large
  adduct, precursor-range and collision-energy-format differences. Suggestions
  include instrument weighting, removing dimer adducts, parsing energy values
  and constructing timsTOF-like CV splits.
- Critical limitation: the visible `test.parquet` is a placeholder sampled from
  training data, while submissions run on a hidden file. The post's statement
  that hidden data are likely drawn the same way is unsupported and conflicts
  with the host clarification already recorded in CI-013/016. It is not evidence
  that hidden test is 100% timsTOF or contains no dimers.
- Use: normalize instrument and collision-energy spelling and audit malformed
  precursor values because those are training-data quality issues. Test
  instrument-weighting and adduct filtering as controlled sensitivity analyses;
  never delete candidates or reference rows solely to mimic the visible fixture.

## September 29 review log

- Scanned the current competition discussion index and fully read all newly
  surfaced or updated technical threads since the September 26 review:
  743254, 743368, 743569, 743974, 744011 and 744338. Nontechnical replies and
  generic dashboard/UI praise were not promoted into research claims.
- The strongest new external evidence is the host's CCS exclusion and
  Enveda-180 permission. The strongest new scientific lead is fragmentation
  parsimony, but its reported offline gain failed publicly in the reporting
  participant's pipeline. EXP009's independently scored G .357 and T .353 are
  stronger evidence for learned fragmentation in our own pipeline; pretrained
  G is retained because the bounded adaptation did not improve it.

## October 1 local update — EXP010 does not cleanly reject learned integration

- EXP010 C scored .285 (submission 56746372), below G .357. Keep G. This is
  local project evidence, not a community claim or a private-score prediction.
- The [result review](../experiments/exp010/reports/RESULT_REVIEW_20261001.md)
  reproduces wrong supported-position assignment in the submitted C code and
  duplicated held-out R1/R2 feature sets caused by a mixed-cohort masking decision.
  The local +.0444 twice is not evidence of two-regime robustness.
- The 156 unsupported entries represent 78 identities, 21 already G top-1.
  Ranking-loss accounting hides supported rank-2–25 cases and the supposed oracle
  is lower than G. These counts do not justify prioritizing another model for
  unsupported structures. A bounded correction should precede a new model choice.
- This qualifies CI-021's integration follow-up, not EXP009's measured .357 gain.
  No production code, fit, GPU job or submission was changed during this review.

## October 2 local closeout and source review — EXP011

- Corrected EXP010 scored **.294**, submission 56770298, against G **.357**.
  Corrected fresh local R1/R2 gains +.0545/+.0787 did not transfer. This
  supersedes the October 1 recommendation for further correction: close the
  scorer recipe. Preserve both .285 and .294 and their different fitted models.
- [MSG MIST release](https://zenodo.org/records/11580401) provides an explicit
  CC-BY-4.0 checkpoint; its publisher checksum matched downloaded bytes. CPU
  metadata inspection found MSG training paths and no initial/forward-model
  checkpoint paths. Source is MIT, revision
  `16b44380097c658f36a4e6043a63988f47abf9ce`. This is provenance/source evidence,
  not inference or CASMI accuracy. [Full inspection](../experiments/exp011/SOURCES.md).
- MIST requires formula-conditioned spectral features. EXP011 derives hypotheses
  from candidate structures and only exchanges same-formula positions, with
  frozen weights and an early scored challenger. Negative-only queries and
  wrong formula allocations remain limitations. CI-014's weak participant
  reports remain relevant; complementarity in our pipeline is untested.
- DreaMS/ms-mole inspected sources would require a further bridge or trained
  head for direct structure ranking; no such checkpoint was verified here.
  Deferred, not categorically rejected. No experiment launched during design.

## October 2 execution closeout — frozen MIST did not transfer

- EXP011 M scored **.297** (submission 56778180), below retained G **.357**.
  This is project evidence, not a general claim that MIST lacks useful spectral
  representations.
- On 256 exposed identities across R1/R2, M also fell from G 0.7176 to 0.5599
  full-denominator MRR@25, despite a within-formula oracle of 0.9268. The gap
  demonstrates available isomer-ordering headroom but rejects this fixed
  candidate-formula, H+-only, .40/.60 reciprocal-rank integration.
- Preserve candidate supply and alternative representation/integration work as
  separate leads. Do not infer hidden pretraining coverage or private-set
  behavior from the rounded public score.

## October 3 review — EXP011 closed; stronger complete public pipelines

- EXP011 M .297 (56778180) loses to G .357. Both local regimes regress. Of 315
  correct G first-place query-regime records, 114 are displaced. Top-32-only
  replay remains negative. No rationale for another MIST blend search.
- Formula-position oracle .9268 includes 52 no-H-view records with impossible
  improvements for this arm. H-view-constrained upper bound .8497 remains
  optimistic. [Verified analysis](../experiments/exp011/reports/RESULT_REVIEW_20261003.md).
- [Wang v29](https://www.kaggle.com/code/wangpenghua/casmi26-v29-fusion-pop-glmh)
  reports .415 for a two-engine, PubChem/popularity and fragmentation pipeline.
  Its current public source substitutes public popularity arrays for the private
  arrays used in the scored version; the author's equivalence claim is local.
- [Public v4b](https://www.kaggle.com/code/huseyinemreaksoy/casmi26-sub-v4b-0-409-on-the-public)
  reports .409 with broader candidate supply and a multi-engine pipeline.
- Evidence type: sources downloaded and inspected October 3, metadata input
  lists available. Author scores unverified by us; listed dependencies are not
  yet fully acquired or eligibility-checked. Current public leader .471 verified
  through the authenticated leaderboard API. Source snapshots are hash-pinned
  in EXP011's review manifest.
- Recommendation: reproduce one coherent stronger baseline before incremental
  modeling. This follows EXP008's successful direction. No execution launched.

## October 3 EXP012 design source checks

- The two public reproduction sources share 14 datasets; all metadata and full
  file lists were accessible through the Kaggle API. Listed files total
  15,370,477,622 bytes (14.31 GiB). This updates prior asset-access uncertainty
  without claiming binary acquisition, runtime compatibility or a reproduced score.
- Downloaded upstream notices: packaged GLACIER declares the same MSG best.ckpt
  origin as EXP009 with stripped trainer state; ICEBERG declares MSG msg_all.
  v4b's fe_D.pt is documented as DreaMS-derived. Tensor equality/model execution
  remain checks for execution. Existing CI-020 guidance is relevant to lineage.
- Source hazards: test-fingerprint-based 12-query commit smoke; mandatory engine
  failures swallowed into fallbacks; simulators can return all-null with exit
  code zero; main RDKit 2026.03.3 and forward-model RDKit 2025.03.6 are intentionally
  separate. Full-input rehearsal and stage receipts are required by EXP012.
- Public popularity arrays are row-aligned to a 105,875,489-row tier and
  710,701-row pool. Hash/identity alignment matters beyond matching lengths.
- [Sources and primary links](../experiments/exp012/SOURCES.md); snapshot/file
  manifests are in EXP012. No model run, publication or submission during design.

## October 4 EXP012 execution — complete public pipeline transfers at .393

- The pinned public Wang v29 copy scored **.393** (submission 56813229), +.036
  over our EXP009 G .357. This supports the practical value of combining broad
  candidate supply, two ranking engines, public popularity priors and learned
  fragmentation in one coherent system. It does not isolate any component's
  causal contribution.
- The score remains below the author's historical .415. That artifact used
  private popularity arrays; the current public copy uses public replacements.
  Record .393 as our public-copy reproduction, not a contradiction or exact
  reconstruction of .415.
- Silent infrastructure fallbacks can materially invalidate a nominal
  reproduction. Exit-zero/all-null forward output and CPU fallback under a
  stale Docker pin were only visible through component coverage/status receipts.
  Require positive non-null counts, supported-molecule completion and device
  identity for expensive optional-looking stages.
- Input row order was scientifically observable in the public code: reversing
  rows changed 24/32 molecule lists. Canonicalize spectra before all components
  while preserving required output order, and run a reordered replay as an
  integration test.
- Identical notebook/assets produced different local-H100 and Kaggle-T4 output
  hashes under Torch 2.11 versus 2.10. Exact source/data hashes are necessary
  but not sufficient for bitwise inference reproducibility; retain runtime and
  output hashes alongside the score.

## October 4 EXP012 independent review and EXP013 design

- EXP012 .393 receipt/notebook/output hashes verified; ten focused tests pass.
  Local H100 versus Kaggle T4 output differs in 380 raw ranked SMILES lists but
  only two first-position SMILES; 225/400 raw candidate sets match. Unlabeled
  reproducibility evidence, not accuracy loss or proof that Torch caused it.
- The exact source PubChem channel full-scores only partial ECFP4 top 5,000 union
  top 200 popularity rows. Interface mass-window census: 365/400 exceed 5,000,
  median 12,801.5, p90 23,435, max 39,377. This is an active cutoff, not truth loss.
- Both parent interface receipts have 400/400 strong-library branches, zero
  PubChem insertions. Unchanged interface predictions cannot veto a challenger
  restricted to weak-library queries. Exercise that route separately in clearly
  labelled tests; never deploy a forced weak-library metadata override.
- EXP013 proposes exact full-fingerprint enumeration in the same mass window,
  preserving parent S0 normalization and downstream settings, with a paired
  same-runtime control. No new model, biological prior or catalog.
- Live GPU quota October 4: 24,302.169 s used / 21,600 allowed, reset October 10
  00:00 UTC. No quota bypass or purchases. [Review](../experiments/exp012/reports/RESULT_REVIEW_20261004.md)
  and [design](../experiments/exp013/PLAN.md). No new scientific run during design.

### 2026-10-04 — local compute and submission quota correction

- User requirement: use our GPUs/CPUs for development, debugging, profiling and
  full rehearsals. Reserve Kaggle for required submission execution/hidden scoring.
- EXP012 report: 9.102 local GPU-hours; 6.751 Kaggle notebook GPU-hours across
  three failed versions and one successful version. Avoid routine duplicate
  visible-fixture execution on Kaggle going forward.
- [Official rerun description](https://www.kaggle.com/code-competition-debugging):
  hidden data replaces public input at scoring; our local outputs cannot replace
  dynamic hidden inference.
- [Kaggle staff Quick Save warning](https://www.kaggle.com/discussions/product-feedback/440750)
  is historical primary evidence of GPU assignment limitations, not proof of
  current functionality. Do not advertise Quick Save as a verified workaround.
- Exhausted notebook quota is not evidence that all scoring is blocked until
  October 10. Verify supported new-version eligibility; keep local work moving.
  No new remote execution or submission was attempted for this correction.

## October 4 EXP013 execution — retrieval succeeds locally, scoring remains unknown

- Exhaustive full-fingerprint enumeration is feasible without changing the
  10-ppm window or S0 calibration. In the independent 32-query weak-route
  profile it scored 673,833 of 673,839 rows, explicitly reported six native
  fingerprint failures, and introduced 40 top-25 identities across 12 queries.
- Strong-library protection was exact, while a labelled `.899`/`.900`
  counterfactual exercised the weak route and isolated forward scorers. These
  are correctness and retrieval findings, not accuracy evidence.
- Runtime ABI and dataset-mount validation must match the actual hosted Python
  image. An accepted dependency source is not proof that a hard-coded Kaggle
  mount path resolves. EXP013's two versions failed before submission, so no
  public P/E comparison exists and EXP012 P `.393` remains champion.

## October 5 EXP013 final scoring — exhaustive retrieval ties at .393

- After explicit reopening and exact local repair validation, E scored `.393`
  on submission 56839183 and P-control scored `.393` on submission 56856390.
  The exhaustive same-window fingerprint search therefore has zero measured
  public uplift under the frozen parent, despite changing weak-route retrieval
  in independent tests.
- Equal rounded scores are not proof of identical hidden rankings. They are
  sufficient to reject promotion because E had to strictly beat both P-control
  and archived EXP012 P `.393`.
- Code-submission filename rules forced a packaging-only P-control twin; both
  packages pin the same scientific notebook, but the planned same-Kaggle-version
  pairing was not achievable. Preserve this caveat in future paired designs.

## October 6 consolidation for independent review

The [research handoff](RESEARCH_HANDOFF_THROUGH_EXP013.md) summarizes problem,
pinned data, all experiments and current community interpretation. Historical
entry text remains dated evidence; the index now reflects completed tests rather
than instructions to restart EXP004 or treat EXP009 as current champion.

- CI-001: EXP004's pinned official notebook ran acceptance/rejection fixtures;
  see `experiments/exp004/manifests/preflight.json` from the repository root.
  Its earlier unavailability is historical, not an outstanding blocker.
- CI-003/005/008/014: EXP010 corrected scorer .294 and EXP011 MIST .297 did not
  beat G .357. These reject the tested recipes, not all learned ranking.
- CI-019/021: EXP012's complete public pipeline .393 remains champion; the
  author's private-asset .415 was not reproduced and component gains are unknown.
- CI-009: EXP013 E/control .393/.393 is a scored tie. The 400-query fixture is
  entirely protected; independent retrieval changes are not accuracy evidence.
- CI-013: actual packaging required two versions because of `submission.csv`;
  mutable popularity assets required an immutable frozen snapshot. Keep this
  deviation visible when interpreting the paired comparison.
- Compute: EXP013 recorded 11.2591 Kaggle version GPU-hours despite zero hours
  labelled routine rehearsal, plus approximately 8.697 hours of hidden-scoring
  elapsed time. Distinguish actual usage from its category. Local-first remains
  the user requirement. Saved runs completed before the asserted October 10 wait;
  this historical observation does not guarantee future quota eligibility.

No new external claim was verified, no next experiment designed, and no run
launched by this documentation consolidation.

## October 6 full forum review

Read all 81 threads in the competition forum, with every comment, through the
authenticated Kaggle API. The topic list endpoint returns 403; IDs came from
repeated search queries until no new threads appeared. Coverage: 740671
(Sep 10) to 746155 (Oct 6). Raw text stays out of Git; thread IDs are cited
below. Earlier entries were checked against the new material and updated
where needed. Team-formation and beginner threads had nothing technical.

## CI-026 — visible molecule_ids reportedly leak hidden answers; the public LB is contaminated

- Source: [745715](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/745715),
  Oct 3, 18 votes; confirming comments from several teams through Oct 6.
- Claim: public notebook `imranarif536/casmi26-v44-pairtail-locked-top1` (V3)
  hard-codes the 400 visible `molecule_id → SMILES` pairs (recoverable because
  the visible spectra are byte-identical training rows; see
  [741756](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/741756))
  and forces them to rank 1. Reported score .417 against .402 for its previous
  version. "Two dozen teams at .416–.418" are forks. This only works if hidden
  reruns reuse visible IDs and some placeholder structures equal hidden truth.
- Evidence: participant measurement, independently reconfirmed by at least two
  other participants. **No host reply as of Oct 6.** Teams are asking for an ID
  remap before the final rerun.
- Size: +.015 is about two public molecules if the public split has ~130
  molecules (CI-027), so the overlap may be small. Unknown.
- Use: (1) Public scores around .41–.42 and possibly the .471 leader can't be
  compared with our clean .393. (2) **Never use the visible IDs or structures in
  any form.** It is an unintended leak, it is likely to be remapped, and it
  would put our final standing at risk. (3) Our EXP014 probes and all future
  submissions must stay ID-agnostic, which they are.
- Conflict to keep open: hengck23's DreaMS coverage probe
  ([744893](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/744893))
  reportedly found zero hidden-public coverage with enveda-180 as the reference.
  That is hard to square with a large ID→structure overlap. Unresolved.

## CI-027 — the public leaderboard is about 130 molecules; single-submission differences under ~.03 are noise

- Sources: [743254](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/743254)
  (Udam Liyanage, replies Sep 29), [742088](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/742088),
  [742055](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/742055).
- Claims: hidden test ≈ 400 molecules (the data page says the hidden file is
  about the size of the visible one); public split "roughly 130 molecules";
  standard error of the difference between two submissions ≈ .016. Their rule
  of thumb: offline gains below ~.03 on the LB scale were invisible publicly.
  GBDT ranker reseeding moves scores ±.006–.007.
- Evidence: participant estimates; the public fraction isn't host-confirmed.
  Our own history fits: EXP009 G .357 vs T .353, EXP013 .393 vs .393 and most
  chapter-1 ties sit inside this band.
- Use: never pick between close variants on one public score. Local
  identity-disjoint validation is the selection instrument. Public submissions
  are for big changes, attribution probes and final checks. One public
  molecule ≈ .0077, so EXP014's partition probes have that resolution.
- Final private split ≈ 270 molecules: also noisy. Prefer robust gains over
  public-LB-tuned ones.

## CI-028 — leaderboard probes and class-share estimates

- [742088](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/742088)
  (Victor Alexandre, Sep 19), on an analog-propagation pipeline scoring .324:
  library twin alone at rank 1 = .275; ranker's #2 alone = .055; ranks 3–25
  alone, promoted = .059. Implied top-25 ceiling ≈ .40 for that pipeline.
  Reordering by Tanimoto-to-twin tied (.324) while choosing different tails in
  about 90% of rows, an argument for blending signals.
- **Filler warning:** the same author reports that padding rows with "junk
  SMILES" scored the whole submission 0.000, twice; single-real-guess rows
  were safe. The official scorer (metric v13, unchanged per host in
  [742265](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/742265))
  should treat unparseable guesses as non-matches, so the cause is unknown.
  For EXP014 this means: use valid, ordinary molecules below the hidden mass
  range (157 Da) as placeholders, not exotic or invalid strings.
- [741597](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/741597):
  library-only submission scored .151 (prvsiyan). With class-1 MRR ≈ .93 on
  held-out library molecules, that implies ~16% class 1. The widely quoted
  16/45/39 class split rests on further assumptions; the commenter's own
  arithmetic gives class 2 ≈ 18%, not 45%. Treat the 45/39 split as
  unsupported.
- Host ([745758](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/745758), Oct 5):
  won't give the breakdown; "enough novel structures to make it worth working
  on them".
- Use: the two probe numbers (.151 library-only; .275 twin-at-1 in a different
  pipeline) disagree about class 1 and both are public-split only. EXP014 A
  and E measure this directly on our champion.

## CI-029 — under a class-2 condition, same-formula ranking is the bottleneck, not recall

- [742055](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/742055),
  DancingLumberjack and alex chilton, two independent pipelines, 249–250
  enveda-np-examples identities with every spectrum of the truth removed from
  every library (checked: zero self-matches):
  - Truth in the candidate set for 98%; in the top 25 for 96%. MRR headroom
    split: recall +.016, ranks 2–25 +.274, beyond 25 +.024. Ranking beats
    recall about 17:1.
  - Removing same-formula blockers raises MRR .7315 → .9869: 95% of the gap.
    About 66 of ~83 window candidates share the truth's formula. Blockers
    usually have a different scaffold (median Tanimoto to truth .48; 69%
    different Murcko scaffold).
  - Seven same-formula features gave nothing marginal over the ranker:
    MetFrag-lite (+.0025 leave-one-out), connectivity scoring, formula gate,
    collision-energy depth, base neutral loss, ICEBERG as a learned feature
    (+.0015), ring-cut infeasibility. DreaMS spectrum similarity put the truth
    closer than the blocker in only 20 of 42 blocked pairs.
  - NPAtlas and LOTUS added zero held-out truths over train ∪ COCONUT.
- [744417](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/744417)
  (Truthseeking): PubChem contains the answer for ~96% of held-out spectra,
  with ~10,000 candidates each.
- [745468](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/745468):
  formula correct in >95% of one participant's validation; isomers fail.
- Caveat: these cohorts are 99.6% COCONUT-covered by construction, so they
  can't measure database coverage of the real test. PubChem as an extra source
  moved one team's LB +.002.
- Use: the chapter-2 model has to separate same-formula, different-scaffold
  isomers. Judge it on a same-formula panel and on full lists, both
  identity-disjoint. Hand-built fragmentation features are mostly exhausted;
  learned spectrum↔structure models are the remaining lever.

## CI-030 — validation harness practice that reportedly tracks the leaderboard

- DancingLumberjack ([742055](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/742055)):
  hold out by InChIKey14 across all libraries and assert zero self-matches;
  resample CV molecules to the test's spectra-per-molecule (visible copy 3.03;
  holdouts 4.3–5.0; average ≥5 draws, one draw ≈ ±.011); build the CV→LB
  translation from CV measured the same way. A feature predicted at +.006
  moved the LB +.008.
- YahiaZakaria ([745952](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/745952),
  Oct 5, public .413 on a fork of the fusion pipeline): three masks on the
  fusion pipeline, class 1/2/3 = .933/.630/.347. Locking the engine's confident
  picks raised validation .63 → .89 but dropped the LB .413 → .409, because
  np-examples are well documented and don't behave like test class 2. Their own
  FPNet (BCE + 10 ppm hard negatives, merge augmentation, bit-prior init)
  matched the public bank (window MRR .548 vs .579) and added only ~.002 in the
  ensemble: "more of the same model is not where the next points are". Offers
  a CPU replay of the fusion stage from stage dumps to grid-search fusion knobs.
- NeckBeard ([743254](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/743254)):
  a fragmentation change tuned on its evaluation panel showed +.065; on four
  untouched panels it was +.023 ± .007 (2.8× inflation); LB .341 → .336.
  Panel gains shrink by the share of isomer-limited molecules (about a third)
  and by overlap with existing signals.
- Udam: two proxies (public-library class-2 holdout; timsTOF NP panel)
  sometimes disagree. For NP-specific changes the timsTOF panel predicted
  better. Curated-DB membership flags help on holdouts and hurt on the LB.
- Use: these are the design rules for our harness: identity-disjoint, count
  matched, multi-panel, frozen config before scoring, and calibrated against
  public scores of systems we evaluate the same way. The "lock confident
  picks" failure is a warning that np-examples overstate class 1.

## CI-031 — host eligibility rulings, Sep 25 – Oct 5

- Allowed (host replies): PubChem for retrieval ([741857](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/741857));
  COCONUT ([743234](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/743234));
  CFM-ID spectra of COCONUT structures and LGPL runtimes ([741912](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/741912));
  **CFM-ID 4 METLIN-trained weights** ([743774](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/743774));
  MassSpecGym and models trained on it, GLACIER/ICEBERG MSG weights
  ([742991](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/742991),
  [744338](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/744338));
  **DreaMS weights** ([745604](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/745604));
  ChEBI/LIPID MAPS ([745841](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/745841));
  ChemBERTa ([742011](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/742011));
  any model trained on train.parquet, including redistributed artifacts
  ([742265](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/742265),
  [743236](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/743236));
  **newer GNPS/MassBank/MoNA releases, including CC BY-SA records**
  ([745228](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/745228));
  the **Enveda-180 Zenodo release**, including 816 structures (3,193 spectra)
  absent from train and ~2,900 in-source-fragment-only structures
  ([743569](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/743569),
  [745148](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/745148));
  private cloud compute for training ([741876](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/741876)).
- Not allowed: NIST or anything trained on it. The host says the end-of-
  competition compliance check **can remove teams from the leaderboard
  entirely**, not just from prizes
  ([744470](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/744470),
  [745841](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/745841)).
  Commercial instrument-vendor libraries and METLIN data (as opposed to CFM-ID 4
  weights) are also out.
- Unanswered: public Kaggle datasets labelled "Other (non-commercial)" whose
  training code isn't published, e.g. `ahmedberatozer/casmi26-v4b-models`,
  `-fpnet-full1`, `-v2-pool`, `-v3-models`
  ([745072](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/745072),
  [745615](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/745615)).
  Also unanswered: the ICEBERG PubChem atlas, which comes from NIST'23-trained
  weights ([745134](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/745134)).
  Treat the atlas as excluded.
- **Our exposure:** the .393 champion depends on the unanswered
  ahmedberatozer assets. Host statements that train.parquet-derived artifacts
  are fine point toward allowed, but reproducibility of unpublished training
  is open. This is one more reason for chapter 2 to own its core models and
  training code.
- Scoring: solutions are stereo-stripped before canonicalization
  ([744556](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/744556));
  live scorer = published metric v13; empty entries are discarded before ranks
  are assigned.

## CI-032 — test and data facts surfaced in the forum

- Hidden test per the data page (quoted in
  [741423](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/741423)):
  neutral mass 157–1,159 Da (median 348), 10 adduct types, 1–16 spectra per
  molecule. The visible copy spans 246–439 Da with 7 adducts, so don't tune
  windows or adduct handling to it. Both `test.parquet` and
  `sample_submission.csv` are replaced in the rerun.
- Positive-mode +0.5 mDa calibration offset (CI-017): on Sep 29 the host said
  they are "tracking down which test spectra were processed with this
  version" ([743395](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/743395)).
  So some hidden spectra may carry it. Relevant to fragment-formula scoring
  at tolerances under ~2 mDa.
- Adducts: Enveda's labels are clean (0/250 np-examples miss their truth
  under the labelled adduct). 12,043 of 16,037 library adduct rescues are
  formate mislabels in GNPS/MassBank: clean or down-weight them in training
  ([742087](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/742087)).
- 22 exact-duplicate spectrum pairs carry conflicting structures (msdial vs
  riken, six isomer pairs)
  ([744446](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/744446)).
- timsTOF in train is essentially all enveda-180 (1,153,785 of 1,154,969
  rows), so "timsTOF fine-tuning" means enveda-180 chemistry. Fine-tuning
  FPNet on it raised held-out top-1 slightly and lowered the LB .337 → .328
  ([742055](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/742055)).
- Spectra: median 230 raw peaks but 93% below 1% of the base peak (18 peaks
  remain at a 1% floor); precursor peak present in only 56%; negative-mode
  `collision_energy_orig` is signed, so use `collision_energy_ev`
  ([741641](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/741641)).
- Kaggle gives participants a standard 30 GPU-hours a week
  ([742082](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/742082)).
  Our account reported 21,600 s (6 h) allowed on Oct 5. Check why with the
  user (account verification or tier); don't buy quota.

## CI-033 — generation has not paid off publicly for anyone who reported

- [741659](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/741659):
  MRR's 1/r shape means one generated false positive above a correct rank-1
  answer costs 0.5, more than several low-ranked successes gain. Generation
  needs confident gating: only add when the database route has demonstrably
  failed.
- Reported results: derivative candidates .337 → .335 (starkhushi); a much
  wider class-3 generator −.024 (v29 author); generated candidates "have not
  yet paid off", even when gated (Udam). Deleting known answers to simulate
  novelty overstated a generator's reach about 3× compared with genuinely
  absent molecules.
- Host still says there are "enough novel structures to make it worth working
  on them" (CI-028).
- Use: class 3 is the largest unclaimed pool if the class shares are anything
  like the forum's guesses, but nobody has a public gain. Defer generation
  until the retrieval model is in. Then test it only on molecules the system
  is confident are out of database, measured on genuinely absent structures
  (e.g. the 816 Enveda-180 Zenodo structures missing from train).

## CI-034 — idea leads from the forum, untested here

- **Forward model for training data** ([744343](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/744343),
  hengck23): train or use a SMILES→MS/MS predictor alongside the backward
  model. Use: generate synthetic spectra for PubChem/COCONUT structures
  without spectra (CFM-ID 4, ICEBERG/GLACIER MSG and our own model are
  allowed) to train the retrieval model on class-2-like structures. Commenters
  recall past competition winners generating very large synthetic sets. A
  cycle-contrastive precedent exists (dMSdMol).
- **Fragment-formula annotation → structure** ([745070](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/745070),
  [745468](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/745468)):
  annotate peaks with subformulas consistent with the precursor formula, then
  score or assemble structures from them (SIRIUS/MIST style). With formula
  >95% correct, subformula-labelled peaks are a strong input for an isomer
  discriminator.
- **DreaMS kNN retrieval** ([744893](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/744893)):
  embedding search against reference spectra is a fast class-1 tool and a
  zero-training coverage probe. On blocked same-formula pairs it was below
  chance (CI-029), so it isn't an isomer discriminator by itself.
- **Target domain** ([745029](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/745029)):
  Enveda's own work (MS2Mol, the EnvedaDark benchmark of 226 NP absent from
  databases, PRISM) suggests the test favours "dark" natural-product
  chemistry. Priors or candidate sets tilted toward NP (COCONUT, LOTUS,
  NPAtlas) fit that, but CI-029 found no extra coverage from LOTUS/NPAtlas and
  Udam saw curated-DB flags hurt on the LB.
- Signals measured as small: isotope M+1 carbon count (+.011 over precursor
  mass, usable for 41% of molecules); collision-energy depth; base neutral
  loss.

## CI-035 — public notebooks and leaderboard, Oct 6: a working ICEBERG is what holds our .393 down

- Source: survey of all 417 public competition notebooks plus the leaderboard,
  fetched 2026-10-06 14:22 UTC via the Kaggle API. Full survey with refs:
  `docs/NOTEBOOK_SURVEY_20261006.md`. Notebooks had no saved outputs, so
  scores are each kernel's listed best public score (which can belong to an
  older version) or author claims.
- Leaderboard: 2,630 teams. Leader .473, second .466 (in 11 submissions);
  rank 10 .437, 25 .429, 50 .425, 100 .422, 300 .415, median .328. 51 teams
  sit at exactly .425 and 98 at .417, which are public-notebook clusters (the
  .417 cluster includes the CI-026 leak forks). None of the top 9 has public
  code.
- **The .393 vs .415 gap.** lszlst's single-submission series on the
  Python 3.13 image, all measured publicly:
  - simulators dead: .378 / .393
  - ICEBERG and GLACIER both healthy: **.393** (b418)
  - ICEBERG off on the base list: .402
  - ICEBERG off after fusion too, GLACIER [M+H]+ only: **.417** (b421)
  - flexonafft, Python 3.12 image, ICEBERG off: .415
  - v29 verbatim on the 3.12 image with public popularity arrays: .411
    (uninhibitedscholar)
  So the private popularity arrays are worth ≤ ~.004. The notebook survey
  guessed our .393 meant dead simulators. **Our receipts say otherwise:**
  EXP012 and EXP013 both report healthy ICEBERG (371/371 covered molecules,
  24,402 non-null scores) and GLACIER (366/366). Our .393 therefore matches
  lszlst's "both healthy" .393: **ICEBERG re-ranking after two-engine fusion
  costs about .02.** That contradicts v29's own "−.013 if off" ablation,
  which predates fusion.
- Best public recipes (single submissions, ~±.03 public SE):
  - bobthebot369 V18, **.425**: b421 plus a promotion rule that moves the top
    PubChem proposal to rank 1 when `(S>6 & pop≥5) OR rel>250` and
    lib_max < 0.9. Its DreaMS tail is dead code.
  - huseyinemreaksoy, **.421**: "PubChem join". 50 PubChem-only proposals
    enter engine 1's LightGBM ranker when lib_max < 0.7; reported .409 → .420.
    Not yet combined with V18 by anyone.
- Ideas by measured public effect (survey's ranking):
  - simulators running correctly, net of ICEBERG harm: +.02
  - two-engine reciprocal-rank fusion: +.015–.023
  - PubChem join: +.011
  - GLACIER restricted to [M+H]+: +.004–.006
  - popularity priors: +.005–.010
  - ChEBI/LIPID MAPS on engine 2: +.015 in one A/B
- Measured null or negative:
  - class-3 generation (−.024 wide; others null)
  - DreaMS (−.004 to −.013)
  - MIST (−.008)
  - FIORA (−.010, confounded)
  - extra external library (0)
  - PubChemLite in engine 2 (−.015)
  - larger pools (−.016)
  - promotion on popularity alone (0)
  No public notebook trains a competitive spectrum encoder from scratch; the
  host's de novo tutorial scores 0.
- Validation reported to track the LB: senanuretin's "V-real" (600 held-out
  structures, scaffold- and tautomer-disjoint, half COCONUT and half
  PubChemLite-only, realistic pool where most decoys have no spectra).
  Caveat: as transcribed, its table shows LB up and V-real down for
  +PubChemLite and +ChEBI, so the "matches direction" claim needs checking at
  the source. np-examples validation got directions wrong repeatedly (panel
  +.20 vs LB +.004; promotion helped the panel but LB −.012).
- Class shares remain unofficial: ~16/45/39 (haideptry, skomuro) vs ~16/28/55
  from prvsiyan's leaderboard fit.
- Hazards: several "SOTA" notebooks (imranarif V44, nursrijan, haideptry)
  hard-code 400 placeholder answers (CI-026). Identical code can show
  different listed scores (V18 code shows .381 elsewhere).
- **Use:**
  1. Immediate, cheap: our healthy stack with ICEBERG off (base and
     post-fusion), GLACIER [M+H]+ only, V18's OR-promotion, plus the PubChem
     join. Expected ~.42–.43 on others' measurements. It becomes the base
     every new engine fuses into.
  2. EXP014 probes stay valid as attribution of the scored .393 system. Read
     results knowing ICEBERG was active.

## CI-036 — literature survey 2023–2026: simulation-augmented training, forward models and priors

- Source: `docs/LITERATURE_SURVEY_20261006.md` (~35 methods, URL-cited;
  unverified claims marked). Numbers are on public benchmarks, mostly the
  June 2026 audited MassSpecGym leaderboard, not on this competition.
- Findings:
  - **Simulation-augmented training:** MIST trained on real spectra plus
    ICEBERG-simulated spectra of 435k PubChem structures, 9.6% → 53.8% Hit@1
    on formula-known retrieval. The largest clean gain in the field.
  - **Forward models beat inverse models** at isomer ranking: GLACIER 49.9%,
    ICEBERG 36–46% vs MIST 9.6%, JESTR 11.9%, FLARE 22.7%.
  - **Priors:** spectrum-blind PubChem CID order gives 50% Hit@1 on that
    benchmark. In CASMI 2016, reference counts alone gave 69% top-1, and
    MS/MS + references 79% vs MS/MS alone 39%.
  - **Formula:** a predicted formula halves MIST's Hit@1 (51% → 27%).
    MIST-CF formula accuracy is 50% on MassSpecGym (forum reports >95% on
    timsTOF; CI-029).
  - **De novo:** best clean top-1 is 18–24% with the true formula (FRIGID,
    MS-GPT), inflated by analogs. With the truth removed from PubChem seeds,
    FOAM gets 1.5–11% top-1 and 10–31% top-10. Realistic class-3 top-1 for
    us: 2–10%.
  - **Test size:** Enveda's launch article says ~2,500 spectra for ~400
    molecules (unverified), against 3.03 spectra per molecule in the visible
    copy.
- Licence/NIST flags from the survey:
  - Allowed: ICEBERG and GLACIER MassSpecGym weights; DreaMS self-supervised
    checkpoint; FOAM (MIT); SAFE-GPT (Apache).
  - Retrain from code instead: FRIGID (CC-BY-NC weights, Apache code).
  - Not allowed: msbuddy/BUDDY, MARASON weights, CSI:FingerID, SIRIUS, and
    DreaMS heads fine-tuned on NIST20.
  - CFM-ID 4: the survey flags its METLIN/NIST training data, but the host
    explicitly allowed it (CI-031). Optional only.
  - SpecBridge was withdrawn by its authors.
- Use: supports CHAPTER2_STRATEGY P1 (timsTOF forward model), P2
  (simulation-augmented inverse model), P5 (own prior) and the lowered P3
  gate.

## CI-037 — public frontier after V1.1: what the three Oct 11 notebooks change, and what is only claimed

Source: kernels pulled and hashed 2026-10-11 (`experiments/exp018/manifests/public_sources.json`); diffs against V18 and our F3.
Evidence strength is stated per item.

- **alexchilton lineage map** (`casmi26-public-lineage-0-34-to-0-44`): markdown only, 17 cells, no code. Its table ranks
  the mechanisms: engine fusion, forward-model rescoring, popularity priors, **PubChem join** (the single largest documented
  step, +.011, 0.409 → 0.420, huseyinemreaksoy, one submission; a second implementation by arman1o1 reports the same step),
  tail backfill/dedup, rank-1 shields. Strength: low-moderate (single-submission differences, SE about ±.016).
- **samanyu1808 `...iceberg-where-glacier-is-blind-lb-0-438`**: V1.1 (.433 measured when re-run verbatim) + GLACIER rerank
  window 40 → 80 (v13) + ICEBERG-only rerank for molecules with no GLACIER score (v14). The .438 is the author's claim; the map says
  a verbatim re-run was still scoring. Strength: low. EXP018 finding on our stack: only the window moves anything on
  class-2/3 molecules (+.0012 MRR); the fallback is a no-op when the other forward model (our Mirror) covers the same
  molecules as ICEBERG.
- **canqiang `...e006-window-40-ice-fallback-true`**: the E004 reproduction of flexonafft v80 (author submission 57008151,
  claimed .436) plus a factorial overlay (window 40/80 × ICE fallback). Its big cells are AST-identical to V18; its changes are
  RDKit 2026.3.3 pins, simulator-wheel selection by tags, `BASE_TAIL_CANDIDATES`, and nursrijan's `metric_fusion` overlay
  (.435 measured by alexchilton). Strength: moderate for .433–.436 (re-run verbatim), low for anything above.
- **The host's ten adducts** (quoted by several notebooks; secondary source): `[M+H]+ [M+NH4]+ [M-H2O+H]+ [M-2H2O+H]+
  [M+Na]+ [M+K]+ [M-H]- [M-H2O-H]- [M+CH2O2-H]- [M+Cl]-`, the three water-loss types only in the hidden set. Strength:
  moderate; used to build EXP018's SHADOW, where water-loss adducts are 56% of spectra.

## CI-038 — the hidden public split, measured on our own system (EXP021, 2026-10-20)

Source: our own control and eight masked submissions of R (`exp019-r` v1, public .439), scored 2026-10-19/20 (`experiments/exp021/`). Not a community finding; recorded here because it changes how every public notebook's gains should be read.
Evidence strength: high for the arithmetic (the four class probes sum to .438 vs .439; the same identity held exactly on labelled BENCH lists), moderate for anything that maps hidden classes to BENCH strata; the split is about 130 molecules (one molecule ~ .0077; scores rounded to .001).

- **Hidden credit of an R-type system:** training identities .146 (33%), pool / COCONUT / engine-2 catalogue structures without training spectra .241 (55%), PubChem-only .036 (8%), generated .015 (3%); top-1 .401 (91% of credit is rank 1);
  lib_max < .7 carries .294 (67%), lib_max >= .9 only .023; molecules without a core adduct .004.
- **Implication for public claims.** A public notebook's PubChem-join or PubChem-retrieval gain (alexchilton's lineage map, CI-037: +.011 for the join) is bounded by an 8% class here; our own EXP018 G2 (-.016) and EXP020 FP1/MF1/GF1 (-.022/-.024/-.023) lost publicly while
  BENCH said +.035/+.04..+.06. The control at .439 shows the third engine itself was the harm. Treat any "+.01 from more PubChem candidates" as capped near +.01 and possibly negative if it displaces catalogue answers on weak-library molecules.
- **Implication for local benchmarks.** BENCH v1 (and the visible fixture: all lib_max >= .988, 98% core adducts) do not look like this mix; selection needs the hidden-composition weights and a hidden-like weak-library catalogue-answer stratum (`reports/HIDDEN_PROFILE.md`).
- Compare EXP014's A-TRAIN: .126 of .393 (32%) on the older system; the training-identity share is stable at about a third.

## CI-039 — R's missing answers are absent from its own deeper lists (EXP022, 2026-10-21)

Source: our own five deep-probe submissions of R (`exp019-r` v1, public .439), scored 2026-10-21 (`experiments/exp022/`). Not a community finding; recorded because it bounds what re-ranking work (ours or a public notebook's) can still gain on an R-type system.
Evidence strength: high for "little credit below the cut" (each probe submits only candidates outside R's final 25; scores rounded to .001, about 130 public molecules); moderate for the molecule counts (conversion from model-based mean credits; BENCH has no such events).

- **Below R's cut:** catalogue order ranks 1-25 .001 (~1 molecule), ranks 26-50 .000, engine-1 generated .000, PubChem channel past its 25 .002 (1-2 molecules), catalogue on lib_max < .7 .000. Of the ~60 public molecules R earns nothing on, at most a few sit in any list R produces to these depths.
- **Implication for public claims.** Gains from re-ranking, fusion tweaks, deeper PubChem windows or more of the same generator on an R-type system are capped at about +.001-.005 from candidates below the cut (plus the in-list reordering ceiling EXP021 found, ranks 2-25 earn .038). Claims above that need new candidate structures.
- **Implication for local benchmarks.** On BENCH v1, R's top 25 already holds every LIB and POOL truth, so BENCH cannot measure catalogue re-ranking at all; the remaining headroom is answers absent from every source (BENCH ABSENT, 59 molecules, is the only such stratum).

## CI-040 — novel-structure generation reaches about one hidden molecule (EXP023, 2026-10-25)

Source: our own masked probes of generators built on R (`exp019-r` v1, public .439), scored 2026-10-24/25 (`experiments/exp023/`). Not a community finding; recorded because the forum and the host describe the answers as novel structures and the leaders' lead over the public frontier is attributed to de novo generation.
Evidence strength: high for "small-edit generation from known structures reaches little" (each probe submits only candidates absent from the universe, R's lists and the engines' lists; ~130 public molecules, scores rounded to .001); moderate for the split by edit type (one to two credited molecules).

- **Reach:** reverse-edit generation from NP-database / pool / train-library structures (hydroxylation, methylation, +-2H, glycosylation, acylation, prenylation, ...) scored .010 (~1 molecule at rank 1); adding PubChem seeds, a formula-constrained genetic search, a second edit or more edit types changed nothing (.009-.010). Forward edits of R's own candidates scored .001.
- **What reaches:** generic edits (hydroxyl, methyl, +-2H) .009; decorations (glycosyl, acyl, prenyl, sulfate) .001.
- **Implication for public claims.** A public generator claiming gains from novel structures on a system like ours should show them on a probe that submits only the novel candidates; an integration cannot add more than the probe scores times the slot discount (tail insertion ~+.001). Literature top-1 rates for de novo methods (FOAM 1.5-11%) on ~45 absent-answer molecules would be 1-5 molecules; we measured 1-2.
- **Implication for local benchmarks.** EXP015's C3-time / C3-absent sets overstate hidden reach (train-library neighbours, leaked forward models: MRR@25 .25-.41 locally, ~.01 hidden); BENCH ABSENT (59 molecules, forward-model-clean) predicted it (~0).
- **Operational:** a code-competition kernel that dies before overwriting `submission.csv` can still be scored on the leftover file (here R's own lists, .439): check file size against R's (562 KB) before reading a probe score.

## CI-041 — the public frontier source chosen and reproduced; its N1 step is retrieval-limited (EXP024, 2026-10-27)

Source: kernels and datasets pulled and hashed 2026-10-26 (`experiments/exp024/manifests/source_selection.json`, `dataset_inventory.json`, `source_audit.json`); our own B0 / B1 / B2 submissions 2026-10-26 (`experiments/exp024/`). Evidence strength: high for "our packaging reproduces the source's public score" (one submission, .463 = .463, rounded, about 130 molecules); moderate for what the pieces are worth (single submissions, differences under about .005 are noise).

- **The Oct 21-22 frontier notebooks.** `dmitriigluzdov/casmi-26-the-data-behind-spectra-to-structures` (.464 at v16), `ahmedberatozer/casmi26-v22-n1-challenger` (.463, one version), `flexonafft/casmi26-closing-the-evidence-gap` (.462 at v47) are one lineage: our own R's engines and E006 cells plus, in order, the engine-2 rank-2 hedge (E2R2), the ChEBI / LIPID MAPS 98k structures (CC BY 4.0, `sergiomalv/casmi-chebi-lmsd-structures`) and PubChemLite (CC0) in engine 2, a PubChem promotion threshold rel > 150, and the N1 challenger (GLACIER [M+H]+ proxies of the [M+NH4]+ / water-loss spectra of molecules without an [M+H]+, jointly re-ranked with ICEBERG). The Kaggle API cannot pull a given version (403): only the latest, which for dmitriigluzdov (Oct 24) and flexonafft (Oct 26, now a "Neural RRF" recipe with an unaudited `sanpier/casmi-spectrum-model-v1` checkpoint) is no longer the scored one. Static scans found no hard-coded molecule ids or structures (CI-026) in any of the three; the only id use is a run-size switch.
- **Reproduction.** ahmedberatozer v22 on our packaging (pinned assets, fail-closed stages, fast path; Python 3.13.15 on the current Kaggle image, the source asserted 3.12 and a T4) scored **.463 on the hidden public split, exactly the source's score**, in about 4 h. +.024 over R (.439): the chain's gain from .440 to .463 is reproducible, not a leak or an environment artefact. The source silently degrades on engine, PubChem-channel and PubChemLite failures (try / except and continue); our packaging fails closed on those and records the rest.
- **What N1 / the Mirror can still add.** Replacing the proxy GLACIER by the native EXP016 Mirror for all no-[M+H]+ molecules (B1 .466, B2 .467 public; BENCH +.002 [-.0007, +.0051], HAS_H lists unchanged) is inside the noise, and a significant POOL loss (-.0125) appears when all molecules are counted (negative-mode Mirror scores demote library-backed answers). The reason is retrieval: for 65 of 498 Mirror-eligible BENCH molecules the truth is among the candidates the forward models score (NH4 / water loss 17 of 366), so any forward re-scorer, ours or a public one, has almost nothing to re-rank. The hidden public score nevertheless rises with the Mirror weight in B1 (.464 at 0.5, .466 at 1, .471 at 2; +.008 is about one molecule at rank 1), against a BENCH POOL loss that also grows with the weight: single-submission variants (~130 molecules) do not settle it. Claims of further gains from "better adduct handling" in a re-ranker should be shown on a probe that includes candidate generation for those molecules.
- **Licences.** B0 adds CC BY 4.0 (ChEBI / LIPID MAPS) and CC0 (PubChemLite) assets to R's; prvsiyan (CC-BY-NC-SA) and ahmedberatozer / dmitriigluzdov ("other") datasets are unchanged flags for the eligibility review. No NIST data.

## CI-042 — the .477 public frontier and how it is built; molecules without [M+H]+ carry .075 of the base's score (EXP025, 2026-10-29)

Source: notebooks and datasets pulled and hashed 2026-10-29 (`experiments/exp025/manifests/source_selection.json`, `dataset_inventory.json`, `source_audit.json`, `assets_manifest.json`); our own A0 / NOH probe / fix-arm and variant submissions 2026-10-29 and 2026-10-30 (`experiments/exp025/`). Evidence strength: high for the structure of the recipe (code read in full, hashes recorded); high for the public score of the reproduction (A0 .477 on the hidden public split, exactly the notebook's stated score); medium for the fix arms (one-to-two-molecule differences on a ~130-molecule split, but monotone in the weight).

- **The Oct 29 cluster.** `busyaprime/lb-0-477-two-0-472-fixes-merged-the-right-way` (80 votes) states .477 (submission 57722897); `alexchilton/casmi26-lb-0-477-0-472-weights-fragment-check` runs it verbatim and reports .477 on his account. The code is dmitriigluzdov's frozen 0.465 pipeline (embedded, sha256 `d1e757c2...`: our own engines and E006 / v7c / E2R2 stages repackaged, with a richer PubChem channel: fold-safe FPNet fold 0, source / natural-product / LOTUS / synonym priors, +47k "delta / growth" structures) plus three public layers that act on its final 25: a neural spectrum-candidate scorer fused by reciprocal rank (`sanpier/casmi-spectrum-model-v1`, trained from scratch on the competition's train.parquet, Apache-2.0; rank 1 at weight .25, ranks 2-25 at .75 = the .472 step), Roman Tamrazov's untrained fragment check, and busyaprime's merge that keeps only the fragment check's rank-1 moves (the .477 step: the two .472 changes collide in the fragment check's contender window when stacked the plain way).
  Detail: `experiments/exp025/reports/A0_DIFF_VS_B0.md`. The forks (kunaldesale2408, youyouwou, rajrajak99, ...) are threshold sweeps of this code (neural weight .8, tail rescue, duplicate-identity refill); heliosli's .478 page needs two private datasets (alexchilton measured .468 for it on his account).
- **Static audit.** Eight notebooks, the decoded frozen pipeline and its eight pinned helper modules: no hard-coded molecule or spectrum ids, no InChIKey or SMILES literals, no id-to-structure table; the only id use is the commit / rerun switch (md5 of the visible spectrum ids), as in EXP024's source. The neural checkpoint's data audit lists the competition's train.parquet (sha256 matches ours) and no external data; its README says exact training provenance is not guaranteed.
- **Licences and eligibility flags.** The v4g bundle `dmitriigluzdov/casmi26-attributed-v4g-reproduction-assets` is CC-BY-NC-SA-4.0 and repackages prvsiyan / ahmedberatozer / dmitriigluzdov datasets; the popularity prior, fold-safe FPNet, NP knowledge table and NP panel benchmark are "other"; `sanpier/catalogue-experiment-saner` ("unknown") is attached by the source but not read. The popularity-prior dataset was re-created on 2026-10-27 (80 GB listing): any notebook that mounts it pins nothing.
- **Kaggle practicalities seen while pinning** (useful to anyone repackaging a public notebook): `kaggle datasets download` of a whole dataset returns 404 for these datasets, the per-file endpoint works; dataset file listings are paged at 200 files, so a 237-file bundle looks complete at 200 (the missing page held the weights a manifest check needs); a private dataset made of a single folder is flattened to the dataset root on upload; the SDK mis-parses a JSON file that has a `code` key as an error response (the file has to be fetched through the raw session); private datasets above about 20 GB are at the upload limit.
- **Molecules without [M+H]+ (NOH probe).** B0's own lists kept only on molecules without an [M+H]+ spectrum, placeholders elsewhere, score **.075** (57771265): 16% of B0's .463 (BENCH: 12%), an order of magnitude more than EXP021's "non-core adducts earn .004" because the set includes negative-mode [M-H]- molecules (NEG_ONLY), where FPNet works. On BENCH, B0's loss on these molecules is retrieval (78% of them have the truth in a source and in the formula hypotheses but outside the candidate set the forward models score), not neutral-mass arithmetic (0%) and not adduct-blind fingerprinting (FPNet AUROC .859 on NH4 / water-loss spectra vs .913 on [M+H]+; relabelling the spectra as [M+H]+ makes the truth rank worse). A formula-restricted fingerprint + prior list added as a third RRF engine gains +.0192 [+.0084, +.0321] MRR on BENCH half C for NH4_WL + NEG_ONLY, almost all of it in the negative-mode molecules (+.0558) and none for [M+NH4]+ (ceiling +.002 over the 416 NH4_WL molecules).
- **A0 reproduces the .477 notebook exactly.** `menoobedrosian/exp025-a0` v2 (the notebook with packaging-only deviations: integrity layer over six pinned private snapshots, canonical full-input execution, fail-closed engine 2 / PubChem channel / main engine, stage receipts, fast path) scored **.477** on the hidden public split (57773927; +.014 over B0). So the neural reciprocal-rank layer plus fragment check plus merge are reproducible from public pieces on our packaging; the recipe is the new base. A hidden rerun takes about 4.5 h.
- **The third-engine fix fails publicly on a second base, and the loss scales with its weight.** The NOH list (fingerprint + prior inside the formula hypotheses, EXP020's frozen settings) passes a BENCH half-C acceptance (+.0192 [+.0084, +.0321] on NH4_WL + NEG_ONLY; HAS_H rows byte-unchanged; no stratum or adduct cell harmed), yet on A0 the hidden public scores are .468 (weight 1.0), .471 (.5), .461 (2.0) against A0's .477, and .464 for the version with the Mirror forward list (weight 2.0): about -.008 per unit weight, one to two public molecules. EXP020's FP1 did the same on R (accepted on half C, .417 vs .439). Takeaway: a candidate-set extension by a fingerprint list for the no-[M+H]+ molecules does not pay on the hidden split, whatever BENCH says; BENCH cannot evaluate what the neural layer then does to the final 25 (its checkpoint was trained on every identity of train.parquet).
- **Where the no-[M+H]+ molecules are lost (BENCH, labels for diagnosis).** Of 580 BENCH molecules without an [M+H]+ spectrum: 0 W (neutral-mass arithmetic is exact), 7.8% S (truth in no source: class 3), 2.4% F (formula not in the first hypotheses), **78% E (truth in a source and the formula hypotheses but outside the candidate set the forward models score)**, 11.6% R. FPNet is not adduct-blind (AUROC .859 vs .913 on [M+H]+) and relabelling the adduct makes the truth rank worse. This is the diagnosis; the cheap fix (above) does not convert it into public score, so the lever, if any, is candidate retrieval that the neural scorer also sees, not another RRF engine.
- **Probe.** The molecules without [M+H]+ earn **.075** of B0's .463 (16%); EXP021's .004 for "non-core adducts" excluded [M-H]-. Any future work on them must be judged by a probe like this one, not by BENCH alone.

## CI-043 — the molecules with no core adduct are worth about one public molecule to the .477 chain; three structural levers for the low-credit molecules do not clear their gates (EXP026, 2026-11-01)

Source: our own SHADOW pre-test, BENCH tests and hidden probes 2026-11-01 (`experiments/exp026/`: `manifests/pretest.json`, `d1_distinct.json`, `sib_thresholds.json`, `decision.json`, `a6_timing.json`, `nc_overlap_slice500.json`, `result.json`; ledger `CASMI_Experiment_026/ledger.jsonl`). Evidence strength: high for the BENCH and SHADOW readings (counts and CIs in the report); moderate for the hidden probes (one submission each, ±.0005, one public molecule is about .0077) and **limited by the missing hidden-output check** (below).

- **What the no-core molecules earn.** A0's own rows on the molecules with no [M+H]+ and no [M-H]- spectrum, `C` elsewhere, score **.007** on the hidden public split (1.5% of .477; about 0.9 of a rank-1 public molecule). EXP021's .004 was for R; EXP025's .075 was for the wider "no [M+H]+" group, which includes the [M-H]- molecules where FPNet works. Any claim that a gain comes from the no-core molecules should show it on a probe of this kind: the whole group is worth about one public molecule at A0's current ranking.
- **Catalogue-restricted retrieval for them (NC-RET).** Mirror v2 scoring of same-formula candidates restricted to a catalogue tier (pipeline pool | train library | COCONUT | LOTUS / NPAtlas | ChEBI / LIPID MAPS) with a prior, native adducts, 20 NC slots + A0's top 5 at 21-25: public **.007** (Mirror) and **.007** (+ FPNet-logit fingerprint score), equal to A0's own rows. The scorer itself is weak at catalogue set sizes: SHADOW pre-test MRR@25 .088 (CI .062-.116, n = 264, set size 100; random .038), and for 128 of 264 molecules no spectrum is Mirror-scorable, so the order falls back to the prior. On catalogue answers by construction (NEG_ONLY POOL / LIB molecules) the machinery works (truth in CAT 40/40, MRR@25 .685).
- **Network over the hidden spectra (SIB).** A modified-cosine network with a transformation table has no usable threshold on our instruments: at tau .9 BENCH edge precision (truths with Tanimoto >= .5) is .393 and 12.5% of the visible molecules connect (Enveda-180 holds analog series); anchors with lib_max >= .9 have BENCH precision .431 (31/72). BENCH has almost no analog families, so the precision criterion may be unreachable on it; the hidden set may still contain families. We did not relax the gate; a hidden P-NET-A0 probe is the way to measure it if someone wants to.
- **Rank-1 collisions (DISTINCT).** In B0's BENCH lists, 15 collision groups, 5 resolved, 5 rows changed, dMRR@25 -.0009 (CI -.0022 to 0); no stratum significantly worse; the rule does not help.
- **Operational lessons** (useful to anyone repackaging a stage cell on a public notebook): (1) a cell that raises at the hidden rerun but not in the fast-path commit run is invisible to the commit; our first probe scored .477 (A0's unmasked file) because the cell failed open on a NameError: replay the cell on a finished local run and run one full local probe before any scored push; (2) the API shows a hidden rerun's status and score only, with no file size and no receipt, so a probe equal to its control cannot separate "earned the same" from "stage fell back": design probes whose fall-back reads differently from success (for example NC rows only, no A0 rows kept); (3) A0's own health check (cell 59) stops a run whose forward-model stage returns no scores, so a local slice must contain GLACIER-scorable molecules (a slice of water-loss / other adducts only trips it); (4) cgroup `memory.peak` includes page cache (16.0 GB peak vs 9.4 GB max RSS on 500 molecules), so compare memory against max RSS.
- **Implication for public claims.** A write-up that credits a cross-molecule or catalogue lever for a leaderboard step should show (a) the lever's credit on a masked probe, (b) that the stage ran at the hidden rerun, and (c) the effect on the final 25 of the base, not only on a local benchmark.

## CI-044 — how much of the .477 chain's remaining credit is reachable by reordering or retrieving, and why a learned matcher of our size does not get there (EXP027, 2026-11-03)

Source: our own hidden probes and local proxy tests 2026-11-01 to 11-03 (`experiments/exp027/`: `manifests/{decision,proxy_leakage,proxy_profile,matcher_manifest,result}.json`, gate and validity-check readings under `manifests/`, `DECISIONS.md` items 1-36; ledger `CASMI_Experiment_027/ledger.jsonl`). Evidence strength: high for the probe scores (exact public readings, ±.0005), high for the proxy and matcher readings (counts, identity-cluster intervals and the checks in the report); moderate for what they say about the hidden set (the proxy has 112 identities and is 80% Orbitrap; the hidden set is timsTOF only).

- **Headroom on the hidden public split (A0 .477).** A0's rank 1 alone earns **.440** (P-TOP1: rank 1 in every row, fillers at 2-25): the credit at ranks 2-25 of A0's own lists is **.037**, so no reorder of A0's 25, however good, can add more than .037. Candidates outside A0's 25 taken from the catalogue tier (pipeline pool | train library | COCONUT | LOTUS / NPAtlas | ChEBI / LIPID MAPS, same formula, Mirror-ordered, no A0 row kept) earn **.013** (P-CAT-FWD). Everything else is novel structures (EXP023: generators reach 1-2 hidden molecules). These are credits, not molecule counts (EXP021 caveat); one public molecule at rank 1 is about .0077.
- **A learned reranker of this size does not add to A0 and does not beat the Mirror as a retriever.** A DreaMS-initialised cross-encoder over one identity's spectra and a candidate graph (107.6 M parameters, `train.parquet` only, 6.2 H100-hours, honest validation MRR .41 over 64 hard candidates) loses **-.162** MRR@25 when fused with A0's order on a hidden-like proxy (CAT2, 112 identities; A0 .776) and **-.287** on NPX (A0 .943); as a retriever over the preselected catalogue set it reaches .635 against the Mirror's .824 on CAT2 and .169 against .842 on NPX. A seed repeat reads the same way. This is about this model and budget, not matchers as a class; the pre-set gates (+.020 reorder, Mirror + .05 retrieval) were missed by a factor, not narrowly.
- **MIRROR-W2 on A0.** Adding the Mirror at weight 2 to A0's E006 overlay (non-[M+H]+ molecules only; weight-0 byte-identical to A0) scores **.478** publicly: +.001, not resolvable from A0. On B0 the same weight family read .464 / .466 / .471 for .5 / 1 / 2, with a BENCH POOL harm that grows with the weight, so treat it as an aggressive option, not an improvement.
- **A proxy that is hidden-like on the metrics that matter.** CAT2 pairs SHADOW (timsTOF) and BENCH (Orbitrap) spectra of the same 112 identities whose truth is in A0's 25 and in the catalogue set; it reproduces the hidden profile (rank-1 share of credit .858 against .91, weak band .978, in-list headroom .110) and the official scorer's MRR exactly. Its limits: one adduct group, truth always inside A0's 25 (a reorder gain on it is an upper bound), 80% Orbitrap.
- **Operational lessons for anyone training a ranker on logits that go through bf16 autocast.** (1) **Check the share of instances where the truth ties with a negative.** Our scores sat near -175 with a spread of 3.7 inside an instance; bf16 spacing there is 1.0, so the truth shared its exact score with a negative in 82% of validation instances, and a rank metric with a strict `>` counts every tie as a win: logged validation MRR .548, honest .410 (ties split, final Linear in fp32). The loss is invariant to a common offset, so nothing in training pulls the offset in. (2) The fp32 head is the fix; running the whole network in fp32 is not (the bf16-trained network scores worse in fp32: .27 against .39). (3) A spectrum-index embedding makes a set encoder order-sensitive: ranks of multi-spectrum queries move with the input order (85% / 80% rank identity at 4+ spectra), the mean MRR does not. (4) Exclusion lists must be applied to **negatives and decoy tables**, not only to truths: our first pools held 214 proxy identities as negatives; a leakage check recomputed from each run's actual input directories caught it before any gate was read. (5) PyTorch's default CUDA scaled-dot-product attention (cuDNN) returned NaN gradients in bf16 on masked candidate batches (finite loss, finite on CPU and with the memory-efficient kernel): pin the backend and fail closed on non-finite steps.
- **Implication for public claims.** A write-up that credits a learned matcher or a reranker for a leaderboard step should show (a) the ceiling the base leaves for it (here .037 for a reorder), (b) its honest validation metric with ties accounted for, and (c) its effect on the base's final 25 on a held-out, hidden-like set, not on its own training distribution.
## CI-045 — the released FRIGID generator reproduces at 11 % top-1 (14 % on [M+H]+) against its reported 16 %; its decoder works; some hidden-like spectra sit in train.parquet under a different structure (EXP028, 2026-11-03)

Source: our own runs (`experiments/exp028/`: `manifests/a6a.json`, `peak_overlap.json`, `t4_timing.json`, `leakage.json`, `DECISIONS.md` 9, 16–18, 24–25). Evidence strength: measured on our system; the reference evaluation set is unpublished, so the comparison is bounded, not exact.

- **Released pipeline, our reproduction.** FRIGID (arXiv 2604.16648; code Apache-2.0, weights Zenodo 19685145 CC-BY-NC-4.0) with its released MIST-MSG encoder and FRIGID-base decoder, the released benchmark script unmodified, formula known: top-1 **11.17 %** (87 of 779 spectra drawn uniformly from MassSpecGym's 17,556 test spectra, reference preprocessed inputs, FRIGID's PubChem-auxiliary token-length recipe) against 16.09 % reported (top-10 12.45 % vs 18.19 %); `[M+H]+` 14.26 % (589 spectra), `[M+Na]+` 1.58 % (190). With the true fingerprint instead of MIST's, the decoder returns the truth at top-1 for 15 of 24 `[M+H]+` molecules: the loss is in the fingerprints (Tanimoto ~0.54; 0.37 for Na) and/or the unpublished test subset (the release's config comment says 803 samples; the data has 17,556). The NGBoost token-length models are not released (they must be built from the benchmark's own test formulas), the DLM's saved training config has no exclusion file, and `use_shared_cross_attention` is a model default, not a saved setting (the 120 "unexpected" checkpoint keys are aliases).
- **Cost on a Kaggle T4.** 27.1 s per (spectrum, formula hypothesis) run at the released sampling settings (n_required 10, max_attempts 100, batch 16): 132 s per molecule, 14.7 h for ~400 molecules; the decoder is fp32-only (`DLM.forward` overrides any outer autocast; forcing fp16 gives non-finite logits) and is compute-bound at ~91 ms per step; an H100 is only about 2x faster (12 s per run). Any de novo stage inside A0's 9 h limit needs about 50 attempts, one hypothesis and two spectra per molecule.
- **Spectra in train.parquet under another structure.** 80 training rows are the same spectrum (peak lists equal to float32 rounding) as spectra of our evaluation sets but carry a different structure label; 68 are spectra of EXP027's ABS molecules (40 of 97 molecules): for example a `[M+NH4]+` spectrum of C18H26N2O2 appears in train.parquet as the `[M+H]+` spectrum of C18H29N3O2 (the same precursor mass under another adduct reading). A library search built from train.parquet therefore ranks the other structure first at similarity ~1.0; exact-equality peak checks miss the rows, a rounded scale-free signature finds them. Implication: for hidden spectra of this kind a spectral-library match can be a confident wrong answer.
- **Not established:** whether a spectrum-conditioned generator trained on our spectra reaches absent hidden-like molecules (G1 was never evaluated: the sanity gate failed first). EXP023's edit-based figure (about one to two public molecules) remains the only measured de novo number.

## CI-046 — the .487 public chain reproduces exactly on our packaging; the ".500" page claims are targets and do not reproduce verbatim (EXP029, 2026-11-13)

Source: our own Kaggle submissions and API readings, 2026-11-12 to 11-13 (`experiments/exp029/`: `manifests/{frontier_survey,pulled_sources,pulled_sources_end,source_audit,library_audit,extlib_upstream_allgnps_cos85,decision,result,score_f0,score_c1,score_c2}.json`, `DECISIONS.md` 1–12; ledger `CASMI_Experiment_029/ledger.jsonl`; forum readings `CASMI_Experiment_029/survey/forum_end.json`).
Evidence strength:
- high for the three public scores (exact readings, ±.0005);
- high for the audit counts;
- moderate for the host statements: they were read through the API, which does not expose authors, and are attributed by content.

**Leaderboard (Kaggle API CSV).**

| | 2026-11-12 18:13 UTC | 2026-11-13 08:10 UTC |
|---|---|---|
| Teams | 5,190 | 5,215 |
| Rank 1 / 5 / 10 / 20 / 50 / 100 / 1,000 | .541 / .510 / .503 / .497 / .490 / .487 / .481 | .541 / .510 / .503 / .498 / .491 / .488 / .481 |
| Teams ≥ .500 / ≥ .487 | 14 / 709 | 15 / 761 |

- The API exposes no notebook score, and notebook pages render only through JavaScript, so every notebook score here is the notebook's own statement.

**The .487 chain.** `alexchilton/casmi26-lb-0-487-peaks-to-structures-scorer` (226 votes; its text cites submission 58185447 = .487) is guhongbin's v589 code. It runs busyaprime's .477 frozen pipeline byte for byte, then:
- a timsTOF mass prior;
- a final layer (documentation-prior weights at ranks 2–25);
- ozertuu's external-library rank-1 overlay over `takumuhata/casmi26-extlib` (200,724 spectra) and samartalwar's MassBank-harmonized table (124,160 after its filters);
- popwenman's v80 scorer, averaged with the public neural bundle by z-score.

On our packaging (633 pinned assets, fail closed) it scores **.487** (submission 58286255), the same as the page. The hidden run took 5.02–5.10 h on a T4.
- The overlay matches **0 of the 400 visible molecules**, in the source's own commit run too: its effect on the hidden set cannot be read from the visible test.
- The +.010 over the .477 chain is not split between the four layers.

**The ".500" claims.** Eight notebooks state ≥ .500 in the title; none has ≥ 20 votes, and none cites a submission with a .500+ score. The ids they cite are the lineage's 57713785–57722897, all ≤ .480. The two run verbatim (the author's commit mode, inputs as attached):
- `ozertuu/0-500-casmi26-dual-neural-physical-isomer` (version b0713ceb, "Continuous Optimization Cycle #9", "Target: 0.500+"): **page claim not reproduced (ours .465)**.
  - Against the .487 code it sets `V8 = 'BOTH'` (learned RR8 isomer reranker on, weight .20) and replaces the two-model neural z-average with its private model.
- `wenbodai/casmi26-apex-0500-probe` (7714a623): **page claim not reproduced (ours .487)**.
  - It sets `V8 = 'BOTH'` (RR8 weight .25), adds a library-leader promotion and a LOTUS candidate mount.

Implication: treat "0.500" in this lineage's titles as a target. The best verified public notebook score is .487 (as of 2026-11-13).

**Library provenance (for anyone using extlib).** Against GNPS's full export (ALL_GNPS, 2.0 M spectra, propagated and synthesis libraries included), at cosine ≥ .85:
- 98.8% of extlib's rows match a public library: GNPS 196,395 (MULTIPLEX-SYNTHESIS-LIBRARY 187,519 = 93.4%), MassBank 1,526, MoNA 375.
- 2,428 rows (1.2%) are unattributed.
- 258 rows match GNPS-NIST14-MATCHES (GNPS contributions annotated by NIST matching). No row matches any other NIST-named library.
- Against the no-propagated export at cosine .95, 98.4% looked "unattributable"; that was an artefact of the export.
- The dataset ships no build code.

MassBank-harmonized: CC-BY-NC-SA-4.0, 41,188 non-commercial records, 0 NIST rows.

**Host statements on eligibility since 2026-10-30** (forum API, read-only). In thread 753662 the host added on 11-04: "Intermediates also need to be reproducible. All solutions need to be fully provenanced to their data." Later answers say:
- public weights may be loaded if the code and data that produced them are available (11-04);
- a team with only one reproducible pick of two is still considered on it ("I believe so", 748065, 11-04);
- a final submission must be reproducible end to end (754610, 11-05);
- COCONUT / ChEBI / LIPID MAPS / NPAtlas are allowed, non-commercial licences are permitted, and the hidden test is roughly the visible size (756064, 11-10 / 11-11);
- solutions that load intermediates they cannot reproduce "are not reproducible" (756893, 11-11);
- MassSpecGym and MIST models are fine (757307, 11-11).

## CI-047 — the network chain reproduces (.488 / .492); the published learned reranker scores .099; the chain's priors encode how proxy sets were built (EXP030, 2026-11-16)

Source: our own Kaggle submissions and API readings, 2026-11-15 to 11-16 (`experiments/exp030/`: `manifests/{frontier_survey,pulled_sources,source_diff,source_audit,network_reading,decision,score_n1,score_n1b,score_v1,cv_report,gates,r1_diagnostics,result}.json`, `DECISIONS.md` 1–12; ledger `CASMI_Experiment_030/ledger.jsonl`; forum `CASMI_Experiment_030/survey/forum_{start,end}.json`).
Evidence strength:
- high for the three public scores (exact readings, ±.0005);
- high for the proxy readings (paired identity bootstrap, receipts);
- moderate for host statements (forum API, authors not exposed, identified by content).

**Leaderboard.** 11-15 15:56 → 11-16 12:51 UTC: rank 1 .549 → .549; teams ≥ .500 26 → 28; ≥ .490 158 → 417; ≥ .487 992 → 1,072; rank 100 .492. Ours .487 (rank 892) → .492 (rank 384 of 5,386).

**Pages (stated, then measured by us).**
- `alexchilton/casmi26-lb-0-488-peaks-to-structures-network` = the .487 notebook + one cell N-1c (test-set molecular network rerank, `LAM` .25). Its page cites submission 58314720 = .488. **Ours: .488.**
- `mathleteutd/casmi26-0-492-network-rerank-learned-reranker` (renamed 11-16 to `casmi26-0-492-test-set-network-rerank`, and its learned-reranker cell removed) = `LAM` .35 (".492") + a published logistic reranker (24 features, `outside` coefficient +2.80). **Ours with `LAM` .35 only: .492. The page verbatim (pinned 11-15, with the reranker): .099.**
- `zz3t3rn41/casmi26-peaks-to-structures-v2` (127 votes) states it removed that reranker because its outsider bonus "displaced true candidates". `heliosli/casmi26-0-494` / `-public-demo`: the title claims .494, the text states .477; no submission for .494.

**Proxy readings.**
- N-1c, twin-free: `LAM` .25 NPX +.0003, CAT2 +.0094; `LAM` .35 NPX −.0038, CAT2 +.0096. A CAT2 reading with the BENCH and SHADOW twins linked inflates the .35 gain by half.
- The published reranker on A0's lists: NPX .943 → .324, CAT2 .776 → .073. The hidden public split gives .492 → .099.
- Our own reranker (nested CV, three strata): +.017 / +.070 / +.160 out of fold, but it fails a 2 % rank-1 safety bar on CAT2.
- The chain's priors (`pool_popularity.csv`: spectral-library flag, natural-product flags, popularity) separate the truths of sets built from deposited spectra (87 % vs 2–6 %) and of Enveda-180's not-in-train screening compounds (popularity 0). A reranker that learns these flags learns how the evaluation set was built.

**Two pitfalls for anyone measuring this chain locally.**
- The extlib / MassBank-harmonized overlay libraries contain public-library query spectra: 220 of 224 CAT2 queries match themselves at cosine 1.0. Remove held-out identities before measuring.
- The fragment check's `finite()` calls `float()` on one-element arrays. NumPy 2.5 raises where Kaggle's NumPy converts, which changes its spectrum selection: 18 of 400 lists on an Enveda-180 set.

**Host statements (forum API).**
- 10-26: "automated, unsupervised processing across test spectra at inference time is allowed".
- 10-05: Enveda-180 Zenodo data "fine to use".
- 11-16 00:52: public weights need the code and permitted data that produced them; a statement that they were trained on train.parquet is not enough.

## CI-048 — public pages at .498; another team's retrains of public models all read lower; the neural layer is worth .017 in our chain and only the one public checkpoint carries it (EXP031, 2026-11-22)

Source: Kaggle API survey 2026-11-22 05:14 UTC (`experiments/exp030/scripts/survey_frontier.py`, leaderboard zip sha bcf0dd91…); the public notebook
`alexchilton/casmi26-0-498-what-moved-the-board-66-arms` (pulled 05:17 UTC, read as data, not run); our own hidden readings in `experiments/exp031/LEDGER.md`.
Evidence strength:
- high for the leaderboard counts and for our own readings (exact public scores);
- moderate for the other team's table (their statement of 180 scored submissions with submission ids; not re-run by us);
- low for the page titles' scores (stated claims).

**Leaderboard.** 5,736 teams; rank 1 .552, rank 10 .518, rank 20 .510, rank 50 .502, rank 100 .498, rank 200 .497, rank 500 .495, rank 1,000 .492; 78 teams at .500 or
above (52 on 11-20). Ours .492 at rank 978.

**Pages.** Four pages state .498 (`goodpjw2008/enveda-casmi-stack-aprior-uniq-lb-0-498`, `alexchilton/…66-arms` = that page's code unchanged,
`ozertuu/0-498-casmi26-dual-neural-physical-isomer`, `heliosli/casmi26-0-498-public-demo`). By its own text the first is `taeyangg4`'s .495 notebook plus an
adduct-pattern prior that re-orders ranks 2–25 (APRIOR), one structure per test molecule (UNIQ) and overlay checks. That is +.006 on our .492, under the +.008 refresh bar.

**The other team's arms (their table).** Of 66 one-knob arms, 4 gained more than .002 (largest +.006), 22 tied and 38 fell. Seven arms replace a public
fingerprint model by their own retrain of it ("his -> ours"): −.013, −.018, −.018, −.024, −.017, −.024, −.007. None held. Their panel preferred an overlay threshold the
board rejected (TAU .85 by .018 on the panel, .80 by .006 on the board).

**Ours, same pattern.** The chain without the neural layer reads .475 (NONEU); with the public 16-epoch model alone .487; with the source's pair .492. Every model
not that checkpoint reads at or under "no layer" when alone (.469–.471: the long public recipe's refit, our 8,000- and 4,000-step runs of the short recipe), and a
model of ours beside the public one removes its value (.470–.477). Two checkpoints of one public run read .011 apart in the same place.

**Reading.** On this board a retrained model does not inherit the score of the checkpoint it replaces, for us and for another team, across two model families.
Either the public checkpoints are better in a way no retrain reproduces, or the public chains were selected on the ~130 public molecules together with these exact
checkpoints. EXP031's rerun of the public recipe by its own code, data and seed (11-23) separates the two for the neural scorer.

## CI-049 — the public chain moves to .505 (FR, P5 tail, APRIOR, UNIQ, NPX, E180X on the .488 chain); 492 teams at .500 or above (EXP031, 2026-11-23)

Source: Kaggle API survey 2026-11-23 06:05 UTC (`experiments/exp030/scripts/survey_frontier.py`); five public notebooks pulled 06:05 – 06:13 UTC and read as data, not run
(`kozykappa/casmi26-lb-0-505` sha 9c011a3a…, `goodpjw2008/enveda-casmi-stack-npx-e180x-1-1-lb-0-505`, `alexchilton/casmi26-0-501-what-moved-the-board-68-arms`,
`omerfarukmerey/casmi26-0-500-aprior-stack-fr-after-p5-tail`, `taeyangg4/casmi26-lb-0-495-network-fr-p5-tail`); metadata and small provenance files of
`taeyangg4/casmi26-extlib-gnps-full` and `taeyangg4/casmi26-fr3to25-clean`.
Evidence strength:
- high for the leaderboard counts, for the cell-by-cell lineage (md5 of every code cell) and for what each added cell does (read from code);
- moderate for the score step of each component (the authors' statements, one run each on about 130 molecules, measured on their own stacks);
- none of it is run by us yet: V505 (the first notebook unchanged on our account) is read on 11-24.

**Leaderboard.** 5,823 teams; rank 1 .554, rank 10 .522, rank 20 .513, rank 50 .505, rank 100 .505, rank 200 .501, rank 500 .499, rank 1,000 .495; **492 teams at .500 or
above (78 the day before)**. Ours .492 at rank 1,156. The public chain is +.013 over our base, above the +.008 refresh bar.

**One chain.** .488 notebook (N1b's source) → taeyangg4 .495 → goodpjw2008 .498 → omerfarukmerey .500 → goodpjw2008 .501 → kozykappa .505 → goodpjw2008 .505. The two .505
notebooks share 22 of 23 code cells byte for byte. Mounts are those of the .488 notebook with `taeyangg4/casmi26-extlib-gnps-full` in place of `takumuhata/casmi26-extlib`
and `taeyangg4/casmi26-fr3to25-clean` added; the two neural scorers are unchanged (the public 16-epoch model and the v80 kernel output).

**What was added** (cells are 0-based indices of kozykappa's notebook; steps are the authors' statements):
- Network D-L1 (cell 14, replaces N-1c): weight .35 plus train.parquet library nodes, mass-difference edge weights, two propagation steps; rank 1 as plain weight .35. +.001.
- Overlay checks (15): InChIKey-14 identity, exact-mass check, a rank-2 hedge at cosine .72 – .80. 0.
- P5 tail (17): Engine 1 of the frozen pipeline rerun in a subprocess with parents ordered "transformable first"; only newly generated candidates enter, at ranks 3 – 25. +.002.
- FR 3-25 (18): a stored fragment-network checkpoint (SHA-pinned, CPU) re-orders ranks 3 – 25 by −rank + 3.0·z; ranks 1 – 2 locked. +.001, +.001 more after P5.
- APRIOR (19): four LightGBM models of "adduct observed given structure", trained at run time on 60,000 enveda-180 molecules; re-orders ranks 2 – 25 by
  −1.5 ln(rank) + .5 · log-likelihood of the adducts in test.parquet. +.003. Allowed to change rank 1 it scored .459.
- UNIQ (20): a structure at rank 1 of several test molecules stays with the best match to train reference spectra; the others swap ranks 1 and 2. 0.
- NPX (22): one LightGBM (natural-product tables against enveda-180, trained at run time); re-orders ranks 2 – 25; swaps rank 1 only for a leader with p < .02 that is in no
  table when a table natural product with p > .6 sits at ranks 2 – 5. +.004. (Unrelated to our NPX proxy set.)
- E180X (23): enveda-180 structures not in COCONUT / LOTUS / NPAtlas go to the end of every list, rank 1 included. +.001.

**Rule checks.**
- Visible test ids or structures: none. 0 of 400 visible molecule ids, 0 of 1,213 spectrum ids, no saved outputs; the only use of the visible file is an md5 of its
  spectrum ids that switches the run mode (as in the .488 notebook). The hidden rerun computes every stage from test.parquet.
- SMILES-like literals: 9 distinct, each read in its cell: three substructure patterns of APRIOR's feature dictionary and six toy molecules in commit self-tests (aspirin,
  glycerol, ethyl acetate, methyl salicylate, ethyl benzoate, phenyl acetate). Recorded in `experiments/exp031/manifests/literal_review_exp031-v505.json`. Our static audit
  (`exp024/scripts/audit_sources.py`) could not parse three of the new cells (a continuation line starting with "%" is read as a notebook magic); the EXP031 gate now parses
  every cell as it is.
- NIST: the new overlay library has 117 rows of `gnps2:GNPS-NIST14-MATCHES` (the old one 258; kept by EXP029 Rule B1 and the host's 11-16 statement); no other NIST name.
- Licences: both new datasets are CC BY-NC-SA 4.0 (**non-commercial; flagged**, prize eligibility is open). 3,929 overlay rows carry "per source library" with the source
  files not shipped. The FR checkpoint's training script is shipped, its derived inputs only as SHA-256s.
- Run: internet off, T4; the added cells' time caps sum to 4.2 h on top of about 5.1 h; NPX and E180X skip themselves past 8.7 h. Every added cell fails closed without a
  failure signal, and datasets are attached by slug, unpinned.

**The 68-arms page.** Its .498 → .501 step is goodpjw2008's E180X version unchanged. Arms above +.002 stay at four (overlay TAU .85 → .80 +.006; network weight .25 → .35
+.004; a reranker's rank weights +.004; one GBM depth +.004 once and −.006 on three other bases). Nothing new on retraining; no arm re-seeds a neural scorer.

**Reading.** The step from .492 to .505 is seven small public steps of +.001 to +.004, each one run on about 130 molecules. E180X and NPX encode a prior that answers
are natural products; APRIOR, NPX and E180X need no new dataset and act on a finished list. The neural layer is untouched, so EXP031's own-scorer readings carry over.

## CI-050 — the .505 claim holds verbatim and on our packaging; public tiers of "virtual natural products" claim .509 / .512; a 70-arm public study finds every retrain falls (EXP031, 2026-11-24)

Source: our own Kaggle submissions of 2026-11-24 (`experiments/exp031/LEDGER.md`, readings table and notes), the board survey `experiments/exp031/manifests/frontier_survey.json` (tag x31_1124), and three public notebooks pulled as untrusted data and read without running anything (`manifests/pulled_sources_1124.json`; a subagent's code reading). Forum texts from the saved read-only survey `CASMI_Experiment_030/survey/forum_end.json`.
Evidence strength: our five scores are measured (one submission each, about 130 public molecules). Everything about the three notebooks is the authors' text plus a code reading; none was run by us.

- **Verified.** `kozykappa/casmi26-lb-0-505` unchanged on our account: **.505** (V505, 58802097). The same chain's cells on our packaging: **.505** (N2, 58803493). The first public claim of three that a verbatim run confirms (CI-046: .465 / .487 for .500; CI-047: .099). N2 with our four short scorer models in the public 16-epoch model's place: .500 (N2K).
- **Own training, again below.** A scorer with every weight ours reads .474 = no scorer (.475); the same recipe on 52 % more molecules reads −.009 against its twin. With CI-048: 22 scorer readings, none above the public pair.
- **Board (07:35 UTC):** top .554, rank 10 .526, rank 50 .510, rank 100 .507, rank 500 .505; 860 teams at .500 or above (492 on 11-23). Ours .505, rank 552 of 5,897.
- **`alexchilton/casmi26-0-506-what-moved-the-board-70-arms`** (67 votes; author's own submissions, 191 scored): 70 one-knob arms on 24 public bases: 5 gained more than .002, 22 tied, 39 fell. Gains: overlay cosine .85 → .80 (+.006), network weight .25 → .35 (+.004), APRIOR allowed to change rank 1 (`_AP_KEEP1` False: +.004 on a .501 base, +.001 on .498), two rank-weight / depth arms. Every own retrain of a public model fell (−.007 to −.024). Five submissions of one unchanged notebook read .467, .467, .466, .466, .447. A held-out panel preferred the opposite overlay threshold to the board's; "the visible test overlaps the train file (369 of 400 molecules at cosine >= 0.995)".
- **`ishankarnick/casmi26-lb-0-509-47-7m-virtual-natural-products`** (26 votes): the .505 chain cell for cell, plus one last cell. A candidate tier of 47.7 M structures built offline by applying the pipeline's 45 one-step transforms (`derive.py`) to every structure of its 710,701-structure pool (train, COCONUT, LOTUS); about 2,800 per molecule in the mass window; scored by three FPNets, a learned prior (one value per structure) and two spectrum scorers on the top 40; merged by score margin; runs only for molecules with a strong library match, an overlay change or a negative spectrum; CPU, 6,000 s budget, skipped silently when the session is short of time. Stated .505 → .509 (submission 58766113 against 58800618). Licence stated: Apache 2.0 (code), CC BY-NC-SA 4.0 (files). The tier, prior and scorer ship without build code.
- **`ozertuu/0-512-casmi26-dual-neural-physical-isomer`** (86 votes): pablodiegoo's v30 (page .506) plus the same tier cell; ".512+" is a title only. Two of its named stages are dead code. It mounts `ozertuu/quantum-sim-linalg-cache`, which the code only prints; the chain locates inputs by recursive file-name search, shortest path first, so a same-named file in that dataset would replace an input unseen. Treat as unsafe to run.
- **NIST-named rows.** Both newer chains drop overlay-library rows whose source library names NIST (117 rows of `gnps2:GNPS-NIST14-MATCHES` in the .505 chain's library). The host allows that set by name for library matching and training (thread 745832, 2026-10-09: "specifically GNPS-NIST14-MATCHES is allowed, because it has been in the GNPS open repository for many years"; restated in 749217 and 757307). Our builds drop the rows from 2026-11-25 (the user's rule is stricter than the host's).
- **Not used:** the tier (two public claims of +.004 and +.007, under our +.008 bar for a refresh; offline products without build code). **Used as one arm:** `_AP_KEEP1` False on our base (N2A).

## 2026-11-27: what the public .509 chain adds to the .505 chain (read, not run)

- Source read (metadata and dataset pages only; nothing executed): `ishankarnick/casmi26-lb-0-509-47-7m-virtual-natural-products` (141 votes, 50 cells, 1.02 MB), kept under `CASMI_Experiment_031/untrusted/pub509_vnp/`.
- The virtual tier is two public datasets: `ishankarnick/casmi26-vt0` (47.7 million one-step derivatives of the 710,701 structures of the public candidate pool: train, COCONUT, LOTUS; 45 transformations; mass-sorted arrays, 4.2 GB) and `ishankarnick/casmi26-vtlp` (one learned "is a real compound" logit per derivative, three models, 0.29 GB).
- **Licence of both: CC-BY-NC-SA-4.0 (non-commercial; flag for prize eligibility).**
- The notebook mounts three more datasets our N2 build does not: `bgunshui/casmi26-scorer-v2-model`, `ishankarnick/casmi-scorer-x1full`, `sanpier/catalogue-experiment-saner`. Whether the .509 needs them or they belong to the .505 chain under other names is not checked (a cell-level diff against the pinned .505 notebook is the first step of a port).
- Not ported: +.004 over our base is under the +.008 bar; the question whether to stack it under our Mirror build is with the user.

### 2026-11-29 00:13 UTC survey (EXP031 day 13)

- Board: 6,231 teams, 1,581 at or above .500; rank 10 .536, rank 50 .517, rank 100 .513, rank 200 .511, rank 500 .510, rank 1,000 .509. Ours .509, rank 644 (rank 358 a day earlier at the same score: the crowd on the public virtual-tier chain passed us).
- New public titles claim .511 for the virtual tier with one setting changed (`kmax1`: at most one tier structure per list instead of ten; `jiyuhao1213/casmi26-v167-kmax1`, `kozykappa/casmi26-from-0-501-to-0-511-npx-e180x-vt`, `alexchilton/casmi26-0-511-what-moved-the-board-77-arms`). Titles only: none downloaded, none run. +.006 over our base .505 and +.002 over our .509 builds: under the +.008 bar, and +.002 is half of one rank-2-to-1 move.
- Titles with .515 to .550 in the name have 0 to 3 votes and no measurement behind them here; not followed.


### 2026-11-29 15:00 UTC survey (EXP031 day 13, after the day's readings)

- Board (public): rank 1 .562, rank 10 .536, rank 50 .518, rank 100 .515, rank 200 .511, rank 500 .511, rank 1,000 .509; 1,652 teams at .500 or more. Ours .513, rank 138 (N2VM2).
- New notebook titles since the morning (titles only; not downloaded, not run; evidence: weak, a title is a claim): "CASMI26 public Rajrajak99 0.518 route validation" (gengsr, 6 votes), "CASMI26 public sovereign 0.520 route with CE fix" (gengsr, 1 vote), "Enveda CASMI26 Apex Sovereign 0520 CE Fix" and "… Congener 0522" (jtheyogi, 0 votes). Rank 50-100 moving from .517 / .513 to .518 / .515 in one day fits a public route near .518.
- Not followed: the user's order of 11-28 caps public-library builds at the two already read (N2V .509, N2VM2 .513), and the rule since 11-17 is that a public claim counts only after a verbatim run and a refresh is a chore at +.008 over our base. The .518 title is +.005 over our best reading. Named to the user as a decision of theirs.


### 2026-11-30 07:06 UTC survey (EXP031 day 14, after the day's readings)

- Board (public): 6,329 teams, 1,721 at .500 or more; rank 1 .569, rank 10 .536, rank 20 .530, rank 50 .519, rank 100 .515, rank 200 .511, rank 500 .511, rank 1,000 .509. Ours .513, rank 146 (N2VM2; rank 138 fifteen hours earlier at the same score).
- Notebook titles (titles only; not downloaded, not run; evidence: weak, a title is a claim): "CASMI26 public Rajrajak99 0.518 route validation" (gengsr, 9 votes, up from 6), "CASMI 2026 | SOTA 0.518+ Virtual Tier Consensus" (Rishabh Bafna, 8 votes, new), "CASMI26 public sovereign 0.520 route with CE fix" (gengsr, 1 vote), "Enveda CASMI26 Apex Sovereign Congener 0522" (0 votes), "casmi26 exp338 sovereign 0520 denovo vanguard" (3 votes), one title with .550 (0 votes).
- Reading: the public chain has moved from .509-.513 to a claimed .518 with two notebooks at 8-9 votes. That is +.005 over our best reading (.513) and +.006 over our best own build (N2WQM2 .512): under the +.008 refresh bar, and the user's order of 11-28 caps public-library builds at the two already read. Not followed.
- Our own reading of the same day, for the record: the virtual tier on our own library with our own prior v2 reads .512 (N2WQM2), against .513 for the public library and prior under the same chain (N2VM2).

## 2026-11-30 12:00 UTC: public notebooks read as text (EXP031 day 14; user order of 11-30: use further public finds on the full stack)

Survey tag `d14_1130`: 6,355 teams, 1,746 at or above .500; rank 1 .569, rank 10 .536, rank 20 .530, rank 50 .519, rank 100 .515, rank 200 .512, rank 500 .511, rank 1,000 .509; ours .513, rank 154.
Thirteen notebook sources pulled into `CASMI_Experiment_031/untrusted/pub_1130` (text only, read with `python -I`, nothing run).

- **What is measured (evidence: strong for the author's own submissions, each row one submission).** Kaggle's score order puts `ishankarnick/casmi26-lb-0-512-parent-spectrum-evidence` first (106 votes; the author of the virtual tier). Its text: junlaii's .511 pipeline with one new signal in the tier cell, **parent-spectrum evidence**: every tier row is a known parent plus one edit; the query's consensus spectrum is compared with the parent's train spectra (modified cosine at .02 Da, at least 4 matched peaks) and the result (0-1) is added to the tier's score at weight 1.0, for the ORDER of the tier's candidates only. Needs one new dataset, `ishankarnick/casmi26-vtpid` (the parent of each tier row; 98.9 % of rows have one parent).
  - Tier alone (probe lists): two scorers .020, + evidence .023; three scorers .019, + evidence .023.
  - Full pipelines: .509 notebook .509; + evidence (order only) .510; + evidence also in the rank-1 comparison .508; `kmax` 1 + third scorer (the pipeline's v80 at .15) .511; junlaii v35 as published (`kmax` 1) .511; junlaii v35 + third scorer + evidence **.512**.
  - Lists cut short on the .509 notebook: rank 1 only .464, ranks 1-2 .500, all 25 .509: about 61 of 130 public molecules right at rank 1, rank 2 holds .036, ranks 3-25 hold .009.
  - Did not work there: tripled scorer weight in the tier (tier alone .024 to .010); a de novo generator (FRIGID) merged in (.509 to .506).
- **One-knob arms on the tier, from `alexchilton/casmi26-0-511-what-moved-the-board-77-arms` (96 votes; 205 scored submissions listed):** `c` 1.0 to .75 = .506 (−.003); `c` 1.25 = .508 (−.001); `kmax` 10 to 1 = .510 (+.001; koushikrudra's notebook); on the `kmax` 1 code, `kmax` 2 and `c1` 1.25 both tie at .510. Of 77 one-knob arms on fixed bases 5 gained more than +.002, the largest +.006; 42 fell.
- **What is only a title (evidence: weak).** The ".515" to ".522" notebooks (`sovereign` / `apex` family: jtheyogi, gengsr, rishabhbafnaiiitd, adityaraj0612, visheshbanna ".550") state a *target* score in the title and header; none is in Kaggle's score order above the .512 notebook. All but one mount `ozertuu/quantum-sim-linalg-cache`, a dataset of the author whose notebooks we do not run: **not used, not mounted.** The exception (`gengsr/...rajrajak99-0-518-route-validation`) mounts `nakhun/casmi26-extlib2`, the optional third library that the .512 author leaves out for the NIST rule: not used either.
- **Not portable cheaply:** `kozykappa/casmi26-0511-combo-vt` (the author of our base chain) is laid out on the junlaii lineage, not as a small change of his .505 notebook (1 of 31 code cells equal).
- **Used:** the .512 notebook's tier cell (kmax 1, third scorer, parent-spectrum evidence) is ported in `vt_port.py` as cell 2, for the public library (FRANK track) and for our own library with our own parent file (OWN track). Licence: `casmi26-vt0` / `casmi26-vtlp` are CC-BY-NC-SA-4.0; `casmi26-vtpid` is treated the same (non-commercial).
- **For our own margin builds:** the public arm `c` .75 (−.003) says loosening the lower margin costs; N2WQC3M2 (margins .3 / −.2 on our prior = about `c` .5 in the public prior's terms) is therefore expected to lose and gives its slot away.

## 2026-12-01 00:30 UTC: public notebooks read as text (EXP031 day 15)

Six notebook sources pulled into `CASMI_Experiment_031/untrusted/pub_1201`, and the small text files of two datasets into `untrusted/fwd_1201` (text only, read with `python -I`, nothing run).

- **Kaggle's score order (the list API returns no score).** First and second on 12-01: `adityaraj0612/casmi26-exp355-0511-icegl-only` and `…-exp356-0511-npx038-nlc-icegl` (run 11-30 10:09 and 11:06 UTC), above the .512 notebooks (ishankarnick's and its copies). Their pages state "0.511 bedrock" and no score of their own. Evidence: weak to moderate. The order says "at least the .512 group", not by how much; within one rounded score the order is not by votes or date.
- **What exp355 adds (one last cell, 4.3 kB):** after the tier, inside the first 25 ranks, every group of candidates with one molecular formula is re-sorted by z(1 / rank) + 0.5 z(ICEBERG) + 0.5 z(GLACIER), slots kept, rank 1 free (`gl_fuse.rerank_multi`; budget 1,500 s per model). Its "bedrock" is ozertuu's "From Peaks to Structures" (kmax 1, third scorer; no parent-spectrum evidence). It does **not** mount `ozertuu/quantum-sim-linalg-cache`. exp356 adds NPX λ .38, a neutral-loss re-rank of ranks 2 – 25 and a locked rank 1, and sits below exp355 in the order.
- **The two datasets it mounts are files we already pin.** `ahmedberatozer/casmi26-iceberg` and `casmi26-glacier` (created 2026-09-26 / 28): `fuse.py`, `ice_runner.py`, `gl_fuse.py`, `gl_runner.py` are byte-identical (sha256) to the copies inside our pinned `casmi26-attributed-v4g-reproduction-assets`, which our chain's main stage has run since B0 (ICEBERG and GLACIER on the first 60 candidates, weights 1.0). Licence notices read: ms-pred subset, MIT; checkpoints = the ms-pred authors' "open-source MassSpecGym-trained weights" (ICEBERG `msg_all`, GLACIER), re-saved without optimizer state; unmodified PyPI wheels. No NIST data. So the find is not a new model for us: it is the same two models speaking once more at the very end, where the tier's candidates and the later stages' moves are judged by them too.
- **Why the cell is not taken verbatim:** on our chain it would call the runners without `--any-rdkit` (our main stage passes it, with a pre-built wheel site), look up `test.parquet` by the shortest path under `/kaggle/input`, and give GLACIER the [M+Na]+ spectra (our main stage: [M+H]+ only). Ported in our own form in `fwd_port.py` (rule kept: weights, 25 ranks, 1 / rank base, formula groups, rank 1 free).
- **`mathleteutd/casmi26-virtual-nps-neighbour-analogues`** (the .512 notebook unchanged + one last cell): for two test molecules with matching spectra (modified cosine at least .6 on 6 peaks), when one has a confident library answer (at least .825), each single edit of that answer whose mass fits the other's precursor (10 ppm) is offered to the other at rank 3, up to two. Stated offline: one edit of a linked neighbour's answer reaches the true answer for 11 % of 234 labelled natural products. No public score stated. Evidence: weak. Not ported: those products are single-step derivatives of a train structure, so they are rows of the virtual tier already, and the link (the query looks like a spectrum of the parent) is what parent-spectrum evidence measures; the cell also pushes the tier's rank-3 candidate down by two. alexchilton's table has the nearest measured arm: "delta-transform injection from network neighbours: 1 of 250 holdout molecules gains a candidate. Not worth a board slot."
- **`alexchilton/casmi26-0-512-what-moved-the-board-78-arms`** (update of the 77-arm notebook): ishankarnick's notebook unchanged scored .512 on their account (59148816); on 11-30 14:53 UTC 132 teams held .512, .511 was rank 314, the 22nd score .527. Of 78 one-knob arms 5 gained more than +.002, the largest +.006; 42 fell. No forward-model arm at the end of the chain is in the table.
- **No score yet:** `shalukumari456/casmi26-exp361 … exp363` (the .512 notebook with NPX .38, the neutral-loss re-rank, kmax 2): run 11-30 20:23 – 21:06 UTC, not in the score order's first 30.

## 2026-12-01 07:30 UTC: public notebooks read as text, second pass (EXP031 day 15)

Survey 07:15 UTC: 6,406 teams; rank 1 .573, rank 10 .537, rank 50 .521, rank 100 .516, rank 200 .513, rank 500 .512; ours .515 (rank 111). Eight notebooks pulled as text only (`CASMI_Experiment_031/untrusted/pub_1201b/<owner>__<slug>/`, read with `python -I`, nothing executed).

- **The end-of-chain forward re-rank is measured: about +.003 on the public chain.** `kozykappa/casmi26-0-514-exp355-ice-gl-guarded-h1n1` (exp355 with its last cell hardened; `dfenglei/casmi26-p514-fork` carries the same cell) states "exp355 (LB 0.514)" against .511 for the same notebook without the cell (exp353); `dennis6886/casmi26-parent-spectrum-reranking` states that exp356 V1 (the same plus NPX .38 and a neutral-loss re-rank, rank 1 held) "earned 0.514". So the re-rank carries the step and the two extras add nothing visible.
- **Why the step only runs in the scoring rerun** (the hardened cell's own note): in a fast commit the runners cannot install their cp312 RDKit wheel on the cp313 image ("reranked=0/400" in exp355's log); in the rerun the frozen pipeline has built `/kaggle/working/ice_site` before, so the runners start. Our cell (`fwd_port.py`) calls the runners the way our main stage does, with that site, so it takes the same path.
- **What the hardened copy adds to exp355's cell:** GLACIER on real [M+H]+ spectra only (the frozen pipeline's own policy; ours does the same), [M+NH4]+ / [M-H2O+H]+ spectra relabelled as [M+H]+ for molecules with no real one (not ported: on our chain the Mirror model serves those molecules in the main stage), a session guard at 8.75 h, a validated atomic write. It predicts every candidate again (no reuse of the main stage's scores) in the main stage's work folders.
- **`mathleteutd/casmi26-parent-spectra-forward-model-isomers`**: the .512 notebook + their neighbour-analogue cell + the hardened re-rank cell with exp355's GLACIER input. No score on the page.
- **`voidhydra/casmi26-v512-jestr`**: a JESTR model (MassSpecGym-trained; dataset `danieludekwe/jestr-massspecgym-weights`) re-implemented without dgl as a third channel, re-ranking ranks 2 to 5 only; +.0088 on a 216-query panel (95 % interval +.002 to +.017), "expected 0 to .002 publicly", no Kaggle score. Not ported (no score; a new model and dataset to pin and licence).
- **`dennis6886/casmi26-parent-spectrum-reranking`**: a documentation prior (PubMed counts, LOTUS references, source breadth) that may promote a same-formula challenger to rank 1; +.011 on an 88-molecule scaffold holdout built from public candidate lists, no Kaggle score. Not ported (the pipeline has a documentation prior already).
- **`samarthmishra208/casmi26-42-nlc-on-parent-spectrum-0512`**: neutral-loss consistency (sugars, acyl groups, C-glycosides) re-ordering ranks 2 to 25 before the tier; title score left blank. Not ported (exp356 carries a neutral-loss re-rank and reads the same as exp355).
- **`bytetraveller/casmi-2026-where-the-mrr-actually-comes-from`**: an account of a self-built pipeline (.259 publicly against .490 in cross-validation: the candidate pool, not the ranker, set the score). `matterhorn3838/evenda-casmi-2026-nextgen`: exp355's cells without the last four, nothing new.

## 2026-12-02 00:30 UTC: public notebooks read as text (EXP031 day 16)

Survey 00:25 UTC: 6,469 teams; rank 1 .573, rank 2 .570, rank 3 .551, rank 10 .537, rank 20 .532, rank 50 .522, rank 100 .516, rank 200 .515, rank 500 .514, rank 1,000 .511; ours .515 (rank 178: the .514 to .516 public notebooks moved about 70 teams past us in 17 hours). Sixteen notebooks pulled as text only (`CASMI_Experiment_031/untrusted/pub_1202a/<owner>__<slug>/`, read with `python -I`, nothing executed).

- **A documentation re-rank of the final lists is the public board's newest step.** `dennis6886/casmi26-parent-spectrum-reranking` (cell 33): the first 25 ranks of every molecule are re-sorted by −log(1 + rank index) + 1.35 × a signal built from PubMed counts, LOTUS references, PubChem substance counts, source breadth, the formula's share among the first ten ranks and the formula's mass error; rank 1 moves only under a guard. Two modes are in public use: `formula_consensus` (a challenger from ranks 2 to 4 may take rank 1) and `corroborated_challenger` (only a same-formula challenger from ranks 2 or 3 with PubMed and natural-product evidence and a margin of .15). The tables are the chain's own inputs (`casmi26-v2-pool/pool_meta.parquet`, `casmi26-pubchem-popularity-prior`), so no dataset is added. The author's own check is an 88-molecule scaffold holdout on public candidate lists (+.011, interval +.003 to +.020), which the author says is not a leaderboard estimate.
- **Public scores named for it (titles and descriptions, not verbatim runs of ours):** .515 for the rule after the forward re-rank (`kozykappa`'s and `accelra`'s descriptions: "parent-spectrum-reranking (0.515) = exp355 (0.514) + formula-consensus overlay"; `easonyanyan/casmi26-v67-dennis515` is the same cells); `kozykappa/casmi26-0516-e-overlay-then-ice-gl-isomer-fusion` runs the `formula_consensus` call BEFORE the guarded forward re-rank, and nine later notebooks of `adityaraj0612` / `shalukumari456` (exp373 to exp381) name that order their ".516" base. The board agrees with a public notebook near .516: rank 100 is .516 and rank 200 .515.
- **On our 48 replay lists (N2VEM2, CPU, the cell's real behaviour):** every list changes below rank 1; rank 1 changes on 5 lists with `formula_consensus` and on 1 with `corroborated_challenger`; rank 2 on 12 / 11; 511 of 1,196 structures have a catalogue entry. The cost is one tautomer-canonical key per structure (78 ms each here: about 100 s for 48 molecules, so 15 to 30 minutes on the hidden set). Ported as `experiments/exp031/scripts/doc_port.py` (the public cell's four functions verbatim, our own call: the pipeline's spectra table, the chain's `chem.py` checked by hash, a session clock, a backup, a receipt, fail closed).
- **`alexchilton/casmi26-0-514-what-moved-the-board-78-arms`**: exp355 verbatim scored .514 on their account (submission 59176352); a table of 78 one-knob arms on fixed bases: 5 gained more than +.002 (largest +.006, an overlay threshold in early November), 42 fell (largest −.047, a neural weight). On the tier: `c` 1.0 → .75 −.003, `c` → 1.25 −.001, `kmax` 1 → 2 .000, `c1` 1.5 → 1.25 .000, the v80 scorer at .15 in the tier .000. Their summary: the board moved by new signals in new notebooks, not by tuning a known one.
- **`josepedrosolano/casmi26-v66ag`** (first in Kaggle's score order; no score on its page): the .512 notebook plus an analogue channel of the author's own (library neighbours at a known mass shift, the edit applied at every site, a LightGBM ranker, inserts at ranks 2 / 4 / 6) and a bonus for tier candidates the channel also proposes. It mounts a dataset that is not public (the ranker and its code), so it cannot be run or ported; `casmi26-jcag` is the same on a notebook that mounts `ozertuu/quantum-sim-linalg-cache` (never used).
- **Not measured, not ported:** `adityaraj0612/casmi26-exp378-0516-sdr` (re-ordering ranks 2 to 25 by the disagreement of the two neural scorers, at most three ranks per candidate); `exp365` / `exp367` / `exp371` (forward re-rank at .65 with rank 1 locked, 40 ranks at .6, GLACIER alone); `dfenglei/casmi26-p518rv-fork` (a ".518 to .520 target" title; the tier's rank-1 margin set by an adduct log-likelihood difference; mounts `nakhun/casmi26-extlib2`, which we do not use); `mizeroluckygall/casmi26-evidence-gated-isomer-rerank` (exp356 + the `corroborated_challenger` call, the same cells as `dennis6886`).

## 2026-12-02 07:20 UTC: public notebooks since midnight (EXP031 day 16, read as text; `untrusted/pub_1202b`)

- Board: 6,497 teams; rank 1 .573, rank 10 .537, rank 50 .522, rank 100 .517, rank 200 .515, rank 500 .514. Ours .517, rank 103.
- `kozykappa/casmi26-v66ag-public-inputs`: `josepedrosolano/casmi26-v66ag` (first in Kaggle's score order) with two guards added so that the analogue channel
  and the agreement step are skipped when the private analogue dataset is not attached. Nothing else differs. Without that dataset the notebook is the
  documentation chain; its distinguishing step still cannot be run or ported.
- `josepedrosolano/casmi26-p518ag`: mounts `nakhun/casmi26-extlib2` (NIST risk) and `ozertuu/quantum-sim-linalg-cache`. Not used.
- `yuna5577/casmi26-shake-up-rehearsal-is-0-004-real` (analysis, no submission): on the 250 example molecules the author draws a public and a private board
  of the real sizes 20,000 times and picks, among 37 one-knob changes of a library rule, the one that looks best on the public draw. On an untuned base
  44 % of the public gain survives on the private draw; on a tuned base none does, and the pick is below the untouched base in 45 % to 64 % of draws.
  The width of a 130-molecule reading is set by the board's size, not by the change. Consequence for us: a +.002 public reading of a knob is not evidence;
  steps that add a new kind of information (a model, a data source) are the ones worth their slot, and the two final picks should differ in kind.
- New forks named ".515" / ".516" (`mraz1006/*`, `shalukumari456/casmi26-exp382-0516-nlc-formula-h1n1-sdr`): titles are targets; not run by us.
- Our own measurement of the public forward re-rank (three paired builds): +.002, +.001, +.001 (public chain: +.003); weights 1.0 / 1.0 with rank 1 held = the same score.

## 2026-12-02 14:10 UTC: forum since 11-14, a literature pass on ranking and analogue methods, and our own calibration of the novel-structure gap (EXP031 day 16)

Sources: all 52 forum threads active since 2026-11-14 read in full through the Kaggle API (raw text in `CASMI_Experiment_031/untrusted/forum_1202/`, not in Git; author names are not returned by the API, the host is identified from signatures and ruling style); a web literature pass by a sub-agent (numbers marked "read" were read on the page); our own structure-only measurements (`CASMI_Experiment_031/moat/`, scripts in the session scratchpad). A second literature pass, on methods that generate novel structures, was stopped by the model's safety filter and was not redone.

- **Host rulings (threads 761105, 761952, 750330, 749217, 756893, 763616).** Class 3 "by definition need[s] to be found by de novo generation (not database retrieval)"; a table of one-step derivatives enumerated offline or at inference "is allowed"; "no additional restrictions on how Class 3 molecules can be identified"; classes do not affect scoring. External data: not limited to the approved list, if open and freely available (non-commercial licences permitted). Public checkpoints may be used unchanged, but the team "remain[s] responsible for providing the original training code and permitted data"; rebuilt tables with own code are cleared; the public library and prior of the .509 notebook (`vt0`, `vtlp`) have no ruling (762314, unanswered). The 117 GNPS-NIST14-MATCHES rows need not be removed. Select both final submissions yourself (749217).
- **Forum facts.** The private split is 69 % of the hidden test (755039). A participant measured eight public structure collections at 95-100 % inside PubChem (749217). `enveda-180` is a synthetic compound library (761171; our count: 182,941 identities, 97.4 % in PubChem, 51 in COCONUT). No top team describes its method; "top teams are past 0.54" was written on 11-17 when the best public notebook read about .49.
- **Literature (read).** "MassSpecGym in the Wild" (arXiv 2606.19624) re-evaluates 26 papers: with the formula known, hit@1 is MIST with 4 M simulated spectra 40.3, GLACIER 39.5, ICEBERG 36.2, FLARE 22.7, MVP 14.0, JESTR 11.8; encoders that read SMILES strings were recognising a formatting shortcut (82.4 falls to 6.7). Adding the test candidates' structures (no spectra) to the simulated training pool gives +2.9 hit@1. Nothing published clearly beats the forward models the chain already has. Analogue methods: BAM produces the right structure for 24 % of pairs at modified cosine > .8; ModiFinder localises a modification better than random on 81 % of pairs but ranks no candidates; NAP improves the median rank 5 -> 2 on NIST17. Open data not yet in train: MultiMS2 (2,899 NP-like compounds, CC0), MSnLib v8 additions of 2025-08.
- **Our local "absent from every catalogue" sets are the wrong chemistry.** G-ABS / BENCH ABSENT (97 molecules, 59 identities) are all `enveda-180` molecules: synthetic screening compounds (NP-likeness mean -1.0, 95 of 97 not NP-like). Of the 15,358 training identities in no catalogue, 4,826 are `enveda-180` and 9,189 are GNPS (largely synthesis-library conjugates). The hidden answers are natural-product-like (the public NP priors gain; demoting `enveda-180` structures gains). So no local set we have predicts a generator's hidden reach; a masked hidden probe is the only valid reading.
- **Calibration on recently catalogued natural products (structures only).** 8,419 pool structures that are in COCONUT 2026, in no pre-2023 catalogue we hold, without training spectra (7,250 not in PubChem): **24 % are a one-step product (the library's 45 transforms) of an older catalogued structure** (18 % by hydroxyl / methyl / +-2H alone); 31 % with either direction; **53 % within two edits** (62 % for NP-likeness > 2; sample 900). The one-step library therefore covers about a quarter of realistic novel natural products.
- **Where the library earns nothing.** A library row shares its mass (1 mDa) with a median of 966 other rows (90 %: 5,884). Our probes of 11-30: the library's own top 25 earn .013 on the stratum with a spectral anchor (library match >= .825, or non-positive spectra) and **.000 on the stratum without one** (positive spectra, no library match). The prior separates known one-step products from library rows at AUC .974, but without an anchor the library's ordering puts no answer in its first 25. Reading: on unanchored molecules the limit is the ordering inside the library, not its coverage.
- **Use.** (1) Next own step: order the library's rows for unanchored molecules with the forward models (ICEBERG, GLACIER, our Mirror) before the merge, read by a masked probe against .000. (2) If that reads above about .008: a two-edit library, pruned by the prior. (3) Final picks: the own library and prior are the cleared path; the public `vt0` / `vtlp` files have no ruling.

## 2026-12-02 15:40 UTC: CORRECTION to CI-044 and to the 14:10 UTC section; an outside review of the plan (EXP031 day 16)

Source: a written review of the repository snapshot 418f066, supplied by the user on 2026-12-02 (`CASMI_2026_research_review.md`; an outside model's work, citations to our own files and to the literature). Its three quantitative points were checked against our records before this entry was written. Earlier entries are left as written; this entry corrects them.

- **CI-044's sentence "no reorder of A0's 25, however good, can add more than .037" is wrong, and so is every later use of .037 as a ceiling** (including the 14:10 UTC section's reading that the remaining headroom is almost all structures in no catalogue). .037 is the credit A0 already EARNS at ranks 2-25. A perfect re-order of the same 25 scores Recall@25, so the re-order headroom is Recall@25 - MRR, and .037 is its LOWER bound (reached only if every tail answer sits at rank 2). The top-1 probe does not measure Recall@25.
- **What our own notes already hold on this** (11-30 section, the public tier author's cut lists on the .509 notebook): rank 1 only .464, ranks 1-2 .500, all 25 .509. So on that build rank 2 holds .036 of credit = **7.2 % of the public molecules have their answer at rank 2**, and ranks 3-25 hold .009. Promoting every rank-2 answer with no loss would add +.036; the gap to rank 10 on 12-02 was +.020 (= 4 % of molecules moved from rank 2 to 1, or 2 % from absent to rank 1). A wrong swap of a correct rank 1 costs the same .5 / N as a right swap gains.
- **The size of the public split is not established.** Our rank-1-only probes read .401 (EXP021) and .440 (EXP027). No N from 100 to 160 gives both under rounding; under truncation 51 / 127 and 56 / 127 do, under rounding 73 / 182 and 80 / 182 do (checked). "About 130 molecules" and "one molecule = .0077" are therefore conditional on an N we have not measured; state per-molecule values as 1 / N and .5 / N.
- **Other points of the review taken on.** (1) The top public notebook's analogue step has no evidence behind it as the leaders' method (its author's team reads .518), as we had recorded. (2) The public author's own ablation of the evidence in the rank-1 comparison read .508 against .510: expect N2VEGFM2 (12-03) flat or slightly down. (3) The end-of-chain forward re-rank can only permute what is already in the first 25: a structure at rank 26 cannot benefit; score the union before the cut (the deep probe N2WQPD does this for the library's structures). (4) Mirror: the .724 against .696 panel mixes both polarities; BENCH POOL lost .025 at weight 2; a retrain is not justified before the deployed weights show a repeatable gain on same-formula finalists. (5) A lead not yet checked: TIMS-Bench (Zenodo 20816379), a plant spike-in reference on the host's instrument type, as a possible independent labelled set.
- **Points of the review not taken as written.** Its evidence against candidate expansion ("one edit recovered 4 of 59 ABSENT truths") rests on the ABSENT set, which is `enveda-180` synthetic compounds (14:10 UTC section); the calibration on recently catalogued natural products reads 24 % (one step) and 53 % (two edits). Its sealed multi-panel local protocol is the right design in principle, but the user's order of 11-17 stands (hidden readings judge; no local gates), and our local panels have pointed the wrong way before (EXP030: +.07 / +.16 locally, .407 against .492 publicly).
- **Use.** (1) Measure the rank histogram of the answers in OUR best list on the hidden split: single-rank probes (rank 2 alone, rank 3 alone, ranks 4-25 moved up); with the base score they also pin N. (2) Count, without labels, how often ranks 1 and 2 of our lists are same-formula isomers of one parent with a measured analogue. (3) Only then decide on a rank-1 / rank-2 decision step (site evidence from an analogue's shifted fragments: ModiFinder's idea, re-implemented) against the candidate line.

## 2026-12-03 08:20 UTC: the public .519 / .520 notebooks (EXP031 day 17, read as text; `CASMI_Experiment_031/public_1203`)

Source: Kaggle API, board and notebook list at 08:17 UTC; five notebooks pulled into their own folders and read as text (never run): kozykappa/casmi26-lb-0-520-v66ag-overlay-ice-gl, koushikrudra/lb-0-519-casmi-overlay-of-baseline, mizeroluckygall/casmi26-v66ag-analog-channel, dennis6886/casmi26-parent-spectrum-reranking (new version), banany338/casmi26-v66ag-explained-public-inputs-only. No ozertuu notebook was opened. Evidence strength: the scores are the notebooks' titles and one author's sentence; none is our own reading.

- **Board.** 6,621 teams; rank 1 .573, rank 10 .541, rank 20 .536, rank 50 .524, rank 100 .520, rank 200 .518, rank 500 .516. 62 teams stand at .520 and 35 at .519 (forks of the two notebooks); 187 teams are above our .518.
- **One base.** All five share 33 cells byte for byte: josepedrosolano/casmi26-v66ag (the kozykappa .505 chain, the .512 tier cell with parent-spectrum evidence, an analog channel and its agreement with the tier; author-reported .517). The tails differ: overlay then ICEBERG / GLACIER (kozykappa, titled .520), ICEBERG / GLACIER on ranks 2-25 then overlay (koushikrudra, titled .519). "Overlay" is the documentation re-rank we ported on 12-02 (`doc_port.py`, mode `formula_consensus`); the tier cell and the forward re-rank are the ones we pin. So N2VEDFM2 (.518) holds every step of the .520 notebook except the next one.
- **The step we did not have: the analog channel and its agreement with the tier** (cells 31, 32, 34). The channel takes training spectra (`enveda-180` left out) whose precursor differs from the query's by one or two of 36 biotransformations and that match under a modified cosine (>= .5, >= 4 peaks, the best 8 structures), applies the edit to the neighbour at every valid site and ranks the products with a LightGBM ranker (300 trees, 19 features, four of them from the chain's fingerprint networks). It runs in mode `dump`: no analog enters a list. The agreement gives a tier candidate that the channel also proposes a bonus (`s += 0.5 * (1 + clip(pred, -3, 3) / 3)` for pred >= -1) and redoes the tier's merge; molecules with a direct library match (cosine >= .80) and molecules whose list is not exactly the tier's merge are skipped. The five files (four modules, one ranker) were a private dataset in the origin notebook and are now packed inside the public cells (sha256 in the cell).
- **Its public evidence.** banany338's text: a fork that silently skipped the two cells read .512, the chain with them .517. One reading, not ours.
- **Other differences from our chain, not ported.** (1) An NPF family prior cell (214 lines, ranks 2-25, weight .35; no isolated reading anywhere). (2) GLACIER input policy `H1N1`: [M+NH4]+ / [M-H2O+H]+ spectra relabelled as proxies where no [M+H]+ exists (no isolated reading; our own Mirror form for the same molecules read -.001 on 12-03). (3) dennis6886's `vt_tail_restore(4)`: ranks 1-4 kept, then the pre-tier list (own development figure +.0058 on 413 held-out molecules; no public reading). (4) banany338's NLC: its author reports no change on the public part.
- **Flags.** No ozertuu source and no `nakhun/casmi26-extlib2` mount in any of the five. Licences: none stated for the analog code or the ranker; the ranker's training data is described only by a code comment ("trained on held-out library molecules"), so its provenance is unverified; the channel itself reads the competition's train.parquet, whose eleven source libraries hold no NIST-named one (checked 12-03). No use of visible test identifiers or answer structures was seen. The four modules hold no network, shell or deserialisation call; the one process call runs the chain's own fingerprint networks.
- **Use.** Ported the same day as `agr_port.py` (FRANK track only: the text sits at the end of the tier cell; the five files as a pinned private dataset `exp031-analog-v66ag`; our additions are the hash checks, the restriction to the molecules whose list the tier changed, a session budget and a receipt). Build N2VEADFM2 = N2VEDFM2 + this step, to be read against .518. The OWN track does not take it (a public model).

## 2026-12-03 10:05 UTC: a generated natural-product database as candidates or as evidence (EXP031 day 17; an outside note supplied by the user)

Source: Tay et al., "67 million natural product-like compound database generated via molecular language processing", Sci Data 10, 296 (2023), doi 10.1038/s41597-023-02207-x (read through PubMed Central); data on figshare, 10.6084/m9.figshare.22324876.v1 (the 100 million sampled SMILES, CC0) and 10.6084/m9.figshare.22639369.v1 (the 67,064,204-row table, CC0, 59 GB). Evidence strength: our own measurement on structures (`experiments/exp031/scripts/gen67_measure.py`, `CASMI_Experiment_031/gen67/measure_v1.json`).

- **The paper's recall figure does not carry to new molecules.** The generator (a recurrent network on 80 % of COCONUT, January 2022) reproduced 37 % of a random 20 % hold-out of the same snapshot. On the 8,419 pool structures catalogued as natural products only after that snapshot it holds 10.7 %; on our pool's COCONUT 2021 / 2022 structures 37.4 %.
- **Coverage it adds to our one-step library: 3.4 % of the new natural products** (285 structures; the library reaches 24 %), at the price of 67.8 M more candidates.
- **Membership as evidence is already inside our own prior.** True rows are members 5.4 times as often as library rows of the same mass, but among the 25 best rows by our prior v2 at a true row's mass 35.5 % are members, against 29.9 % of the true rows. A generative model of natural-product space and a learned prior over one-step products pick the same rows.
- **Use.** Nothing built. A larger generated candidate set is not a route to the molecules our lists miss; the limit there stays the order inside a mass window, and this resource does not add to it.

## 2026-12-03 18:30 UTC: the two public .521 notebooks, a public table of 215 scored submissions, and a correction to our AGR port (EXP031 day 17; read as text; `CASMI_Experiment_031/public_1203b`)

Board at 18:10 UTC: 6,677 teams; rank 1 .573, rank 5 .549, rank 10 .543, rank 20 .536, rank 50 .525, rank 100 .521, ranks 150 to 500 .520. 554 teams are above our .518; 525 hold .520 or more and 134 hold .521 or more: the public notebooks carry that many teams.

- **kozykappa/casmi26-lb-0-521-isomer-fusion-as355** (run 04:30 UTC, notebook sha256 not pinned: nothing of it is used). The .520 notebook with ONE switch changed: `ICEGL_GL_POLICY` 'H1N1' -> 'AS355' in the last cell, so GLACIER gets the input of the exp355 cell, [M+Na]+ spectra included. The other 36 cells are byte-identical. Its later version (17:56 UTC, title "λ0.65") changes the two forward-model weights .5 -> .65 and keeps .521 in the title. Reading: +.001 on the display for the switch (one reading).
- **koushikrudra/lb-0-521-casmi-overlay-gli** (run 04:46 UTC, sha256 35996eb7…4cf). The .520 notebook (H1N1) plus a new cell, "ANALOG RANK-2 INSERT" (N34-A, cell 36, sha256 673aa064…caee): the analog channel's best structure goes to rank 2 for molecules without a direct library match (direct < .80) whose ranker score is at least −.5, the upper half of those by score; rank 1 is never replaced; it sits after the overlay and before the forward re-rank. Also time guards on the channel (2,700 s, no molecule after hour 7.25) and on the overlay. Reading: +.001 on the display (one reading). An absent answer inserted at rank 2 is +.0039, so the net is less than one such answer. On our 48 replay molecules 13 have a channel candidate and 1 passes the −.5 floor: at its thresholds the rule inserts nothing there, and by proportion one or two structures on the public split.
- **alexchilton/casmi26-0-520-what-moved-the-board-78-arms** (10:02 UTC): kozykappa's .520 notebook unchanged (scored .520 on their account too) and a table of their 215 scored submissions. Readings that bear on our chain: (1) the analog channel + tier agreement REBUILT independently on the .512 code scored .517 (+.005): a second reading of that step beside josepedrosolano's; (2) the overlay + guarded forward fusion on it: .520 (+.003); (3) of 78 one-knob arms on fixed bases 5 gained more than +.002, 27 tied, 42 fell; (4) a held-out panel was not a ruler for the board (their C2: the panel prefers the overlay threshold .85 by .018, the board prefers .80 by .006); (5) dennis6886's parent-spectrum notebook (page .515) scored .497 twice on their account: it chooses its late stages by wall clock; (6) tier knobs: `c` .75 −.003, 1.25 −.001, `kmax` 2 and `c1` 1.25 tie; a third scorer in the tier ties.
- **dennis6886/casmi26-candidate-rank-stability** (17:24 UTC): the .520 notebook plus a last cell that re-sorts ranks 2-25 from the chain's own earlier lists and the forward models' scores (six features, weights calibrated on the Enveda development split and CASMI 2022 folds; +.0071 on 413 held-out molecules, 41 up and 16 down; rank 1 fixed). No board score on its page yet. To read again on 12-04.
- **Two analysis notebooks** (pablodiegoo, rank-1 asymmetry and tautomer audit; knightfork, pool recall on training data .953 at 5 ppm): nothing to port.
- **Scope of our port of the agreement step (AGR): checked, and widened to the public one.** The public notebook runs the analog channel for every molecule, and its agreement cell acts wherever the current list equals the tier's merge. Our first form (N2VEADFM2, never pushed) ran the channel only where the tier had changed the list (26 of the 48 replay molecules). Reading the code again raised the question whether that leaves out lists the merge kept unchanged inside the tier's stratum (a tier candidate below the margin could enter once it has the bonus, up to +1.0 against margins of 1.0 and 1.5). Measured on the replay with the channel on every molecule (N2VEAWDFM2, job 417354): the 22 skipped molecules are all outside the tier's stratum, where the agreement does not act (8 of them have channel candidates, all 8 counted 'outside'), and the final lists of the two builds are identical. So the first form was not a narrower step in practice; the two can differ only on an in-stratum molecule whose list the merge does not change. `agr_port.py` option `scope: 'all'` gives the public scope at about twice the channel time, and N2VEAWDFM2 takes the slot so that nothing of the public step is left out. On the replay neither form changes a list (13 molecules with channel candidates, none shared with the tier's 50 rows): the replay checks the packaging, the hidden split is the reading.
- **Flags.** No ozertuu source and no `nakhun/casmi26-extlib2` mount in the notebooks read here; their dataset lists equal the .520 notebook's. Nothing of them was run.
- **Use.** Tonight: N2VEAWDFM2 (the step worth +.005 in two public readings, on our .518 chain with our Mirror). Not ported tonight: the GLACIER input switch (+.001 on one reading; our forward cell reuses the main stage's [M+H]+ GLACIER scores, so the switch means re-scoring every candidate and a GPU dry run first) and the rank-2 insert (+.001 on one reading; it acts on no replay molecule at its thresholds; the probe N2VEAP, sent tonight, reads the ceiling of that insert on the hidden split). Both are candidates for 12-05 on the best FRANK build of the morning.

## 2026-12-04 00:35 UTC: public notebooks six hours later (EXP031 day 18; read as text; `CASMI_Experiment_031/public_1204`)

- **Nothing new above .521.** mizeroluckygall/casmi26-v66ag-formula-consensus-iceberg now sorts first by score: its code cells equal kozykappa's .520 notebook except the same one switch (`ICEGL_GL_POLICY` 'AS355'), re-laid out in 56 cells. xuchentao/casmi26-0521-an2-as355 and easonyanyan/casmi26-v70-gli521 are the .520 notebook + the analog rank-2 insert (the first also with the AS355 switch); no score above .521 is shown for either. alexchilton's table notebook is retitled .521.
- **A ".526+" title without a reading:** mohitnehete2005/casmi26-apex-526-sota-v66ag-icegl35-facs-v15 (the .517 notebook + NLC + overlay + a hardened forward cell + an 18 KB last cell). It does not sort among the first thirty by score; it mounts no ozertuu dataset (it adds ahmedberatozer/casmi26-glacier and casmi26-iceberg). Not read further, not used.
- **dennis6886/casmi26-candidate-rank-stability** was run again at 19:00 UTC and still does not sort among the first thirty by score.
- **Use.** None beyond the 18:30 UTC section: the two +.001 changes stay the candidates for 12-05.

## 2026-12-04 08:20 UTC: board and public notebooks after day 18 (EXP031; `CASMI_Experiment_031/public_1204`)

Board at 08:16 UTC: 6,742 teams; rank 1 .573, rank 5 .553, rank 10 .543, rank 20 .536, rank 50 .527, rank 100 .523, ranks 150 to 300 .521, ranks 500 to 700 .520. 892 teams are above our .518 (867 at .520 or more, 491 at .521 or more, 135 at .522 or more, 70 at .525 or more).

- **The public frontier is still the .520 notebook plus the two +.001 changes** (GLACIER input 'AS355'; analog rank-2 insert "AN2"). lucifer19/ionwraith-v11 (first by score) is kozykappa's .521 notebook verbatim; xuchentao has both changes in one notebook; many forks carry `an2` and `as355` in their titles. The 135 teams at .522 or more are consistent with the two changes adding up.
- **torrreeesss/casmi26-0-521-baseline-analog-candidate-rescue**: the .521 notebook + an "analog candidate rescue" cell before the forward re-rank (experimental, no score on the page). Same idea as AN2.
- **Another team reads the recorded output size as we now do:** lucifer19's notebook explains a .000 of its own by "the size of the answer file Kaggle scored (submission list)". The `total_bytes` field of a submission is the hidden run's file (EXP031 ledger, note of 12-04 08:30 UTC).
- **Correction to the 18:30 UTC section of 12-03:** our N2VEDFM2 (.518) already runs the documentation step in the public chain's mode (`formula_consensus`); the spare N2VEDCFM2 is the other public mode (`corroborated_challenger`, dennis6886's). The step that our chain lacks against the public .520 notebook is the analog channel + agreement alone, and in our hidden runs of 12-04 it did not act (ledger).
- **Use.** AGR v2 (tonight, loud form), the rank-2 insert ported on top of it (`agr_port.an2_text`, at the end of the documentation cell: the public order), the probe again. The GLACIER input switch is not built: our forward cell would have to re-score every candidate with GLACIER (about 25 more minutes on a T4 by the 12-01 dry-run rates) in a session that reaches the forward step about 6.6 hours in.

## 2026-12-05 00:25 UTC: the GNPS nearest-neighbour suspect library as a source of parents (EXP031 day 19; an outside note supplied by the user)

Source: Bittremieux et al., "Open access repository-scale propagated nearest neighbor suspect spectral library for untargeted metabolomics" (Nat Commun 2023); Zenodo 10.5281/zenodo.8282733, `GNPS-SUSPECTLIST.mgf` (729,155,748 bytes, md5 698e692e…5414), CC0; kept at `CASMI_Experiment_031/suspect/raw` (read as text only).

- **What a record holds.** A measured spectrum of an unknown compound (GNPS living data of 2020-11-17), a rounded precursor m/z, an adduct, a predicted formula, a mass shift, and the NAME of the reference compound it was linked to. No structure and no reference spectrum id. 172,512 records (the paper's 87,916 are the distinct suspects).
- **Resolving the reference.** By name against the GNPS reference export we hold (no NIST-named library: 5,763 records left out): 69,121 of 170,833 usable records get a structure (3,706 reference structures).
- **Measured, not built.** The route "query matches a suspect, take the suspect's reference as a parent, apply the analog channel's edit rules" reaches no held-out molecule that the channel's own 32 parents do not reach: 0 of 800 molecules new to public libraries since 2024 (6 match a suspect at all), 0 of the 250 host-instrument natural products (91 match; 51 reached, all of them also by the channel's own first 8 parents). A control with the references shuffled inside a mass shift reaches 0 and 6. The link from a suspect to its reference was made by the same kind of spectral alignment the channel uses on the query, so it brings back the same parents.
- **Flags.** CC0. The living-data annotations behind the links may include matches to NIST-named GNPS libraries; our name resolution leaves those out. Nothing of it is in any build.
- **Use.** None. The record is here so that it is not tried again.

## 2026-12-05 07:50 UTC: the public notebooks at .522 (EXP031 day 19; read as text; `CASMI_Experiment_031/public_1205`)

Board at 07:32 UTC: 6,843 teams; rank 1 .574, rank 5 .554, rank 10 .546, rank 20 .538, rank 50 .529, rank 100 .524, rank 150 .523, ranks 200 to 300 .522, rank 500 .521. Our N2VEA2LDFM2 reads .522: 165 teams above, 307 at .522.

- **kozykappa/casmi26-0-522-isomer-fusion-as355-0-65** (.522): the .521 notebook (GLACIER input 'AS355') with three more changes: `AGREE_TOWER = True` in the agreement cell, and in the forward fusion the leader held (`FUSE_KEEP1`) with weights .65 / .65. +.001 on the display for the three together.
- **gloriachen0816/casmi26-agreetower-0522**: the same plus the overlay's evidence scale 1.35 -> 1.0. **panyizhouhahaha/casmi26-0-521-fuse75-as355**: weights .75, budgets 3,000 s, and a new last cell "forward consensus leader correction". **mizeroluckygall/…leader-locked** and **alexchilton/…79-arms**: the leader held at weights .5.
- **jaxa623/casmi26-lb-0-522-when-should-r3-overtake-r2** (.522): a last rule that lets rank 3 overtake rank 2 on catalogue evidence (PubMed and substance counts) after the forward fusion. One such swap is worth .0013 on the public split.
- **dennis6886/casmi26-candidate-rank-stability** was changed again (a "same-formula runner-up confirmed by independent spectrum evidence" cell); still no score on the page.
- **Flags.** No ozertuu source and no `nakhun/casmi26-extlib2` mount in the seven notebooks read. Nothing of them was run.
- **Use.** The tower switch is the public cell's own option and is read on our chain tonight (N2VEA2RDFM2, N2VEA2RK32DFM2). The forward settings are not: our N2VEF1LM2 (weights 1.0 / 1.0, rank 1 held) read .517 against .517 for the plain re-rank. The GLACIER switch is still unbuilt on our chain. The rank-3 / rank-2 rule is not ported (a few .0013 steps at most).

## 2026-12-06 09:30 UTC: the public .524 rule (late re-rankers only outside the weak group) and a public .526 (EXP031 day 20; read as text; `CASMI_Experiment_031/public_1206`)

Board at 09:26 UTC: 6,964 teams; rank 1 .575, rank 5 .554, rank 10 .549, rank 20 .540, rank 50 .532, rank 100 .526, rank 150 .525, ranks 200 to 500 .524. Our N2VEA2RK32DFM2 reads .523: 604 teams above, 453 of them at .524.

- **omerfarukmerey/casmi26-lb-0-524-rerank-only-where-it-helps** (.524; notebook sha256 bc7284ff…ee6f; the two public .521 notebooks merged + three cells). A copy of the lists is saved before the late re-rankers (formula-consensus overlay, analog rank-2 insert, ICEBERG + GLACIER fusion); at the end every molecule of the *weak* group gets its list back from that copy. Weak = the virtual tier's 'restpos' stratum: best library cosine below 0.825, the external-library stage left rank 1 alone, positive spectra only. The author's board readings on one base: merged base .521; inserts below rank 1 in weak lists .517 and .518; a rank-1 restore on all molecules .521; the weak-group undo .524. The author's reading of the tier author's probes: in weak lists the answer is first or missing, elsewhere rank 2 holds about a tenth of the score, so re-ordering weak lists can only lose.
- **Many forks at .524** within a day (xuchentao strat, jnliang e158b verbatim, mobeenfatimah, dovydigital, xinghe0124, mraz1006, easonyanyan …) and ablations without readings: kozykappa/casmi26-lb-0-52x-weak-group-stage-ablation (forward weights .65 on it), mileswang070808 (only the forward fusion undone; the library threshold at 0.85), dfenglei (the mirror group), rishabhbafna (skip weak simulations, hold the leader).
- **jnliang/casmi-e160-0524-strat-keep1-6p-h1n1** (says .526): the .524 notebook + the leader held in the forward fusion + four scorer models its author published on 12-05 (datasets jnliang/casmi26-scorer-v7-crossphys, -v9-fwdfrag, -v10-fwdfrag, -v11-isomercross, marked CC0) added to the ICEBERG + GLACIER fusion with fixed weights, also for negative-mode molecules, and GLACIER input 'H1N1'. Training data of the four models: not stated beyond the notebook's text. Not ported.
- **romantamrazov/casmi-2026-spectral-parallax**: the .524 notebook + one more last cell (a mass and identity based selection among the first ranks, `SP524_*`); no reading on the page.
- **Flags.** One notebook in Kaggle's score order is ozertuu's ('0.524+ … dual-neural & physical isomer'): not pulled, not read, never run. No `nakhun/casmi26-extlib2` mount in the seven notebooks read. Nothing of them was run.
- **Use.** The weak-group rule is ported today as `strat_port.py` (the public helper verbatim, the chain's own backups as the snapshot) and goes on both tracks on 12-07. The four new scorer models are not used: their training data cannot be checked against the no-NIST rule in the time left.

## 2026-12-06 18:05 UTC: evening survey before the 12-07 push (EXP031 day 20; read as text; `CASMI_Experiment_031/public_1206b`)

Board: 6,995 teams; rank 1 .575, rank 5 .556, rank 10 .550, rank 20 .542, rank 50 .533, rank 100 .527, rank 150 .526, rank 200 .525, ranks 300-700 .524, rank 1,000 .522. 841 teams above our .523; 612 at .524; 229 above .524; 113 above .526.

- **kozykappa/casmi26-6-scorer-fusion-analog-neighbours-12** (run 14:31 UTC). Its own header: jnliang's .526 notebook (weak-group rule + leader held in the forward fusion + six-scorer fusion) "with one change: analog channel TOP_NEIGHBOURS 8 -> 12 (yunlong's v111 knob, +0.001 on three bases)". No reading of its own yet (the author's team stands at .524). Agrees with our own reading: 32 parents +.001 (N2VEA2K32DFM2 .523 against .522). Not ported: it carries the four jnliang scorer models whose training data is not documented.
- **guiwuer/casmi26-kz532-dreamsunion** and **-kz530-dreamsfuse2** (run 10:18 / 08:16 UTC, no votes). A last cell re-orders each list with a DreaMS embedding of the query spectra (pretrained DreaMS checkpoint -> adapter -> cosine against precomputed molecule vectors, rank fusion with the chain order, and up to 25 structures of the precursor-mass window may enter the list). Inputs: `n10705013/casmi26-align-weights-1011`, `n10705013/casmi26-align-train-inputs-1014`. **The numbers in the titles are experiment labels, not scores**: the author's team stands at .522 (rank 1,125, last submission 06:40 UTC, before these notebooks ran) and the team of the weights' author at .511. No reading exists. Not ported, and not usable as it is: the training data of the adapter and of the DreaMS embedding checkpoint is not documented in the notebook (the no-NIST rule cannot be checked), and the cell loads both checkpoints as pickles.
- **mileswang070808/casmi26-strat-icegl-only-undo-weak-group**: the .524 notebook with the other snapshot (only the ICEBERG + GLACIER fusion undone in the weak group). Its text is the original's; no reading of its own. Our N2VEA2TRK32DFSFM2 (12-07) reads that arm on our chain.
- xinghe0124 (team .524) published a series of single-switch arms on the .524 notebook (v131-v143: hcov, preicegl2, fuselock, fusegate, iceonlygate, nohv, vtkmax0). No readings in the texts; the team's best is the base's .524, so none of them is known to gain.
- An ozertuu '0.524+' notebook is listed again. Not pulled (standing rule).

Reading: nothing public above .526, and the +.002 above the rule is the notebook we do not port. The 12-07 list is unchanged.

## 2026-12-07 03:45 UTC: night survey after the 12-07 push (EXP031 day 21; read as text; `CASMI_Experiment_031/public_1207a`)

Board at 03:42 UTC: 7,025 teams; rank 1 .575, rank 5 .556, rank 10 .552, rank 20 .541, rank 50 .533, rank 100 .528, rank 150 .527, ranks 200-300 .526, rank 500 .525, ranks 700-1,000 .524. Our .523 stands at position 1,041 (1,018 teams above: 515 at .524, 52 at .525, 286 at .526, 57 at .527, about 108 higher). The .526 notebook spread overnight.

- **alexchilton/casmi26-0-526-what-moved-the-board-79-arms** (run 02:06 UTC; team .526). jnliang's .526 notebook unchanged, plus the author's whole submission record: 230 scores and 79 one-knob arms, each with its submission id. What it says about the last steps, on public bases: the weak-group rule +.002 (.522 -> .524, omerfarukmerey's notebook verbatim); the four extra trained scorers in the isomer fusion +.002 (.524 -> .526); the rank-1 lock of the isomer fusion on top of the weak-group rule .523, −.001 (the lock gave +.001 without the rule; "guards on top of guards did not add"); the lock extended to ranks 1-2 .522, tie; a rank 2 / 3 swap rule (jaxa623 Pair23) on top of the lock .522, tie; the GLACIER input switch on the .522 code .522, tie (our N2VEA2DFNM2: tie as well); AN2 with AS355 .521, tie with either alone; a public `analog_ranker4` in place of ranker3 .520, tie. A verbatim copy of dennis6886's parent-spectrum notebook read .497 twice against .515 on its page: that notebook drops late stages by wall clock. Of the 79 arms 5 gained more than +.002, 28 tied, 42 fell.
- **banany338/casmi26-0-522-explained-ice-gl-rank-1-lock** (team .526): a readable copy of the best public code with a version table. It names a public .527: kozykappa's notebook = the .526 code with 12 analog parents instead of 8 (the change we hold as 32 parents).
- **rishabhbafnaiiitd/casmi26-skip-weak-sims-guard-the-leader** (team .524; v10 read .524 = its base). Three changes on the .524 code: the weak group computed once before the late steps; ICEBERG / GLACIER simulate the non-weak molecules only (the rule discards their output for the weak ones, and two thirds of the simulator load go away); a leader correction outside the weak group (a rank-2 or rank-3 isomer goes to rank 1 only when ICEBERG and GLACIER both pick it with a margin and no library spectrum matches well). v11 adds a collision-energy-matched library search for weak molecules; no reading yet.
- The four jnliang scorer datasets behind the .526 / .527 notebooks (`casmi26-scorer-v7-crossphys`, `-v9-fwdfrag`, `-v10-fwdfrag`, `-v11-isomercross`, helpers `-v7-xinst`) still carry no description: licence field CC0-1.0, training data not stated, checkpoints are pickled `.pt` files. Checked through the dataset metadata at 03:50 UTC. They stay unused (the no-NIST rule cannot be checked).
- The 'oz526' series (ezberch, hanzalatafzeel23, coder057, adityaraj0612, shalukumari456) and the new ozertuu '0.524+' notebook: not pulled (standing rule).

Reading: every public score above .524 runs on the four undocumented scorers; without them the public ceiling is the weak-group rule (.524) plus the wider parent set (+.001), which is what tonight's N2VEA2TRK32DFSDM2 reads on our chain. Public evidence that fits our own plan: the isomer re-order gains where it also covers negative-mode queries; a rank-1 lock on top of the rule loses.

## 2026-12-08 07:55 UTC: the public board moves to .531 on a rank-1 swap by the four undocumented scorers (EXP031 day 22; read as text, nothing run; scratch copies only)

Board at 07:50 UTC: 7,109 teams; rank 1 .578, rank 10 .552, rank 20 .546, rank 50 .537, rank 100 .533, ranks 200-700 .531 (592 teams at exactly .531), rank 1,000 .527, rank 1,200 .526, rank 1,500 .524. Ours .523: 1,527 teams above.

- **sanpier/casmi26-lb-0-531-neural-rank-1-swap** (team .531, 225 votes; forks by ozertuu, mizeroluckygall, ferchichiwassim and many '531' copies). The .527 code (v66ag + overlay + AN2 + six-scorer fusion + STRAT + 12 analog neighbours) with one new last cell: on the lists where ICEBERG and GLACIER scored nothing (negative mode, an adduct they cannot simulate, over budget) and without a good library match (< 0.825), a same-formula candidate that ALL FOUR jnliang neural scorers (V10, V9, V7 CrossPhys, V11) score above the leader takes rank 1 and the old leader goes to rank 2; at most 15 lists, those with the largest agreed margin (min over the four scorers of the z-score difference). +.004 on the public part (about one molecule).
- **banany338/casmi26-0-531-explained-small-experiments**: a readable copy; its version 1 raises the cap from 15 to 20 lists (reading pending).
- Mounted by both: the five jnliang scorer datasets (descriptions still empty at 07:55 UTC: licence field CC0-1.0, no training data stated, pickled `.pt` files), `sanpier/casmi-spectrum-model-v1` (Apache-2.0, files of 2026-10-23), `sanpier/catalogue-experiment-saner` (CC0-1.0), the kernel output `popwenman/casmi26-scorer-train-v80`.

Reading: every public score above .524 still runs on the four undocumented scorers, now also for the rank-1 decision. They stay unused (the no-NIST rule cannot be checked; user steer of 12-07: stay out of the herd). Not ported. Our own evidence in the same group of molecules is the Mirror: it is worth +.004 to +.005 in four matched pairs (12-08 twins: .518 vs .523 and .511 vs .515), and as a third model of the last re-rank with rank 1 free it read −.001 (N2VEFXM2, 12-03), so a swap rule on the Mirror alone has no fresh evidence behind it.

## 2026-12-12 07:40 UTC: the public .532 step (ranks 2-25 fusion of twelve scorers) and the board two days before the deadline (EXP031 day 27; read as text, nothing run; scratch copies only)

Board at 07:32 UTC: 7,296 teams; rank 1 .591, rank 10 .561, rank 20 .552, rank 50 .545, rank 100 .539, rank 200 .535, rank 300 .534; 929 teams at .532 and 709 at .531; ours .523 with 2,305 teams above.

- **cosmorin, ".532 repro: Iter17 R2-25 KEEP1"** (read through two readable copies, `banany338/casmi26-0-532-explained-small-experiments` and `mizeroluckygall/casmi26-twelve-model-rank-2-25-fusion`): the .531 notebook plus one cell after the neural rank-1 swap. Eight scorers trained by cosmorin (dataset `cosmorin/casmi26-neon-3neural-scorers`, CC0-1.0) score the top 25 and are fused at 55 % with the four jnliang scorers at 45 % (0.75 z-score + 0.25 reciprocal-rank fusion); the fused score re-orders ranks 2-25 only, rank 1 is locked, lists with a library match of 0.80 or more are left alone. +.001 on the public part.
- The same copy records four one-line experiments on the .531 code: swap cap 15 -> 20 lists .531, library guard 0.825 -> 0.70 .531, 3 of 4 scorers agreeing .531, 3 of 4 with the cap at 40 lists .527 (−.004).
- Training data: the cosmorin dataset says "self-trained by cosmorin, with zero leakage from the competition test labels" and names no training spectra; the jnliang scorer datasets are still without a description (checked 07:38 UTC).

Reading: the step from .531 to .532 is one more fusion of scorers whose training data is not stated, on top of the four undocumented ones. Neither set is used (the no-NIST rule cannot be checked), and the step is not ported: +.001 is far inside the noise of the public part, and the user's steer of 12-07 is to stay out of this group. Nothing new in kind since 12-10.

## 2026-12-15 11:40 UTC: the post-close write-ups of the best teams (read as text from the forum and one public README; nothing run; scratch copies only; standings still preliminary, every number below is the author's own claim)

Base `https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/`. Test = 400 molecules, about 125 public and 275 private.

- **1st, MarvinTMB (topic 768119; code `github.com/CarsonBurke/casmi`, MIT, tag `v13-winning-submission`):** private .509, public .529 (public position 2,452). Every weight trained from scratch, no pretrained MS/MS weights; inference database PubChem + COCONUT + LOTUS. Four ideas named in the README: (1) validation that models cannot shortcut: disjoint splits plus a check that shuffling spectra across queries drops MRR to chance (popularity alone gets .248 within-formula MRR on CASMI 2022; dropping all 28 popularity features cost −.013 private); (2) three kinds of same-formula re-scorers (96.5 % of top-25 errors share the formula); (3) a de novo SMILES writer: 512 unguided samples per query ranked by log p(mol | spectrum) − log p(mol), "+.084 private from non-catalogue molecules alone"; (4) a final layer held to 29 parameters, one arm re-ordering inside a formula, one arm interleaving catalogue and de novo answers. Avoided on purpose: library-cosine shields, rank-1 locks, swap margins, ppm re-ordering, training-set-membership rules, NP-likeness overrides, a popularity term at ranking time. Investigated edits of known molecules and judged that they do not reach many of the test's natural products.
- **2nd, Ignis in Specu (768161):** private .486, public .551. Core = a generative model, spectrum encoder + Qwen3.5-0.8B writing formula then SMILES, trained on real spectra plus 29 M simulated spectra of 6 M structures; the simulator is GLACIER fine-tuned on the competition's timsTOF spectra. Development models never saw the held-out molecules or structures simulated because of them. Their fusion with the public notebook stack read public .569 and private .427; they dropped it three days before the deadline (assets without training code, NIST-derived rows in one library, and fitting to 125 molecules). All their fusions with the public stack scored .36-.45 private; all their own runs .46-.49.
- **6th, Kamil Machalica (768179):** private .455 (an unselected run .483). Own contrastive spectrum / structure encoder, two autoregressive SMILES writers (one conditioned on retrieved analogs), retrieved and generated lists ranked separately and then merged. Local validation with the answer present in and excluded from the search space. Their best public run (own re-rank on a public model, public .513) scored .359 private.
- **18th, chronoscop (768144):** private .438, public .443 (the smallest gap read). Five forward-model families trained from scratch on `train.parquet` (the first one: public .258 -> .355, their largest step), a learned ranker on out-of-fold evidence, a peak-level re-ranker. Structure-grouped folds mirroring the submission, external sets, pre-registered readings, the public board as a veto only. Their finding: 94 % of in-list class-2 losses are same-formula isomers.
- **Teams that started from the public .531 notebook and still finished in the top 100:** 63rd (768115, private .411): a local panel of 790 molecules from nine sources; Spearman with private +.962 for the local panel, −.572 for the public score, over 16 variants. 79th (768083, .405): the notebook's scores re-weighted by a conditional logit fitted on 800 held-out GNPS molecules. 85th (768182, .404; unselected .416).
- **Recurring statements:** the best private run was left unselected because of a slightly lower public score (6th, 85th, 63rd, topic 768066); pick the second submission for different errors, not for the second-best public score (6th, 85th); test classes about 16-17 % with library spectra, 32-45 % database-only, 39-50 % in no database (76th, 104th).

Reading against our record: (a) the two best teams got their margin from de novo generation for molecules in no database; we closed that line twice on weak generators read through the public board (EXP023 .010, EXP028 .000). (b) every team above trusted a labelled held-out panel over the public score; from 11-17 we judged by the public score alone. (c) the public chain's hand-set rules, which we ported, are what the winner avoided and what cost the second team .06 when fused. (d) a held-out panel of a few hundred molecules was enough to turn the public notebook from .370 into .40-.41 private.
