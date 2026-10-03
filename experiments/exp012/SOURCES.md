# EXP012 source inspection — 2026-10-03

## Primary and fallback

- [Wang v29](https://www.kaggle.com/code/wangpenghua/casmi26-v29-fusion-pop-glmh),
  notebook ID 136597487. Source SHA
  `092249f5be321e64c418332accc0c2ace6e7721d7e9c566ef47072375ef0237f`.
  Author-reported .415; public popularity-array substitution is explicitly
  disclosed. Source snapshots and metadata were downloaded through Kaggle's
  authenticated API. Ordinary web rendering was unavailable.
- [Public v4b](https://www.kaggle.com/code/huseyinemreaksoy/casmi26-sub-v4b-0-409-on-the-public),
  notebook ID 136654213, author-reported .409. Pinned separately in the source
  manifest. Later source versions are not automatically the originally scored
  version; our frozen public source is the object of reproduction.

These are source/author claims, not scores achieved in our account. Both sources
declare the same 14 datasets. The previously inaccessible Ahmed-assets concern
is superseded **for metadata and file-list access** by this design's successful
API checks. Full binary acquisition, model execution and score are still pending.

## Access and provenance checks performed

All dataset metadata/file lists and selected README/license/manifest files were
retrieved and saved privately under EXP012 `source_audit/`. Compact access, size,
license and snapshot hashes are in `manifests/assets.json`. Total listed bytes:
15,370,477,622, approximately 14.31 GiB. No inference or bulk model download ran.

- [v4b assets](https://www.kaggle.com/datasets/ahmedberatozer/casmi26-v4b-models):
  feature-family manifest and DreaMS attribution notice downloaded. Dataset
  description ties models/data to competition training plus COCONUT. `fe_D.pt`
  is documented as a DreaMS-derived fingerprint predictor.
- [GLACIER package](https://www.kaggle.com/datasets/ahmedberatozer/casmi26-glacier):
  notice identifies ms-pred revision 708148c2a8eb and the same MSG best.ckpt SHA
  prefix as EXP009, stripped to hyperparameters/state tensors. Tensor equality
  is the publisher's claim and remains an execution verification step.
- [ICEBERG package](https://www.kaggle.com/datasets/ahmedberatozer/casmi26-iceberg):
  notice declares MSG `msg_all`, MIT inference source and stripped checkpoints.
  README documents the separate RDKit 2025.03.6 subprocess environment and
  exit-zero/null-score failure behavior. Do not interpret success exit as health.
- [Public popularity](https://www.kaggle.com/datasets/dmitriigluzdov/casmi26-pubchem-popularity-prior):
  README and manifest specify public PubChem-derived row-aligned arrays, tier
  105,875,489 and pool 710,701. Use only the four original arrays read by the source;
  later annotations do not authorize new feature engineering. The manifest pins
  original array hashes; additional preview files need not be downloaded locally.

The source includes a visible-test hash switch and silent stage fallbacks. These
are execution hazards we will explicitly control, not scientific features to
reproduce. Main RDKit and simulator RDKit versions differ intentionally.

## Rules and licensing context

Several datasets say `Other`; training-derived descriptions say their inputs
include CC-BY-NC components and COCONUT CC-BY-4.0. The ChEBI/LIPID MAPS asset
lists CC-BY-NC-SA-4.0; it was already part of our public-baseline lineage. Source
license notices distinguish underlying components. Do not infer prize eligibility
or ineligibility solely from the broad dataset label or a participant's warning.

Existing organizer guidance:
[MSG-trained open models](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/742991#3527946)
and [competition-training models](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/743236#3528347),
previously authenticated and recorded in CI-020. This design did not verify a new
organizer reply or a blanket exemption for every downstream asset. Apply existing
guidance and check concrete lineage/terms; escalate only a specific unresolved
conflict after independent preparation, not a hypothetical licensing question.

No messages to authors or organizers were sent or authorized. No new terms were
accepted. Preserve the applicable component notices in the private reproduction.
