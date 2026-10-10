"""Canonical data locations. Large artifacts never live in git."""
import os
DATA = os.environ.get("CASMI_DATA", "/mnt/weka/mbedrosian/data/enveda-casmi-2026")
ART = os.path.join(DATA, "CASMI_Experiment_015")
EXT = os.path.join(DATA, "external_v2")
TRAIN_PARQUET = os.path.join(DATA, "CASMI_Experiment_001/raw/release-9423f90ec08b941a/train.parquet")
UNIVERSE = os.environ.get("CASMI_UNIVERSE", os.path.join(ART, "universe_v1"))
SPECTRA = os.path.join(ART, "spectra_v1")
HARNESS = os.environ.get("CASMI_HARNESS", os.path.join(ART, "harness_v1"))
SCORER_NB = os.path.join(DATA, "CASMI_Experiment_004/official_scorer/casmi-mean-reciprocal-rank.ipynb")
