"""EXP027 Part M (M6): the matcher's reproducibility manifest and an explicit leakage check.

    build_manifest.py [--out manifests/matcher_manifest.json]

For every matcher run: the training script and its git SHA, the arguments and seed, the data manifests' sha256, the checkpoint sha256, the step / hours / skipped-step counts and why it stopped.
Leakage check, recomputed here and not copied from the prep scripts: the proxy identities (NPX + their harness twin component, CAT2, ABS) must be in no pool truth, no pool negative (candidate rows carry
their key), no twin list, and no training spectrum (a spectrum is trained on only if its official key is a pool truth). The peak-level check of the proxy queries against train.parquet is T2 of
manifests/proxy_leakage.json and is referenced, not repeated.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO))
import prep_pools as PP  # noqa: E402
from casmi_harness.packed import Packed  # noqa: E402

D27 = PP.D / "CASMI_Experiment_027" / "matcher"
RUNS = {"M-A": "ma_c27", "M-B": "mb_c27", "M-B2 (seed repeat)": "mb_c28", "M-B-NT (twins off)": "mb_c27_notwins"}
DIRTY_EVIDENCE = {"M-A on the first pools (DECISIONS 24)": "ma_s27", "M-B on the first pools (DECISIONS 24)": "mb_s27"}   # not eligible for the gates
DREAMS_CKPT = PP.D / "CASMI_Experiment_016/models/dreams/ssl_model.ckpt"
DREAMS_LICENCE = PP.D / "external_v2/code/DreaMS/LICENSE"


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 24), b""):
            h.update(b)
    return h.hexdigest()


def leakage(pools_dir: Path, cat_dir: Path, twins_dir: Path) -> dict:
    structs = pd.read_parquet(PP.STRUCTS, columns=["key", "smiles", "formula", "twin", "fold_scaffold", "is_np_examples", "n_spectra"])
    bad, info = PP.excluded_keys(structs)
    pools_full = pd.read_parquet(pools_dir / "pools.parquet")
    pools = pools_full[["key"]]
    cs = pd.read_parquet(pools_dir / "cand_smiles.parquet", columns=["row", "key"])
    bad_rows = set(cs.row[cs.key.isin(bad)].tolist())
    neg_rows = {r for lst in pools_full.hard for r in lst} | {r for lst in pools_full.rand for r in lst}
    cat = pd.read_parquet(cat_dir / "cat_table.parquet", columns=["key"])
    tw = pd.read_parquet(twins_dir / "twins.parquet")
    tw_all = {t for ts in tw.twins for t in ts}
    meta = Packed().meta
    train_rows = meta[meta.source.str.startswith("train") & ~meta.flag_adduct_bad & ~meta.flag_isf]
    trained_keys = set(train_rows.official_key[train_rows.official_key.isin(set(pools.key))])
    out = {
        "excluded_identities": info,
        "pools_dir": str(pools_dir), "cat_dir": str(cat_dir), "twins_dir": str(twins_dir),
        "pool_truths": int(len(pools)), "pool_truths_in_excluded": len(set(pools.key) & bad),
        "pool_negative_rows_used": len(neg_rows), "pool_negatives_in_excluded": len(neg_rows & bad_rows),
        "decoy_table_rows": int(len(cat)), "decoy_table_in_excluded": int(cat.key.isin(bad).sum()),
        "twin_truth_keys_in_excluded": len(set(tw.key) & bad), "twin_negatives_in_excluded": len(tw_all & bad),
        "trained_spectrum_identities": len(trained_keys), "trained_spectrum_identities_in_excluded": len(trained_keys & bad),
        "peak_level_check": "manifests/proxy_leakage.json T2: 0 signature candidates and 0 exact matches between the proxy queries and the filtered train.parquet",
    }
    out["passed"] = all(out[k] == 0 for k in ("pool_truths_in_excluded", "pool_negatives_in_excluded", "decoy_table_in_excluded", "twin_truth_keys_in_excluded", "twin_negatives_in_excluded", "trained_spectrum_identities_in_excluded"))
    return out


def run_entry(name: str, rd: str) -> dict:
    p = D27 / "runs" / rd
    e = {"run": rd, "dir": str(p)}
    tm = p / "train_manifest.json"
    if not tm.exists():
        e["status"] = "no train_manifest.json (still running, or aborted)"
        return e
    m = json.loads(tm.read_text())
    best = p / "best.pt"
    e.update(status="finished", stopped_by=m.get("stopped_by"), steps=m.get("steps"), hours=m.get("hours"), best_val_score=m.get("best_val_score"), skipped_nonfinite_steps=m.get("skipped_nonfinite_steps"),
             params_total=m.get("params_total"), params_per_pair=m.get("params_per_pair"), seed=m["args"].get("seed"), args=m["args"], git=m.get("git"), best_sha256=sha256(best) if best.exists() else None,
             best_sha256_recorded_by_training=m.get("best_sha256"))
    if best.exists() and e["best_sha256"] != e["best_sha256_recorded_by_training"]:
        e["WARNING"] = "best.pt hash differs from the hash recorded at the end of training"
    return e


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=REPO / "experiments/exp027/manifests/matcher_manifest.json")
    a = ap.parse_args()
    head = subprocess.run(["git", "-C", str(REPO), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    man = {
        "date": pd.Timestamp.utcnow().strftime("%Y-%m-%d"), "repo_head": head,
        "code": {f: sha256(REPO / "experiments/exp027/matcher" / f) for f in ("train.py", "model.py", "data.py", "features.py", "score.py", "prep_pools.py", "prep_twins.py", "prep_cat_table.py", "make_clean_inputs.py", "eval_proxy.py", "score_resolution.py", "scorer_parity.py", "batch_dependence.py")},
        "data": {"pools_clean_parquet_sha256": sha256(D27 / "pools_clean" / "pools.parquet"), "pools_clean_manifest": json.loads((D27 / "pools_clean" / "pools_clean_manifest.json").read_text()),
                 "cand_smiles_sha256": sha256(D27 / "pools" / "cand_smiles.parquet"), "twins_sha256": sha256(D27 / "twins" / "twins.parquet"), "decoy_table_clean_sha256": sha256(D27 / "cat_clean" / "cat_table.parquet"),
                 "pools_manifest": json.loads((D27 / "pools" / "pools_manifest.json").read_text()), "twins_manifest": json.loads((D27 / "twins" / "twins_manifest.json").read_text()),
                 "spectra": "train.parquet only (packed_v1 rows with source train*, not adduct-bad, not in-source-fragment); MassSpecGym is not used in v1 (DECISIONS 15)"},
        "licences": {"train.parquet": "competition data (Kaggle competition rules)", "EXP020 universe": "CC0 / CC BY (PubChem, COCONUT, LOTUS, NPAtlas, ChEBI, LIPID MAPS as recorded in the universe manifest)",
                     "DreaMS code": f"MIT ({DREAMS_LICENCE.read_text().splitlines()[0]}; Copyright 2024 Roman Bushuiev)", "DreaMS SSL weights (M-B only)": f"{DREAMS_CKPT} sha256 {sha256(DREAMS_CKPT)}; host-allowed, CI register",
                     "our code": "this repository", "NIST": "not used"},
        "inference": {"head_mode_for_all_gate_and_replication_readings": "fp32_last", "why": "DECISIONS 30/31: bf16 output ties inflate the logged validation MRR; the final Linear is evaluated in fp32 (Matcher.head_mode, default bf16 = as trained)",
                      "note_hours": "`hours` of a resumed run is the resumed segment only (mb_c28: first segment 2.67 h, mb_c27_notwins: 2.62 h)"},
        "runs": {n: run_entry(n, r) for n, r in RUNS.items()},
    }
    seen = {}
    for n, e in {**man["runs"]}.items():
        if e.get("status") != "finished":
            continue
        a_ = e["args"]
        k = (a_["pools"], a_["cat"], a_["twins"])
        if k not in seen:
            seen[k] = leakage(Path(k[0]), Path(k[1]), Path(k[2]))
        e["leakage_check"] = seen[k]
    man["leakage_check_all_runs_passed"] = bool(seen) and all(v["passed"] for v in seen.values()) and all(e.get("status") == "finished" for e in man["runs"].values())
    man["dirty_input_evidence_runs"] = {n: {"run": r, "eligible_for_gates": False, **{k: v for k, v in run_entry(n, r).items() if k in ("status", "best_val_score", "steps", "hours", "stopped_by", "skipped_nonfinite_steps")},
                                           "leakage_check": leakage(*[Path(x) for x in (run_entry(n, r).get("args", {}).get(k_) for k_ in ("pools", "cat", "twins"))]) if run_entry(n, r).get("args") else None}
                                       for n, r in DIRTY_EVIDENCE.items()}
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(man, indent=1))
    print(json.dumps({"runs": {n: (v.get("status"), v.get("best_val_score"), v.get("skipped_nonfinite_steps"), v.get("leakage_check", {}).get("passed")) for n, v in man["runs"].items()},
                      "all_runs_clean": man["leakage_check_all_runs_passed"], "dirty_evidence": {n: v.get("leakage_check", {}).get("passed") for n, v in man["dirty_input_evidence_runs"].items()}}, indent=1))


if __name__ == "__main__":
    main()
