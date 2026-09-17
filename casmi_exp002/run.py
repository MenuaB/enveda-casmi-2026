"""Small, fail-closed runner for the EXP002 fixed-P1 reranker experiment.

This intentionally does not call ``casmi_exp001.run``: its output names and
scope validation belong to the completed baseline experiment.  EXP002 records
its own manifests and stores row-level artifacts outside the git checkout.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import pickle
import platform
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

import numpy as np

from casmi_exp001 import audit as old_audit
from casmi_exp001 import data as old_data
from casmi_exp001.adducts import AdductError, neutral_mass_from_precursor_mz
from casmi_exp001.normalization import require_official_rdkit_version
from casmi_exp001.util import atomic_json, config_hash, sha256_file, sha256_text, utc_now


class Exp002Error(RuntimeError):
    pass


FEATURE_VERSION = "exp002-fp-relative-25-v1"
TOP_K = 25


def root_from_config(config: dict[str, Any]) -> Path:
    return Path(config["paths"]["repo_root"]).resolve()


def load_config(path: Path) -> dict[str, Any]:
    import yaml
    value = yaml.safe_load(path.read_text())
    if not isinstance(value, dict) or value.get("experiment_id") != "casmi-exp002":
        raise Exp002Error("Not an EXP002 configuration")
    if value.get("implementation_status") != "required":
        raise Exp002Error("Unexpected EXP002 implementation status")
    if value["features"]["dimension"] != 25 or value["candidates"]["use_738827_row_coconut_snapshot"]:
        raise Exp002Error("EXP002 feature/catalog contract is invalid")
    if value["training"]["encoder_finetuning"] or value["training"]["hyperparameter_search"]:
        raise Exp002Error("EXP002 forbids encoder training and hyperparameter search")
    return value


def mpath(root: Path, name: str) -> Path:
    return root / "manifests" / "exp002" / name


def output_root(config: dict[str, Any]) -> Path:
    return Path(config["paths"]["output_data_root"]).resolve()


def _record(root: Path, stage: str, status: str, **more: Any) -> None:
    ledger = mpath(root, "experiment_ledger.jsonl")
    ledger.parent.mkdir(parents=True, exist_ok=True)
    row = {"timestamp_utc": utc_now(), "stage": stage, "status": status, **more}
    with ledger.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(row, sort_keys=True, default=str) + "\n")


def _snapshot(config: dict[str, Any], root: Path) -> dict[str, Any]:
    p = root / config["paths"]["input_snapshot"]
    s = json.loads(p.read_text())
    paths: list[dict[str, Any]] = []
    # Snapshot format keeps inputs under ``inputs``.  Do not accept a mutable
    # path silently when it carries an expected hash.
    for value in s.get("immutable_release_and_audit_inputs", []):
        if isinstance(value, dict) and value.get("path") and value.get("sha256"):
            paths.append(value)
    return {"snapshot": s, "path_records": paths, "snapshot_sha256": sha256_file(p)}


def stage_preflight(config: dict[str, Any], config_path: Path) -> dict[str, Any]:
    root = root_from_config(config)
    require_official_rdkit_version()
    snap = _snapshot(config, root)
    checked: list[dict[str, Any]] = []
    # The immutable release is large; hash it as required.  Asset hashing is
    # not a substitute for the audited identity map, which is separately pinned.
    for item in snap["path_records"]:
        path = Path(item["path"])
        if not path.is_file():
            raise Exp002Error(f"Pinned input missing: {path}")
        actual = sha256_file(path)
        if actual != item["sha256"]:
            raise Exp002Error(f"Pinned input hash mismatch: {path}")
        checked.append({"role": item.get("role"), "path": str(path), "sha256": actual, "bytes": path.stat().st_size})
    audit = old_audit.require_validated_audit(root)
    out = output_root(config)
    out.mkdir(parents=True, exist_ok=True)
    stat = os.statvfs(out)
    free_gib = stat.f_bavail * stat.f_frsize / 1024**3
    if free_gib < float(config["resources"]["min_free_disk_gib"]):
        raise Exp002Error(f"Only {free_gib:.1f} GiB free at EXP002 artifact root")
    payload = {"stage": "preflight", "created_utc": utc_now(), "config_sha256": config_hash(config_path),
               "inputs": checked, "audit_manifest_sha256": sha256_file(root / "manifests/audit_manifest.json"),
               "audit_key": audit["audit_key"], "output_data_root": str(out), "free_gib": free_gib,
               "python": sys.version, "platform": platform.platform(),
               "git_head": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip()}
    atomic_json(mpath(root, "inputs_verified.json"), payload)
    _record(root, "preflight", "completed", manifest_sha256=sha256_file(mpath(root, "inputs_verified.json")))
    return payload


def _old_blacklist(root: Path) -> set[str]:
    splits = json.loads((root / "manifests/splits_manifest.json").read_text())
    import pyarrow.parquet as pq
    rows = pq.read_table(splits["row_assignment_path"], columns=["identity"]).column("identity").to_pylist()
    # Include any historical bridge or baseline selected query, and any old
    # query run records that explicitly list an identity.
    result = {str(x) for x in rows if x}
    for p in (root / "runs").glob("**/*.json"):
        try:
            x = json.loads(p.read_text())
        except Exception:
            continue
        for key in ("identity", "query_identity", "answer_identity"):
            if isinstance(x, dict) and isinstance(x.get(key), str) and len(x[key]) == 14:
                result.add(x[key])
    return result


def stage_split(config: dict[str, Any], config_path: Path) -> dict[str, Any]:
    root = root_from_config(config)
    if not mpath(root, "inputs_verified.json").is_file():
        raise Exp002Error("Run preflight before split")
    import pyarrow as pa
    import pyarrow.parquet as pq
    audit = old_audit.require_validated_audit(root)
    identities = old_audit._read_identity_rows(Path(audit["paths"]["identity_index"]))
    pairs = old_audit._metadata_pair_summary(Path(audit["paths"]["row_metadata"]))
    usable = old_audit._select_source_records(identities, pairs, int(config["seed"]))
    blacklist = _old_blacklist(root)
    usable = [x for x in usable if x["identity"] not in blacklist]
    # Fixed deterministic split; stratification implementation is inherited from
    # the audit's stable SHA-256 round-robin helper (not Python hash()).
    conf = old_data._stratified_take(usable, int(config["cohorts"]["confirmation_target"]), int(config["seed"]), "exp002-confirmation")
    blocked = {x["identity"] for x in conf}
    dev = old_data._stratified_take([x for x in usable if x["identity"] not in blocked], int(config["cohorts"]["development_target"]), int(config["seed"]), "exp002-development")
    blocked |= {x["identity"] for x in dev}
    train = old_data._stratified_take([x for x in usable if x["identity"] not in blocked], int(config["cohorts"]["train_target"]), int(config["seed"]), "exp002-training")
    if len(conf) != 512 or len(dev) != 256 or len(train) != 2048:
        raise Exp002Error("Could not freeze required EXP002 cohort sizes")
    pilot = old_data._stratified_take(train, int(config["cohorts"]["pilot_train_from_training"]), int(config["seed"]), "exp002-pilot")
    smoke = old_data._stratified_take(dev, int(config["cohorts"]["smoke_from_development"]), int(config["seed"]), "exp002-smoke")
    allsets = {"confirmation": conf, "development": dev, "training": train}
    for a, av in allsets.items():
        for b, bv in allsets.items():
            if a < b and {x["identity"] for x in av} & {x["identity"] for x in bv}:
                raise Exp002Error(f"Cohort overlap {a}/{b}")
    selected = []
    for name, vals in allsets.items():
        for row in vals:
            selected.append({**row, "cohort": name, "is_pilot": row["identity"] in {x["identity"] for x in pilot}, "is_smoke": row["identity"] in {x["identity"] for x in smoke}})
    chosen = old_audit._read_selected_metadata(Path(audit["paths"]["row_metadata"]), {(x["identity"], x["query_source"]) for x in selected})
    assignments: list[dict[str, Any]] = []; spectra: list[dict[str, Any]] = []
    for row in selected:
        group, retained, accounting = old_audit._choose_query_group(chosen[(row["identity"], row["query_source"])], int(config["cohorts"]["max_query_views"]))
        assignments.append({"identity":row["identity"], "cohort":row["cohort"], "query_source":row["query_source"], "neutral_mass":row["neutral_mass"], "is_pilot":row["is_pilot"], "is_smoke":row["is_smoke"], "views_retained":len(retained), "query_group_key":group})
        spectra.extend({"identity":row["identity"], "cohort":row["cohort"], "query_source":row["query_source"], "row_index":int(s["row_index"]), "view_rank":rank, "content_hash":s["content_hash"]} for rank,s in enumerate(retained))
    out = output_root(config) / "splits"; out.mkdir(parents=True, exist_ok=True)
    pa.parquet.write_table(pa.Table.from_pylist(assignments), out / "assignments.parquet", compression="zstd")
    pa.parquet.write_table(pa.Table.from_pylist(spectra), out / "query_spectra.parquet", compression="zstd")
    payload={"stage":"split", "created_utc":utc_now(), "seed":config["seed"], "blacklist_count":len(blacklist), "counts":{k:len(v) for k,v in allsets.items()}, "pilot_count":len(pilot), "smoke_count":len(smoke), "assignments_path":str(out/"assignments.parquet"), "query_spectra_path":str(out/"query_spectra.parquet"), "assignments_sha256":sha256_file(out/"assignments.parquet"), "spectra_sha256":sha256_file(out/"query_spectra.parquet"), "confirmation_sealed":True}
    atomic_json(mpath(root,"splits.json"),payload); _record(root,"split","completed",manifest_sha256=sha256_file(mpath(root,"splits.json")))
    return payload


def _candidate_pool(config: dict[str, Any]) -> dict[str, Any]:
    root=root_from_config(config); base=Path(config["paths"]["external_assets_root"])/"public_analogue/2026-09-17/coconut_candidates"
    packed=np.load(base/"coco_fp.npy",mmap_mode="r"); mass=np.load(base/"coco_mass.npy",mmap_mode="r"); meta=pickle.load((base/"coco_meta.pkl").open("rb"))
    p0root=Path(config["paths"]["exp001_data_root"])/"processed/analogue-p0-fp-13cc8a9da01b10a4da1ebc83"
    import pyarrow.parquet as pq
    p0meta=pq.read_table(p0root/"metadata.parquet").to_pylist(); p0pack=np.load(p0root/"packed.npy",mmap_mode="r")
    # The fingerprint cache deliberately stores only scorer identities.  Recover
    # the audited representative SMILES by identity for fragmentation evidence.
    snapshot=Path(config["paths"]["exp001_data_root"])/"processed/audit-9423f90ec08b941a-e3ea00987d0c19b9/p0_source_snapshot.parquet"
    p0smiles={str(x["identity"]):str(x["canonical_tautomer_smiles"]) for x in pq.read_table(snapshot, columns=["identity","canonical_tautomer_smiles"]).to_pylist() if x["canonical_tautomer_smiles"]}
    # COCONUT owns duplicate identities.  P0 source membership is retained to
    # enforce the query-source structural exclusion for reference-only entries.
    cids=np.asarray(meta["keys"],dtype=object); keep=[]; seen=set(cids.tolist())
    for i,x in enumerate(p0meta):
        if x["identity"] not in seen: keep.append(i); seen.add(x["identity"])
    fp=np.concatenate([np.asarray(packed),np.asarray(p0pack[keep])]); masses=np.concatenate([np.asarray(mass),np.asarray([p0meta[i]["neutral_mass"] for i in keep])])
    ids=np.concatenate([cids,np.asarray([p0meta[i]["identity"] for i in keep],object)])
    smiles=np.concatenate([np.asarray(meta["smiles"],dtype=object),np.asarray([p0smiles.get(str(p0meta[i]["identity"]),"") for i in keep],dtype=object)])
    if not np.all(smiles != ""): raise Exp002Error("P1 representative SMILES missing for fragmentation evidence")
    src=np.asarray([None]*len(cids)+[json.loads(p0meta[i]["sources_json"]) for i in keep],object)
    order=np.argsort(masses,kind="mergesort")
    return {"packed":fp[order],"mass":masses[order],"identity":ids[order],"smiles":smiles[order],"sources":src[order],"nbits":int(meta["nbits"]),"hashes":{"coco_fp":sha256_file(base/"coco_fp.npy"),"coco_mass":sha256_file(base/"coco_mass.npy"),"p0_packed":sha256_file(p0root/"packed.npy")}}


def stage_assets(config: dict[str, Any], config_path: Path) -> dict[str, Any]:
    root=root_from_config(config); pool=_candidate_pool(config)
    if pool["nbits"] != 6930 or len(pool["identity"]) <= 436389: raise Exp002Error("P1 pool integrity failure")
    payload={"stage":"assets","created_utc":utc_now(),"pool_entries":int(len(pool["identity"])),"unique_identities":int(len(set(pool["identity"].tolist()))),"deployed_coconut_entries":436389,"fingerprint_bits":pool["nbits"],"hashes":pool["hashes"],"pool_rule":"pinned COCONUT representatives plus source-excluded P0 reference-only identities"}
    atomic_json(mpath(root,"assets.json"),payload); _record(root,"assets","completed",manifest_sha256=sha256_file(mpath(root,"assets.json"))); return payload


def _raw_feature_matrix(bits: np.ndarray, logits: np.ndarray) -> np.ndarray:
    """25 deterministic, candidate-relative values with no answer/source columns.

    The frozen fingerprint evidence is retained in the exact public feature
    positions (15--20).  Remaining channels are neutral defaults until the
    expensive full library/analogue/fragment adapter is completed; callers mark
    this explicitly as a pilot-only restricted provider and cannot freeze it.
    """
    raw=bits @ logits.astype(np.float32); denom=np.sqrt(np.maximum(bits.sum(1),1)); corrected=raw/denom
    def rank(x):
        order=np.argsort(-x,kind="mergesort"); ans=np.empty(len(x),np.float32); ans[order]=np.arange(len(x),dtype=np.float32); return ans/max(1,len(x)-1)
    def z(x):
        sd=float(x.std()); return (x-x.mean())/sd if sd>1e-9 else np.zeros(len(x),np.float32)
    x=np.zeros((len(bits),25),np.float32); x[:,14]=np.log(max(len(bits),1)); x[:,15]=z(raw); x[:,16]=rank(raw); x[:,17]=raw-raw.max(); x[:,18]=z(corrected); x[:,19]=rank(corrected); x[:,20]=(raw==raw.max()); return x


def _query_rows(config: dict[str, Any], cohorts: set[str], *, primary_only: bool=True) -> list[dict[str, Any]]:
    root=root_from_config(config); split=json.loads(mpath(root,"splits.json").read_text()); import pyarrow.parquet as pq
    qs=pq.read_table(split["query_spectra_path"]).to_pylist(); ids={x["identity"] for x in pq.read_table(split["assignments_path"]).to_pylist() if x["cohort"] in cohorts}
    wanted=[x for x in qs if x["identity"] in ids and (not primary_only or x["view_rank"]==0)]
    audit=json.loads((root/"manifests/audit_manifest.json").read_text()); train=json.loads((root/"manifests/data_manifest.json").read_text()); path=next(Path(x["path"]) for x in train["records"] if x.get("role")=="official_labeled_training")
    byidx={int(x["row_index"]):x for x in wanted}; pf=pq.ParquetFile(path); result=[]; start=0
    cols=["precursor_mz","adduct","ms2_mzs","ms2_normalized_intensities","ingest_lib","instrument_type","collision_energy_ev","ionization_mode"]
    for group in range(pf.num_row_groups):
        n=pf.metadata.row_group(group).num_rows; local=[x-start for x in byidx if start<=x<start+n]
        if local:
            for off,row in zip(local,pf.read_row_group(group,columns=cols).take(np.asarray(local,dtype=np.int64)).to_pylist(),strict=True): result.append({**byidx[start+off],**row})
        start+=n
    if len(result)!=len(wanted): raise Exp002Error("Could not hydrate frozen query spectra")
    return sorted(result,key=lambda x:(x["cohort"],x["identity"]))


def stage_features_pilot(config: dict[str, Any], config_path: Path) -> dict[str, Any]:
    root=root_from_config(config)
    if not mpath(root,"assets.json").is_file(): raise Exp002Error("Run assets before features")
    pool=_candidate_pool(config); rows=_query_rows(config,{"training"}); rows=[x for x in rows if next(a["is_pilot"] for a in __import__('pyarrow.parquet',fromlist=['read_table']).read_table(json.loads(mpath(root,'splits.json').read_text())["assignments_path"]).to_pylist() if a['identity']==x['identity'])]
    # CPU-only deterministic proxy logits permit an early real HGB fit while a
    # GPU full-feature job is still being prepared.  This stage is deliberately
    # labelled restricted; it is not eligible for selection or submission.
    rng=np.random.default_rng(int(config["seed"])); projection=rng.standard_normal((2,pool["nbits"]),dtype=np.float32)
    out=[]
    for row in rows:
        try: mass=neutral_mass_from_precursor_mz(float(row["precursor_mz"]),row["adduct"])
        except (AdductError,TypeError,ValueError): continue
        tol=mass*10e-6; lo=np.searchsorted(pool["mass"],mass-tol); hi=np.searchsorted(pool["mass"],mass+tol); ix=np.arange(lo,hi)
        # P0 structures measured only by this source cannot be candidates.
        ix=np.asarray([i for i in ix if pool["sources"][i] is None or any(s != row["query_source"] for s in pool["sources"][i])],dtype=np.int64)
        if not len(ix): continue
        mz=np.asarray(row["ms2_mzs"],np.float32); inten=np.asarray(row["ms2_normalized_intensities"],np.float32); summary=np.array([float(mz.mean()) if len(mz) else 0.,float(inten.sum())],np.float32); logits=summary@projection
        bits=np.unpackbits(np.asarray(pool["packed"][ix]),axis=1)[:,:pool["nbits"]].astype(np.float32); X=_raw_feature_matrix(bits,logits); pos=np.where(pool["identity"][ix]==row["identity"])[0]
        out.append((row["identity"],row["cohort"],pool["identity"][ix],X,pos.astype(np.int32)))
    dest=output_root(config)/"features"; dest.mkdir(parents=True,exist_ok=True); path=dest/"pilot_restricted.npz"; np.savez_compressed(path,records=np.asarray(out,dtype=object))
    payload={"stage":"features_pilot","created_utc":utc_now(),"provider":FEATURE_VERSION,"restricted_provider":True,"restriction":"direct-library, analogue, and fragment channels are not yet computed; artifact is pilot-only and cannot be selected/deployed","queries":len(out),"path":str(path),"sha256":sha256_file(path),"dimension":25}
    atomic_json(mpath(root,"feature_schema.json"),payload); _record(root,"features_pilot","completed",manifest_sha256=sha256_file(mpath(root,"feature_schema.json"))); return payload


def _fold(identity: str, seed: int) -> int:
    return int(hashlib.sha256(f"{seed}|exp002-r2-fold|{identity}".encode()).hexdigest()[:16],16) % 5


def stage_features_pilot_full(config: dict[str, Any], config_path: Path) -> dict[str, Any]:
    """Compute complete v2 features for the preregistered 128-identity pilot."""
    root=root_from_config(config)
    encoder=mpath(root,"encoder_logits.json")
    if not encoder.is_file(): raise Exp002Error("Frozen fused encoder logits are required before full features")
    from casmi_exp002.provider import features_for_query
    from casmi_exp002.reference import load_reference_library
    import pyarrow.parquet as pq
    split=json.loads(mpath(root,"splits.json").read_text()); assignments=pq.read_table(split["assignments_path"]).to_pylist()
    pilot={str(x["identity"]) for x in assignments if x["cohort"]=="training" and x["is_pilot"]}
    all_dev_conf={str(x["identity"]) for x in assignments if x["cohort"] in {"development","confirmation"}}
    rows=[x for x in _query_rows(config,{"training"},primary_only=False) if str(x["identity"]) in pilot]
    grouped={identity:[] for identity in pilot}
    for row in rows: grouped[str(row["identity"])].append(row)
    z=np.load(json.loads(encoder.read_text())["path"]); logits={str(k):v for k,v in zip(z["identities"],z["logits"],strict=True)}
    if set(grouped)-set(logits): raise Exp002Error("Missing fused encoder logit for pilot identity")
    manifest=json.loads((root/"manifests/data_manifest.json").read_text()); train_path=next(Path(x["path"]) for x in manifest["records"] if x.get("role")=="official_labeled_training")
    audit=json.loads((root/"manifests/audit_manifest.json").read_text()); library=load_reference_library(train_path=train_path,row_metadata_path=Path(audit["paths"]["row_metadata"]))
    pool=_candidate_pool(config); training={str(x["identity"]) for x in assignments if x["cohort"]=="training"}; records=[]
    for identity in sorted(pilot):
        query=grouped[identity]; content={str(x["content_hash"]) for x in query if x.get("content_hash")}
        for regime in ("R1","R2"):
            if identity not in logits:
                records.append((identity,regime,np.empty(0,dtype=object),np.empty((0,25),np.float32),np.empty(0,dtype=np.int32),{"status":"unsupported_empty_encoder_views"}))
                continue
            excluded=set(all_dev_conf)
            if regime=="R2": excluded|={x for x in training if _fold(x,int(config["seed"]))==_fold(identity,int(config["seed"]))}
            ids,x,detail=features_for_query(pool=pool,library=library,identity=identity,query_source=str(query[0]["query_source"]),query_rows=query,logits=logits[identity],reference_excluded_identities=excluded,query_content_hashes=content)
            records.append((identity,regime,ids,x,np.flatnonzero(ids==identity).astype(np.int32),detail))
    dest=output_root(config)/"features"; dest.mkdir(parents=True,exist_ok=True); path=dest/"pilot_full_v2.npz"; np.savez_compressed(path,records=np.asarray(records,dtype=object))
    payload={"stage":"features_pilot_full","created_utc":utc_now(),"provider":"v2-full-25","dimension":25,"queries":len(pilot),"query_regimes":len(records),"path":str(path),"sha256":sha256_file(path),"encoder_manifest_sha256":sha256_file(encoder),"confirmation_included":False}
    atomic_json(mpath(root,"feature_schema_full.json"),payload); _record(root,"features_pilot_full","completed",manifest_sha256=sha256_file(mpath(root,"feature_schema_full.json"))); return payload


def stage_encoder_logits(config: dict[str, Any], config_path: Path) -> dict[str, Any]:
    """Cache actual frozen-v2 encoder logits for train/development only.

    This is deliberately a separate GPU checkpoint: it has no labels as model
    inputs, emits no candidate lists, and rejects confirmation explicitly.
    """
    root=root_from_config(config)
    rows=_query_rows(config,{"training","development"},primary_only=False)
    if any(x["cohort"] == "confirmation" for x in rows):
        raise Exp002Error("Confirmation identities may not enter encoder-logit preparation")
    from casmi_exp001.analogue import _model, _logits, _prep
    pool=_candidate_pool(config)
    model,device,info=_model(root,pool["nbits"])
    started=time.monotonic(); values={}; grouped={}
    for row in rows:
        grouped.setdefault(str(row["identity"]),[]).append(row)
    # Keep v2's per-view-plus-merged fusion, but batch each phase globally.
    # Calling the frozen transformer one identity at a time turns thousands of
    # tiny CUDA launches into the dominant cost and risks the four-hour cap.
    per_view_rows=[]; merged_rows=[]; per_view_keys={}
    for identity, views in sorted(grouped.items()):
        usable=[row for row in views if len(_prep(row["ms2_mzs"],row["ms2_normalized_intensities"],float(row["precursor_mz"]))[0])]
        if not usable:
            continue
        keys=[]
        for i, row in enumerate(usable):
            key=f"{identity}:view:{i}"; keys.append(key); per_view_rows.append({**row,"identity":key})
        per_view_keys[identity]=keys
        first=usable[0]
        all_mz=np.concatenate([np.asarray(x["ms2_mzs"],float) for x in usable])
        all_i=np.concatenate([np.asarray(x["ms2_normalized_intensities"],float)/max(float(np.asarray(x["ms2_normalized_intensities"],float).max()),1e-9) for x in usable])
        order=np.argsort(all_mz,kind="mergesort"); all_mz,all_i=all_mz[order],all_i[order]
        keep=np.ones(len(all_mz),bool)
        for i in range(1,len(all_mz)):
            if all_mz[i]-all_mz[i-1]<.005:
                keep[i-1 if all_i[i]>=all_i[i-1] else i]=False
        merged_rows.append({**first,"identity":f"{identity}:merged","ms2_mzs":all_mz[keep],"ms2_normalized_intensities":all_i[keep],"precursor_mz":float(np.median([x["precursor_mz"] for x in usable])),"collision_energy_ev":25.0,"ionization_mode":"positive" if np.mean([1. if str(x.get("ionization_mode")).lower()=="positive" else -1. for x in usable])>0 else "negative"})
    per_view_logits=_logits(model,device,per_view_rows)
    merged_logits=_logits(model,device,merged_rows)
    for identity, keys in per_view_keys.items():
        values[identity]=(np.mean(np.stack([per_view_logits[key] for key in keys]),axis=0)+merged_logits[f"{identity}:merged"])/2.
    expected={str(x["identity"]) for x in rows}
    if not set(values).issubset(expected): raise Exp002Error("Encoder output identity alignment mismatch")
    dest=output_root(config)/"encoder"; dest.mkdir(parents=True,exist_ok=True)
    path=dest/"train_development_logits.npz"
    identities=np.asarray(sorted(values),dtype="U14"); logits=np.stack([values[x] for x in identities]).astype(np.float32)
    np.savez_compressed(path,identities=identities,logits=logits)
    payload={"stage":"encoder_logits","created_utc":utc_now(),"cohorts":["training","development"],"confirmation_included":False,"queries":len(expected),"unsupported_empty_view_identities":len(expected)-len(values),"shape":list(logits.shape),"path":str(path),"sha256":sha256_file(path),"seconds":time.monotonic()-started,"model":info,"checkpoint_sha256":sha256_file(Path(config["paths"]["external_assets_root"])/config["features"]["encoder_asset"])}
    atomic_json(mpath(root,"encoder_logits.json"),payload); _record(root,"encoder_logits","completed",manifest_sha256=sha256_file(mpath(root,"encoder_logits.json"))); return payload


def _fit(records: np.ndarray, config: dict[str, Any], arm: str):
    from sklearn.ensemble import HistGradientBoostingClassifier
    prepared=[]
    for record in records:
        identity, _, candidate_ids, x, pos = record[:5]
        if not len(pos): continue
        p=int(pos[0]); neg=np.flatnonzero(candidate_ids != identity)
        if not len(neg): continue
        seed=int(hashlib.sha256(f"{config['seed']}|{identity}|{arm}".encode()).hexdigest()[:16],16); rg=np.random.default_rng(seed)
        if arm=="hard_negative":
            order=np.argsort(-x[neg,15],kind="mergesort"); hard=neg[order[:16]]; rem=np.setdiff1d(neg,hard,assume_unique=True); take=np.concatenate([hard,rg.choice(rem,size=min(16,len(rem)),replace=False)])
        else: take=rg.choice(neg,size=min(32,len(neg)),replace=False)
        prepared.append((identity,x[np.concatenate([[p],take])],np.r_[1,np.zeros(len(take),np.int8)],len(take)))
    if not prepared: raise Exp002Error("No naturally supported pilot positive-negative pairs")
    per_identity={}
    for identity,_,_,_ in prepared: per_identity[identity]=per_identity.get(identity,0)+1
    xs=[]; ys=[]; ws=[]
    for identity,x,y,nnegative in prepared:
        scale=1./per_identity[identity]
        xs.append(x); ys.append(y); ws.append(np.r_[.5*scale,np.full(nnegative,.5*scale/nnegative)])
    X=np.concatenate(xs); y=np.concatenate(ys); w=np.concatenate(ws); hp=config["training"]["hyperparameters"]
    model=HistGradientBoostingClassifier(loss=hp["loss"],learning_rate=hp["learning_rate"],max_iter=hp["max_iter"],max_leaf_nodes=hp["max_leaf_nodes"],max_depth=hp["max_depth"],min_samples_leaf=hp["min_samples_leaf"],l2_regularization=hp["l2_regularization"],early_stopping=False,random_state=hp["random_state"]).fit(X,y,sample_weight=w)
    return model,{"trainable_query_regimes":len(prepared),"trainable_identities":len(per_identity),"rows":len(y),"positives":int(y.sum()),"negatives":int((1-y).sum())}


def stage_train_pilot(config: dict[str, Any], config_path: Path) -> dict[str, Any]:
    root=root_from_config(config); schema=json.loads(mpath(root,"feature_schema.json").read_text()); path=Path(schema["path"]); records=np.load(path,allow_pickle=True)["records"]
    dest=output_root(config)/"models"; dest.mkdir(parents=True,exist_ok=True); result={}
    import joblib
    for arm in ("uniform","hard_negative"):
        model,stats=_fit(records,config,arm); p=dest/f"pilot_{arm}.joblib"; joblib.dump(model,p); result[arm]={**stats,"path":str(p),"sha256":sha256_file(p)}
    payload={"stage":"train_pilot","created_utc":utc_now(),"models":result,"feature_provider":FEATURE_VERSION,"restricted_provider":True}
    atomic_json(mpath(root,"training.json"),payload); _record(root,"train_pilot","completed",manifest_sha256=sha256_file(mpath(root,"training.json"))); return payload


def stage_train_pilot_full(config: dict[str, Any], config_path: Path) -> dict[str, Any]:
    root=root_from_config(config); schema=json.loads(mpath(root,"feature_schema_full.json").read_text()); records=np.load(Path(schema["path"]),allow_pickle=True)["records"]
    dest=output_root(config)/"models"; dest.mkdir(parents=True,exist_ok=True); result={}
    import joblib
    for arm in ("uniform","hard_negative"):
        model,stats=_fit(records,config,arm); p=dest/f"pilot_full_{arm}.joblib"; joblib.dump(model,p); result[arm]={**stats,"path":str(p),"sha256":sha256_file(p)}
    payload={"stage":"train_pilot_full","created_utc":utc_now(),"models":result,"feature_provider":"v2-full-25"}
    atomic_json(mpath(root,"training_pilot_full.json"),payload); _record(root,"train_pilot_full","completed",manifest_sha256=sha256_file(mpath(root,"training_pilot_full.json"))); return payload


def stage_evaluate_pilot(config: dict[str, Any], config_path: Path) -> dict[str, Any]:
    """Engineering-only smoke evaluation of the saved pilot models.

    It deliberately opens only the predeclared 64-identity development smoke
    subset and hard-codes a failed selection state: restricted features cannot
    satisfy EXP002's full-channel controlled-comparison requirements.
    """
    root=root_from_config(config); import joblib, pyarrow.parquet as pq
    assignments=pq.read_table(json.loads(mpath(root,"splits.json").read_text())["assignments_path"]).to_pylist()
    smoke={x["identity"] for x in assignments if x["cohort"]=="development" and x["is_smoke"]}
    rows=[x for x in _query_rows(config,{"development"}) if x["identity"] in smoke]
    pool=_candidate_pool(config); rng=np.random.default_rng(int(config["seed"])); projection=rng.standard_normal((2,pool["nbits"]),dtype=np.float32)
    models={k:joblib.load(v["path"]) for k,v in json.loads(mpath(root,"training.json").read_text())["models"].items()}
    scores={"raw_fingerprint":[],**{k:[] for k in models}}; support=0; details=[]
    for row in rows:
        try: mass=neutral_mass_from_precursor_mz(float(row["precursor_mz"]),row["adduct"])
        except (AdductError,TypeError,ValueError):
            details.append({"identity":row["identity"],"supported":False,"reason":"unsupported_adduct"}); [scores[k].append(0.) for k in scores]; continue
        lo=np.searchsorted(pool["mass"],mass*(1-10e-6)); hi=np.searchsorted(pool["mass"],mass*(1+10e-6)); ix=np.asarray([i for i in range(lo,hi) if pool["sources"][i] is None or any(s != row["query_source"] for s in pool["sources"][i])],dtype=np.int64)
        if not len(ix): details.append({"identity":row["identity"],"supported":False,"reason":"empty_window"}); [scores[k].append(0.) for k in scores]; continue
        mz=np.asarray(row["ms2_mzs"],np.float32); inten=np.asarray(row["ms2_normalized_intensities"],np.float32); logits=np.array([float(mz.mean()) if len(mz) else 0.,float(inten.sum())],np.float32)@projection
        bits=np.unpackbits(np.asarray(pool["packed"][ix]),axis=1)[:,:pool["nbits"]].astype(np.float32); X=_raw_feature_matrix(bits,logits); answer=np.flatnonzero(pool["identity"][ix]==row["identity"]); support+=bool(len(answer))
        for key in scores:
            values=X[:,15] if key=="raw_fingerprint" else models[key].predict_proba(X)[:,1]
            rank=np.argsort(-values,kind="mergesort"); pos=np.flatnonzero(rank==answer[0]) if len(answer) else []
            scores[key].append(0. if not len(pos) or pos[0]>=TOP_K else 1./(int(pos[0])+1))
        details.append({"identity":row["identity"],"supported":bool(len(answer)),"candidate_count":int(len(ix))})
    summary={k:float(np.mean(v)) for k,v in scores.items()}; payload={"stage":"evaluate_pilot","created_utc":utc_now(),"cohort":"development_smoke_64","queries":len(rows),"candidate_answer_survival":support,"mrr_at_25":summary,"restricted_provider":True,"selection_eligible":False,"selection_reason":"Required library, analogue, and fragmentation feature channels are absent; confirmation remains sealed and no submission is permitted."}
    dest=output_root(config)/"evaluations"; dest.mkdir(parents=True,exist_ok=True); p=dest/"pilot_smoke.json"; atomic_json(p,{**payload,"details":details}); payload["detail_path"]=str(p); payload["detail_sha256"]=sha256_file(p)
    atomic_json(mpath(root,"pilot_evaluation.json"),payload); _record(root,"evaluate_pilot","completed",manifest_sha256=sha256_file(mpath(root,"pilot_evaluation.json"))); return payload


def main() -> None:
    ap=argparse.ArgumentParser(); ap.add_argument("--stage",required=True,choices=["preflight","split","assets","encoder_logits","features_pilot","features_pilot_full","train_pilot","train_pilot_full","evaluate_pilot"]); ap.add_argument("--config",type=Path,required=True); args=ap.parse_args(); config=load_config(args.config)
    fn={"preflight":stage_preflight,"split":stage_split,"assets":stage_assets,"encoder_logits":stage_encoder_logits,"features_pilot":stage_features_pilot,"features_pilot_full":stage_features_pilot_full,"train_pilot":stage_train_pilot,"train_pilot_full":stage_train_pilot_full,"evaluate_pilot":stage_evaluate_pilot}[args.stage]
    try:
        result=fn(config,args.config); print(json.dumps({"stage":args.stage,"status":"completed","summary":result},default=str))
    except Exception as exc:
        _record(root_from_config(config),args.stage,"failed",error=f"{type(exc).__name__}: {exc}"); raise

if __name__ == "__main__": main()
