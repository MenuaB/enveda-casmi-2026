# EXP009 source review — 2026-09-26

## Verified baseline

Use [EXP008's manifest](../exp008/manifests/champion.json) and
[measured report](../exp008/reports/SHORT_REPORT.md): .341, submission 56576504,
notebook version 1. The author's source updated after our snapshot; retain our
pinned bytes. The name “protected bio-db tail” does not describe the executed
two-ranker pipeline faithfully. No bio-db expansion ran in our reproduction.

## Official model source

[ms-pred](https://github.com/coleygroup/ms-pred), inspected Git revision
`708148c2a8eb0c32120644436fefd2fe90cd2214`, MIT code license. Its README links
separate open MassSpecGym GLACIER and ICEBERG weights. Only those weights are
eligible candidates here; the adjacent NIST offerings are not substitutes.
The [GLACIER paper](https://arxiv.org/abs/2606.29161) and upstream speed/accuracy
claims motivate a test, not a CASMI gain forecast. No checkpoint was downloaded
or executed in this planning task; file hash, size, exact variant and compatibility
remain execution-stage checks.

Inspected entry points at that revision:
- `src/ms_pred/glacier/predict_smis_joint.py`: single-device inference supported;
  expensive molecular featurization is cached. Default checkpoint is NIST and
  unknown instrument silently falls back to Orbitrap: override both explicitly.
- `src/ms_pred/common/chem_utils.py`: categories Orbitrap/QTOF/IT-FT/Unknown;
  `collision_energy_to_float` parses numbers, it does not establish eV/NCE parity.
- `configs/glacier/joint_train_msg.yaml` and
  `configs/glacier/joint_contr_finetune_msg.yaml`: native MSG model/training settings.
  Contrastive path `src/ms_pred/glacier/train_contr_joint.py` accepts an initial
  training checkpoint. Its default huge PubChem negative map must be replaced
  with our small training-only candidate pool, not downloaded wholesale.
- Launcher defaults of 32–64 workers, 200 epochs and multiple GPUs exceed this
  experiment's limits. Use plan/config limits and record the patch.

## Competition/community evidence

- [Host MassSpecGym clarification](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/742991#3527946):
  host explicitly allows MassSpecGym and permissively released models trained
  on it; commercial/restricted NIST and METLIN are counterexamples. Retrieved
  through the authenticated Kaggle discussion API; ordinary web fetch failed.
- [Host on training-derived models](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/743236#3528347):
  released competition training data combine open sources; models trained on
  them may be open-sourced. Preserve reproducibility and source provenance.
- [NP ranking diagnostics](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/742055):
  participant reports substantial candidate-present isomer errors, weak incremental
  ICEBERG evidence and a fingerprint fine-tune that regressed publicly. These are
  not independent reproduction or proof GLACIER/adaptation will succeed.
- [Thirty-submission lessons](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/743254):
  participant argues for structure-dependent fragmentation and reports conflicting
  proxies. See CI-016 for limitations; hidden composition is not established.

## Deferred alternatives, preserved for later

[FIORA](https://github.com/BAMeScience/fiora), inspected revision
`e19ef82c9a6cb9dbac92bce23e914008f1aeb44e`, packages an open MSnLib-v7-trained
`fiora_OS_v1.0.0` checkpoint. Its model parameters list HCD only; four supported
precursor modes are [M+H]+, [M-H]-, [M]+ and [M]-. The generic encoder's Q-TOF
category does not establish Q-TOF training support in these actual weights.
Do not silently relabel timsTOF as HCD. Earlier paper models used restricted
training sources, so “FIORA” alone is not an adequate provenance description.

[PubChemLite August 2026](https://zenodo.org/records/22143400) provides a bounded
catalog-expansion option for later, if candidate-absent evidence justifies it.
Do not assume a Kaggle fingerprint mirror contains a full mass-searchable catalog
rather than visible-test-selected structures. A larger pool can harm ranking.

These leads and the separate Enveda-180 eligibility question remain in the shared
community register even though they are outside this experiment.
