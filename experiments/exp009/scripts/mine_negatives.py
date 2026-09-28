"""Mine up to five fixed hard negatives per identity with frozen B ranking."""

from __future__ import annotations

import importlib
import json
import pickle
import sys
from functools import lru_cache
from pathlib import Path

import h5py
import numpy as np
import pandas as pd
import pyarrow.parquet as pq
import torch
from rdkit import Chem
from rdkit.Chem import rdMolDescriptors

ROOT = Path(__file__).resolve().parents[3]
PRIVATE = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_009")
PARENT = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_008/notebooks/public/exp008_public.ipynb")
POOL_PATH = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_002/wrapup/native_pool_dbd2e59bfbdc4e83.pkl")
TRAIN = ROOT / "data/raw/release-9423f90ec08b941a/train.parquet"
DATA = PRIVATE / "adaptation/upstream"
ASSETS = PRIVATE / "adaptation/b_assets"
WORK = PRIVATE / "adaptation/b_mining"


def materialize_engine() -> None:
    notebook = json.loads(PARENT.read_text())
    cells = {"pv.py": 6, "pv_fp.py": 8, "casmi_engine.py": 10}
    WORK.mkdir(parents=True, exist_ok=True)
    for name, index in cells.items():
        source = "".join(notebook["cells"][index]["source"]).split("\n", 1)[1]
        if name == "casmi_engine.py":
            source = source.replace(
                "def molecule_channels(L, I, specs, precs, pols, target):",
                "def molecule_channels(L, I, specs, precs, pols, target, exclude_ik=None):",
            )
            source = source.replace(
                'crow = I["lib_rows"][lo:hi]',
                'crow = I["lib_rows"][lo:hi]\n'
                '    if exclude_ik is not None:\n'
                '        crow = crow[L["ik"][crow] != exclude_ik]',
            )
            source = source.replace(
                'p, s = analog_search(I["all"], Q, target)\n    ana = top_analogs(p, s)',
                'p, s = analog_search(I["all"], Q, target)\n'
                '    if exclude_ik is not None:\n'
                '        keep_ref = POOL["keys"][p] != exclude_ik\n'
                '        p, s = p[keep_ref], s[keep_ref]\n'
                '    ana = top_analogs(p, s)',
            )
            source = source.replace(
                'p, s = analog_search(I[name], QQ, target); ps.append(p); ss.append(s)',
                'p, s = analog_search(I[name], QQ, target)\n'
                '            if exclude_ik is not None:\n'
                '                keep_ref = POOL["keys"][p] != exclude_ik\n'
                '                p, s = p[keep_ref], s[keep_ref]\n'
                '            ps.append(p); ss.append(s)',
            )
            source = source.replace(
                'molecule_channels(L, I, specs, sub.precursor_mz.values.astype(np.float64), modes, target)',
                'molecule_channels(L, I, specs, sub.precursor_mz.values.astype(np.float64), modes, target, exclude_ik=mid)',
            )
        (WORK / name).write_text(source)


def query_frame() -> pd.DataFrame:
    labels = pd.read_csv(DATA / "labels.tsv", sep="\t")
    split = pq.read_table(PRIVATE / "adaptation/split_rows.parquet").to_pandas()
    split = split[split.spec.isin(labels.spec)].set_index("spec")
    rows = []
    with h5py.File(DATA / "spec_files.hdf5") as spectra:
        for label in labels.itertuples():
            text = spectra[f"{label.spec}.ms"][0]
            if isinstance(text, bytes):
                text = text.decode()
            peak_lines = text.split(">collision", 1)[1].splitlines()[1:]
            peaks = np.asarray([[float(value) for value in line.split()[:2]]
                                for line in peak_lines if line.strip()], dtype=float)
            frozen = split.loc[label.spec]
            rows.append({
                "molecule_id": frozen.identity,
                "ms2_mzs": peaks[:, 0].tolist(),
                "ms2_normalized_intensities": peaks[:, 1].tolist(),
                "precursor_mz": float(label.precursor),
                "adduct": label.ionization,
                "ionization_mode": "positive" if label.ionization.endswith("+") else "negative",
                "instrument_type": label.instrument,
                "collision_energy_ev": [float(frozen.energy)],
            })
    return pd.DataFrame(rows)


@lru_cache(maxsize=200_000)
def equivalent_key(smiles: str) -> str | None:
    try:
        from rdkit.Chem.MolStandardize import rdMolStandardize
        molecule = Chem.MolFromSmiles(smiles)
        if molecule is None:
            return None
        molecule = rdMolStandardize.TautomerEnumerator().Canonicalize(molecule)
        return Chem.MolToInchiKey(molecule)[:14]
    except Exception:
        return None


def main() -> None:
    output = PRIVATE / "adaptation/fixed_negatives.json"
    if output.exists():
        raise FileExistsError(output)
    pv_rows = ASSETS / "rank_train.npz"
    with np.load(pv_rows) as frozen_rank_rows:
        if frozen_rank_rows["X"].shape != (142_762, 31):
            raise RuntimeError(f"unexpected EXP008 ranker features: {frozen_rank_rows['X'].shape}")
    materialize_engine()
    sys.path.insert(0, str(WORK))
    engine = importlib.import_module("casmi_engine")
    pv_fp = importlib.import_module("pv_fp")
    library = engine.load_library(TRAIN)
    with POOL_PATH.open("rb") as source:
        pool = pickle.load(source)
    pool["fp"] = pool.pop("_fp")
    pool["k2i"] = pd.Series(np.arange(len(pool["keys"])), index=pool["keys"])
    pool["k2i"] = pool["k2i"][~pool["k2i"].index.duplicated()]
    engine.POOL = pool
    library["row_p"] = pool["k2i"].reindex(library["ik"]).fillna(-1).values.astype(np.int64)
    index = engine.build_index(library)
    models = sorted(ASSETS.rglob("fp_*.pt"))
    if not models:
        raise FileNotFoundError("FPNet model assets are not present")
    device = "cuda" if torch.cuda.is_available() else "cpu"
    single, merged, _ = pv_fp.load_fp_models([str(path) for path in models], device)
    molecules, records = engine.compute_channels(library, index, (single, merged, device), query_frame())
    del index, library, single, merged
    engine.compute_frag(records, workers=8)
    rank_rows = next(ASSETS.rglob("sim_rank_rows_nofp.npz"))
    rankers, blocks = engine.fit_rankers(rank_rows)
    score_ours = engine.score_molecules(records, rankers, blocks, use_fp=False)
    del rankers
    pv_rankers, _ = engine.fit_pv_rankers(pv_rows)
    score_pv = engine.score_molecules(records, pv_rankers, ["base"], use_fp=True)
    del pv_rankers
    scores, _ = engine.adaptive_blend_scores(score_pv, score_ours, records)
    target_smiles = pd.read_csv(DATA / "labels.tsv", sep="\t").drop_duplicates("spec")
    frozen = pq.read_table(PRIVATE / "adaptation/split_rows.parquet").to_pandas()
    target_by_identity = frozen[frozen.spec.isin(target_smiles.spec)].drop_duplicates("identity").set_index("identity").smiles
    fixed = {}
    audit = {
        "identities": 0,
        "with_five": 0,
        "with_fewer_than_five": 0,
        "without_negatives": 0,
        "same_formula_selected": 0,
    }
    for record in records:
        identity = record["mid"]
        ranked = record["cand"][np.argsort(-scores[identity], kind="mergesort")]
        target_smi = target_by_identity[identity]
        target_key = equivalent_key(target_smi)
        target_formula = rdMolDescriptors.CalcMolFormula(Chem.MolFromSmiles(target_smi))
        same_formula, other, seen = [], [], set()
        for candidate in ranked:
            smiles = str(pool["smiles"][candidate])
            key = equivalent_key(smiles)
            if key is None or key == target_key or key in seen:
                continue
            seen.add(key)
            molecule = Chem.MolFromSmiles(smiles)
            destination = same_formula if rdMolDescriptors.CalcMolFormula(molecule) == target_formula else other
            destination.append(smiles)
            if len(same_formula) >= 5 and len(other) >= 5:
                break
        chosen = (same_formula + other)[:5]
        fixed[identity] = chosen
        audit["identities"] += 1
        audit["with_five"] += int(len(chosen) == 5)
        audit["with_fewer_than_five"] += int(len(chosen) < 5)
        audit["without_negatives"] += int(len(chosen) == 0)
        audit["same_formula_selected"] += min(5, len(same_formula))
    expected_identities = len(target_by_identity)
    if audit["identities"] != expected_identities:
        raise RuntimeError(
            f"fixed-negative coverage failed: {audit}, expected={expected_identities}"
        )
    output.write_text(json.dumps({"decoys": fixed, "audit": audit}, indent=2) + "\n")
    print(json.dumps(audit, indent=2))


if __name__ == "__main__":
    main()
