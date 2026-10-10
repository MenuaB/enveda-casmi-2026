# Chapter-2 download manifest

Written 2026-10-06 for EXP015 onward. Everything lands under
`/mnt/weka/mbedrosian/data/enveda-casmi-2026/external_v2/<item>/` with a
`SOURCE.json` per item recording:

- URL, version or record ID, and access date;
- licence, file list, bytes and SHA-256;
- the filter applied, if any.

`/mnt/weka` has ~35 TB free (91% used), so stay inside the size budgets
below. URLs are starting points. Resolve the current release and record what
you actually took.

Licence rule (CI-031): keep CC0, CC BY, CC BY-SA, MIT, Apache, BSD and
host-approved assets. Drop anything NIST-derived, HMDB-derived, NC or ND,
and commercial vendor libraries. When unsure, download into `quarantine/` and
don't use it until the ledger says it's clean.

## Tier 1 — needed in week 1 (EXP015 depends on these)

| # | Item | Source | Keep | Why | Budget |
|---|---|---|---|---|---|
| 1 | PubChem CID→SMILES | `https://ftp.ncbi.nlm.nih.gov/pubchem/Compound/Extras/CID-SMILES.gz` | all | candidate universe; CID number ≈ deposition order (time split) | ~10 GB gz |
| 2 | PubChem CID→PMID, CID→Patent | same folder: `CID-PMID.gz`, `CID-Patent.gz` | all | our own prior (P5): literature/patent counts | ~5–15 GB gz |
| 3 | PubChem CID→InChIKey, CID→Mass/Formula | same folder (`CID-InChI-Key.gz`, `CID-Mass.gz`) | all | fast keying and mass indexing before RDKit canonicalisation | ~10 GB gz |
| 4 | PubChem SID counts per CID (data-source count) | PubChem FTP `Compound/Extras/CID-SID.gz` | counts only | prior feature (as used by the public popularity arrays) | ~5 GB gz |
| 5 | COCONUT, latest full release (CSV + SDF) | `https://coconut.naturalproducts.net/download` | all (CC BY 4.0) | NP candidate universe | ~2 GB |
| 6 | COCONUT 1.0 / 2021 archive | Zenodo (search "COCONUT 2021"; record the ID) | all | old snapshot for the time-split class-3 regime | ~1 GB |
| 7 | LOTUS frozen release | Zenodo ("LOTUS frozen"; wikidata NP occurrences, CC0) | structures + taxa | NP universe; biosynthetic-edit seeds | ~1 GB |
| 8 | NPAtlas full download | `https://www.npatlas.org/download` | structures, origin organism, publication year | NP universe; publication year gives a second time split | <1 GB |
| 9 | PubChemLite (Aug 28 2026) | Zenodo record 22143400 (CI-023) | all | exposome subset; prior feature | <1 GB |
| 10 | Enveda-180 Zenodo release | Zenodo record 21346580 (host-approved) | all spectra incl. in-source-fragment adducts | 816 structures absent from train (real held-out queries); extra timsTOF spectra for Mirror | a few GB |
| 11 | GNPS libraries, current | `https://external.gnps2.org/gnpslibrary` (per-library MGF/JSON) | CC0/BY/BY-SA records; drop GNPS-NIST14-MATCHES and NC/ND libs | extra real spectra and structures beyond the train snapshot | ~5–20 GB |
| 12 | MassBank release 2026.03 | GitHub `MassBank/MassBank-data` releases (or Zenodo mirror) | CC0/BY/BY-SA records | same | ~2 GB |
| 13 | MoNA exports | `https://mona.fiehnlab.ucdavis.edu/downloads` | CC0/BY/BY-SA records; drop NIST/HMDB-derived | same | ~5–10 GB |
| 14 | MassSpecGym | HF `roman-bushuiev/MassSpecGym` (+ candidate sets, MCES folds) | all | sanity benchmark for our models against published numbers | ~5 GB |

## Tier 2 — needed by weeks 2–3 (models)

| # | Item | Source | Keep / note | Used by |
|---|---|---|---|---|
| 15 | ms-pred code (ICEBERG, GLACIER, MARASON training code) | `https://github.com/coleygroup/ms-pred` | code (MIT) + **MassSpecGym weights only**. No NIST weights, no MARASON weights. | Mirror (EXP017), simulator for EXP019 |
| 16 | DreaMS code + SSL checkpoint | `https://github.com/pluskal-lab/DreaMS`, Zenodo 10997887 | GeMS-only self-supervised checkpoint (CC BY 4.0). Not the NIST20 fine-tuned heads. | Judge encoder init (EXP018) |
| 17 | MIST + MIST-CF code | `https://github.com/samgoldman97/mist`, `.../mist-cf` | code; we already hold the MSG MIST checkpoint (EXP011) | formula ranker; subformula labelling; Judge baseline |
| 18 | FIORA | `https://github.com/BAMeScience/fiora` | code + open weights if the licence is clean | optional second simulator |
| 19 | FOAM | `https://github.com/coleygroup/FOAM` | code (MIT) | class-3 search (EXP020) |
| 20 | FRIGID code | `https://github.com/coleygroup/FRIGID` | **code only** (Apache). Checkpoints are CC-BY-NC (Zenodo 19685145): don't use. | class-3 generator retrain (EXP020) |
| 21 | SAFE-GPT | HF `datamol-io/safe-gpt` (model + tokenizer) | Apache | class-3 generator base (EXP020) |
| 22 | DiffMS code + weights | GitHub coleygroup/DiffMS, Zenodo 15122968 (MIT) | for comparison only; check training data before use | EXP020 baseline |
| 23 | Audit code ("MassSpecGym in the Wild") | `https://github.com/coleygroup/Audit_ML_MS_analysis` | MIT | correct evaluation protocol, sub-formula rule baseline |

## Tier 3 — optional / later

| # | Item | Note |
|---|---|---|
| 24 | GeMS (DreaMS pretraining spectra) | HF `roman-bushuiev/GeMS`. Terabytes: take a subset (e.g. GeMS-A10) only if Judge pretraining needs more unlabelled spectra. |
| 25 | CFM-ID 4 (docker + weights) | Host allowed it (CI-031), but its training data are METLIN/NIST. Optional diversity simulator only, never a core dependency. |
| 26 | Enveda MS2Mol / EnvedaDark supplements | Check ChemRxiv for EnvedaDark spectra (226 NP absent from databases). If public and licensed, it's the best real class-3 test set there is. |
| 27 | shiferaxa/casmi26 public harness | `https://github.com/shiferaxa/casmi26`. Read its split design; it claims only np-examples tracked the LB. |

## Do not download / do not use

- NIST anything, including the ICEBERG PubChem atlas (NIST'23 weights) and
  any NIST-trained ICEBERG/MARASON/DreaMS heads.
- msbuddy/BUDDY, CSI:FingerID, SIRIUS (NIST/commercial training).
- METLIN, mzCloud and vendor libraries.
- Anything keyed to the visible `test.parquet` molecule IDs (CI-026).

## Already on disk (reuse, don't re-download)

- `train.parquet` (SHA `9423f90e…`) under `CASMI_Experiment_001/raw/`.
- The EXP012 15.4 GB public bundle (`CASMI_Experiment_012/assets/`): 105M-row
  PubChem tier, 711k pool, FPNet banks, ICEBERG/GLACIER packages,
  COCONUT/ChEBI/LIPID MAPS candidates, public popularity arrays.
- MSG GLACIER checkpoint (`CASMI_Experiment_009/models/`) and MSG MIST
  (`CASMI_Experiment_011/models/`).
- The official scorer (`CASMI_Experiment_004/official_scorer/`).
- COCONUT 2026-09 (`CASMI_Experiment_001/external/coconut/`); refresh to
  latest anyway for item 5.
