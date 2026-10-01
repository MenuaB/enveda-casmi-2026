"""Reference-safe frozen B/G feature extraction for one disjoint EXP010 shard."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import pickle
import sys
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[3]
EXP = ROOT / "experiments/exp010"
PRIVATE = Path(os.environ.get("EXP010_PRIVATE_ROOT", "/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_010"))
RAW = ROOT / "data/raw/release-9423f90ec08b941a/train.parquet"
META = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_001/processed/audit-9423f90ec08b941a-e3ea00987d0c19b9/row_metadata.parquet")
NOTEBOOK = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_009/notebooks/g/exp009_g.ipynb")


def digest(path: Path) -> str:
    value = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            value.update(block)
    return value.hexdigest()


def _lookup() -> dict[str, str]:
    value = {"train.parquet": str(RAW)}
    assets = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_009/adaptation/b_assets")
    for name in ("rank_train.npz", "sim_rank_rows_nofp.npz", "fp_single_s2.pt", "fp_merged_m1.pt"):
        value[name] = str(assets / name)
    for root in (Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_003/kaggle_private_deployment_assets"),
                 ROOT / "data/external/public_analogue/2026-09-17", ROOT / "data/raw",
                 Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_009")):
        if root.is_dir():
            for path in root.rglob("*"):
                if path.is_file(): value.setdefault(path.name, str(path))
    return value


def prepare_parent_modules(output: Path) -> Any:
    """Materialize the frozen notebook modules; only the file lookup is local."""
    output.mkdir(parents=True, exist_ok=True)
    lookup = _lookup(); notebook = json.loads(NOTEBOOK.read_text())
    for cell in notebook["cells"]:
        if cell["cell_type"] != "code": continue
        code = "".join(cell["source"])
        if not code.startswith("%%writefile "): continue
        target, body = code.split("\n", 1); name = Path(target.split(maxsplit=1)[1]).name
        if name == "casmi_engine.py": body += "\n_EXP010_LOOKUP = " + repr(lookup) + "\ndef find(name):\n    return _EXP010_LOOKUP[name]\n"
        (output / name).write_text(body)
    sys.path.insert(0, str(output))
    import casmi_engine as engine
    import glacier_runtime as runtime
    return engine, runtime, lookup


def source_index(engine: Any, library: dict[str, np.ndarray], allowed: np.ndarray) -> dict[str, Any]:
    rows = np.flatnonzero(np.isfinite(library["nm"]) & (library["row_p"] >= 0) & allowed)
    ordered = rows[np.argsort(library["nm"][rows], kind="mergesort")]
    return {"lib_rows": ordered, "lib_nm": library["nm"][ordered],
            "all": engine._reps(library, rows),
            "pos": engine._reps(library, rows[library["pol"][rows] == 1]),
            "neg": engine._reps(library, rows[library["pol"][rows] == -1])}


def reference_mask(library: dict[str, np.ndarray], query_source: str, cohort: str, regime: str,
                   forbidden_pool_ids: np.ndarray) -> np.ndarray:
    """Return the pre-retrieval spectral-reference policy for one query cohort.

    R1 evaluation deliberately retains independently acquired references.  R2
    removes the held-out identities, while training R2 additionally removes its
    own identity later in ``restricted_channels``.  This function is kept pure
    so a mixed-source shard cannot accidentally inherit its first cohort.
    """
    mask = library["source"] != str(query_source)
    if regime == "R2" or cohort == "training":
        mask &= ~np.isin(library["row_p"], forbidden_pool_ids)
    return mask


def combined_polarity_analogs(engine: Any, polarity_matches: list[tuple[np.ndarray, np.ndarray]]) -> list[tuple[int, float]]:
    """Apply the parent aggregation once across positive and negative matches."""
    present = [(identities, values) for identities, values in polarity_matches if len(identities)]
    if not present:
        return []
    return engine.top_analogs(np.concatenate([item[0] for item in present]), np.concatenate([item[1] for item in present]))


def restricted_channels(engine: Any, library: dict[str, np.ndarray], index: dict[str, Any], models: Any,
                        test: pd.DataFrame, excluded_pool: set[int]) -> tuple[list[tuple[str, pd.DataFrame]], list[dict[str, Any]]]:
    """Exact B channels with exclusions applied before direct/analogue retrieval."""
    import pv
    from pv import CFG
    mols = list(test.groupby("molecule_id", sort=True)); recs = []
    for mid, sub in mols:
        specs = []
        for row in sub.itertuples():
            mz, intensity = np.asarray(row.ms2_mzs, np.float32), np.asarray(row.ms2_normalized_intensities, np.float32)
            keep = mz <= float(row.precursor_mz) + 2.; mz, intensity = mz[keep], intensity[keep]
            specs.append((mz, intensity / intensity.max() if len(intensity) and intensity.max() > 0 else intensity))
        masses = pv.neutral_mass(sub.precursor_mz.values.astype(float), sub.adduct.astype(str).values); masses = masses[np.isfinite(masses)]
        rec: dict[str, Any] = {"mid": str(mid), "cand": np.zeros(0, np.int64)}
        if len(masses):
            target = float(np.median(masses)); modes = np.where(sub.ionization_mode.astype(str).eq("positive"), 1., -1.)
            prepared = [engine.clean(*item) for item in specs]; keep = [item for item, value in enumerate(prepared) if len(value[0])]
            prepared = [prepared[item] for item in keep]; p = sub.precursor_mz.values.astype(float)[keep]; signs = modes[keep]
            tol = target * CFG.PPM_WIN / 1e6; left = np.searchsorted(index["lib_nm"], target - tol, "left"); right = np.searchsorted(index["lib_nm"], target + tol, "right")
            rows = index["lib_rows"][left:right]; rows = rows[~np.isin(library["row_p"][rows], list(excluded_pool))]
            identities, inverse = np.unique(library["row_p"][rows], return_inverse=True)
            direct = np.zeros((max(len(prepared), 1), len(identities)), np.float32); shifted = np.zeros_like(direct)
            for view, (qm, qi) in enumerate(prepared):
                if not len(rows): break
                values = pv.search(qm, qi, rows, library["off"], library["mz"], library["it"], CFG.MZ_TOL, CFG.INT_FLOOR, CFG.MAX_PEAKS, CFG.INT_POWER, CFG.ENT_WEIGHT)
                np.maximum.at(direct[view], inverse, values)
                values = pv.search_shift_rows(qm, qi, rows, library["off"], library["mz"], library["it"], CFG.MZ_TOL, CFG.INT_FLOOR, CFG.MAX_PEAKS, CFG.INT_POWER, CFG.ENT_WEIGHT, (p[view] - library["prec"][rows]).astype(np.float32))
                np.maximum.at(shifted[view], inverse, values)
            def analogue_raw(name: str, query: list[Any]) -> tuple[np.ndarray, np.ndarray]:
                block = index[name]
                identities, values = engine.analog_search(block, query, target) if query else (np.zeros(0, np.int64), np.zeros(0, np.float32))
                # A representative is one row per candidate identity; excluding
                # an identity therefore removes it after exact similarity and
                # before the parent top-k aggregation without changing others.
                allowed = ~np.isin(identities, list(excluded_pool))
                return identities[allowed], values[allowed]
            candidates = engine.pool_window(target, CFG.PPM_WIN)
            if not len(candidates): candidates = engine.pool_window(target, CFG.PPM_FALLBACK)
            import pv_fp
            energy = np.asarray([engine.parse_ce(value) for value in sub.collision_energy_ev.values], np.float32)
            logits = pv_fp.molecule_logits(models, specs, sub.precursor_mz.values.astype(np.float32), list(sub.adduct.astype(str)), list(sub.instrument_type.astype(str)), energy, modes)
            pos = {int(value): item for item, value in enumerate(identities)}; take = np.asarray([pos.get(int(value), -1) for value in candidates], dtype=np.int64); has = take >= 0
            ana_p, ana_s = analogue_raw("all", prepared)
            pol_p, pol_s = [], []
            for sign, name in ((1, "pos"), (-1, "neg")):
                identities, values = analogue_raw(name, [query for query, value in zip(prepared, signs) if value == sign])
                if len(identities):
                    pol_p.append(identities); pol_s.append(values)
            # This is the frozen parent contract: combine raw polarity matches,
            # deduplicate by identity using their maximum, then sort/truncate.
            anapol = combined_polarity_analogs(engine, list(zip(pol_p, pol_s, strict=True)))
            rec.update(target=target, cand=candidates, zlog=None if logits is None else logits.astype(np.float32), specs=specs, mode=float(np.mean(modes)), modes=modes,
                       adducts=list(sub.adduct.astype(str)), precursors=list(sub.precursor_mz.astype(float)), instruments=list(sub.instrument_type.astype(str)),
                       ana=engine.top_analogs(ana_p, ana_s), anapol=anapol)
            for name, values in (("lib", direct.max(0)), ("lib_mean", direct.mean(0)), ("libsh", shifted.max(0)), ("lib_cnt", np.bincount(inverse, minlength=len(identities)).astype(np.float32))):
                out = np.zeros(len(candidates), np.float32); out[has] = values[take[has]]; rec[name] = out
        recs.append(rec)
    return mols, recs


def main() -> None:
    parser = argparse.ArgumentParser(); parser.add_argument("--shard", type=int, required=True); parser.add_argument("--limit-identities", type=int); parser.add_argument("--cohorts", nargs="+"); args = parser.parse_args()
    suffix = f"-smoke{args.limit_identities}" if args.limit_identities else ""
    part_root = PRIVATE / "features" / "parts" / f"shard-{args.shard}{suffix}"
    attempt = os.environ.get("SLURM_JOB_ID", "manual")
    output = part_root / f"attempt-{attempt}"; output.mkdir(parents=True, exist_ok=False)
    engine, runtime, lookup = prepare_parent_modules(output / "modules")
    all_assignments = pq.read_table(PRIVATE / "execution/assignments.parquet").to_pandas()
    assignments = all_assignments.copy(); query = pq.read_table(PRIVATE / "execution/query_spectra.parquet").to_pandas()
    assignments = assignments[assignments.shard.eq(args.shard)].copy(); query = query[query.shard.eq(args.shard)].copy()
    if args.cohorts:
        allowed_cohorts = set(args.cohorts)
        assignments = assignments[assignments.cohort.isin(allowed_cohorts)].copy()
        query = query[query.cohort.isin(allowed_cohorts)].copy()
    if args.limit_identities:
        keep = sorted(assignments.identity.astype(str).unique())[:args.limit_identities]
        assignments = assignments[assignments.identity.astype(str).isin(keep)].copy(); query = query[query.identity.astype(str).isin(keep)].copy()
    # Query input is recovered by immutable raw row index; no candidate or outcome
    # field participates in membership/source/mask construction.
    raw = pq.ParquetFile(RAW); starts = [0]
    for item in range(raw.num_row_groups): starts.append(starts[-1] + raw.metadata.row_group(item).num_rows)
    frames = []
    for group in range(raw.num_row_groups):
        selected = query[(query.row_index >= starts[group]) & (query.row_index < starts[group + 1])]
        if len(selected):
            frame = raw.read_row_group(group).take(pa.array((selected.row_index - starts[group]).astype("int64").tolist())).to_pandas()
            frame["identity"] = selected.identity.astype(str).tolist(); frame["query_source"] = selected.query_source.astype(str).tolist(); frame["cohort"] = selected.cohort.astype(str).tolist(); frame["view_rank"] = selected.view_rank.astype(int).tolist(); frame["content_hash"] = selected.content_hash.astype(str).tolist(); frames.append(frame)
    test = pd.concat(frames, ignore_index=True)
    library = engine.load_library(str(RAW)); metadata = pq.read_table(META, columns=["row_index", "source", "content_hash"]).to_pandas().sort_values("row_index")
    if not np.array_equal(metadata.row_index.to_numpy(), np.arange(len(library["prec"]))): raise RuntimeError("reference metadata is not raw-row aligned")
    library["source"] = metadata.source.astype(str).to_numpy(); library["content"] = metadata.content_hash.astype(str).to_numpy(); del metadata
    engine.POOL = engine.build_pool(library, 8); library["row_p"] = engine.POOL["k2i"].reindex(library["ik"]).fillna(-1).values.astype(np.int64); del library["ik"], library["smi"]
    import pv_fp
    single, merged, _ = pv_fp.load_fp_models([lookup["fp_single_s2.pt"], lookup["fp_merged_m1.pt"]], "cuda")
    models = single, merged, "cuda"
    devconf = set(all_assignments.loc[all_assignments.cohort.isin(["development", "confirmation"]), "identity"].astype(str))
    old_np = set(pq.read_table("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_004/wrapup/np_assignments.parquet", columns=["identity"]).column("identity").to_pylist())
    sealed = set(pq.read_table("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_004/splits/assignments.parquet", columns=["identity", "cohort"]).to_pandas().query("cohort == 'confirmation'").identity.astype(str))
    forbidden_eval = devconf | old_np | sealed
    forbidden_pool_ids = np.asarray([engine.POOL["k2i"].get(value, -1) for value in forbidden_eval], dtype=np.int64)
    all_recs: list[dict[str, Any]] = []; context: dict[str, Any] = {}
    for regime in ("R1", "R2"):
        for source, sub in test.groupby("query_source", sort=True):
            for cohort, cohort_sub in sub.groupby("cohort", sort=True):
                base_mask = reference_mask(library, str(source), str(cohort), regime, forbidden_pool_ids)
                index = source_index(engine, library, base_mask)
                available_content = set(library["content"][base_mask])
                frame = cohort_sub.copy(); frame["molecule_id"] = [f"{row.cohort}|{row.identity}|{regime}" for row in frame.itertuples()]
                for mid, group in frame.groupby("molecule_id", sort=True):
                    identity = str(group.identity.iloc[0]); excluded = set()
                    if regime == "R2" and str(cohort) == "training": excluded.add(int(engine.POOL["k2i"].get(identity, -1)))
                    copies = set(group.content_hash.astype(str)) & available_content if "content_hash" in group else set()
                    # Exact copies can change a representative. They are rare (and
                    # audited) but must rebuild the index before retrieval rather
                    # than filter after top-k selection.
                    query_index = source_index(engine, library, base_mask & ~np.isin(library["content"], list(copies))) if copies else index
                    mols, recs = restricted_channels(engine, library, query_index, models, group, excluded); all_recs.extend(recs)
                    context[mid] = {"identity": identity, "cohort": str(cohort), "query_source": str(source), "regime": regime}
    engine.compute_frag(all_recs, 8); ours, blocks = engine.fit_rankers(lookup["sim_rank_rows_nofp.npz"]); s_ours = engine.score_molecules(all_recs, ours, blocks, use_fp=False)
    pvr, _ = engine.fit_pv_rankers(lookup["rank_train.npz"]); s_pv = engine.score_molecules(all_recs, pvr, ["base"], use_fp=True); baseline, _ = engine.adaptive_blend_scores(s_pv, s_ours, all_recs)
    orders, evidence, diagnostics = __import__("casmi_exp010.glacier_evidence", fromlist=["rerank_with_evidence"]).rerank_with_evidence(all_recs, baseline, engine.POOL, lookup["glacier_msg_best.ckpt"], runtime)
    with (output / "raw.pkl").open("wb") as stream: pickle.dump({"recs": all_recs, "context": context, "s_pv": s_pv, "s_ours": s_ours, "baseline": baseline, "orders": orders, "evidence": evidence, "pool": {key: engine.POOL[key] for key in ("keys", "smiles", "mass")}, "diagnostics": diagnostics}, stream, protocol=5)
    receipt = {"shard": args.shard, "queries": len(context), "diagnostics": diagnostics, "raw_sha256": digest(output / "raw.pkl"), "path": str(output)}
    (output / "receipt.json").write_text(json.dumps(receipt, indent=2) + "\n")
    temporary = part_root / "latest.json.tmp"; temporary.write_text(json.dumps(receipt, indent=2) + "\n"); temporary.replace(part_root / "latest.json")


if __name__ == "__main__": main()
