"""Scheduled core computation for EXP004.

This adapter calls EXP003's frozen label-free provider directly, but writes no
EXP003 artifact and regenerates all feature matrices against EXP004 exclusions.
It intentionally opens development only; confirmation is not hydrated here.
"""
from __future__ import annotations

import copy
import hashlib
import json
import time
from collections import Counter, defaultdict
from functools import lru_cache
from pathlib import Path

import joblib
import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq
import yaml
from sklearn.ensemble import HistGradientBoostingClassifier

from .core import agreement_features, atomic_json, paired_interval, sample_training_rows, sha256, stable_hash
from .run import Exp004Error, ledger, mpath, outroot, repo


def _runtime_config() -> dict:
    cfg = yaml.safe_load((repo() / "configs/exp003.yaml").read_text())
    cfg["paths"]["repo_root"] = str(repo())
    cfg["paths"]["output_data_root"] = str(outroot(EXP4))
    cfg["paths"]["manifests"] = "experiments/exp004/.runtime/manifests"
    cfg["paths"]["ledger"] = "experiments/exp004/.runtime/ledger.jsonl"
    return cfg


def _runtime_manifest(cfg: dict, assignments: Path, queries: Path) -> None:
    path = repo() / cfg["paths"]["manifests"] / "inventory_and_split.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"assignments_path": str(assignments), "query_spectra_path": str(queries)}) + "\n")


def _subset_queries(source: Path, *, cohort: str, draw: int | None, max_views: int | None = None) -> list[dict]:
    rows = pq.read_table(source).to_pylist()
    if cohort == "training":
        return [row for row in rows if row["cohort"] == "training"]
    grouped: dict[str, list[dict]] = {}
    result = [row for row in rows if row["cohort"] == "training"]
    for row in rows:
        if row["cohort"] == cohort:
            grouped.setdefault(str(row["identity"]), []).append(row)
    for identity, values in grouped.items():
        values.sort(key=lambda x: int(x["view_rank"]))
        if draw is None:
            result.extend(values)
            continue
        anchor, rest = values[0], values[1:]
        if max_views == 1:
            result.append(anchor)
            continue
        rest.sort(key=lambda x: stable_hash(f"20260924|{identity}|{draw}|{x['row_index']}"))
        limit = 3 if max_views is None else max_views
        result.extend([anchor, *rest[:max(0, limit - 1)]])
    return result


def _write_queries(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    pq.write_table(pa.Table.from_pylist(rows), path, compression="zstd")


def _produce_records(cfg: dict, *, assignments: Path, source_queries: Path, cohort: str, draw: int | None,
                     max_views: int | None = None) -> np.ndarray:
    """Re-run encoder fusion and every feature channel for one actual selected view set."""
    from casmi_exp003.run import _feature_records, stage_encoder_logits
    temporary = outroot(EXP4) / "runtime" / f"{cohort}-{'all' if draw is None else f'draw{draw}'}.parquet"
    rows = _subset_queries(source_queries, cohort=cohort, draw=draw, max_views=max_views)
    _write_queries(temporary, rows)
    _runtime_manifest(cfg, assignments, temporary)
    stage_encoder_logits(cfg, repo() / "configs/exp003.yaml", confirmation=False)
    # The adapter's query parquet contains no training rows for development draws;
    # _feature_records still includes the frozen development+confirmation exclusion union.
    ids = {str(row["identity"]) for row in pq.read_table(assignments).to_pylist() if row["cohort"] == cohort}
    records = _feature_records(cfg, cohort=cohort, identities=ids, encoder_manifest="encoder_training_development.json")
    return np.asarray(records, dtype=object)


def _fit(records: np.ndarray, *, formula_preferred: bool, agreement: bool) -> tuple[HistGradientBoostingClassifier, dict]:
    from casmi_exp003.run import _candidate_pool
    cfg = _runtime_config(); pool = _candidate_pool(cfg)
    smiles = {str(identity): str(pool["smiles"][index]) for identity, index in pool["identity_to_index"].items()}
    prepared = []; audit = Counter(); changed = 0; formula_available = 0
    for identity, regime, candidate_ids, features, positions, detail in records:
        if len(positions) != 1:
            audit["answer_not_unique_or_absent"] += 1; continue
        candidate_smiles = np.asarray([smiles.get(str(x), "") for x in candidate_ids], object)
        take, row_audit = sample_training_rows(identity=str(identity), regime=str(regime), candidate_ids=candidate_ids,
                                                base=np.asarray(features), candidate_smiles=candidate_smiles,
                                                formula_preferred=formula_preferred, seed=20260918)
        if not len(take): audit[str(row_audit["reason"])] += 1; continue
        if row_audit.get("same_formula_available"): formula_available += 1
        if formula_preferred:
            ordinary, _ = sample_training_rows(identity=str(identity), regime=str(regime), candidate_ids=candidate_ids,
                                                base=np.asarray(features), candidate_smiles=candidate_smiles,
                                                formula_preferred=False, seed=20260918)
            changed += int(not np.array_equal(take, ordinary))
        x = agreement_features(features) if agreement else np.asarray(features)
        prepared.append((str(identity), x[take], len(take) - 1))
    if not prepared: raise Exp004Error("no naturally trainable EXP004 rows")
    per_id = Counter(item[0] for item in prepared); xs=[]; ys=[]; ws=[]
    for identity, x, negatives in prepared:
        scale = 1 / per_id[identity]
        xs.append(x); ys.append(np.r_[1, np.zeros(negatives, np.int8)])
        ws.append(np.r_[0.5 * scale, np.full(negatives, 0.5 * scale / negatives)])
    x, y, w = np.concatenate(xs), np.concatenate(ys), np.concatenate(ws)
    hp = EXP4["factorial"]["hyperparameters"]
    model = HistGradientBoostingClassifier(loss=hp["loss"], learning_rate=hp["learning_rate"], max_iter=hp["max_iter"], max_leaf_nodes=hp["max_leaf_nodes"], max_depth=hp["max_depth"], min_samples_leaf=hp["min_samples_leaf"], l2_regularization=hp["l2_regularization"], early_stopping=False, random_state=hp["random_state"]).fit(x, y, sample_weight=w)
    return model, {"trainable_query_regimes": len(prepared), "trainable_identities": len(per_id), "rows": len(y), "formula_available_pairs": formula_available, "changed_sampling_pairs": changed, "skips": dict(audit), "feature_dimension": int(x.shape[1])}


def _rank(ids: np.ndarray, score: np.ndarray, answer: str) -> tuple[float, int | None]:
    order = np.lexsort((np.asarray(ids, str), -np.asarray(score, float)))
    found = np.flatnonzero(np.asarray(ids, str)[order] == answer)
    if not len(found): return 0.0, None
    rank = int(found[0]) + 1
    return (1 / rank if rank <= 25 else 0.0), rank


def _evaluate(records: np.ndarray, models: dict[str, object]) -> list[dict]:
    output=[]
    for identity, regime, ids, features, positions, detail in records:
        entry={"identity": str(identity), "regime": str(regime), "candidate_count": len(ids), **dict(detail)}
        for arm, model in models.items():
            if not len(ids): score=np.empty(0)
            elif arm == "F": score=np.asarray(features)[:, 15]
            elif arm in {"B01", "B11"}: score=model.predict_proba(agreement_features(features))[:, 1]
            else: score=model.predict_proba(features)[:, 1]
            value, rank = _rank(ids, score, str(identity)) if len(ids) else (0.0, None)
            entry[f"{arm}_mrr"] = value; entry[f"{arm}_rank"] = rank
        output.append(entry)
    return output


def _aggregate(draws: dict[str, list[dict]], arms: list[str]) -> dict:
    # mean each identity across all five draw results before cohort mean.
    by_key: dict[tuple[str, str], dict[str, list[float]]] = defaultdict(lambda: defaultdict(list))
    for draw_rows in draws.values():
        for row in draw_rows:
            for arm in arms: by_key[(row["identity"], row["regime"])][arm].append(float(row[f"{arm}_mrr"]))
    result={}
    for regime in ("R1", "R2"):
        rows=[value for (identity, row_regime), value in sorted(by_key.items()) if row_regime == regime]
        values={arm: np.asarray([np.mean(row[arm]) for row in rows], float) for arm in arms}
        metrics={arm: {"n": len(values[arm]), "mrr_at_25": float(values[arm].mean())} for arm in arms}
        comparisons={}
        for left, right in (("A", "B10"), ("B00", "B10"), ("A", "B01"), ("B00", "B01"), ("A", "B11"), ("B00", "B11"), ("B00", "B11")):
            if left in values and right in values:
                comparisons[f"{right}_minus_{left}"] = paired_interval(values[left], values[right], seed=20260924 + len(comparisons), resamples=5000)
        result[regime]={"metrics": metrics, "comparisons": comparisons}
    return result


def run(config: dict, *, only_draw: int | None = None) -> dict:
    global EXP4
    EXP4 = config
    cohorts=json.loads(mpath(config, "cohorts.json").read_text()); assignments=Path(cohorts["assignments_path"]); queries=Path(cohorts["query_spectra_path"])
    runtime=_runtime_config(); runtime_dir=repo()/runtime["paths"]["manifests"]; runtime_dir.mkdir(parents=True, exist_ok=True)
    # Training uses the all-view policy once; fresh exclusions are active in both regimes.
    store=outroot(config)/"features"; store.mkdir(parents=True, exist_ok=True)
    training_path=store/"training.npz"
    training=(np.load(training_path,allow_pickle=True)["records"] if training_path.is_file() else _produce_records(runtime, assignments=assignments, source_queries=queries, cohort="training", draw=None))
    if not training_path.is_file(): np.savez_compressed(training_path, records=training)
    models={}; audits={}
    for arm, formula, agree in (("B00", False, False), ("B10", True, False), ("B01", False, True), ("B11", True, True)):
        path=outroot(config)/"models"/f"{arm}.joblib"; path.parent.mkdir(parents=True, exist_ok=True)
        if path.is_file():
            model=joblib.load(path); audit={"resumed_existing_model": True}
        else:
            model, audit=_fit(training, formula_preferred=formula, agreement=agree); joblib.dump(model,path)
        models[arm]=model; audits[arm]={**audit,"path":str(path),"sha256":sha256(path)}
    frozen=json.loads(mpath(config,"preflight.json").read_text())["frozen_exp003_assets"]
    models={"A":joblib.load(frozen["A"]["path"]), "H2":joblib.load(frozen["H2"]["path"]), "F":None, **models}
    all_path=store/"development_all.npz"
    all_records=(np.load(all_path,allow_pickle=True)["records"] if all_path.is_file() else _produce_records(runtime, assignments=assignments, source_queries=queries, cohort="development", draw=None))
    if not all_path.is_file(): np.savez_compressed(all_path,records=all_records)
    draw_rows={"all":_evaluate(all_records,models)}
    requested=range(5) if only_draw is None else (only_draw,)
    for draw in requested:
        path=store/f"development_draw{draw}.npz"
        records=(np.load(path,allow_pickle=True)["records"] if path.is_file() else _produce_records(runtime,assignments=assignments,source_queries=queries,cohort="development",draw=draw))
        if not path.is_file(): np.savez_compressed(path,records=records)
        draw_rows[str(draw)]=_evaluate(records,models)
    if only_draw is not None:
        payload={"stage":"S2_S4_draw","draw":only_draw,"created_utc":time.strftime("%Y-%m-%dT%H:%M:%SZ",time.gmtime()),"records":len(draw_rows[str(only_draw)]),"feature_path":str(store/f"development_draw{only_draw}.npz"),"feature_sha256":sha256(store/f"development_draw{only_draw}.npz")}
        atomic_json(mpath(config,f"draw_{only_draw}.json"),payload); ledger(config,"S2_S4_draw","completed",draw=only_draw,manifest_sha256=sha256(mpath(config,f"draw_{only_draw}.json")))
        return payload
    # Refuse to summarize a partially regenerated primary endpoint.
    for draw in range(5):
        if str(draw) not in draw_rows:
            records=np.load(store/f"development_draw{draw}.npz",allow_pickle=True)["records"]
            draw_rows[str(draw)]=_evaluate(records,models)
    primary=_aggregate({key:value for key,value in draw_rows.items() if key != "all"}, list(models))
    all_summary=_aggregate({"all":draw_rows["all"]}, list(models))
    # First-failure taxonomy for A on the all-view fresh development cohort.
    taxonomy=Counter()
    for row in draw_rows["all"]:
        if row["regime"] != "R2": continue
        if row.get("status") != "supported": bucket="no_usable_view_or_encoder"
        elif not row.get("full_catalog_answer_present", False): bucket="answer_absent_full_pool"
        elif not row.get("mass_filter_answer_present", False): bucket="answer_absent_mass_window"
        elif row["A_rank"] is None or row["A_rank"] > 25: bucket="admitted_rank_over_25"
        elif row["A_rank"] == 1: bucket="rank_1"
        else: bucket="rank_2_to_25"
        taxonomy[bucket] += 1
    gates=[]
    for arm in ("B10","B01","B11"):
        r1,r2=primary["R1"]["metrics"],primary["R2"]["metrics"]
        a=all_summary["R2"]["metrics"]
        gates.append({"arm":arm,"r2_vs_a":r2[arm]["mrr_at_25"]-r2["A"]["mrr_at_25"]>=.010,"r2_vs_b00":r2[arm]["mrr_at_25"]-r2["B00"]["mrr_at_25"]>=.005,"r1":r1[arm]["mrr_at_25"]-r1["A"]["mrr_at_25"]>=-.010,"all_r2":a[arm]["mrr_at_25"]-a["A"]["mrr_at_25"]>=-.010})
    eligible=[x for x in gates if all(x.values())]
    selected=max(eligible,key=lambda x:primary["R2"]["metrics"][x["arm"]]["mrr_at_25"])["arm"] if eligible else None
    payload={"stage":"S2_S4_core","created_utc":time.strftime("%Y-%m-%dT%H:%M:%SZ",time.gmtime()),"training":audits,"development_primary":primary,"development_all_views":all_summary,"failure_taxonomy_R2_A":dict(taxonomy),"selection": {"gates":gates,"selected_arm":selected,"confirmation_opened":False,"reason": "no eligible development challenger" if selected is None else "selection frozen; confirmation not implemented by this job"},"actual_feature_cache":"fresh EXP004 generation","np_safety":"untested: no non-fit NP identities available after exposure union"}
    atomic_json(mpath(config,"core_results.json"),payload); ledger(config,"S2_S4_core","completed",manifest_sha256=sha256(mpath(config,"core_results.json")))
    return payload


def run_one_view_diagnostic(config: dict) -> dict:
    """Run the frozen A/H2 one-view endpoint without fitting or selection."""
    global EXP4
    EXP4 = config
    cohorts = json.loads(mpath(config, "cohorts.json").read_text())
    assignments, queries = Path(cohorts["assignments_path"]), Path(cohorts["query_spectra_path"])
    runtime = _runtime_config()
    (repo() / runtime["paths"]["manifests"]).mkdir(parents=True, exist_ok=True)
    store = outroot(config) / "features"; store.mkdir(parents=True, exist_ok=True)
    path = store / "development_one_view.npz"
    records = (np.load(path, allow_pickle=True)["records"] if path.is_file() else _produce_records(
        runtime, assignments=assignments, source_queries=queries, cohort="development", draw=0, max_views=1))
    if not path.is_file():
        np.savez_compressed(path, records=records)
    frozen = json.loads(mpath(config, "preflight.json").read_text())["frozen_exp003_assets"]
    models = {"A": joblib.load(frozen["A"]["path"]), "H2": joblib.load(frozen["H2"]["path"]), "F": None}
    rows = _evaluate(records, models)
    summary = _aggregate({"one": rows}, list(models))
    realized = Counter()
    for row in rows:
        if row["regime"] == "R1":
            realized[(int(row.get("input_views", 0)), int(row.get("retained_views", 0)))] += 1
    payload = {
        "stage": "S2_D2_one_view",
        "created_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "feature_path": str(path), "feature_sha256": sha256(path), "records": len(records),
        "metrics": summary,
        "requested_policy": "anchor_only",
        "realized_input_and_retained_views": {f"{requested}->{retained}": count for (requested, retained), count in sorted(realized.items())},
        "selection_impact": "diagnostic only; no selected challenger exists and confirmation remains sealed",
    }
    atomic_json(mpath(config, "d2_one_view.json"), payload)
    ledger(config, "S2_D2_one_view", "completed", manifest_sha256=sha256(mpath(config, "d2_one_view.json")))
    return payload


def run_retrospective_d1(config: dict) -> dict:
    """Classify every exposed EXP003 evaluation identity without refitting."""
    from rdkit import Chem
    from rdkit.Chem.rdMolDescriptors import CalcMolFormula
    from casmi_exp003.run import _candidate_pool
    from casmi_exp003.shared import source_eligible
    import joblib
    import pyarrow.parquet as pq

    exp3 = yaml.safe_load((repo() / "configs/exp003.yaml").read_text())
    pool = _candidate_pool(exp3)
    pool_index = pool["identity_to_index"]
    split = json.loads((repo() / exp3["paths"]["manifests"] / "inventory_and_split.json").read_text())
    query_source = {str(row["identity"]): str(row["query_source"])
                    for row in pq.read_table(split["assignments_path"]).to_pylist()
                    if row["cohort"] in {"development", "confirmation"}}

    @lru_cache(maxsize=None)
    def formula(identity: str) -> str | None:
        index = pool_index.get(identity)
        if index is None:
            return None
        molecule = Chem.MolFromSmiles(str(pool["smiles"][index]))
        return CalcMolFormula(molecule) if molecule is not None else None

    preflight = json.loads((repo() / "manifests/exp003/preflight.json").read_text())
    models = {arm: joblib.load(spec["path"]) for arm, spec in preflight["models"].items() if arm in {"A", "H2"}}
    taxonomy: dict[str, dict[str, Counter[str]]] = defaultdict(lambda: defaultdict(Counter))
    strata: Counter[str] = Counter()
    oracle: dict[str, dict[str, list[float]]] = defaultdict(lambda: defaultdict(list))
    denominator: Counter[str] = Counter()

    for cohort in ("development", "confirmation"):
        details = json.loads((Path(exp3["paths"]["output_data_root"]) / "evaluations" / f"{cohort}.json").read_text())["details"]
        feature_records = np.load(Path(exp3["paths"]["output_data_root"]) / "features" / f"{cohort}.npz", allow_pickle=True)["records"]
        records = {(str(item[0]), str(item[1])): item for item in feature_records}
        for detail in details:
            if detail["regime"] != "R2":
                continue
            identity, regime = str(detail["identity"]), str(detail["regime"])
            denominator[cohort] += 1
            source = str(detail.get("anchor_adduct") or "missing_adduct")
            record = records[(identity, regime)]
            candidate_ids, features, positions = np.asarray(record[2], dtype=object), np.asarray(record[3]), np.asarray(record[4])
            computed_rank: dict[str, int | None] = {arm: None for arm in models}
            if len(positions) == 1:
                positive = int(positions[0])
                for arm, model in models.items():
                    scores = model.predict_proba(features)[:, 1]
                    order = np.lexsort((np.asarray(candidate_ids, str), -scores))
                    computed_rank[arm] = int(np.flatnonzero(order == positive)[0]) + 1
            for arm in models:
                if detail.get("status") != "supported":
                    bucket = "no_usable_view_or_encoder"
                elif not detail.get("full_catalog_answer_present", False):
                    bucket = "answer_absent_full_pool"
                elif not source_eligible(pool["sources"][pool_index[identity]], query_source[identity]):
                    bucket = "answer_excluded_candidate_source"
                elif not detail.get("mass_filter_answer_present", False):
                    bucket = "answer_absent_mass_window"
                elif computed_rank[arm] is None or computed_rank[arm] > 25:
                    bucket = "admitted_rank_over_25"
                elif computed_rank[arm] == 1:
                    bucket = "rank_1"
                else:
                    bucket = "rank_2_to_25"
                taxonomy[cohort][arm][bucket] += 1
                strata[f"{cohort}|{arm}|{source}|{bucket}"] += 1

            if len(positions) != 1:
                continue
            positive = int(positions[0]); truth_formula = formula(identity)
            for arm, model in models.items():
                scores = model.predict_proba(features)[:, 1]
                order = np.lexsort((np.asarray(candidate_ids, str), -scores))
                retained = [index for index in order if index == positive or formula(str(candidate_ids[index])) != truth_formula]
                oracle_rank = retained.index(positive) + 1
                observed = 1.0 / computed_rank[arm] if computed_rank[arm] is not None and computed_rank[arm] <= 25 else 0.0
                oracle_value = 1.0 / oracle_rank if oracle_rank <= 25 else 0.0
                oracle[f"{cohort}|{arm}"]["observed"].append(observed)
                oracle[f"{cohort}|{arm}"]["oracle"].append(oracle_value)

    payload = {
        "stage": "S2_D1_retrospective",
        "created_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "denominator_R2": dict(denominator),
        "taxonomy_R2": {cohort: {arm: dict(counts) for arm, counts in arms.items()} for cohort, arms in taxonomy.items()},
        "adduct_bucket_counts_R2": dict(strata),
        "oracle_same_formula_removal_R2": {
            key: {"n_candidate_present": len(values["observed"]), "observed_mrr_at_25": float(np.mean(values["observed"])),
                  "oracle_mrr_at_25": float(np.mean(values["oracle"])), "headroom_mrr_at_25": float(np.mean(values["oracle"]) - np.mean(values["observed"]))}
            for key, values in oracle.items()
        },
        "scope": "exposed EXP003 development and confirmation traces; post-hoc oracle never enters prediction or selection",
    }
    atomic_json(mpath(config, "d1_retrospective.json"), payload)
    ledger(config, "S2_D1_retrospective", "completed", manifest_sha256=sha256(mpath(config, "d1_retrospective.json")))
    return payload
