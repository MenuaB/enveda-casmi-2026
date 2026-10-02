# EXP011 sources and asset inspection — 2026-10-02

## Primary model sources

- [MassSpecGym MIST release](https://zenodo.org/records/11580401), v2:
  `mist_fp.ckpt`, 103,416,120 bytes; publisher MD5
  `5de817f9016b594db4965e7bceee4705` matched downloaded bytes. The
  [record API](https://zenodo.org/api/records/11580401) declares CC-BY-4.0.
  Local SHA-256 is pinned in `manifests/model_source.json`.
- [MSG source branch](https://github.com/Janne98/mist/tree/mass-spec-gym),
  inspected revision `16b44380097c658f36a4e6043a63988f47abf9ce`.
  [MIT license](https://github.com/Janne98/mist/blob/16b44380097c658f36a4e6043a63988f47abf9ce/LICENSE.md).
- [MSG native subformula invocation](https://github.com/Janne98/mist/blob/16b44380097c658f36a4e6043a63988f47abf9ce/data_processing/MassSpecGym/01_run_subform.sh)
  and [assignment implementation](https://github.com/Janne98/mist/blob/16b44380097c658f36a4e6043a63988f47abf9ce/src/mist/subformulae/assign_subformulae.py):
  formula-dependent spectral preprocessing, 20 ppm and 50-peak defaults.
- [MSG retrieval script](https://github.com/Janne98/mist/blob/16b44380097c658f36a4e6043a63988f47abf9ce/run_scripts/MassSpecGym/retrieval_fp.py)
  uses fingerprint cosine. [Native featurizers](https://github.com/Janne98/mist/blob/16b44380097c658f36a4e6043a63988f47abf9ce/src/mist/data/featurizers.py)
  define Morgan4096 separately from other Morgan radii.

The checkpoint was downloaded and loaded on CPU for metadata inspection only.
No model object, predictions or accuracy evaluation ran. Selected metadata are
saved in the source manifest. Source paths point to MSG and no initial or forward
augmentation checkpoint is recorded. The generic README also discusses CSI2022
and NIST: those examples are not the selected asset and must not be followed.

## Competition context

Authenticated Kaggle `competition_leaderboard_view` on October 2 returned
leading public scores .471, .440 and .435. The .114 difference from our .357
is public-score context, not a private-score estimate. This supersedes older
September 29 references to .440 as the leader.

Existing verified organizer guidance permits permissively released MSG models:
[host clarification](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/742991#3527946).
See `docs/COMMUNITY_INSIGHTS.md` CI-020 for the authenticated September 26
retrieval and limits. Ordinary web retrieval failed October 2; no new host reply
was verified here. Reconcile current rules on execution, without treating code
licensing alone as training-data eligibility or demanding new organizer approval
when existing guidance applies. No message to the host is authorized.

CI-014 preserves prior participants' weak MIST/DreaMS results. They are cautionary
reports from different pipelines, not proof of failure or gain in ours. MIST's
formula requirement is why EXP011 restricts comparisons to same-formula slots.

## Alternatives considered

[DreaMS](https://github.com/pluskal-lab/DreaMS) exposes pretrained spectral
embeddings, while [its released weights](https://zenodo.org/records/10997887)
contain SSL/embedding checkpoints. Direct candidate-structure scoring would
require an additional reference-based or trained bridge; no verified drop-in
structure scorer was identified in this review. [ms-mole](https://github.com/gdewael/ms-mole)
provides retrieval training code and a frozen-DreaMS-plus-trained-head path;
its inspected README did not establish a downloadable trained checkpoint for
our task. These remain alternatives, not authorized fallback experiments.

This is a bounded model/source review, not an exhaustive literature survey.
MIST's usefulness and deployment compatibility remain unmeasured. Formula slots,
H+-only support and existing catalog coverage limit possible improvement.
