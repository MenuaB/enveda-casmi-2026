# CASMI26 public notebook survey (fetched 2026-10-06 ~14:20 UTC)

Competition: `enveda-CASMI26-molecule-id-mass-spectra`.

**What this survey covers**
- 417 public notebooks are attached to the competition (CLI listing). Scores come from the Kaggle search API field `best_public_score`, which is the best public LB over the notebook's linked submissions. That can be an older version than the current code; see §e.
- I pulled 170 notebooks and converted them to text. The pull covered:
  - every notebook with a score of .38 or more;
  - the top 45 by votes;
  - every notebook with a distinct approach (de novo, DreaMS, MIST, FIORA, own encoders, validation, EDA).

**Where the files are** (all under the scratchpad `notebooks/` folder)

| Content | Path |
|---|---|
| Raw notebooks | `src/` |
| Text conversions (markdown + code, no outputs) | `txt/` |
| Index of all 417 notebooks with scores | `index.json`, `merged.json` |
| Leaderboard CSV | `lb/` |
| Keyword matrix | `feature_matrix.txt` |

None of the pulled .ipynb files contain cell outputs. Every number below is either a measured public LB (index) or an author claim quoted from markdown or comments, and is labelled as one or the other.

---

## (a) Leaderboard snapshot (public LB, downloaded 2026-10-06 14:22 UTC)

**Size and counts**
- 2,630 teams on the board; 2,524 have a non-zero score.
- 309 teams are at or above .415, and 777 are at or above our .393.

**Score at selected ranks**

| Rank | Score |
|---|---|
| 1 | .473 |
| 5 | .443 |
| 10 | .437 |
| 25 | .429 |
| 50 | .425 |
| 100 | .422 |
| 200 | .417 |
| 300 | .415 |
| 500 | .410 |
| median | .328 |

**Top 30**

| # | Team | Score | Subs |
|---|---|---|---|
| 1 | pikachu (jzhpfn) | .473 | 78 |
| 2 | MarvinTMB | .466 | **11** |
| 3 | Nicolas Krusche | .443 | 45 |
| 4 | Sho Saga | .443 | 49 |
| 5 | Sls2 | .443 | 90 |
| 6 | Bertan Sezgin | .441 | 75 |
| 7 | Shehab Alshehabi | .441 | 67 |
| 8 | Oliver Ford | .440 | 53 |
| 9 | chopper | .440 | 28 |
| 10 | Arsokan (incl. **huseyinemreaksoy**, author of the public .421) | .437 | 31 |
| 11 | Randy | .435 | 59 |
| 12 | Xolotl (xolotlmictlan, has public R32 notebooks) | .435 | 102 |
| 13 | Baligh | .435 | |
| 14 | Netram Faran | .432 | |
| 15 | Alex #2 | .432 | |
| 16 | Arun Kumar Pucha | .432 | |
| 17 | RUBlevka (kratosyan) | .432 | |
| 18 | Gustavo Mota | .431 | |
| 19 | Faraz92 | .431 | |
| 20 | Shizuku | .431 | |
| 21 | m.ohki7 | .431 | |
| 22 | LeeVvin | .430 | |
| 23 | yuki0731 | .430 | |
| 24 | Musa Tur Farazi | .429 | |
| 25 | HowardLeeTW | .429 | |
| 26 | yogesh | .428 | |
| 27 | Naoism | .428 | |
| 28 | pjmathematician | .428 | |
| 29 | CHU1PC | .427 | |
| 30 | Santiago Maniches | .427 | |

**Score clusters that match public notebooks** (number of teams at exactly that score)

| Score | Teams | Matching public notebook |
|---|---|---|
| .425 | 51 | bobthebot V18. Many teams reproduce it, so .425 looks reproducible. |
| .417 | 98 | V44 / evgendvorkin / lszlst b421 |
| .413 | 68 | v28 / gengsr |
| .411 | 91 | v29 reruns |
| .409 | 36 | huseyin v4b |
| .328 | 107 | |
| .341 | 51 | two-ranker W088 |

**Bands**
- 66 teams sit in [.425, .43).
- 14 teams sit in [.43, .44).
- 9 teams are at .44 or above.

**Private scores of public-notebook authors** (rank, best score)
- wangpenghua: .423 (#97)
- lehau007: .426 (#35)
- huaiansun: .426 (#38)
- uninhibitedscholar: .425
- yufotest: .421
- kitopl: .421
- thakurmeenukumari: .420
- Nobody in the top 9 has a public notebook in the competition.

---

## (b) Notebook table: important notebooks

Abbreviations used in the table:
- **E1** = Özer v4 engine: FPNet A or full1, 711k pool (COCONUT + train), class-3 generation, 160-feature 4-booster LightGBM.
- **E2** = two-ranker engine from prvsiyan, megayak and Seyit: FP models v2, COCONUT + ChEBI/LIPID MAPS, analog propagation, MetFrag-lite, HGB rankers fitted at runtime.
- **PC** = PubChem-only channel: 105.9M structures, ±10 ppm, FPNet A+B, gated slot merge.
- **poolpop** = pool-popularity re-rank, log1p(SID) + log1p(PMID).
- **pcpop** = PubChem-list popularity prior.
- **RRF** = 1/(3+r1) + 0.6/(3+r2).

"Image" is from the `docker_image` field in kernel-metadata:
- `dafd4c` = pinned Python 3.12 image.
- `37c64f` = BYOD image that is also Python 3.12. This is an inference: ozertuu asserts 3.12 on it and still scores.
- `2757e0` = Python 3.13 image.

| Ref | Public (measured) | Claimed | Last run | Image | Lineage | Key components / what is new |
|---|---|---|---|---|---|---|
| [bobthebot369/enveda-casmi-2026-v18-sovereign-zenith](https://www.kaggle.com/code/bobthebot369/enveda-casmi-2026-v18-sovereign-zenith) | **.425** | "verified 0.421 architecture" | 10-05 | 3.13 | lszlst b421 plus 3 edits | v29 recipe with: cp313 rdkit fix (dataset `eveliaveldrine/rdkit-wheels`), **base-list ICEBERG off**, **post-fusion ICE off (GLACIER only)**, and PubChem promotion to rank 1 if `(S>6 & pop>=5) OR rel>250`. The DreaMS tail is dead code (NameError). |
| [huseyinemreaksoy/casmi26-v4n-fusion-pubchem-on-public-0-421](https://www.kaggle.com/code/huseyinemreaksoy/casmi26-v4n-fusion-pubchem-on-public-0-421) | **.421** | .420 (v1) | 10-05 | 3.12 (37c64f) | Seyit .399, then own .409 | **PubChem join**: 50 PubChem proposals are injected into E1's LightGBM when lib_max < 0.7. Also: poolpop μ = 0.25, no pcpop, ICE/GL off for library hits, FRAG "gap" re-score, GLACIER on all adducts. No cp313 fix. |
| [evgendvorkin/enveda-casmi-2026](https://www.kaggle.com/code/evgendvorkin/enveda-casmi-2026) | .417 | .417 | 10-04 | 3.12 | bobthebot V10, matterhorn supernext, imranarif V43/V44 | E2 "pair-tail": an LGBM LambdaRank fitted at runtime on megayak's simulated rows, blended 0.15 into E2 ranks 2 and below. No pcpop. ICE budget 300 s. |
| [imranarif536/casmi26-v44-pairtail-locked-top1](https://www.kaggle.com/code/imranarif536/casmi26-v44-pairtail-locked-top1) | .417 | | 10-03 | 3.12 | V43 | Same as above, plus a **hardcoded 400-entry top-1 dict built from the placeholder test** (a non-method; see §c). |
| [lszlst/casmi26-b421](https://www.kaggle.com/code/lszlst/casmi26-b421) (b416, b423) | .417 (.417, .416) | | 10-05/06 | 3.13 | v29 | Working cp313 fix + BASE_ICE=False + CELL19_ICE=False + promotion S>6 & pop≥5. Full changelog in §c. |
| [flexonafft/casmi26-public-baseline-adaptation-experiments](https://www.kaggle.com/code/flexonafft/casmi26-public-baseline-adaptation-experiments) | .415 | | 10-06 | 3.12 | v29, own .411 run | `ICE_CHUNKS=0` (ICE off), GLACIER limited to 9 chunks, V18 dual promotion. |
| [wangpenghua/casmi26-v29-fusion-pop-glmh](https://www.kaggle.com/code/wangpenghua/casmi26-v29-fusion-pop-glmh) | .415 | | 10-02 | 3.12 (dafd4c) | v28 | Our reference recipe. |
| [uninhibitedscholar/enveda-wang-v29-v1-image-test-20261003](https://www.kaggle.com/code/uninhibitedscholar/enveda-wang-v29-v1-image-test-20261003) | .411 | | 10-04 | 3.12 | v29 verbatim | **A v29 run with public popularity arrays on the pinned 3.12 image scored .411.** |
| [gengsr/casmi26-fusion-glacier-mh-lb-0-413](https://www.kaggle.com/code/gengsr/casmi26-fusion-glacier-mh-lb-0-413) (= qiaoxinang) | .413 | | 10-03 | 3.12 | huseyin .409 | Adds GLACIER on [M+H]+ only (+0.004). |
| [lehau007 v26–v32](https://www.kaggle.com/code/lehau007/casmi26-sota-v32-fiora-tri-forward-0420) | .403–.413 | titles say 0413–0420 (targets, not scores) | 10-04/05 | 3.12 | gengsr | Variants tried: FILL_25, pair-tail, extlib bonus (`takumuhata/casmi26-extlib`), consensus shield, **FIORA third forward model** (`ahmedberatozer/casmi26-fiora-os-v1`). None of these improved the score. |
| [nursrijan/forensics-lab-dual-shield-two-ranker-sota](https://www.kaggle.com/code/nursrijan/forensics-lab-dual-shield-two-ranker-sota) | .411 | "target 0.422–0.435+" | 10-06 | | lehau v32 + champion dict | FIORA, extlib |
| [remagen/casmi26-v29-pairtail-xgb](https://www.kaggle.com/code/remagen/casmi26-v29-pairtail-xgb) | .411 | | 10-06 | | lehau v29 | XGBRanker pairwise in place of HGB for the PV ranker. May have fallen back to HGB. |
| [dmitriigluzdov/casmi-26-from-spectra-to-structures](https://www.kaggle.com/code/dmitriigluzdov/casmi-26-from-spectra-to-structures) | .410 | | 10-06 | | many | Documentation-grade notebook: identity-disjoint folds, NP panel, popularity dataset (36k PubChem delta), PubChem join, FPNet A only, forward λ 0.5. Full LB log (§c). |
| [huseyinemreaksoy/casmi26-sub-v4b-0-409-on-the-public](https://www.kaggle.com/code/huseyinemreaksoy/casmi26-sub-v4b-0-409-on-the-public) | .409 | | 10-02 | 3.12 | Seyit .399 | `fusion_core` framework: POP_MU .25, FRAG gap, ICE/GL off for library hits. |
| [ozertuu/casmi26-v9-hybrid-sota](https://www.kaggle.com/code/ozertuu/casmi26-v9-hybrid-sota) | .407 | | 10-05 | 3.12 | v29 | Library protection ≥0.90, coverage-mask re-rank, μ .10, max(ppm, 0.01 Da) window, official-key dedup. |
| [rajrajak99 apex v100–v165](https://www.kaggle.com/code/rajrajak99/casmi26-apex-v115-dreams-foundation) | .382–.407 | | 10-04/06 | | huseyin .409/.421 | DreaMS (Enveda180/MassSpecGym kNN) RRF tail: no gain. Alternative cp313 fix using runtime rdkit 2026.03 (`--any-rdkit`). |
| [matterhorn3838/evenda-casmi-inferencesupernext](https://www.kaggle.com/code/matterhorn3838/evenda-casmi-inferencesupernext) | .405 | | 10-01 | 3.12 | v29 without the V17 patch (no pcpop) | |
| [haideptry/casmi26-sota-mass-dreams-champion](https://www.kaggle.com/code/haideptry/casmi26-sota-mass-dreams-champion) | .404 | | 10-04 | | V44 | DreaMS 3-way RRF: −0.013 vs parent |
| [seyitkaangunes/casmi26-v4n-engine-fusion-union-lb-0-399](https://www.kaggle.com/code/seyitkaangunes/casmi26-v4n-engine-fusion-union-lb-0-399) | .399 | | 09-30 | 3.12 | Özer v4n | **Origin of E2 + RRF fusion + forward models on the union** |
| [ahmedberatozer/casmi26-v4q-inference](https://www.kaggle.com/code/ahmedberatozer/casmi26-v4q-inference) (v4f–v4n) | .399 (.362–.384) | | 09-30 | 3.12 | own | **Origin of E1, PC tier, ICE/GL packaging.** FPNet training code is not public. |
| [haideptry/0-350-casmi-2026-v32-ensemble](https://www.kaggle.com/code/haideptry/0-350-casmi-2026-v32-ensemble) | .397 | "0.411–0.425+" | 10-06 | | evgendvorkin | DreaMS tail, ICE disabled |
| [denpugovkin/casmi-2026-protected-bio-db-tail](https://www.kaggle.com/code/denpugovkin/casmi-2026-protected-bio-db-tail) | .347 | | 10-02 | | W088 | Curated PubChemLite (90,816 structures, annotation ≥2), GLACIER [M+H]+ protected. |
| [prvsiyan/analog-propagation-casmi-2026-baseline](https://www.kaggle.com/code/prvsiyan/analog-propagation-casmi-2026-baseline) | .335 | | 09-21 | | | **Origin of FP models v2 (training script embedded), ranker features, COCONUT/ChEBI datasets, class-share calibration** |
| [megayak/casmi26-two-rankers-one-engine](https://www.kaggle.com/code/megayak/casmi26-two-rankers-one-engine) | .337 | | 09-17 | | prvsiyan | Simulated ranker rows (2,250 molecules × class 1/2) |
| [tamerlanomralinov/casmi-tamerlan-baseline](https://www.kaggle.com/code/tamerlanomralinov/casmi-tamerlan-baseline) (+ stage2-class3-sim) | .346 | | 09-29 | | W088 | 40 NP reaction-SMARTS class-3 generator: +0.005, within noise |
| [alexchilton/casmi26-mist-blend-msbuddy-v65](https://www.kaggle.com/code/alexchilton/casmi26-mist-blend-msbuddy-v65) (+ franciscoangulo v60/v62) | .334 | | 09-22 | | own .342 | MIST (MassSpecGym checkpoint) + msbuddy formula, z-blend w = 0.3: −0.008 on the LB |
| [alexchilton/casmi26-genll-tail-v58](https://www.kaggle.com/code/alexchilton/casmi26-genll-tail-v58) | .341 | | 09-21 | | | BRICS class-3 tail scored by FPNet log-likelihood: null |
| [inversion/casmi-denovo-tutorial-notebook](https://www.kaggle.com/code/inversion/casmi-denovo-tutorial-notebook) | (0 / none) | host tutorial; reported 0.000 by denpugovkin | 09-14 | | host | Encoder–decoder transformer (6+6 layers, d = 768, BPE SMILES), trained on 200k non-enveda-180 spectra for 1 epoch |
| [hengck23/dreams-structure-from-spectrum-retrival-demo](https://www.kaggle.com/code/hengck23/dreams-structure-from-spectrum-retrival-demo) | none | | 10-01 | | | DreaMS embeddings + MassSpecGym kNN demo. Dataset `hengck23/hengck23-dreams-enveda-casmi26`. |
| [skomuro/casmi26-silent-failures-in-the-public-pipeline](https://www.kaggle.com/code/skomuro/casmi26-silent-failures-in-the-public-pipeline) | none | | 10-05 | | | **Diagnosis of the cp313 ICEBERG failure**, coverage holes, promotion LB table, CPU timings |
| [senanuretin/casmi26-a-bigger-candidate-pool-lowered-my-score](https://www.kaggle.com/code/senanuretin/casmi26-a-bigger-candidate-pool-lowered-my-score) (+ "ranker learns how you built the pool") | none | | 09-26 | | | **The only validation reported to track the LB in direction** (V-real) |
| [kratosyan/casmi-2026-five-data-facts-that-break-validation](https://www.kaggle.com/code/kratosyan/casmi-2026-five-data-facts-that-break-validation) | none | | 10-03 | | | Placeholder test = enveda-180 copies; key pitfalls (author is in the #17 team) |
| [dariushafshar/*](https://www.kaggle.com/code/dariushafshar/casmi26-rank-10-to-bronze-is-2-8-standard-errors) (6 notebooks) | none | | 09-16..22 | | | LB standard error, ppm window, tie order, key changes, decoy cost |

The full list of 86 notebooks scoring .38 or more, with flags, is in Appendix A.

---

## (c) Technical notes on the important notebooks (all ablations are author claims unless marked "measured")

### c1. The reproduction gap (.393 vs .415): diagnosis
- **skomuro** found that Kaggle's Python 3.13 image cannot install the cp312 RDKit wheel bundled inside `ahmedberatozer/casmi26-iceberg` and `casmi26-glacier`.
  - The log shows `rdkit-2025.3.6-cp312-...whl is not a supported wheel` and then `ICE FAILED -> ranker order kept` / `GL FAILED`.
  - The pipeline fails open, so the run still finishes and writes a submission.
  - skomuro: "A public v29 re-run that we measured scored **0.393** against the author's stated **0.415**."
- **Independent .393 results on the 3.13 image or with dead simulators:**
  - lszlst b415c (its fix was broken: `glob('/kaggle/input/**/…')` without `recursive=True`).
  - royalacecat b415c-gpu-repro.
  - dmitriigluzdov v22 ("public v29 config … 0.393"; he attributes it to public popularity arrays, but the image explanation fits better).
- **v29 on the pinned 3.12 image with Gluzdov's public popularity arrays scored .411** (uninhibitedscholar, submission #56792520, "Kaggle's pinned Python 3.12 image and GPU").
  - So the private popularity arrays are worth at most about .004, which is within noise.
  - The image/ICE failure explains most of the .022.
- **Action for us:** grep our .393 run log for `is not a supported wheel` and `ICE FAILED`/`GL FAILED`. Check the `docker_image` in our kernel metadata. 3.12 = `kaggle-images/python@sha256:dafd4c…` or `kaggle-private-byod@sha256:37c64f…`; 3.13 = `kaggle-private-byod@sha256:2757e0…`.

### c2. lszlst (Sutee) series on the 3.13 image (measured, single submissions each)

| Version | Change | LB |
|---|---|---|
| base415 | v29 copy, simulators dead | .378 (a comment says .374) |
| b415c | cp313 preseed, but the non-recursive glob means it **does not run**, so both simulators are dead | .393 |
| b416 | Glob fixed. The site marker mismatch leaves ICE failing while **GLACIER runs**. Adds promotion `S>6 & pop>=5` | **.417** |
| b417 | b415c-style broken fix + promotion | .378 |
| b418 | Fix fully working: ICE + GL both healthy, no promotion | .393 |
| b419 | b418 + promotion | .393 |
| b420 | `BASE_ICE=False`: no ICE/GL re-rank on the E1 base list | .402 |
| b421 | `CELL19_ICE=False`: the post-fusion re-rank uses `z(RRF)+1.0·z(GLACIER)` only | **.417** |
| b422 / b423 / b424 | E2 `pv.py MZ_TOL` 0.003 / 0.005 / 0.020 (default 0.01) | .409 / .416 / unscored |

**Reading of the series**
- On 3.13, a working ICEBERG *hurts*: .393 → .402 → .417 as ICE is removed from the base list and then from the fused list.
- The promotion rule alone is about 0 (b418 → b419).
- Sutee's own b416/b417 comment ("promotion worth ≥+0.024") assumed ICE was alive in b415c. The b418 comment shows it was not, so that claim is wrong.
- flexonafft (3.12 image) independently ran ICE off (`ICE_CHUNKS=0`) with GLACIER-only on 9 chunks plus dual promotion, and got .415, the same as v29. So **on either image, ICEBERG adds about nothing once E2 fusion and GLACIER [M+H]+ are present.**
- This contradicts v29's own table ("Switching ICEBERG off for the main list −0.013") and Wang v20 (BASE_ICE off: .380 → .367). Those were measured before fusion existed (v19/v20 era).

### c3. bobthebot369 V18 (.425): exactly what changed from b421 (.417)
- **Promotion trigger** becomes `(S>6.0 and pop_top>=5.0) or rel>250.0`, with `rel = fz_top − best_pool_fz` (raw FPNet logit margin). If `best_pool_fz` is NaN, rel = 1e9 and promotion always fires. This applies only when lib_max < 0.9.
  - This is skomuro's "popularity OR structure margin" idea. skomuro measured +0.004 (.399 → .403) on a different base.
- `--any-rdkit` passed to both runners.
- A fallback glob for any cp313 rdkit wheel.
- cp313 wheel from `eveliaveldrine/rdkit-wheels`.
- DreaMS "tail" from `hengck23-dreams-enveda-casmi26`: **dead code** (`Path` is never imported, so NameError is caught) and could only fill lists shorter than 25 anyway.
- **Unchanged:** RRF α 0.6 / K 3 / n 40, poolpop μ .15, pcpop λ .25 / union 200, GL_LAM 1.0 [M+H]+ only, budgets 5400/4000.
- **Measured: +0.008 over b421.** That is inside the ±0.03 public SE, but 51 teams sit at exactly .425, which suggests it reproduces.
- Caveats:
  - matterhorn3838 "nextgen" has *identical code* and shows .381. The best_public_score may belong to an older version.
  - goodjane/chem-v3-1 is an unscored copy.

### c4. huseyinemreaksoy .421: PubChem join (3.12 image, no cp313 fix)
Author table (verbatim):

| Step | Change | Config | LB |
|---|---|---|---|
| 0 | reference (Seyit .399) | defaults | 0.399 |
| 1 | pool popularity + fragment re-score where ICEBERG cannot score | `POP_MU=0.15, FRAG_LAM=0.5, FRAG_MODE='gap'` | 0.404 |
| 2 | ICE/GL off for library hits | `ICE_LAM_LIB=0, GL_LAM_LIB=0` | 0.404 |
| 3 | stronger popularity | `POP_MU=0.25` | 0.409 |
| 4 | **PubChem join**: PubChem-only candidates ranked by the main engine | `PC_JOIN_N=50, PC_JOIN_MAX_LIB=0.7` | **0.420** |

**How the join works**
- When lib_max < 0.7, the top 50 PubChem-only proposals are built into full candidate records and appended to E1's candidate set, then scored by the same public LightGBM (160 features).
- Injected rows are placed last so the stable-tie rank features favour pool rows.
- pcpop is turned off because the join needs raw f·z order.

**What did not work (author)**
- FRAG on every molecule: 0.390.
- pcpop with the public arrays: 0.393–0.405.
- Tie handling, fusion gate, GLACIER [M+H]+ only: 0.405–0.408.

**Other**
- Optional `surrogate.py` scores [M+NH4]+ and water-loss adducts as [M+H]+ for ICEBERG ("in-group MRR 0.34 vs 0.33, n=18"). It is off.
- `fold-safe-fpnet` is only used in validation mode, which is off.
- **This join (+0.011) is the largest single measured step after fusion. It has not been combined with the GLACIER-only / promotion recipe of V18 in any public notebook.** That combination is an obvious next experiment.

### c5. Dmitrii Gluzdov (.410): LB log and validation infrastructure
Appendix LB table (verbatim; .393 = his copy of the public v29 config):

| Version | Change | Public |
|---|---|---|
| 33 | v31 method | 0.410 |
| 32 | v24 + fingerprint model D (DreaMS-based) in PubChem channel | 0.405 |
| 31 | v24 + fragment re-score for molecules without ICEBERG | **0.410** |
| 30 | v24 with engine weight 0.3 in RRF | 0.404 |
| 29 | v24 without popularity prior in PubChem channel | 0.404 |
| 27 | v24 with forward weight 0.25 on fused list | 0.398 |
| 26 | v24 with popularity 0.25 in main list | 0.405 |
| 25 | v24 + popularity re-order of Engine 2 list (0.1) | 0.395 |
| 24 | v21 with GLACIER [M+H]+ only | 0.406 |
| 23 | v22 with fusion limited to lib_max<0.9 | 0.393 |
| 22 | public v29 config (unit forward weights, full1, fuse all, GL [M+H]+) | 0.393 |
| 21 | v19 merge + 0.5 forward weights + fusion for lib_max<0.9 | 0.401 |
| 20 | + promotion of documented PubChem proposals, unit forward weights | 0.374 |
| 19 | + deeper PubChem screen and popularity prior | 0.386 |
| 18 | + GLACIER (v4h) | 0.373 |
| 17 | v4g + PubChem + ICEBERG | 0.366 |

**Infrastructure**
- Identity-disjoint folds (`dmitriigluzdov/casmi26-identity-disjoint-validation-folds`): identity = scorer key OR stored key; there is also a scaffold-grouped variant.
- NP panel benchmark with three scenarios: "panel hidden", "in pool, no reference", "pool removal".
- Popularity arrays come from the PubChem CID-SID and CID-PMID files, plus a 36,303-structure PubChem delta (2026-09-27).

**Panel numbers (author)**
- FPNet A: top-1 42% / top-25 95% on panel NPs, versus 89% top-1 on training queries.
- The promotion rule takes the panel from 0.519 to 0.718, but the LB went .386 → .374.

**Validation stance**
- He says explicitly that his validation is a "development proxy, not a clean estimate" and does **not** track the LB.

**Trained models**
- None trained in the notebook.

**MassSpecGym**
- 99.7% of its IK14 blocks are already in train ("adds little new labelled chemistry").

### c6. Pair-tail / LambdaRank lineage (evgendvorkin .417, imranarif V43/V44)
- V43 (.402): runtime `LGBMRanker(objective="lambdarank", eval_at=(1,5,25), n_estimators=350, lr 0.035, leaves 31, min_child 80)` on `megayak/casmi26-simulated-ranker-rows/sim_rank_rows_fppair.npz`. Two models are sample-weighted 0.35 or 0.55 on class-1 rows. Routing: lib_max ≥ 0.9 → base, else pure LambdaRank.
- V44 (.417): `0.85·rank(base)+0.15·rank(pair)`, base top-1 kept. ICE budget is 300 s.
- **V44 also contains `_champion_top1`.** This is a 400-entry dict mapping visible placeholder molecule_ids to SMILES (verified locally: 396/400 are train IK14s matching the placeholder) and it forces rank 1.
  - On the hidden test it either crashes (V44 uses `dict[...]`), is skipped, or injects wrong answers.
  - evgendvorkin's current code removes it and still shows .417.
- evgendvorkin growth table (author): V10 .401 → V44 PairTail .417 (+0.016). The author attributes "+0.010–0.012" to pair-tail and "+0.004–0.006" to the lock and cleanup.
- Cross-check, measured in another lineage: lehau v29 added the same pair-tail to the .413 base and got .411 (−0.002). **Weak evidence that pair-tail helps.**

### c7. FIORA, extlib, consensus, DreaMS, ICE fine-tune (all measured null or negative)
- **FIORA** (`ahmedberatozer/casmi26-fiora-os-v1`, Orbitrap OS model, covers [M+H]+/[M−H]−/[M]±):
  - Integrated as `+0.5·z(FIORA)` in same-formula groups.
  - lehau v30 .413 → v32 .403. Confounded: ICE/GL budgets were cut in the same change.
- **extlib** (`takumuhata/casmi26-extlib`, about 200k "measured spectra" of undocumented provenance; only the metadata is used as an IK14 + adduct + ppm bonus of 0.05): ±0.
- **Consensus shield** (keep E1 top-1 if E1 and E2 agree or it is a library hit): −0.004.
- **DreaMS** (`hengck23/hengck23-dreams-enveda-casmi26`: MassSpecGym and Enveda180 embeddings, kNN):
  - haideptry v38 → v40 (3-way RRF): −0.004.
  - imranarif V42 tail: 0.
  - haideptry mass-dreams: −0.013 vs parent.
  - rajrajak99 v100–v130: ≤ base.
  - Gluzdov "model D" DreaMS-based FP in PC: −0.005.
  - prvsiyan, DreaMS as analog similarity: worse than entropy (0.113 vs 0.156 at n=130).
  - megayak: ties classical search on class 2.
- **ICEBERG fine-tune** (`ahmedberatozer/casmi26-ice-ft`, `inten.pt`; training data undocumented): used only in bobthebot V13/V14 (.381/.386 vs .409 base), confounded and probably with ICE dead anyway.

### c8. Where the learned components come from
- **prvsiyan FPNet** (`prvsiyan/casmi26-fp-models-v2`; the full training script is embedded in prvsiyan_analog-propagation):
  - Architecture: transformer d = 512, 6 layers, 8 heads, sinusoidal m/z embedding, inputs for adduct, instrument family, CE and mode.
  - Output: 6,930 bits (ECFP4 4096 ‖ ECFP6 4096 ‖ RDKitFP 2048 ‖ MACCS, frequency-filtered).
  - Loss: BCE + 64-way contrastive softmax over f·z with 63 decoys **from the same ±10 ppm pool window**.
  - Training: batch 256, lr 3e-4, `merge_p 0.6` (spectra of the same structure merged), peak dropout, intensity and m/z jitter.
  - Overfits quickly: held-out top-1 peaks at 0.457 at 12k steps and falls to 0.127 at 69k steps.
  - Author's Class-2 MRR: single-view 0.4799, merged-view 0.4896, matched pair 0.4904.
  - LB: the model pair beats merged-only by +0.019 (0.330 vs 0.311).
  - A cross-encoder over (z, f) failed in every variant (−0.007 to −0.18).
- **Özer FPNet** (`casmi26-v2/v3/v4b-models`, `fpnet-full1`):
  - 10,226 bits; inputs include `ce_known` and `n_merged`.
  - Molecule logit = 0.5·(mean per-spectrum + mean per-polarity merged).
  - "A/B" appear to be trained fold-wise with np-examples held out; "full1" includes them.
  - **Training code is not public.**
  - fpnet_full1 as the engine bank: −0.002 (Wang v22).
- **E1 LightGBM:** 160 features (fe_v4: derivation/class-3 priors, fragmentation 2.0, analog relations, "DreamsFP views"), trained on "sim1x" simulated rows (not public).
- **Pool:** 711k = COCONUT 2.0 (462k) ∪ train (275,810), deduplicated by IK14. The PubChem tier holds 105.9M.
- **No public notebook trains a competitive spectrum encoder from scratch.**
  - Host de novo transformer: 0.000.
  - denpugovkin CNN→2048 bits: 0.174.
  - Sylva peak-set transformers: about 0.22–0.24.
  - avikdas transformer + cosine: 0.14.
  - alexchilton: "My own fingerprint model beats a public one by 26.5% on fingerprint accuracy and *loses* by 0.1353 of MRR as a ranking channel."

### c9. Class-3 generation (all measured null or negative)

| Change | Result |
|---|---|
| Wang v25: wider generator (n_analog 20, 100/parent, 600 total, min_sim 0.2) | .380 → .356 (**−0.024**); v29 table also gives −0.024 |
| tamerlan: 40 NP reaction SMARTS on top-80 analogs | truth reachable for ~39% of class-3 *simulated* cases; LB +0.005 (noise) |
| alexchilton BRICS tail | 0.341 vs 0.342 |
| prvsiyan targeted derivatives | 0.337 → 0.335 |
| marcofpereira constitutional isomers | truth reached 1/60 |
| Özer E1 default "moderate" generation | no public on/off ablation |

### c10. Seyit .399: fusion origin (verbatim)
- On the v4g base: 0.366 → 0.382 (fusion) → 0.386 (forward models on the union).
- On v4n: 0.384 → **0.399**.
- Forward weight 2.0 gave 0.352. TOPN 100 made no change.
- doukanturan: attaching `prvsiyan/chebi-lipidmaps-casmi26` (BIO DB for E2) gave **+0.015** (.384 → .399/.400, identical code). This suggests E2 degrades silently without that dataset.

### c11. Test-composition and validation facts (consolidated)

**Official facts, as quoted by several notebooks**
- About 400 molecules, about 1,500 spectra, 1–16 spectra per molecule (median 3), 157–1,159 Da.
- All Bruker timsTOF.
- 10 adducts: `[M+H]+, [M+NH4]+, [M-H2O+H]+, [M-2H2O+H]+, [M+Na]+, [M+K]+, [M-H]-, [M-H2O-H]-, [M+CH2O2-H]-, [M+Cl]-`. The three water-loss adducts appear only in the hidden set.
- Collision energies 20/40/60 plus summed "20,40,60" spectra (about 20–25% of rows).
- Public LB ≈ 33% of molecules (about 130–132).

**Visible test.parquet is a placeholder**
- Verbatim enveda-180 copies: 1,213/1,213 spectra have a train copy with cosine ≥0.999 (kratosyan).
- Adducts in the placeholder: [M+H]+ 959, [M−H]− 193.

**Class shares are unofficial**

| Source | Class 1 | Class 2 | Class 3 |
|---|---|---|---|
| haideptry / skomuro | 16% | 45% | 39% (no derivation given) |
| prvsiyan, LB fit `LB ≈ 0.162·c1 + 0.271·c2` | about 16% | about 27–30% | about 55% |

- prvsiyan also estimates a "perfect ranker ceiling ≈ 0.43 for this pool".
- Library-only search tops out at .143–.158 everywhere. 0.151/0.87 implies about 17% class 1.
- The .47 leader exceeds prvsiyan's pool ceiling. That implies either PubChem-tier answers (class 2 outside COCONUT) or class 3 is being reached. The share estimates are uncertain by roughly ±10 points.

**Forward-model coverage**
- ICEBERG checkpoint covers only [M+H]+ and [M+Na]+.
- 18.6% of spectra and 7.3% of molecules get no forward-model evidence (skomuro).

**LB noise**
- One public molecule ≈ 0.0076 (kitopl).
- Public SE ≈ 0.03–0.04 (dariushafshar).
- Ranker seed noise ≈ 0.006 (prvsiyan: identical code scored 0.292 vs 0.298).
- Identical code reproduces exactly in several pairs (b415c and royalacecat; gengsr and qiaoxinang).

**Validation that tracked the LB**
- **senanuretin "V-real"**: 600 held-out training-library structures (half COCONUT, half PubChemLite-only), scaffold- and tautomer-excluded, with a realistic pool in which most decoys have no spectra. It matched the LB direction on all 4 pool changes.

  | Pool | Public LB | V-real Class-2 MRR |
  |---|---|---|
  | base | .258 | .594 |
  | + PubChemLite | .267 | .548 |
  | + ChEBI / LIPID MAPS | .268 | .529 |
  | + top-250k PubChem | .252 | .518 |

  The in-sample np-examples validation (V-in) got all three directions wrong. senanuretin's ranker knockout also matched LB ordering: .190 / .245 / .258.
- **beraterolelk**: `f1·c1 + B·c2` predicted .247 against an actual .245.

**Validation that failed**
- np-examples saturates at 0.93–0.94.
- skomuro: panel +0.20 versus LB +0.004.
- Gluzdov: promotion helped the panel, LB −0.012.
- alexchilton: 1 of 6 offline predictions held.
- aelhajj: panel regression leave-one-out error ±0.06.
- prvsiyan: the local A/B preferred the model that lost on the LB.

**Metric details** (fahmidarmankaggle reimplementation)
- Tautomer-canonical IK14 plus a heavy-atom composition check.
- Solutions can list several accepted SMILES.
- Duplicates consume ranks.
- More than 25 rows, or 0 rows, is invalid.
- One malformed SMILES reportedly zeroes the file.

---

## (d) Ranked list of the ideas that carry the most score

| # | Idea | Measured gain (public LB) | Evidence strength |
|---|---|---|---|
| 1 | **Run the forward simulators correctly for the image**: pinned 3.12 image, or a working cp313 rdkit 2025.3.6 wheel (`recursive=True` glob plus a matching `.ice_site_ok` marker) | +0.018–0.022 (v29 .393 on 3.13 vs .411–.415 on 3.12) | **Strong**: four independent .393 reproductions, the uninhibitedscholar 3.12 rerun, skomuro logs |
| 2 | **Two-engine RRF fusion** (E1 + E2 two-ranker; `1/(3+r1)+0.6/(3+r2)`, n=40; forward models scored on the union) | +0.015 (v4n .384 → .399); +0.023 (Wang v27 .390 → v28 .413) | **Strong**: several lineages |
| 3 | **PubChem join**: inject 50 PubChem-only proposals into E1's LightGBM when lib_max < 0.7 | +0.011 (.409 → .420) | Medium: single A/B, but the 3.12 base and numbers are consistent; Gluzdov adopted it |
| 4 | **GLACIER-only re-rank (ICEBERG off)** once fusion exists; GLACIER restricted to [M+H]+ | ICE removal on 3.13: +0.024 (b419 .393 → b421 .417); flexonafft ICE-off = .415 on 3.12; GL [M+H]+ only: +0.004–0.006 (three confirmations) | Medium-strong for "ICE adds ~0 or hurts after fusion"; strong for GL [M+H]+ |
| 5 | **Popularity priors** (log1p SID + log1p PMID): pool re-rank μ 0.15–0.25; PubChem list λ 0.25 / union 200 | pool μ .15: +0.010 (Wang v19); μ .25 vs .15: +0.005 (huseyin) / −0.001 (Gluzdov); pcpop: +0.004 (Wang v17), +0.010 (supernext vs v29 comparison) | Medium |
| 6 | **ChEBI / LIPID MAPS BIO DB in E2** (`prvsiyan/chebi-lipidmaps-casmi26` attached) | +0.015 (doukanturan identical code ± dataset) | Medium: one clean A/B |
| 7 | **PubChem promotion to rank 1 on popularity OR structure margin** (`S>6 & pop≥5` OR `rel>250`) | popularity-only: 0 (b418 → b419), −0.002 (skomuro ×2), −0.012 (Gluzdov); OR-margin version: +0.004 (skomuro), +0.008 (b421 → V18) | Weak-medium: within noise, but positive twice |
| 8 | FRAG "gap" MetFrag-lite re-score only for molecules without ICEBERG coverage | +0.004 (Gluzdov v31 vs v24; huseyin step 1 bundled with μ .15); FRAG on all molecules: −0.014 to −0.019 | Weak-medium |
| 9 | Pair-tail LambdaRank in E2 | +0.016 claimed (confounded by the placeholder dict); −0.002 in lehau | Weak |
| 10 | Library-hit gating (ICE/GL off when lib_max ≥ 0.9; fuse only when lib_max < 0.9) | 0 (huseyin step 2); Gluzdov v23 0; ozertuu protection ≈ −0.008 | Neutral |
| — | **Negative or null:** class-3 generation widening (−0.024), PubChem-first router (−0.069), forward weight 2.0 (−0.047), FIORA (−0.010, confounded), DreaMS (−0.004 to −0.013), MIST blend (−0.008), extlib (0), consensus shield (−0.004), PubChemLite into E2 (−0.015), PC_N1 100k (−0.005), fpnet_full1 bank (−0.002), wider ppm (−0.001), pool expansion by top-PubMed PubChem (−0.016) | | Mostly single submissions, but consistently ≤0 |

**Combinations no public notebook has tried** (candidates for our next experiment)
- **V18 settings + PubChem join:** GLACIER-only, cp313-correct or 3.12, OR-promotion, plus the join.
- Also include pcpop / poolpop μ 0.25.

**Above-.415 scores:** no public notebook claims or shows a *method* above .425.
- The top 9 teams (.440–.473) have no public code.
- MarvinTMB reached .466 in 11 submissions, which suggests a substantively different method rather than knob-tuning.

---

## (e) Things that contradict our assumptions

1. **The .393 is not caused by the "private popularity arrays".**
   - v29's own text says the public arrays "gave equivalent rankings".
   - A 3.12-image v29 rerun with the public arrays scored .411.
   - The cause is almost certainly the Python 3.13 image killing ICEBERG and GLACIER (cp312 rdkit wheel). Check our log.
2. **v29's ablation "ICEBERG off −0.013" no longer holds on top of fusion.**
   - On 3.13 with working simulators, ICE+GL scored .393, ICE removed from the base list scored .402, and GLACIER-only scored .417.
   - flexonafft on 3.12 with ICE off matched v29 at .415.
   - ICEBERG's main value may already be captured by fusion and GLACIER, or ICE may behave differently under the cp313 build (unknown).
3. **lszlst's claim that promotion is worth ≥ +0.024 is wrong.** It rests on mislabelled ICE health. Measured with healthy ICE, promotion was 0.
4. **The DreaMS dataset adds nothing anywhere.** In the .425 notebook the DreaMS code does not even execute.
5. **The public best_public_score can belong to a different version than the current code.**
   - matterhorn nextgen has code identical to V18 and shows .381.
   - nursrijan 67b967a is byte-identical to evgendvorkin (.417) and shows .375.
   - Treat the score/code pairing as provisional unless corroborated, for example by the 51-team .425 cluster.
6. **Several "SOTA" notebooks contain non-methods:**
   - the hardcoded placeholder-test top-1 dict (V44, nursrijan, haideptry);
   - dead `CONSENSUS_SHIELD` flags (rajrajak99 v160);
   - stub de novo functions (haideptry FRIGID);
   - title "scores" that are targets (lehau "0418/0420").
7. **Local validation on enveda-np-examples is anti-informative.**
   - Every serious author reports this.
   - The only harness reported to track LB direction is senanuretin's V-real (structure- and scaffold-disjoint answers, half from non-COCONUT sources, realistic pool in which most decoys have no spectra).
8. **Class shares are not 16/45/39 with confidence.**
   - prvsiyan's LB fit gives about 16/28/55.
   - The leaders at .44–.47 exceed the claimed 0.43 pool ceiling, so either PubChem-tier class-2 answers or class 3 are being reached at scale.
9. **Adding candidates usually lowers the score unless they are ranked by the strong learned ranker.**
   - senanuretin: top-250k PubChem → −0.016.
   - antriksharya: PubChemLite into E2 → −0.015.
   - prvsiyan: PubChem isomers in the pool → .335 → .205.
   - The PubChem *join* works because it routes through E1's LightGBM, is gated on lib_max < 0.7, and is placed last for ties.
10. **MassSpecGym adds almost nothing as labelled data.** 99.7% of its IK14 are already in train (Gluzdov). GLACIER and ICEBERG checkpoints are trained on MassSpecGym, so their independence from train is not established.

---

## Appendix A: all pulled notebooks with public score ≥ .38

Flags:
- `cp313fix`: the code contains a cp313 wheel workaround (it may still be broken, as in b415c and b417).
- `DreaMS`: hengck23 dataset attached.
- `FIORA`: `ahmedberatozer/casmi26-fiora-os-v1` attached.
- `fold-safe-FPNet`: `dmitriigluzdov/casmi26-fold-safe-fpnet` attached.
- `extlib`: `takumuhata/casmi26-extlib` attached.
- `ICE-ft`: `ahmedberatozer/casmi26-ice-ft` attached.

| Ref | Public | Last run | Votes | Flags |
|---|---|---|---|---|
| [bobthebot369/enveda-casmi-2026-v18-sovereign-zenith](https://www.kaggle.com/code/bobthebot369/enveda-casmi-2026-v18-sovereign-zenith) | 0.425 | 2026-10-05 | 49 | cp313fix, DreaMS |
| [huseyinemreaksoy/casmi26-v4n-fusion-pubchem-on-public-0-421](https://www.kaggle.com/code/huseyinemreaksoy/casmi26-v4n-fusion-pubchem-on-public-0-421) | 0.421 | 2026-10-05 | 37 | fold-safe-FPNet |
| [evgendvorkin/enveda-casmi-2026](https://www.kaggle.com/code/evgendvorkin/enveda-casmi-2026) | 0.417 | 2026-10-04 | 154 |  |
| [imranarif536/casmi26-v44-pairtail-locked-top1](https://www.kaggle.com/code/imranarif536/casmi26-v44-pairtail-locked-top1) | 0.417 | 2026-10-03 | 75 |  |
| [lszlst/casmi26-b416](https://www.kaggle.com/code/lszlst/casmi26-b416) | 0.417 | 2026-10-05 | 6 | cp313fix |
| [lszlst/casmi26-b421](https://www.kaggle.com/code/lszlst/casmi26-b421) | 0.417 | 2026-10-05 | 1 | cp313fix |
| [lszlst/casmi26-b423](https://www.kaggle.com/code/lszlst/casmi26-b423) | 0.416 | 2026-10-06 | 0 | cp313fix |
| [flexonafft/casmi26-public-baseline-adaptation-experiments](https://www.kaggle.com/code/flexonafft/casmi26-public-baseline-adaptation-experiments) | 0.415 | 2026-10-06 | 68 |  |
| [wangpenghua/casmi26-v29-fusion-pop-glmh](https://www.kaggle.com/code/wangpenghua/casmi26-v29-fusion-pop-glmh) | 0.415 | 2026-10-02 | 90 |  |
| [wangpenghua/casmi26-v28-fusion-pop](https://www.kaggle.com/code/wangpenghua/casmi26-v28-fusion-pop) | 0.413 | 2026-10-01 | 5 |  |
| [gengsr/casmi26-fusion-glacier-mh-lb-0-413](https://www.kaggle.com/code/gengsr/casmi26-fusion-glacier-mh-lb-0-413) | 0.413 | 2026-10-03 | 31 |  |
| [qiaoxinang/casmi-2026-fusion-glacier](https://www.kaggle.com/code/qiaoxinang/casmi-2026-fusion-glacier) | 0.413 | 2026-10-04 | 2 |  |
| [lehau007/casmi26-sota-v26-golden-apex-0413](https://www.kaggle.com/code/lehau007/casmi26-sota-v26-golden-apex-0413) | 0.413 | 2026-10-04 | 8 |  |
| [lehau007/casmi26-sota-v28-golden-tailfill-0416](https://www.kaggle.com/code/lehau007/casmi26-sota-v28-golden-tailfill-0416) | 0.413 | 2026-10-04 | 0 |  |
| [lehau007/casmi26-sota-v30-extlib-provenance-0418](https://www.kaggle.com/code/lehau007/casmi26-sota-v30-extlib-provenance-0418) | 0.413 | 2026-10-05 | 6 | extlib |
| [nursrijan/forensics-lab-dual-shield-two-ranker-sota](https://www.kaggle.com/code/nursrijan/forensics-lab-dual-shield-two-ranker-sota) | 0.411 | 2026-10-06 | 14 | FIORA, extlib |
| [yufotest/casmi26-v29-mu030](https://www.kaggle.com/code/yufotest/casmi26-v29-mu030) | 0.411 | 2026-10-04 | 2 |  |
| [uninhibitedscholar/enveda-wang-v29-v1-image-test-20261003](https://www.kaggle.com/code/uninhibitedscholar/enveda-wang-v29-v1-image-test-20261003) | 0.411 | 2026-10-04 | 2 |  |
| [lehau007/casmi26-sota-v29-pairtail-apex-0418](https://www.kaggle.com/code/lehau007/casmi26-sota-v29-pairtail-apex-0418) | 0.411 | 2026-10-05 | 0 |  |
| [remagen/casmi26-v29-pairtail-xgb](https://www.kaggle.com/code/remagen/casmi26-v29-pairtail-xgb) | 0.411 | 2026-10-06 | 0 |  |
| [dmitriigluzdov/casmi-26-from-spectra-to-structures](https://www.kaggle.com/code/dmitriigluzdov/casmi-26-from-spectra-to-structures) | 0.410 | 2026-10-06 | 87 |  |
| [huseyinemreaksoy/casmi26-sub-v4b-0-409-on-the-public](https://www.kaggle.com/code/huseyinemreaksoy/casmi26-sub-v4b-0-409-on-the-public) | 0.409 | 2026-10-02 | 27 |  |
| [rajrajak99/casmi26-apex-v4b-0-409-sota](https://www.kaggle.com/code/rajrajak99/casmi26-apex-v4b-0-409-sota) | 0.409 | 2026-10-02 | 3 |  |
| [rajrajak99/casmi26-apex-v55-ultra-sovereign-sota](https://www.kaggle.com/code/rajrajak99/casmi26-apex-v55-ultra-sovereign-sota) | 0.409 | 2026-10-02 | 1 |  |
| [uninhibitedscholar/casmi26-library-gated-fusion](https://www.kaggle.com/code/uninhibitedscholar/casmi26-library-gated-fusion) | 0.409 | 2026-10-03 | 1 |  |
| [lehau007/casmi26-sota-v31-consensus-gated-0418](https://www.kaggle.com/code/lehau007/casmi26-sota-v31-consensus-gated-0418) | 0.409 | 2026-10-05 | 0 |  |
| [lszlst/casmi26-b422](https://www.kaggle.com/code/lszlst/casmi26-b422) | 0.409 | 2026-10-06 | 0 | cp313fix |
| [ozertuu/casmi26-v9-hybrid-sota](https://www.kaggle.com/code/ozertuu/casmi26-v9-hybrid-sota) | 0.407 | 2026-10-05 | 1 |  |
| [rajrajak99/casmi26-apex-v120-master-ensemble](https://www.kaggle.com/code/rajrajak99/casmi26-apex-v120-master-ensemble) | 0.407 | 2026-10-04 | 0 | DreaMS |
| [rajrajak99/casmi26-apex-v130-sovereign-titan](https://www.kaggle.com/code/rajrajak99/casmi26-apex-v130-sovereign-titan) | 0.407 | 2026-10-05 | 0 | DreaMS |
| [rajrajak99/casmi26-apex-v100-sovereign-grandmaster](https://www.kaggle.com/code/rajrajak99/casmi26-apex-v100-sovereign-grandmaster) | 0.406 | 2026-10-04 | 0 | DreaMS |
| [rajrajak99/casmi26-apex-v115-dreams-foundation](https://www.kaggle.com/code/rajrajak99/casmi26-apex-v115-dreams-foundation) | 0.406 | 2026-10-04 | 0 | DreaMS |
| [rajrajak99/casmi26-apex-v145-sovereign-champion](https://www.kaggle.com/code/rajrajak99/casmi26-apex-v145-sovereign-champion) | 0.406 | 2026-10-06 | 0 |  |
| [matterhorn3838/evenda-casmi-inferencesupernext](https://www.kaggle.com/code/matterhorn3838/evenda-casmi-inferencesupernext) | 0.405 | 2026-10-01 | 26 |  |
| [lehau007/casmi26-sota-v27-zenith-apex-0417](https://www.kaggle.com/code/lehau007/casmi26-sota-v27-zenith-apex-0417) | 0.405 | 2026-10-04 | 0 |  |
| [haideptry/casmi26-sota-mass-dreams-champion](https://www.kaggle.com/code/haideptry/casmi26-sota-mass-dreams-champion) | 0.404 | 2026-10-04 | 2 | DreaMS |
| [thakurmeenukumari/casmi-v22-evidence-lock](https://www.kaggle.com/code/thakurmeenukumari/casmi-v22-evidence-lock) | 0.404 | 2026-10-03 | 1 |  |
| [lehau007/casmi26-sota-v32-fiora-tri-forward-0420](https://www.kaggle.com/code/lehau007/casmi26-sota-v32-fiora-tri-forward-0420) | 0.403 | 2026-10-05 | 1 | FIORA, extlib |
| [imranarif536/casmi26-v43-pair-lambdarank-partial-ice](https://www.kaggle.com/code/imranarif536/casmi26-v43-pair-lambdarank-partial-ice) | 0.402 | 2026-10-02 | 0 |  |
| [lszlst/casmi26-b420](https://www.kaggle.com/code/lszlst/casmi26-b420) | 0.402 | 2026-10-05 | 0 | cp313fix |
| [bobthebot369/enveda-casmi-2026-v10-apex-fusion-sota](https://www.kaggle.com/code/bobthebot369/enveda-casmi-2026-v10-apex-fusion-sota) | 0.401 | 2026-09-30 | 32 |  |
| [doukanturan/casmi-ours-v14](https://www.kaggle.com/code/doukanturan/casmi-ours-v14) | 0.400 | 2026-10-01 | 1 |  |
| [haideptry/casmi26-sota-v38-decoupled-champion](https://www.kaggle.com/code/haideptry/casmi26-sota-v38-decoupled-champion) | 0.400 | 2026-10-02 | 2 |  |
| [imranarif536/casmi26-v42-dreams-ice-cap10-fusion](https://www.kaggle.com/code/imranarif536/casmi26-v42-dreams-ice-cap10-fusion) | 0.400 | 2026-10-02 | 0 | DreaMS |
| [antriksharya/casmi26-team-nb-v7a](https://www.kaggle.com/code/antriksharya/casmi26-team-nb-v7a) | 0.400 | 2026-10-02 | 0 |  |
| [seyitkaangunes/casmi26-v4n-engine-fusion-union-lb-0-399](https://www.kaggle.com/code/seyitkaangunes/casmi26-v4n-engine-fusion-union-lb-0-399) | 0.399 | 2026-09-30 | 52 |  |
| [ahmedberatozer/casmi26-v4q-inference](https://www.kaggle.com/code/ahmedberatozer/casmi26-v4q-inference) | 0.399 | 2026-09-30 | 5 |  |
| [ozertuu/casmi26-gold-apex-fusion-sota](https://www.kaggle.com/code/ozertuu/casmi26-gold-apex-fusion-sota) | 0.399 | 2026-10-02 | 1 |  |
| [doukanturan/casmi-ours-v11](https://www.kaggle.com/code/doukanturan/casmi-ours-v11) | 0.399 | 2026-10-01 | 0 |  |
| [ozertuu/casmi26-apex-fusion-v30](https://www.kaggle.com/code/ozertuu/casmi26-apex-fusion-v30) | 0.399 | 2026-10-03 | 1 |  |
| [rajrajak99/casmi26-apex-v155-sovereign-grandmaster](https://www.kaggle.com/code/rajrajak99/casmi26-apex-v155-sovereign-grandmaster) | 0.399 | 2026-10-06 | 0 |  |
| [haideptry/0-350-casmi-2026-v32-ensemble](https://www.kaggle.com/code/haideptry/0-350-casmi-2026-v32-ensemble) | 0.397 | 2026-10-06 | 34 | DreaMS |
| [haideptry/casmi26-sota-v37b-adduct-aware-metfrag](https://www.kaggle.com/code/haideptry/casmi26-sota-v37b-adduct-aware-metfrag) | 0.397 | 2026-10-01 | 0 |  |
| [bang1850/casmi26-sovereign-multi-engine-apex](https://www.kaggle.com/code/bang1850/casmi26-sovereign-multi-engine-apex) | 0.397 | 2026-10-02 | 0 |  |
| [ozertuu/casmi26-protected-evidence-fusion](https://www.kaggle.com/code/ozertuu/casmi26-protected-evidence-fusion) | 0.397 | 2026-10-03 | 1 |  |
| [haideptry/casmi26-sota-v37a-adaptive-forward-weights](https://www.kaggle.com/code/haideptry/casmi26-sota-v37a-adaptive-forward-weights) | 0.396 | 2026-10-01 | 0 |  |
| [haideptry/casmi26-sota-v40-dreams-champion](https://www.kaggle.com/code/haideptry/casmi26-sota-v40-dreams-champion) | 0.396 | 2026-10-02 | 0 | DreaMS |
| [rajrajak99/casmi26-sota-v40-dreams-champion](https://www.kaggle.com/code/rajrajak99/casmi26-sota-v40-dreams-champion) | 0.396 | 2026-10-02 | 0 | DreaMS |
| [doukanturan/casmi-ours-v12](https://www.kaggle.com/code/doukanturan/casmi-ours-v12) | 0.395 | 2026-10-01 | 0 |  |
| [rajrajak99/casmi26-apex-v150-sovereign-gold](https://www.kaggle.com/code/rajrajak99/casmi26-apex-v150-sovereign-gold) | 0.394 | 2026-10-06 | 0 | cp313fix |
| [ozertuu/casmi26-gold-apex-v10-clean](https://www.kaggle.com/code/ozertuu/casmi26-gold-apex-v10-clean) | 0.393 | 2026-10-02 | 1 |  |
| [ozertuu/casmi26-evidence-priors-two-engine-fusion](https://www.kaggle.com/code/ozertuu/casmi26-evidence-priors-two-engine-fusion) | 0.393 | 2026-10-02 | 1 |  |
| [lszlst/casmi26-b415c](https://www.kaggle.com/code/lszlst/casmi26-b415c) | 0.393 | 2026-10-03 | 0 | cp313fix |
| [royalacecat/casmi26-b415c-gpu-repro](https://www.kaggle.com/code/royalacecat/casmi26-b415c-gpu-repro) | 0.393 | 2026-10-03 | 0 | cp313fix |
| [lszlst/casmi26-b418](https://www.kaggle.com/code/lszlst/casmi26-b418) | 0.393 | 2026-10-04 | 0 | cp313fix |
| [lszlst/casmi26-b419](https://www.kaggle.com/code/lszlst/casmi26-b419) | 0.393 | 2026-10-04 | 0 | cp313fix |
| [wangpenghua/casmi26-v27-gl-mh](https://www.kaggle.com/code/wangpenghua/casmi26-v27-gl-mh) | 0.390 | 2026-10-01 | 0 |  |
| [rajrajak99/casmi26-apex-v110-adduct-specialist](https://www.kaggle.com/code/rajrajak99/casmi26-apex-v110-adduct-specialist) | 0.389 | 2026-10-04 | 0 | DreaMS |
| [seyitkaangunes/casmi26-e5c-union-gl-a06](https://www.kaggle.com/code/seyitkaangunes/casmi26-e5c-union-gl-a06) | 0.386 | 2026-09-29 | 17 |  |
| [royalacecat/casmi26-multispectrum-lambdarank-cascade](https://www.kaggle.com/code/royalacecat/casmi26-multispectrum-lambdarank-cascade) | 0.386 | 2026-10-02 | 0 |  |
| [royalacecat/casmi26-multispec-lambda-all](https://www.kaggle.com/code/royalacecat/casmi26-multispec-lambda-all) | 0.386 | 2026-10-02 | 0 |  |
| [bobthebot369/enveda-casmi-2026-v14-imperial-titan](https://www.kaggle.com/code/bobthebot369/enveda-casmi-2026-v14-imperial-titan) | 0.386 | 2026-10-04 | 0 | DreaMS, ICE-ft |
| [ahmedberatozer/casmi26-v4n-inference](https://www.kaggle.com/code/ahmedberatozer/casmi26-v4n-inference) | 0.384 | 2026-09-30 | 20 |  |
| [wangpenghua/casmi26-v21-v4i-pop](https://www.kaggle.com/code/wangpenghua/casmi26-v21-v4i-pop) | 0.384 | 2026-10-01 | 4 |  |
| [wangpenghua/casmi26-v26-v21-mu02](https://www.kaggle.com/code/wangpenghua/casmi26-v26-v21-mu02) | 0.384 | 2026-10-01 | 1 |  |
| [bobthebot369/enveda-casmi-2026-v11-sovereign-apex](https://www.kaggle.com/code/bobthebot369/enveda-casmi-2026-v11-sovereign-apex) | 0.384 | 2026-09-30 | 0 |  |
| [doukanturan/casmi-ours-v9](https://www.kaggle.com/code/doukanturan/casmi-ours-v9) | 0.384 | 2026-09-30 | 1 |  |
| [doukanturan/casmi-ours-v10](https://www.kaggle.com/code/doukanturan/casmi-ours-v10) | 0.384 | 2026-10-01 | 0 |  |
| [siddhartha3939/notebooke7bd6288d5](https://www.kaggle.com/code/siddhartha3939/notebooke7bd6288d5) | 0.383 | 2026-10-02 | 0 |  |
| [wangpenghua/casmi26-v22-v4m-pop](https://www.kaggle.com/code/wangpenghua/casmi26-v22-v4m-pop) | 0.382 | 2026-10-01 | 0 |  |
| [doukanturan/casmi-ours-v17](https://www.kaggle.com/code/doukanturan/casmi-ours-v17) | 0.382 | 2026-10-03 | 0 |  |
| [rajrajak99/casmi26-apex-v160-sovereign-zenith](https://www.kaggle.com/code/rajrajak99/casmi26-apex-v160-sovereign-zenith) | 0.382 | 2026-10-06 | 0 | cp313fix, fold-safe-FPNet |
| [ahmedberatozer/casmi26-v4l-inference](https://www.kaggle.com/code/ahmedberatozer/casmi26-v4l-inference) | 0.381 | 2026-09-29 | 28 |  |
| [bobthebot369/enveda-casmi-2026-v13-sovereign-dreams-titan](https://www.kaggle.com/code/bobthebot369/enveda-casmi-2026-v13-sovereign-dreams-titan) | 0.381 | 2026-10-02 | 0 | DreaMS, ICE-ft |
| [matterhorn3838/evenda-casmi-2026-nextgen](https://www.kaggle.com/code/matterhorn3838/evenda-casmi-2026-nextgen) | 0.381 | 2026-10-06 | 8 | cp313fix, DreaMS |
| [wangpenghua/casmi26-v19-poolpop](https://www.kaggle.com/code/wangpenghua/casmi26-v19-poolpop) | 0.380 | 2026-10-01 | 0 |  |

## Appendix B: other pulled notebooks

The text of all 170 pulled notebooks is in `txt/`. `index.json` lists all 417 competition notebooks with their score, votes and last run date.
