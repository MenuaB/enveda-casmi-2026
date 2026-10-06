# Literature survey: small-molecule structure ID from MS/MS (2023–2026), focused on CASMI 2026 gains

Compiled 2026-10-06. Every claim has a URL. Claims I could not check against a primary source are marked **[unverified]**. The PDFs and text extracts I read are in `scratchpad/literature/pdfs/`. MassSpecGym leaderboard CSVs are in `scratchpad/literature/msg_results/`.

---

## 0. Corrections and facts about the competition itself

- **Test size is about 400 molecules, not "a few thousand queries".** Enveda's launch article says about 2,500 spectra from about 400 unpublished molecules that are "real or potential natural molecules and their analogs", isolated on Enveda's own platform ([Yahoo/Enveda](https://finance.yahoo.com/healthcare/articles/enveda-launching-next-alphafold-contest-120700676.html)). A GitHub summary of the competition gives about 400 molecules and about 1,500 timsTOF spectra ([mitanshkanani repo](https://github.com/mitanshkanani/Enveda-CASMI-2026---Molecule-ID-From-Mass-Spectra)) **[the exact count is unverified]**.
  - With about 400 molecules, 9 h on a T4 is roughly **80 GPU-seconds per molecule**. Expensive per-molecule methods become feasible: de novo generation and forward-model search are affordable at least for a subset.
- **Training data.** About 2.5M spectra and 275k molecules. Enveda-180 alone has about 1.16M spectra of 184k synthetic small molecules (same article).
  - Enveda-180 is very likely the only large training block measured on the test instrument family **[inference]**.
- **Validation lesson from a public harness** ([shiferaxa/casmi26](https://github.com/shiferaxa/casmi26)). The only split that tracked the public LB was "the 250 structures the host measured on the test instrument". Random held-out training structures did not predict LB ordering.
- **PRISM** (Enveda + Microsoft, about 1.2B unlabeled spectra) is closed. No code or weights are available ([Enveda PRISM](https://enveda.com/prism-a-foundation-model-for-lifes-chemistry/), [Anal. Chem. 2026 review, PMC13470971](https://www.ebi.ac.uk/europepmc/webservices/rest/PMC13470971/fullTextXML)). **LSM1-MS2** is also closed (same review).

---

## 1. Method table

Abbreviations:
- **MSG** = MassSpecGym.
- **Bonus** = formula-known retrieval: up to 256 PubChem candidates with the same formula.
- **Mass** = up to 256 candidates within the precursor-mass window.
- Hit@k is in %.

### Licence and NIST notes for reused weights

- **ms-pred MSG checkpoints (ICEBERG, GLACIER):** NIST-free. NIST'20/23 checkpoints are only distributed to NIST licensees ([ms-pred README](https://github.com/coleygroup/ms-pred/blob/main/README.md)).
- **FRIGID:** the code is Apache-2.0 per the README, but the **released checkpoints are CC-BY-NC-4.0** ([Zenodo 19685145 API](https://zenodo.org/api/records/19685145)). That is commercially restricted, so they are **likely not allowed**. Retrain from the code instead.
- **DreaMS:** the pretrained SSL checkpoint is GeMS-only and CC-BY-4.0 ([Zenodo 10997887](https://zenodo.org/records/10997887)). Some fine-tuned DreaMS models used NIST20 (see §4).
- **BUDDY/msbuddy (formula annotation):** its ML model was trained on purchased NIST20 ([bioRxiv](https://www.biorxiv.org/content/10.1101/2022.08.03.502704.full.pdf)). **Not allowed.**

### Retrieval: spectrum → candidate ranking

**CSI:FingerID / SIRIUS 6** — 2015 → 2024
- Task: fragmentation tree, then SVM fingerprint, then PubChem/biodatabase retrieval with COSMIC confidence.
- Reported metrics:
  - Won CASMI 2017 cat. 1, 2 and 4; cat. 4 was 66/198 (33%) top-1 ([Jena](https://bio.informatik.uni-jena.de/2017/11/casmi-2017-results-are-out)).
  - JESTR beats the public SIRIUS model by 31% rank@1 on an MSG subset ([JESTR](https://arxiv.org/abs/2411.14464)).
- Code/weights: web service only, academic use; commercial use through Bright Giant ([Jena](https://bio.informatik.uni-jena.de/?p=8451)).
- Training data: GNPS, MassBank and NIST ([De Waele 2026](https://arxiv.org/abs/2602.16507)). Training structures are listed at the CSI WebAPI.
- NIST-free: **No**.
- Runtime / T4: **Unusable** on Kaggle (needs internet and a licence).

**MIST** — 2023
- Task: subformula-annotated peak transformer, fingerprint, cosine retrieval.
- Reported metrics:
  - MSG mass 14.64 (with GT formula, i.e. oracle).
  - MSG bonus 9.57 / 22.11 / 41.12 ([MSG LB](https://github.com/pluskal-lab/MassSpecGym/tree/main/results)).
- Code/weights: MIT ([repo](https://github.com/samgoldman97/mist)).
- Training data: NPLIB1/MSG for public weights **[NPLIB1 provenance unverified]**.
- NIST-free: Yes (public checkpoints).
- Runtime / T4: Fast; scores millions of fingerprints per second.

**MIST + ICEBERG augmentation ("MIST vFRIGID")** — 2026
- Task: MIST trained on MSG real spectra plus about 2.33M ICEBERG-simulated spectra of 435k PubChem structures (8% real / 92% synthetic).
- Reported metrics:
  - **MSG bonus 53.76 / 65.32 / 74.71** (leakage-free setting).
  - Plain MIST: 9.57.
  - Spectrum-to-fingerprint Tanimoto: 0.581 vs 0.262 ([Wild audit, Tab. 1 and 3, App. A.2](https://arxiv.org/abs/2606.19624)).
- Code/weights: MIT code ([MIST-FRIGID branch](https://github.com/coleygroup/FRIGID/tree/MIST-FRIGID)). Weights are in the CC-BY-NC bundle.
- Training data: MSG plus ICEBERG trained on the MSG train split.
- NIST-free: Yes.
- Runtime / T4: Training took about 12 h on one RTX PRO 6000. Inference is the same as MIST.

**MIST-CF (formula ranking)** — 2023
- Task: energy-based formula/adduct ranker.
- Reported metrics:
  - Near-winner in CASMI 2022 positive mode ([abstract](https://astro.paperswithcode.com/paper/mist-cf-chemical-formula-inference-from)).
  - **Only 50.5% top-1 / 73.2% top-5** on an MSG-split retrain ([Wild Tab. 7](https://arxiv.org/abs/2606.19624)).
  - Retrained in-domain on MoNA: 74% top-1 ([Che 2026](https://arxiv.org/abs/2601.00941)).
- Code/weights: MIT ([repo](https://github.com/samgoldman97/mist-cf)).
- Training data: NPLIB1/MSG.
- NIST-free: Yes.
- Runtime / T4: Fast.

**ESP** — 2022/25
- Task: ensemble spectral prediction used for ranking.
- Reported metrics: MSG mass 10.71; bonus 11.05 ([LB](https://github.com/pluskal-lab/MassSpecGym/tree/main/results)).
- Code/weights: MIT ([repo](https://github.com/HassounLab/ESP)).
- Training data: originally NIST20 **[unverified]**.
- NIST-free: ? (original model).
- Runtime / T4: Fast.

**JESTR** — 2024/25
- Task: contrastive spectrum–graph joint embedding plus same-formula candidate "regularization" (hard negatives).
- Reported metrics:
  - MSG mass 15.13; bonus 11.85 / 32.95 / 61.46.
  - Hard negatives give +5.72% rank@1 ([paper](https://arxiv.org/abs/2411.14464)).
- Code/weights: MIT ([repo](https://github.com/HassounLab/JESTR1)).
- Training data: MSG.
- NIST-free: Yes.
- Runtime / T4: Fast.

**MVP** — 2025
- Task: multiview contrastive (graph, fingerprint, spectrum, consensus spectrum).
- Reported metrics:
  - Consensus spectrum: MSG mass 35.99; bonus 13.96.
  - Aggregate-then-rank beats rank-then-aggregate ([bioRxiv](https://www.biorxiv.org/content/10.1101/2025.11.12.688047.full.pdf)).
- Code/weights: CC-BY preprint; code from the Hassoun lab.
- Training data: MSG.
- NIST-free: Yes.
- Runtime / T4: Fast.

**FLARE** — 2026
- Task: peak↔atom fine-grained contrastive alignment with subformula peaks.
- Reported metrics:
  - MSG mass **43.15** / 75.59 / 92.89.
  - Bonus **22.66** / 50.00 / 75.15 ([PMC](https://pmc.ncbi.nlm.nih.gov/articles/PMC12873900/)).
  - MSAlign could not reproduce this; it got lower numbers ([MSAlign](https://arxiv.org/abs/2605.19752)).
- Code/weights: HF Space, CC-BY-4.0.
- Training data: MSG.
- NIST-free: Yes.
- Runtime / T4: Fast.

**MSAlign** — 2026
- Task: aligns frozen DreaMS with MolDeBERTa using candidate-InfoNCE, plus late score fusion of 7 scorers.
- Reported metrics:
  - MSG *formula split* (not the MCES split) R@1 58.2.
  - Score fusion adds +10.7 pts ([arXiv](https://arxiv.org/abs/2605.19752)).
- Code/weights: released per the paper **[unverified]**.
- Training data: MSG, Spectraverse.
- NIST-free: Yes.
- Runtime / T4: Fast.
- Caveat: SMILES-LM molecule encoders are exposed to the canonicalization shortcut (§2.1).

**DreaMS kNN / "sub-formula rule" NN** — 2026
- Task: nearest-neighbour fingerprint lookup in the training library.
- Reported metrics:
  - MSG scaffold-split Tanimoto 0.371–0.381, on par with a properly trained MIST (0.375).
  - DreaMS cosine is the best formula-free similarity ([Khoo 2610.02249](https://arxiv.org/abs/2610.02249), [Coley audit](https://github.com/coleygroup/Audit_ML_MS_analysis)).
- Code/weights: MIT.
- Training data: none (lookup).
- NIST-free: Yes.
- Runtime / T4: CPU/GPU, cheap.

**SpecBridge** — 2026
- Task: DreaMS→ChemBERTa alignment.
- Reported metrics: **withdrawn** by the authors because of an "evaluation pipeline problem" ([arXiv](https://arxiv.org/abs/2601.17204)).
- Do not use.

**GLMR ("Breaking the modality barrier")** — 2025/26
- Task: contrastive pre-retrieval followed by generative re-rank.
- Reported metrics: claims "+40% top-1" ([arXiv](https://arxiv.org/abs/2511.06259)). The audit shows a "ChemFormer two-stage retrieval" with this design is inflated, 63.9 → 7.6 corrected ([Wild Tab. 3](https://arxiv.org/abs/2606.19624)). **[Matching GLMR to that row is my inference.]**
- Do not use.

**Cross-instrument contrastive (Yoo et al.)** — 2026
- Task: spectrum → frozen chemical-LM space.
- Reported metrics: 42.2% top-1 on 256-way scaffold-disjoint ([arXiv](https://arxiv.org/abs/2602.00547)). The same SMILES-shortcut risk applies **[unverified whether fixed]**.

### Forward models: structure → spectrum, used to rerank

**ICEBERG 2.0/2.1** — 2024–25
- Task: fragment DAG generator plus intensity model; adds CE embedding, charge migration, negative mode, contrastive fine-tuning (CF).
- Reported metrics:
  - NIST'20 [M+H]+ top-1 25.1 → 40.0 with the new tricks ([bioRxiv](https://www.biorxiv.org/content/10.1101/2025.05.28.656653v1.full)).
  - MSG simulation-bonus 45.95 / 75.43 / 91.69 ([LB](https://github.com/pluskal-lab/MassSpecGym/tree/main/results)).
  - Full MSG bonus test with imputed CE: **36.18** / 60.70 / 78.83 ([Wild](https://arxiv.org/abs/2606.19624)).
- Code/weights: MIT code ([ms-pred](https://github.com/coleygroup/ms-pred)). MSG weights on Dropbox. NIST weights only for licensees.
- Training data: MSG (public weights).
- NIST-free: Yes (MSG weights).
- Runtime / T4: 46 spectra/s/GPU on A5000 ([GLACIER Tab. 3](https://arxiv.org/abs/2606.29161)). A T4 is perhaps about 20/s **[estimate]**.

**GLACIER** — 2026 (NeurIPS)
- Task: single-stage "object-detection" fragment predictor.
- Reported metrics:
  - MSG mass 69.95; **formula 49.88** / 78.13 / 90.75.
  - NIST'20 random 52.5 with CF vs 39.0 without CF ([arXiv](https://arxiv.org/abs/2606.29161)).
- Code/weights: MIT; MSG weights released.
- Training data: MSG.
- NIST-free: Yes (MSG weights).
- Runtime / T4: **1.3 ms/spectrum**; 369 spectra/s/GPU on A5000. That is 8× ICEBERG. A T4 is perhaps 150/s **[estimate]**.

**MARASON** — 2025 (ICML)
- Task: RAG / graph-matching on top of ICEBERG.
- Reported metrics: 28% top-1 vs 19% on NIST; MSG bonus 34.03 ([arXiv](https://arxiv.org/abs/2502.17874)).
- Code/weights: MIT (ms-pred).
- Training data: NIST'20 in the paper.
- NIST-free: No (paper weights).
- Runtime / T4: Slower than ICEBERG.

**FraGNNet** — 2024/25 (TMLR)
- Task: probabilistic fragment-graph model.
- Reported metrics: MSG mass 46.64; bonus 31.93 ([LB](https://github.com/pluskal-lab/MassSpecGym/tree/main/results), [arXiv](https://arxiv.org/abs/2404.02360)).
- Code/weights: open code **[licence unverified]**.
- Training data: NIST / MSG.
- NIST-free: Partly.

**FIORA** — 2025 (Nat Commun)
- Task: GNN bond-cleavage model; also predicts RT and CCS.
- Reported metrics: SOTA claims vs CFM-ID ([README](https://github.com/BAMeScience/fiora)). No MSG numbers found.
- Code/weights: MIT. The default open model is trained on **MSnLib**.
- Training data: MSnLib (open).
- NIST-free: Yes (default model).
- Runtime / T4: Seconds per molecule on CPU; a GPU option exists.

**CFM-ID 4.0** — 2022
- Task: probabilistic fragmentation.
- Reported metrics:
  - About 35% better ID on CASMI 2016 than earlier versions ([NAR](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC9252813/)).
  - MSG formula top-1 only **2.00%** in MVP's test.
- Code/weights: LGPL-ish **[unverified]**.
- Training data: METLIN (commercial) plus others.
- NIST-free: **No** (METLIN).
- Runtime / T4: Slow (CPU).

**NEIMS / GrAFF-MS / MassFormer / 3DMolMS** — 2019–24
- Task: binned or formula-level predictors.
- Reported metrics: MSG bonus NEIMS 7.6%; NIST GrAFF 16.5% and MassFormer 21.2% top-1 ([GLACIER Tab. 1–2](https://arxiv.org/abs/2606.29161)).
- Code/weights: various.
- Training data: mostly NIST.
- NIST-free: No (published weights).
- Weak; not worth adding.

### De novo / generative

**MSNovelist** — 2022
- Task: CSI fingerprint → LSTM SMILES.
- Reported metrics: MSG 0% ([LB](https://github.com/pluskal-lab/MassSpecGym/tree/main/results)).
- Code/weights: needs CSI:FingerID.
- Training data: CSI (NIST).
- NIST-free: No.
- Not usable.

**Spec2Mol / MassGenie / MS2Mol** — 2021–23
- Task: seq2seq transformers.
- Reported metrics:
  - MSG 0% (Spec2Mol).
  - MS2Mol: 21% "close match" on EnvedaDark ([ChemRxiv](https://chemrxiv.org/engage/chemrxiv/article-details/6492507524989702c2b082fc)).
- Code/weights: MS2Mol closed.
- Not useful.

**MADGEN** — 2025 (ICLR)
- Task: scaffold retrieval, then scaffold-conditioned graph generation.
- Reported metrics: MSG 1.31% top-1; 10.5% with an oracle scaffold ([arXiv](https://arxiv.org/abs/2501.01950)).
- Training data: NIST23 / MSG.
- NIST-free: Partly.
- Runtime / T4: 23.8 s per spectrum.

**DiffMS** — 2025 (ICML)
- Task: MIST encoder plus formula-constrained graph diffusion; pretrained on 2.8M fingerprint–molecule pairs.
- Reported metrics: MSG **2.30** / 4.25 top-1/10 ([LB](https://github.com/pluskal-lab/MassSpecGym/tree/main/results)).
- Code/weights: MIT code and weights ([Zenodo 15122968](https://zenodo.org/records/15122968)).
- Training data: MSG / CANOPUS.
- NIST-free: Yes.
- Runtime / T4: **131 s per spectrum** on Ada.
- Its MIST checkpoint is "unreproducible" ([Wild §6.1](https://arxiv.org/abs/2606.19624)).

**MIST + MolForge** — 2025 (NeurIPS)
- Task: fingerprint → autoregressive SMILES.
- Reported metrics:
  - Reported 31.75% MSG top-1 was **inflated** by a batch-padding bug.
  - Corrected: **10.73 / 14.48** ([Wild Tab. 4](https://arxiv.org/abs/2606.19624)).
- Code/weights: re-implementation ([MIST-MolForge](https://github.com/harrylaucngd/MIST-MolForge)).
- NIST-free: Yes.
- Runtime / T4: Fast.

**MS-BART** — 2025 (NeurIPS)
- Task: BART over fingerprint and SMILES tokens.
- Reported metrics: MSG 1.07% ([arXiv](https://arxiv.org/abs/2510.20615)).
- Code/weights: open ([repo](https://github.com/OpenDFM/MS-BART)).
- NIST-free: Yes.

**Test-time-tuned LM (Mismetti/IBM)** — 2025/26
- Task: end-to-end transformer pretrained on simulated spectra, then test-time tuning.
- Reported metrics: MSG 3.16%; NPLIB1 12.88% ([arXiv](https://arxiv.org/abs/2510.23746)).
- Training data: pretrained on the Alberts 2024 simulated set. FRIGID excludes it because test-structure overlap is >10% ([FRIGID App. A.6](https://arxiv.org/abs/2604.16648)).
- NIST-free: ? (the simulators were NIST-trained).

**FRIGID** — 2026 (ICML)
- Task: MIST fingerprint plus formula, then a masked-diffusion LM over SAFE strings (pretrained on up to 1B structures), then ICEBERG-guided remask-and-refine.
- Reported metrics:
  - **MSG 18.29 / 22.00**; base model 16.09 / 18.19.
  - NPLIB1 25.03 / 33.37.
  - Generative retrieval on MSG bonus: 45.27 Hit@1 ([arXiv](https://arxiv.org/abs/2604.16648)).
- Code/weights: Apache code; **CC-BY-NC weights**.
- Training data: SAFE-GPT corpus (Apache) plus MSG.
- NIST-free: Yes.
- Runtime / T4: Base model **6.58 s per spectrum** on a 6000 Ada (247M parameters). Full refinement 86 s per spectrum. A T4 is about 3–5× slower **[estimate]**.

**MS-GPT** — 2026
- Task: SAFE-GPT conditioned on fingerprint and formula; queries a band of fingerprint thresholds; LoRA posterior adapter; frequency consensus.
- Reported metrics: **MSG 23.91 / 28.65**; NPLIB1 29.76 / 41.07 ([arXiv](https://arxiv.org/abs/2607.23607)). The provenance of the MIST encoder was not audited **[unverified vs Wild-paper issues]**.
- Code/weights: Apache code; checkpoints on SJTU cloud **[licence unverified]**.
- Training data: 100M structures plus MSG.
- NIST-free: Yes.
- Runtime / T4: Autoregressive with B=100 samples; fast.

**CoRe-Gen** — 2026
- Task: synthetic-spectrum encoder pretraining, noise-matched decoder, differentiable fingerprint bridge.
- Reported metrics:
  - MSG 20.02 / 22.45 ("encoder-aligned").
  - NPLIB1 21.49 / 35.42.
  - Removing synthetic pretraining drops NPLIB1 to 11.46 ([arXiv](https://arxiv.org/abs/2605.12980)).
- Training data: Alberts 2024 simulated set (CFM-ID / ICEBERG / SCARF).
- NIST-free: **?** (the simulators were NIST/METLIN-trained).

**MARLIN** — 2026
- Task: no-formula de novo; DreaMS or MIST encoder plus block-diffusion LM with a mass-shell constraint.
- Reported metrics: NPLIB1 top-1 16.94 (DreaMS) / 19.18 (MIST with predicted formula) ([arXiv](https://arxiv.org/abs/2607.04774)).
- NIST-free: Yes.

**FOAM** — 2026
- Task: formula-constrained graph genetic algorithm seeded from PubChem isomers (true structure removed) plus DiffMS samples, scored by ICEBERG.
- Reported metrics:
  - NIST'20: true structure encountered 68%; **top-1 11%, top-10 31% after 3 generations** with the true structure absent from the seeds.
  - MSG: top-1 1.5%, top-10 10.28% ([arXiv](https://arxiv.org/abs/2602.07709)).
- Code/weights: MIT ([repo](https://github.com/coleygroup/FOAM)).
- Training data: ICEBERG on MSG or NIST.
- NIST-free: Yes (MSG version).
- Runtime / T4: 4 min per instance (3 generations); 20 min full. GLACIER would be about 8× faster.

**DeepMet (Qiang/Skinnider)** — 2026 (Nature)
- Task: chemical LM trained on known metabolites; sampling frequency acts as a prior; filter by mass, rank with CFM-ID.
- Reported metrics:
  - Held-out metabolites from mass alone: 29% top-1, 51% top-3, 72% top-10.
  - Prospective HMDB v5: 22.9% / 61.7%.
  - Combined with MS/MS (CFM-ID): about 52% top-1 ([bioRxiv](https://www.biorxiv.org/content/10.1101/2024.11.13.623458.full.pdf)).
- Code/weights: preprint is "all rights reserved"; code status **[unverified]**.
- Training data: HMDB.
- NIST-free: Yes (LM). The CFM-ID used was NIST/METLIN-trained.

**DarkNPS** — 2021
- Task: same CLM-prior idea for designer drugs.
- Reported metrics: 51% top-1, 86% top-10 ([Princeton](https://collaborate.princeton.edu/en/publications/a-deep-generative-model-enables-automated-structure-elucidation-o/)).

### Foundation models and data

**DreaMS** — 2025 (Nat Biotech)
- What it is: 116M-parameter transformer; self-supervised (masked peaks plus retention order) on GeMS-A10, 24M spectra.
- Reported results:
  - Zero-shot embedding beats MS2DeepScore on Tanimoto correlation.
  - Fingerprint head performs "on par with MIST".
  - Best formula-free kNN (see the kNN entry above) ([PMC full text](https://www.ebi.ac.uk/europepmc/webservices/rest/PMC13090125/fullTextXML)).
- Code/weights: MIT code ([repo](https://github.com/pluskal-lab/DreaMS)); weights CC-BY-4.0.
- Training data: GeMS from GNPS/MassIVE, MIT ([HF](https://huggingface.co/datasets/roman-bushuiev/GeMS)).
- NIST-free: SSL checkpoint yes. Fine-tuned similarity and fluorine models used NIST20 (validation and/or training).
- Runtime / T4: 1M spectra/h on an A100. A T4 is roughly 4–6× slower **[estimate]**.

**MassSpecGym v1.5** — 2026
- What it is: benchmark fixes (canonicalization, data-safe MIST-CF / ICEBERG / DreaMS), and decoder-pretraining sets of 2.5M and 50M molecules excluding Tanimoto ≥0.7 analogs ([GitHub](https://github.com/pluskal-lab/MassSpecGym), [HF](https://huggingface.co/datasets/roman-bushuiev/MassSpecGym)).
- Licence: MIT.
- Training data: MSG.
- NIST-free: Yes.

**SAFE-GPT** — 2023
- What it is: GPT-2 on 1.1B SAFE molecules. It is the base model of FRIGID and MS-GPT ([HF](https://huggingface.co/datasets/datamol-io/safe-gpt)).
- Licence: **Apache-2.0** for both the weights and the dataset.
- NIST-free: Yes.

---

## 2. Cross-cutting findings that matter for us

### 2.1 Benchmark hygiene: what the numbers really mean

The "MassSpecGym in the Wild" audit is by MIT, IOCB and **Enveda** — the hosts' own group ([arXiv 2606.19624](https://arxiv.org/abs/2606.19624)). It found evaluation issues in at least 17 of 26 papers that report MSG results. The main findings:

- **Canonicalization shortcut.**
  - True SMILES kept repository formatting while decoys were RDKit-canonical.
  - A ChemBERTa classifier that never looks at the spectrum reaches 99.66% Hit@1. After correction it gets 8.2%.
  - **Lesson for us:** canonicalize every candidate and training structure identically before any learned ranker sees string- or source-derived features. Check whether "source of candidate" (training set, COCONUT, PubChem tier) leaks label information in a way that will not transfer to test.
- **Spectrum-blind priors are very strong.** Ranking the MSG bonus candidates by PubChem's default (CID) order gives **49.98% Hit@1**, better than every model except augmented MIST.
  - Gupta and Skinnider show that property-matched decoys push spectrum-blind baselines to near random ([bioRxiv](https://www.biorxiv.org/content/10.64898/2026.05.03.722532v1)).
  - In our setting (true PubChem candidates), this "bias" is **exploitable signal for class 1/2**, which is why popularity priors help us.
- **Formula leakage and formula difficulty.**
  - Known formula vs a clean MIST-CF top-1 formula changes MIST mass-track Hit@1 from 51.45 to 26.64.
  - MIST-CF top-1 formula accuracy is only 50.5% on MSG.
  - **Formula/adduct determination is a first-order lever** whenever we restrict candidates by formula.
- **Simulator leakage.** If the ICEBERG used for augmentation saw test structures, Hit@1 inflates by about 10 pts (63.85 → 67.75 in the leaky settings vs 53.76 clean).
  - **Lesson:** forward models used to simulate training data or features must be trained without the validation structures, or validation is optimistic.
- **Decoder memorization.** De novo accuracy rises steeply when Tanimoto ≥0.7 analogs of test molecules are in decoder pretraining (Fig. 2).
  - For our class 3 (absent from PubChem and COCONUT), published de novo top-1 numbers are optimistic. Many MSG test molecules have near analogs in ZINC/PubChem-scale corpora.

### 2.2 Retrieval: what works

- **Synthetic-spectra augmentation of the inverse model is the single largest verified gain.** MIST Hit@1 on MSG bonus went from 9.57 to 53.76 after mixing 92% ICEBERG-simulated spectra of 435k PubChem structures ([Wild App. A.2](https://arxiv.org/abs/2606.19624)).
  - The recipe:
    - 4096-bit Morgan r2 target, cosine loss, iterative "growing" fingerprint.
    - Peak-formula-annotated inputs, up to 10 peaks.
    - 2 peak-attention layers plus 4 refinement layers, hidden size 640.
    - EMA 0.995, 150 epochs, batch 256, lr 7.7e-4 with a cosine schedule.
    - CE grid 5–30 eV for the simulations.
  - CoRe-Gen independently finds that synthetic pretraining doubles downstream de novo top-1 (11.5 → 21.5 on NPLIB1) ([arXiv](https://arxiv.org/abs/2605.12980)).
- **Train longer and fit thresholds.** MIST checkpoints selected by validation BCE were badly under-trained. A fitted binarization threshold plus 600 epochs with the final checkpoint gave +0.09–0.10 Jaccard on scaffold splits ([Coley audit](https://github.com/coleygroup/Audit_ML_MS_analysis)).
- **Loss vs metric trade-off.**
  - Contrastive losses give the best Hit@k. IoU/Tanimoto losses give the best fingerprint similarity, and the two trade off on a Pareto front.
  - At inference, **cosine** scoring beats Tanimoto for every loss.
  - MAP4/RDKit fingerprints retrieve somewhat better than Morgan r2 under IoU loss ([De Waele 2026](https://arxiv.org/abs/2602.16507)).
  - **Lesson:** keep the fingerprint model, but add a contrastive scoring head trained against same-formula candidates.
- **Hard negatives from the same formula.**
  - JESTR candidate regularization: +5.72% rank@1 ([JESTR](https://arxiv.org/abs/2411.14464)).
  - ICEBERG/GLACIER contrastive fine-tuning with 50% same-formula PubChem decoys and 50% graph-mutation decoys: GLACIER NIST random 39.0 → 52.5 ([GLACIER](https://arxiv.org/abs/2606.29161), [ICEBERG](https://www.biorxiv.org/content/10.1101/2025.05.28.656653v1.full)).
  - MSAlign: candidate-InfoNCE beats batch-InfoNCE and regression ([arXiv](https://arxiv.org/abs/2605.19752)).
- **Late score fusion.** A convex combination of heterogeneous scorers, with weights tuned on validation R@1, adds about 10 pts R@1 ([MSAlign](https://arxiv.org/abs/2605.19752)).
  - CASMI 2016: combining fragmenters beat each one, and adding metadata took top-1 from 39% to 79% (see §2.4).
- **Multi-spectrum aggregation.** Merging all spectra of one molecule into a consensus spectrum before ranking beats rank-then-aggregate (mean rank or reciprocal rank) ([MVP](https://www.biorxiv.org/content/10.1101/2025.11.12.688047.full.pdf)).
  - FRIGID scans a CE grid (10–90 eV) and keeps the best-matching simulated CE when CE is uncertain ([FRIGID App. B.3](https://arxiv.org/abs/2604.16648)).
  - Our test has about 4–6 spectra per molecule, so this is directly applicable.
- **Library / nearest-neighbour channel.**
  - When test structures or close analogs are in training (MSG random split: 95% overlap), NN lookup beats learned models.
  - DreaMS-embedding NN is the best formula-free similarity.
  - The training-free "sub-formula rule" (formula-token fragment and neutral-loss vectors plus an element-weighted formula prior, softmax over top-k) matches a well-trained MIST on scaffold splits ([Khoo 2610.02249](https://arxiv.org/abs/2610.02249), [audit](https://github.com/coleygroup/Audit_ML_MS_analysis)).
  - It is cheap to add as features (fingerprint of the kNN-weighted neighbours, scored against candidates).
- **Forward models as rerankers.**
  - On MSG formula retrieval, GLACIER (49.9) and ICEBERG (36–46) are 3–5× better than plain inverse models (MIST 9.6, JESTR 11.9, FLARE 22.7), and roughly on par with augmented MIST (53.8).
  - The two families are complementary: FRIGID uses ICEBERG to correct MIST-driven generations.
  - No paper I found reports a clean MIST+ICEBERG score-fusion number on MSG **[gap; our own fusion is already doing this]**.

### 2.3 Instrument and domain shift

- DreaMS pretraining data is 97% Orbitrap (GeMS-A). Ablations show quality beats quantity ([DreaMS](https://www.ebi.ac.uk/europepmc/webservices/rest/PMC13090125/fullTextXML)). The test set is Bruker timsTOF (QTOF).
- Public ICEBERG/GLACIER MSG weights saw about 100–230k mostly-Orbitrap spectra ([GLACIER](https://arxiv.org/abs/2606.29161), [FRIGID Tab. 12](https://arxiv.org/abs/2604.16648)).
- ICEBERG, GLACIER and MIST-CF all embed adduct, CE and instrument covariates ([Wild App. A.2](https://arxiv.org/abs/2606.19624)).
- Retraining on our 2.5M spectra with instrument conditioning should close part of the timsTOF gap **[inference; untested in the literature]**.
- Domain adaptation (in-domain retraining) dominated de novo accuracy in Che et al.: pretrained DiffMS 7.7% vs retrained 66% top-5, on random splits that are probably leaky ([arXiv](https://arxiv.org/abs/2601.00941)).

### 2.4 CASMI history

- **CASMI 2016** (208 Orbitrap challenges, candidates given) ([J Cheminf](https://pmc.ncbi.nlm.nih.gov/articles/PMC5368104/)):
  - In-silico only: best above 30% top-1 (CSI:IOKR).
  - With metadata: 70% top-1.
  - Post-hoc MetFrag analysis: **reference count alone 143/208 (69%) top-1**; combined MS/MS only 82 (39%); MS/MS + RT + refs 164 (79%).
  - Consensus across fragmenters beat each individual one.
- **CASMI 2017:** CSI:FingerID won cat. 1, 2 and 4, with 33% top-1 in database search, more than 6× the next team ([Jena](https://bio.informatik.uni-jena.de/2017/11/casmi-2017-results-are-out)).
- **CASMI 2022:**
  - Adducts and formulas were 93–96% correct for the best teams; compound classes 69–77%.
  - **2D structure: 26–38% correct** (Dührkop/SIRIUS 26–29%; Nothias/Rutz 25–28%) ([Fiehn lab](https://fiehnlab.ucdavis.edu/casmi/casmi-2022-results)).
- **PubChemLite / metadata:** adding PubMed and patent counts raised MetFrag correct rankings from 6% to 71% (PubChem) and from 22% to 89% (ChemSpider) for 473 environmental standards ([PubChemLite paper](https://www.doi.org/10.1186/S13321-021-00489-0)).
- **Caveat:** these were "popular" anthropogenic compounds. Enveda's test molecules are isolated natural products and analogs, so the prior's strength is lower and it is useless for class 3 **[inference]**.

---

## 3. What the reported numbers imply for our problem

1. **Class 1 and 2 (in PubChem/COCONUT), retrieval among same-formula candidates.**
   - Best clean NIST-free models reach **about 50% Hit@1 among ≤256 same-formula, bio-prioritised PubChem candidates** (augmented MIST 53.8, GLACIER 49.9).
   - A spectrum-blind PubChem prior also gets about 50%.
   - Across all same-formula PubChem isomers (thousands for common formulas; for example 44,374 for C12H18N2O2, [JESTR](https://arxiv.org/abs/2411.14464)), expect a substantial drop. My guess is 20–35% Hit@1 for a single model, and higher with priors **[extrapolation]**.
   - On a COCONUT-restricted pool (our 711k tier), candidate sets are much smaller, so 50–70% top-1 for spectra with a correct formula is plausible **[extrapolation]**.
   - Formula errors cut this roughly in half (MIST 51.5 → 26.6 with predicted formula), unless we keep several formulas or use mass-window candidates.
2. **Class 1 with library spectra.** NN / spectral-library lookup is near-oracle when the structure is in training: 95% overlap gives about 0.95 fingerprint Jaccard ([Khoo](https://arxiv.org/abs/2610.02249)). Exact-structure library hits should reach top-1 in most cases. Errors here are cheap to fix and high-value for MRR.
3. **Class 3 (absent from PubChem and COCONUT).**
   - Even oracle-formula SOTA de novo reaches only about 18–24% top-1 on MSG (FRIGID, MS-GPT). That is inflated by analog memorization; with a predicted formula it is lower (MARLIN NPLIB1 17–19%).
   - The FOAM setting (true structure removed from PubChem seeds) gives 11% top-1 / 31% top-10 on in-distribution NIST, and 1.5% / 10% on MSG.
   - **Realistic expectation for our class 3: about 2–10% top-1, 10–30% top-10**, best for close analogs of COCONUT compounds (Enveda says "natural molecules and their analogs").
   - At MRR@25 that is worth roughly 0.03–0.12 per class-3 molecule. Gating matters: do not displace good retrieval candidates.
4. **Runtime.**
   - With about 400 molecules, ~80 T4-seconds per molecule is available.
   - GLACIER at about 150 spectra/s on a T4 **[estimate]** gives about 12k simulated spectra per molecule: for example 3 CE × 4k candidates.
   - The 711k pool and COCONUT are fixed, so their simulated spectra (and DreaMS/FP embeddings) can be **precomputed offline and shipped as a Kaggle dataset**. That removes forward-model cost for those tiers. Only the PubChem tier and de novo candidates need on-the-fly simulation.
   - FRIGID-base is about 20–30 s per molecule on a T4 **[estimate]**, so it fits for a gated subset of about 100–200 suspected class-3 molecules. Full FRIGID refinement (86 s on Ada) or DiffMS (131 s) only fits for a few dozen.

---

## 4. Licence and NIST checklist for components we might add

- **Allowed (NIST-free, permissive):**
  - ms-pred code (MIT) with the **MSG** ICEBERG/GLACIER weights.
  - DreaMS SSL weights (CC-BY-4.0) and GeMS (MIT).
  - MIST and MIST-CF code (MIT).
  - DiffMS code and weights (MIT).
  - FOAM (MIT).
  - FIORA default model (MIT, MSnLib).
  - SAFE-GPT (Apache-2.0).
  - MassSpecGym v1.5 data and pretraining sets (MIT).
  - JESTR / MVP / ms-mole (MIT).
- **Avoid or check:**
  - FRIGID checkpoints (CC-BY-NC-4.0, so retrain from the Apache code).
  - msbuddy/BUDDY ML model (NIST20).
  - ICEBERG/MARASON NIST weights.
  - CFM-ID (METLIN/NIST).
  - CSI:FingerID / SIRIUS / MSNovelist (licensed web service, NIST in training).
  - Alberts-2024 simulated corpora (built with NIST-trained simulators **[unverified]**).
  - DreaMS fine-tuned heads that touched NIST20.
  - MS-GPT checkpoints (licence of the bundle unverified).

---

## 5. Ranked shortlist: the 5 most promising directions for us

### 1. Simulation-augmented training of our spectrum encoder (FPNet / MIST-style)

**Idea**
- Use a forward model (GLACIER/ICEBERG) trained only on our training split (with timsTOF/instrument and CE conditioning).
- Simulate spectra at a CE grid for **COCONUT plus NP-like PubChem structures** (millions).
- Mix them about 90/10 with real spectra to train the fingerprint and contrastive encoder.
- Add same-formula hard negatives and a cosine/contrastive head.

**Rationale**
- This is the largest clean, audited gain in the literature: 9.6 → 53.8 Hit@1 on MSG bonus ([Wild](https://arxiv.org/abs/2606.19624)).
- It is consistent with CoRe-Gen (2× de novo).
- It specifically helps class 2: structures in COCONUT/PubChem without library spectra.

**Risks**
- Our real set (274k structures) is already 10× MSG, so the marginal gain will be smaller.
- Simulator artifacts and the timsTOF gap.
- About a day of GPU time to simulate millions of spectra (GLACIER 369/s/A5000 means 10M spectra in about 8 h).
- Validation leakage unless the simulator excludes validation structures.

### 2. Retrain the forward model on the full 2.54M competition spectra, then rerank more candidates with precomputed simulations

**Idea**
- Retrain GLACIER (and ICEBERG 2.1), with CF using 50% same-formula PubChem and 50% mutation decoys.
- Precompute simulated spectra for the whole 711k pool at the CE grid offline.
- Score every candidate within the mass/formula window, not just the top-N, and fuse with the fingerprint score using a learned convex combination or LTR.

**Rationale**
- Forward models are the strongest NIST-free single scorers on MSG formula retrieval (GLACIER 49.9).
- Contrastive fine-tuning adds up to 13 pts on NIST.
- The public weights saw only MSG (mostly Orbitrap), while our data includes about 1.16M Enveda-180 spectra from the test platform.

**Risks**
- Training cost: ICEBERG takes about 2 h on MSG; scaling to 2.5M spectra may take days. MAGMa labelling is CPU-heavy.
- Precomputed-spectra dataset size: 711k × 5 CE × about 100 peaks, a few GB, which is fine.
- Gains overlap with what the current ICEBERG/GLACIER fusion already captures.

### 3. Formula/adduct determination plus learned candidate priors as first-class features

**Idea**
- Train a MIST-CF-style formula/adduct ranker on our 2.5M spectra (subformula explanation, isotope cues if available).
- Propagate the top-k formulas with probabilities instead of hard-filtering.
- Learn a "measured/NP-likelihood" prior from PubChem CID order, patent/literature counts (PubChemLite-style), COCONUT membership, NP-likeness and synthetic accessibility, and fuse it in the ranker.

**Rationale**
- A predicted formula halves Hit@1 vs the true formula (51 → 27) ([Wild Tab. 2](https://arxiv.org/abs/2606.19624)). MIST-CF top-1 is only 50% on MSG.
- Spectrum-blind PubChem order alone gives 50% Hit@1. Reference counts alone gave 69% top-1 in CASMI 2016.

**Risks**
- Enveda's isolated natural products may be low-citation, which weakens priors.
- Priors actively hurt class 3 and rare analogs, so the fusion weight must be learned on host-instrument-like validation (the 250 host-measured structures).
- msbuddy is NIST-trained (not allowed).

### 4. Multi-spectrum consensus plus library/analog (kNN) channel upgrades

**Idea**
- Build a per-molecule consensus spectrum (merge peaks across CEs and adducts by subformula, keep the maximum intensity) and score on it (aggregate-then-rank). Also add CE-grid best-match for simulated spectra.
- Add DreaMS-embedding kNN and the training-free sub-formula NN rule: a kNN-weighted fingerprint of the top-k training neighbours, scored against candidates.
- Use exact/near library hits, with analog-shift features as in the public pipeline.

**Rationale**
- MVP: aggregate-then-rank beats rank aggregation.
- NN baselines match a well-trained MIST on scaffold splits and dominate when the structure or an analog is in the library ([Khoo](https://arxiv.org/abs/2610.02249)).
- Cheap: no new big model.

**Risks**
- Limited upside if the current pipeline already does max-aggregation and entropy library search.
- DreaMS is Orbitrap-biased; test this on the host-instrument validation set.

### 5. Gated class-3 generation: fingerprint/formula-conditioned SAFE-GPT/FRIGID-style decoder plus FOAM-style local search, scored by forward model plus fingerprint

**Idea**
- When retrieval confidence is low (selective-prediction scores, [Jürgens 2026](https://arxiv.org/abs/2603.10950)), generate candidates:
  - (a) Fine-tune SAFE-GPT (Apache) or retrain FRIGID-base from Apache code on COCONUT + NP corpora, conditioned on predicted fingerprint and top formulas. Query a band of thresholds as MS-GPT does.
  - (b) Mutate and cross over the top retrieved COCONUT/PubChem candidates under the formula constraint, as FOAM does.
  - (c) Re-score with GLACIER plus the fingerprint, and use generation frequency as a prior (as in DeepMet/MS-GPT).
- Insert into ranks 2–25, not rank 1, unless confident.

**Rationale**
- This is the only path to class-3 credit. Reported top-10 rates are 10–31% when the true structure is absent from PubChem ([FOAM](https://arxiv.org/abs/2602.07709)), and SOTA de novo is 18–24% top-1 with an oracle formula ([FRIGID](https://arxiv.org/abs/2604.16648), [MS-GPT](https://arxiv.org/abs/2607.23607)).

**Risks**
- Published numbers are inflated by analog memorization and formula oracles; expect 2–10% top-1.
- FRIGID weights are NC, so retraining is needed: about 400k steps × batch 576 for the largest model, a large compute cost (smaller models still scale log-linearly).
- T4 latency (about 20–30 s per molecule for the base model).
- Over-insertion can lower MRR on class 1/2.

### Honourable mentions

- **Contrastive spectrum↔molecule-graph head trained with candidate-InfoNCE**, fused late (JESTR/MSAlign style). It adds diversity to the ensemble, but use graph or fingerprint molecule encoders, not SMILES LMs, to avoid canonicalization shortcuts.
- **FIORA (MSnLib-trained, MIT)** as an extra, differently-biased forward scorer for ensembling.
- **Test-time tuning** (Mismetti) is orthogonal to the other ideas, but its gains are small (3% top-1 on MSG).

---

## 6. Source list (main)

- MassSpecGym in the Wild (audit, Enveda co-authors): https://arxiv.org/abs/2606.19624
- MassSpecGym repo / leaderboard CSVs: https://github.com/pluskal-lab/MassSpecGym/tree/main/results ; https://massspecgym.onrender.com
- FRIGID: https://arxiv.org/abs/2604.16648 ; https://github.com/coleygroup/FRIGID ; weights licence https://zenodo.org/api/records/19685145
- GLACIER: https://arxiv.org/abs/2606.29161 ; ms-pred: https://github.com/coleygroup/ms-pred
- ICEBERG 2025: https://www.biorxiv.org/content/10.1101/2025.05.28.656653v1.full
- MARASON: https://arxiv.org/abs/2502.17874
- FOAM: https://arxiv.org/abs/2602.07709
- MS-GPT: https://arxiv.org/abs/2607.23607
- CoRe-Gen: https://arxiv.org/abs/2605.12980
- MARLIN: https://arxiv.org/abs/2607.04774
- DiffMS: https://arxiv.org/abs/2502.09571 ; https://zenodo.org/records/15122968
- MADGEN: https://arxiv.org/abs/2501.01950
- Test-time tuning LM: https://arxiv.org/abs/2510.23746
- De Waele et al. (loss vs retrieval): https://arxiv.org/abs/2602.16507
- NN baselines (Khoo): https://arxiv.org/abs/2610.02249 ; audit: https://github.com/coleygroup/Audit_ML_MS_analysis
- MSAlign: https://arxiv.org/abs/2605.19752
- FLARE: https://pmc.ncbi.nlm.nih.gov/articles/PMC12873900/
- MVP: https://www.biorxiv.org/content/10.1101/2025.11.12.688047.full.pdf
- JESTR: https://arxiv.org/abs/2411.14464
- DreaMS: https://www.ebi.ac.uk/europepmc/webservices/rest/PMC13090125/fullTextXML ; https://github.com/pluskal-lab/DreaMS ; https://zenodo.org/records/10997887
- Foundation-model review (PRISM, LSM1): https://www.ebi.ac.uk/europepmc/webservices/rest/PMC13470971/fullTextXML
- DeepMet: https://www.biorxiv.org/content/10.1101/2024.11.13.623458.full.pdf
- Formula/structure comparative analysis: https://arxiv.org/abs/2601.00941
- BUDDY (NIST-trained): https://www.biorxiv.org/content/10.1101/2022.08.03.502704.full.pdf
- CASMI 2016: https://pmc.ncbi.nlm.nih.gov/articles/PMC5368104/ ; CASMI 2017: https://bio.informatik.uni-jena.de/2017/11/casmi-2017-results-are-out ; CASMI 2022: https://fiehnlab.ucdavis.edu/casmi/casmi-2022-results
- PubChemLite: https://www.doi.org/10.1186/S13321-021-00489-0
- Gupta & Skinnider (decoys): https://www.biorxiv.org/content/10.64898/2026.05.03.722532v1
- SpecBridge (withdrawn): https://arxiv.org/abs/2601.17204
- Selective prediction: https://arxiv.org/abs/2603.10950
- Competition facts: https://finance.yahoo.com/healthcare/articles/enveda-launching-next-alphafold-contest-120700676.html ; https://github.com/shiferaxa/casmi26
