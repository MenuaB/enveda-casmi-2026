"""Small, fail-closed runner for the EXP002 fixed-P1 reranker experiment.

This intentionally does not call ``casmi_exp001.run``: its output names and
scope validation belong to the completed baseline experiment.  EXP002 records
its own manifests and stores row-level artifacts outside the git checkout.
"""
from __future__ import annotations

import argparse
import base64
import io
import hashlib
import json
import os
import pickle
import platform
import shutil
import subprocess
import sys
import tarfile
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
    shard_count=int(os.environ.get("EXP002_FEATURE_SHARD_COUNT","1")); shard_index=int(os.environ.get("EXP002_FEATURE_SHARD_INDEX","0"))
    if shard_count < 1 or not 0 <= shard_index < shard_count: raise Exp002Error("Invalid pilot feature shard range")
    selected={str(x) for x in np.array_split(np.asarray(sorted(pilot),object),shard_count)[shard_index]}
    all_dev_conf={str(x["identity"]) for x in assignments if x["cohort"] in {"development","confirmation"}}
    rows=[x for x in _query_rows(config,{"training"},primary_only=False) if str(x["identity"]) in selected]
    grouped={identity:[] for identity in selected}
    for row in rows: grouped[str(row["identity"])].append(row)
    z=np.load(json.loads(encoder.read_text())["path"]); logits={str(k):v for k,v in zip(z["identities"],z["logits"],strict=True)}
    if set(grouped)-set(logits): raise Exp002Error("Missing fused encoder logit for pilot identity")
    manifest=json.loads((root/"manifests/data_manifest.json").read_text()); train_path=next(Path(x["path"]) for x in manifest["records"] if x.get("role")=="official_labeled_training")
    audit=json.loads((root/"manifests/audit_manifest.json").read_text()); library=load_reference_library(train_path=train_path,row_metadata_path=Path(audit["paths"]["row_metadata"]))
    pool=_candidate_pool(config); training={str(x["identity"]) for x in assignments if x["cohort"]=="training"}; records=[]
    for identity in sorted(selected):
        query=grouped[identity]; content={str(x["content_hash"]) for x in query if x.get("content_hash")}
        for regime in ("R1","R2"):
            if identity not in logits:
                records.append((identity,regime,np.empty(0,dtype=object),np.empty((0,25),np.float32),np.empty(0,dtype=np.int32),{"status":"unsupported_empty_encoder_views"}))
                continue
            excluded=set(all_dev_conf)
            if regime=="R2": excluded|={x for x in training if _fold(x,int(config["seed"]))==_fold(identity,int(config["seed"]))}
            ids,x,detail=features_for_query(pool=pool,library=library,identity=identity,query_source=str(query[0]["query_source"]),query_rows=query,logits=logits[identity],reference_excluded_identities=excluded,query_content_hashes=content)
            records.append((identity,regime,ids,x,np.flatnonzero(ids==identity).astype(np.int32),detail))
    dest=output_root(config)/"features"; dest.mkdir(parents=True,exist_ok=True); suffix=f"{shard_index:02d}-of-{shard_count:02d}"; path=dest/f"pilot_full_v2.shard-{suffix}.npz"; np.savez_compressed(path,records=np.asarray(records,dtype=object))
    payload={"stage":"features_pilot_full","created_utc":utc_now(),"provider":"v2-full-25","dimension":25,"queries":len(selected),"query_regimes":len(records),"path":str(path),"sha256":sha256_file(path),"encoder_manifest_sha256":sha256_file(encoder),"confirmation_included":False}
    manifest_path=mpath(root,f"feature_schema_full_shard_{suffix}.json")
    atomic_json(manifest_path,payload); _record(root,"features_pilot_full","completed",manifest_sha256=sha256_file(manifest_path)); return payload


def _stage_encoder_logits(config: dict[str, Any], *, cohorts: set[str], filename: str,
                          manifest_name: str, require_frozen_selection: bool) -> dict[str, Any]:
    """Cache fused frozen-encoder logits for one explicitly permitted cohort set."""
    root=root_from_config(config)
    if require_frozen_selection:
        selection_path=mpath(root,"selection.json")
        if not selection_path.is_file():
            raise Exp002Error("Confirmation encoder logits require a frozen development selection")
        selection=json.loads(selection_path.read_text())
        if selection.get("selected_arm") not in {"uniform","hard_negative"}:
            raise Exp002Error("Confirmation remains sealed because development selected no model")
    elif "confirmation" in cohorts:
        raise Exp002Error("Confirmation encoder logits require the sealed confirmation stage")
    rows=_query_rows(config,cohorts,primary_only=False)
    if {str(x["cohort"]) for x in rows} - cohorts:
        raise Exp002Error("Encoder cohort alignment mismatch")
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
    path=dest/filename
    identities=np.asarray(sorted(values),dtype="U14"); logits=np.stack([values[x] for x in identities]).astype(np.float32)
    np.savez_compressed(path,identities=identities,logits=logits)
    payload={"stage":"encoder_logits","created_utc":utc_now(),"cohorts":sorted(cohorts),
             "confirmation_included":"confirmation" in cohorts,"queries":len(expected),
             "unsupported_empty_view_identities":len(expected)-len(values),"shape":list(logits.shape),
             "path":str(path),"sha256":sha256_file(path),"seconds":time.monotonic()-started,
             "model":info,"checkpoint_sha256":sha256_file(Path(config["paths"]["external_assets_root"])/config["features"]["encoder_asset"])}
    atomic_json(mpath(root,manifest_name),payload)
    _record(root,manifest_name.removesuffix(".json"),"completed",manifest_sha256=sha256_file(mpath(root,manifest_name)))
    return payload


def stage_encoder_logits(config: dict[str, Any], config_path: Path) -> dict[str, Any]:
    """Cache actual frozen-v2 encoder logits for training and development only."""
    return _stage_encoder_logits(config,cohorts={"training","development"},
                                 filename="train_development_logits.npz",manifest_name="encoder_logits.json",
                                 require_frozen_selection=False)


def stage_encoder_logits_confirmation(config: dict[str, Any], config_path: Path) -> dict[str, Any]:
    """Open confirmation logits only after an immutable eligible selection."""
    return _stage_encoder_logits(config,cohorts={"confirmation"},filename="confirmation_logits.npz",
                                 manifest_name="encoder_confirmation_logits.json",require_frozen_selection=True)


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


def _full_records(config: dict[str, Any], cohort: str, identities: set[str], *,
                  encoder_manifest_name: str="encoder_logits.json") -> list[tuple[Any, ...]]:
    """Materialize complete features before sampling, with the protocol R1/R2 masks."""
    root=root_from_config(config)
    from casmi_exp002.provider import features_for_query
    from casmi_exp002.reference import load_reference_library
    import pyarrow.parquet as pq
    encoder_path=mpath(root,encoder_manifest_name)
    if not encoder_path.is_file():
        raise Exp002Error(f"Missing frozen encoder manifest for {cohort}: {encoder_manifest_name}")
    encoder=json.loads(encoder_path.read_text())
    z=np.load(encoder["path"]); logits={str(k):v for k,v in zip(z["identities"],z["logits"],strict=True)}
    assignments=pq.read_table(json.loads(mpath(root,"splits.json").read_text())["assignments_path"]).to_pylist()
    training={str(x["identity"]) for x in assignments if x["cohort"]=="training"}
    dev_conf={str(x["identity"]) for x in assignments if x["cohort"] in {"development","confirmation"}}
    rows=[x for x in _query_rows(config,{cohort},primary_only=False) if str(x["identity"]) in identities]
    grouped={identity:[] for identity in identities}
    for row in rows: grouped[str(row["identity"])].append(row)
    if set(grouped)-set(logits):
        raise Exp002Error(f"Missing frozen encoder logits for {cohort} feature construction")
    manifest=json.loads((root/"manifests/data_manifest.json").read_text())
    train_path=next(Path(x["path"]) for x in manifest["records"] if x.get("role")=="official_labeled_training")
    audit=json.loads((root/"manifests/audit_manifest.json").read_text())
    library=load_reference_library(train_path=train_path,row_metadata_path=Path(audit["paths"]["row_metadata"]))
    pool=_candidate_pool(config); records=[]
    for identity in sorted(identities):
        query=grouped[identity]; content={str(x["content_hash"]) for x in query if x.get("content_hash")}
        for regime in ("R1","R2"):
            excluded=set()
            if cohort=="training":
                excluded=set(dev_conf)
                if regime=="R2":
                    excluded|={x for x in training if _fold(x,int(config["seed"]))==_fold(identity,int(config["seed"]))}
            elif regime=="R2":
                excluded=set(dev_conf)
            started=time.monotonic()
            ids,x,detail=features_for_query(pool=pool,library=library,identity=identity,
                query_source=str(query[0]["query_source"]),query_rows=query,logits=logits[identity],
                reference_excluded_identities=excluded,query_content_hashes=content)
            detail={**detail,"feature_seconds":time.monotonic()-started,
                    "regime":regime,"excluded_identity_count":len(excluded)}
            records.append((identity,regime,ids,x,np.flatnonzero(ids==identity).astype(np.int32),detail))
    return records


def _save_full_records(config: dict[str, Any], *, cohort: str, filename: str,
                       manifest_name: str, identities: set[str],
                       encoder_manifest_name: str="encoder_logits.json") -> dict[str, Any]:
    root=root_from_config(config); records=_full_records(config,cohort,identities,
                                                          encoder_manifest_name=encoder_manifest_name)
    dest=output_root(config)/"features"; dest.mkdir(parents=True,exist_ok=True); path=dest/filename
    np.savez_compressed(path,records=np.asarray(records,dtype=object))
    supported=sum(1 for r in records if r[5].get("status")=="supported")
    payload={"stage":manifest_name.removesuffix(".json"),"created_utc":utc_now(),"provider":"v2-full-25",
             "dimension":25,"cohort":cohort,"identities":len(identities),"query_regimes":len(records),
             "supported_query_regimes":supported,"path":str(path),"sha256":sha256_file(path),
             "encoder_manifest_sha256":sha256_file(mpath(root,encoder_manifest_name)),
             "confirmation_included":cohort=="confirmation"}
    atomic_json(mpath(root,manifest_name),payload)
    _record(root,payload["stage"],"completed",manifest_sha256=sha256_file(mpath(root,manifest_name)))
    return payload


def stage_merge_features_pilot(config: dict[str, Any], config_path: Path) -> dict[str, Any]:
    root=root_from_config(config); count=int(os.environ["EXP002_FEATURE_SHARD_COUNT"]); records=[]
    for i in range(count):
        suffix=f"{i:02d}-of-{count:02d}"; manifest=json.loads(mpath(root,f"feature_schema_full_shard_{suffix}.json").read_text()); path=Path(manifest["path"])
        if sha256_file(path)!=manifest["sha256"]: raise Exp002Error(f"Pilot shard integrity failure: {suffix}")
        records.extend(np.load(path,allow_pickle=True)["records"].tolist())
    records.sort(key=lambda r:(str(r[0]),str(r[1]))); dest=output_root(config)/"features"; path=dest/"pilot_full_v2.npz"; np.savez_compressed(path,records=np.asarray(records,dtype=object))
    payload={"stage":"features_pilot_full","created_utc":utc_now(),"provider":"v2-full-25","dimension":25,"queries":len(records)//2,"query_regimes":len(records),"path":str(path),"sha256":sha256_file(path),"confirmation_included":False}
    atomic_json(mpath(root,"feature_schema_full.json"),payload); _record(root,"merge_features_pilot","completed",manifest_sha256=sha256_file(mpath(root,"feature_schema_full.json"))); return payload


def stage_features_train(config: dict[str, Any], config_path: Path) -> dict[str, Any]:
    import pyarrow.parquet as pq
    root=root_from_config(config); assignments=pq.read_table(json.loads(mpath(root,"splits.json").read_text())["assignments_path"]).to_pylist()
    identities={str(x["identity"]) for x in assignments if x["cohort"]=="training"}
    return _save_full_records(config,cohort="training",filename="train_full_v2.npz",manifest_name="feature_schema_train.json",identities=identities)


def _training_identities(config: dict[str, Any]) -> list[str]:
    """Return the frozen full training cohort in a stable order."""
    import pyarrow.parquet as pq
    root=root_from_config(config)
    assignments=pq.read_table(json.loads(mpath(root,"splits.json").read_text())["assignments_path"]).to_pylist()
    return sorted(str(x["identity"]) for x in assignments if x["cohort"]=="training")


def stage_features_train_shard(config: dict[str, Any], config_path: Path) -> dict[str, Any]:
    """Materialize one deterministic, independently mergeable training shard.

    Sharding changes only execution scheduling.  Every identity still receives
    the exact R1/R2 exclusions and complete candidate-relative feature matrix
    in ``_full_records`` before the later, global training sampler runs.
    """
    root=root_from_config(config)
    try:
        shard_index=int(os.environ["EXP002_FEATURE_SHARD_INDEX"])
        shard_count=int(os.environ["EXP002_FEATURE_SHARD_COUNT"])
    except (KeyError, ValueError) as exc:
        raise Exp002Error("Set integer EXP002_FEATURE_SHARD_INDEX and EXP002_FEATURE_SHARD_COUNT") from exc
    if shard_count < 1 or not 0 <= shard_index < shard_count:
        raise Exp002Error("Invalid EXP002 training feature shard range")
    parts=np.array_split(np.asarray(_training_identities(config),dtype=object),shard_count)
    identities={str(x) for x in parts[shard_index].tolist()}
    suffix=f"{shard_index:02d}-of-{shard_count:02d}"
    return _save_full_records(config,cohort="training",filename=f"train_full_v2.shard-{suffix}.npz",
                              manifest_name=f"feature_schema_train_shard_{suffix}.json",identities=identities)


def stage_merge_features_train(config: dict[str, Any], config_path: Path) -> dict[str, Any]:
    """Validate and merge all fixed training-feature shards without recomputing."""
    root=root_from_config(config)
    try:
        shard_count=int(os.environ["EXP002_FEATURE_SHARD_COUNT"])
    except (KeyError, ValueError) as exc:
        raise Exp002Error("Set positive integer EXP002_FEATURE_SHARD_COUNT for merge") from exc
    if shard_count < 1:
        raise Exp002Error("EXP002_FEATURE_SHARD_COUNT must be positive")
    expected=_training_identities(config); expected_set=set(expected); records=[]; seen=set(); inputs=[]
    for shard_index in range(shard_count):
        suffix=f"{shard_index:02d}-of-{shard_count:02d}"; manifest_path=mpath(root,f"feature_schema_train_shard_{suffix}.json")
        if not manifest_path.is_file():
            raise Exp002Error(f"Missing completed training feature shard manifest: {manifest_path.name}")
        manifest=json.loads(manifest_path.read_text()); path=Path(manifest["path"])
        if not path.is_file() or sha256_file(path)!=manifest["sha256"]:
            raise Exp002Error(f"Training feature shard integrity failure: {suffix}")
        shard_records=np.load(path,allow_pickle=True)["records"]
        shard_ids={str(r[0]) for r in shard_records}
        # Each identity deliberately has exactly one R1 and one R2 record.
        # Duplicates are invalid only within an identity/regime pair or across
        # shards, not because the two required regimes share an identity.
        shard_pairs={(str(record[0]),str(record[1])) for record in shard_records}
        if len(shard_ids)*2!=len(shard_records) or len(shard_pairs)!=len(shard_records) or seen & shard_ids:
            raise Exp002Error(f"Training feature shard identity overlap: {suffix}")
        for record in shard_records:
            if record[1] not in {"R1","R2"} or np.asarray(record[3]).shape[1:] != (25,):
                raise Exp002Error(f"Training feature schema failure: {suffix}")
        seen |= shard_ids; records.extend(shard_records.tolist())
        inputs.append({"manifest":str(manifest_path),"manifest_sha256":sha256_file(manifest_path),"path":str(path),"sha256":manifest["sha256"]})
    if seen!=expected_set or len(records)!=2*len(expected):
        raise Exp002Error("Merged training features do not cover the frozen cohort exactly once per regime")
    records.sort(key=lambda r:(str(r[0]),str(r[1])))
    dest=output_root(config)/"features"; dest.mkdir(parents=True,exist_ok=True); path=dest/"train_full_v2.npz"
    np.savez_compressed(path,records=np.asarray(records,dtype=object))
    supported=sum(1 for r in records if r[5].get("status")=="supported")
    payload={"stage":"feature_schema_train","created_utc":utc_now(),"provider":"v2-full-25","dimension":25,
             "cohort":"training","identities":len(expected),"query_regimes":len(records),"supported_query_regimes":supported,
             "path":str(path),"sha256":sha256_file(path),"shard_inputs":inputs,
             "encoder_manifest_sha256":sha256_file(mpath(root,"encoder_logits.json")),"confirmation_included":False}
    atomic_json(mpath(root,"feature_schema_train.json"),payload)
    _record(root,"merge_features_train","completed",manifest_sha256=sha256_file(mpath(root,"feature_schema_train.json")))
    return payload


def _confirmation_identities(config: dict[str, Any]) -> list[str]:
    import pyarrow.parquet as pq
    root=root_from_config(config)
    assignments=pq.read_table(json.loads(mpath(root,"splits.json").read_text())["assignments_path"]).to_pylist()
    return sorted(str(row["identity"]) for row in assignments if row["cohort"]=="confirmation")


def stage_features_confirmation_shard(config: dict[str, Any], config_path: Path) -> dict[str, Any]:
    """Build a deterministic sealed-confirmation feature shard after selection."""
    root=root_from_config(config); selection=json.loads(mpath(root,"selection.json").read_text())
    if selection.get("selected_arm") not in {"uniform","hard_negative"}:
        raise Exp002Error("Confirmation feature construction requires an eligible frozen selection")
    if not mpath(root,"encoder_confirmation_logits.json").is_file():
        raise Exp002Error("Confirmation feature construction requires post-selection encoder logits")
    try:
        shard_index=int(os.environ["EXP002_FEATURE_SHARD_INDEX"]); shard_count=int(os.environ["EXP002_FEATURE_SHARD_COUNT"])
    except (KeyError,ValueError) as exc:
        raise Exp002Error("Set integer confirmation feature shard environment variables") from exc
    if shard_count<1 or not 0<=shard_index<shard_count: raise Exp002Error("Invalid confirmation feature shard range")
    identities={str(x) for x in np.array_split(np.asarray(_confirmation_identities(config),dtype=object),shard_count)[shard_index].tolist()}
    suffix=f"{shard_index:02d}-of-{shard_count:02d}"
    return _save_full_records(config,cohort="confirmation",filename=f"confirmation_full_v2.shard-{suffix}.npz",
                              manifest_name=f"feature_schema_confirmation_shard_{suffix}.json",identities=identities,
                              encoder_manifest_name="encoder_confirmation_logits.json")


def stage_merge_features_confirmation(config: dict[str, Any], config_path: Path) -> dict[str, Any]:
    """Verify and merge sealed-confirmation feature shards without recomputation."""
    root=root_from_config(config)
    try: shard_count=int(os.environ["EXP002_FEATURE_SHARD_COUNT"])
    except (KeyError,ValueError) as exc: raise Exp002Error("Set confirmation shard count for merge") from exc
    expected=set(_confirmation_identities(config)); records=[]; seen=set(); inputs=[]
    for index in range(shard_count):
        suffix=f"{index:02d}-of-{shard_count:02d}"; manifest_path=mpath(root,f"feature_schema_confirmation_shard_{suffix}.json")
        if not manifest_path.is_file(): raise Exp002Error(f"Missing confirmation shard manifest: {manifest_path.name}")
        manifest=json.loads(manifest_path.read_text()); path=Path(manifest["path"])
        if not path.is_file() or sha256_file(path)!=manifest["sha256"]: raise Exp002Error(f"Confirmation shard integrity failure: {suffix}")
        chunk=np.load(path,allow_pickle=True)["records"]; ids={str(record[0]) for record in chunk}; pairs={(str(record[0]),str(record[1])) for record in chunk}
        if len(ids)*2!=len(chunk) or len(pairs)!=len(chunk) or seen&ids: raise Exp002Error(f"Confirmation shard coverage failure: {suffix}")
        for record in chunk:
            if record[1] not in {"R1","R2"} or np.asarray(record[3]).shape[1:]!=(25,): raise Exp002Error(f"Confirmation schema failure: {suffix}")
        seen|=ids; records.extend(chunk.tolist()); inputs.append({"manifest":str(manifest_path),"manifest_sha256":sha256_file(manifest_path),"path":str(path),"sha256":manifest["sha256"]})
    if seen!=expected or len(records)!=2*len(expected): raise Exp002Error("Merged confirmation features do not cover sealed cohort")
    records.sort(key=lambda record:(str(record[0]),str(record[1]))); dest=output_root(config)/"features"; dest.mkdir(parents=True,exist_ok=True); path=dest/"confirmation_full_v2.npz"; np.savez_compressed(path,records=np.asarray(records,dtype=object))
    payload={"stage":"feature_schema_confirmation","created_utc":utc_now(),"provider":"v2-full-25","dimension":25,"cohort":"confirmation","identities":len(expected),"query_regimes":len(records),"supported_query_regimes":sum(1 for record in records if record[5].get("status")=="supported"),"path":str(path),"sha256":sha256_file(path),"shard_inputs":inputs,"encoder_manifest_sha256":sha256_file(mpath(root,"encoder_confirmation_logits.json")),"confirmation_included":True}
    atomic_json(mpath(root,"feature_schema_confirmation.json"),payload); _record(root,"merge_features_confirmation","completed",manifest_sha256=sha256_file(mpath(root,"feature_schema_confirmation.json"))); return payload


def _fit_author(config: dict[str, Any]):
    from sklearn.ensemble import HistGradientBoostingClassifier
    root=root_from_config(config); path=Path(config["paths"]["external_assets_root"])/config["references"]["author_training_asset"]
    z=np.load(path); X,Y,M=z["X"],z["Y"],z["M"]
    if X.shape[1]!=25 or not (len(X)==len(Y)==len(M)):
        raise Exp002Error("Pinned author feature archive has an invalid schema")
    hp=config["training"]["hyperparameters"]
    model=HistGradientBoostingClassifier(loss=hp["loss"],learning_rate=hp["learning_rate"],max_iter=hp["max_iter"],
        max_leaf_nodes=hp["max_leaf_nodes"],max_depth=hp["max_depth"],min_samples_leaf=hp["min_samples_leaf"],
        l2_regularization=hp["l2_regularization"],early_stopping=False,random_state=int(config["references"]["author_random_state"]))
    model.fit(X,Y,sample_weight=np.where(M==0,float(config["references"]["author_class1_weight"]),1.-float(config["references"]["author_class1_weight"])))
    return model,{"rows":int(len(Y)),"positives":int(Y.sum()),"archive_sha256":sha256_file(path),"feature_dimension":int(X.shape[1])}


def stage_train(config: dict[str, Any], config_path: Path) -> dict[str, Any]:
    root=root_from_config(config); schema=json.loads(mpath(root,"feature_schema_train.json").read_text())
    records=np.load(Path(schema["path"]),allow_pickle=True)["records"]; dest=output_root(config)/"models"; dest.mkdir(parents=True,exist_ok=True)
    import joblib
    models={}
    for arm in ("uniform","hard_negative"):
        model,stats=_fit(records,config,arm); path=dest/f"full_{arm}.joblib"; joblib.dump(model,path)
        models[arm]={**stats,"path":str(path),"sha256":sha256_file(path)}
    author,author_stats=_fit_author(config); author_path=dest/"author_derived.joblib"; joblib.dump(author,author_path)
    payload={"stage":"train","created_utc":utc_now(),"feature_provider":"v2-full-25","models":models,
             "author_reference":{**author_stats,"path":str(author_path),"sha256":sha256_file(author_path),"exposure":"unknown"}}
    atomic_json(mpath(root,"training_full.json"),payload); _record(root,"train","completed",manifest_sha256=sha256_file(mpath(root,"training_full.json")))
    return payload


def _rank_mrr(ids: np.ndarray, score: np.ndarray, identity: str) -> tuple[float,int | None]:
    answer=np.flatnonzero(ids==identity)
    if not len(answer): return 0.,None
    order=np.lexsort((np.asarray(ids,dtype=str),-np.asarray(score,float)))
    rank=int(np.flatnonzero(order==int(answer[0]))[0])+1
    return (1./rank if rank<=TOP_K else 0.),rank


def _summary(values: list[float], ranks: list[int | None]) -> dict[str, Any]:
    a=np.asarray(values,float); surviving=np.asarray([r is not None for r in ranks],bool)
    return {"n":int(len(a)),"mrr_at_25":float(a.mean()) if len(a) else 0.,"candidate_answer_survival":int(surviving.sum()),
            "conditional_mrr_at_25":float(a[surviving].mean()) if surviving.any() else 0.,
            **{f"hit_at_{k}":float(np.mean([r is not None and r<=k for r in ranks])) if ranks else 0. for k in (1,5,10,25)}}


def _paired(left: list[float], right: list[float], seed: int, n: int=2000) -> dict[str,float]:
    delta=np.asarray(right,float)-np.asarray(left,float); rng=np.random.default_rng(seed)
    draws=np.empty(n,float)
    for i in range(n): draws[i]=delta[rng.integers(0,len(delta),len(delta))].mean()
    return {"delta_mrr_at_25":float(delta.mean()),"low":float(np.quantile(draws,.025)),"high":float(np.quantile(draws,.975))}


def stage_evaluate_development(config: dict[str, Any], config_path: Path) -> dict[str, Any]:
    import pyarrow.parquet as pq, joblib
    root=root_from_config(config); train=json.loads(mpath(root,"training_full.json").read_text())
    assignments=pq.read_table(json.loads(mpath(root,"splits.json").read_text())["assignments_path"]).to_pylist()
    identities={str(x["identity"]) for x in assignments if x["cohort"]=="development"}
    schema_path=mpath(root,"feature_schema_development.json")
    if not schema_path.exists(): _save_full_records(config,cohort="development",filename="development_full_v2.npz",manifest_name="feature_schema_development.json",identities=identities)
    records=np.load(Path(json.loads(schema_path.read_text())["path"]),allow_pickle=True)["records"]
    models={"A":joblib.load(train["author_reference"]["path"]),"U":joblib.load(train["models"]["uniform"]["path"]),"H":joblib.load(train["models"]["hard_negative"]["path"])}
    result={}; details=[]
    for regime in ("R1","R2"):
        rows=[r for r in records if r[1]==regime]; values={"F":[],"A":[],"U":[],"H":[]}; ranks={k:[] for k in values}; elapsed={k:0. for k in values}
        full_seconds={k:[] for k in values}
        for identity,_,ids,x,_,detail in rows:
            scores={"F":x[:,15] if len(x) else np.empty(0,np.float32)}
            score_seconds={"F":0.0}
            for key,model in models.items():
                started=time.monotonic(); scores[key]=model.predict_proba(x)[:,1] if len(x) else np.empty(0,np.float32); score_seconds[key]=time.monotonic()-started; elapsed[key]+=score_seconds[key]
            entry={"identity":identity,"regime":regime,**detail,"candidate_count":int(len(ids))}
            for key,score in scores.items():
                value,rank=_rank_mrr(ids,score,identity); values[key].append(value); ranks[key].append(rank); entry[f"{key}_rank"]=rank; entry[f"{key}_mrr"]=value
                full_seconds[key].append(float(detail.get("feature_seconds",0.))+score_seconds[key])
            entry["score_seconds"]=score_seconds
            entry["full_seconds"]={key:full_seconds[key][-1] for key in values}
            details.append(entry)
        metrics={k:_summary(values[k],ranks[k]) for k in values}
        comparisons={f"{b}_minus_{a}":_paired(values[a],values[b],int(config["seed"])) for a,b in (("F","U"),("F","H"),("A","U"),("A","H"),("U","H"))}
        median_full_seconds={key:float(np.median(full_seconds[key])) if full_seconds[key] else float("inf") for key in values}
        result[regime]={"metrics":metrics,"comparisons":comparisons,"score_seconds":elapsed,
                        "median_full_seconds":median_full_seconds,
                        "runtime_ratio_vs_author":{k:(median_full_seconds[k]/median_full_seconds["A"] if median_full_seconds["A"] else float("inf")) for k in ("U","H")}}
    dest=output_root(config)/"evaluations"; dest.mkdir(parents=True,exist_ok=True); detail_path=dest/"development_full.json"; atomic_json(detail_path,{"details":details})
    payload={"stage":"evaluate_development","created_utc":utc_now(),"cohort":"development","identities":len(identities),"regimes":result,
             "detail_path":str(detail_path),"detail_sha256":sha256_file(detail_path),"confirmation_opened":False}
    atomic_json(mpath(root,"development_evaluation.json"),payload); _record(root,"evaluate_development","completed",manifest_sha256=sha256_file(mpath(root,"development_evaluation.json")))
    return payload


def stage_evaluate_confirmation(config: dict[str, Any], config_path: Path) -> dict[str, Any]:
    """Evaluate the selected model once; this refuses to open an unselected cohort."""
    import joblib
    import pyarrow.parquet as pq
    root=root_from_config(config); selection_path=mpath(root,"selection.json")
    if not selection_path.is_file(): raise Exp002Error("Confirmation requires a frozen selection manifest")
    selection=json.loads(selection_path.read_text()); arm=str(selection.get("selected_arm") or "")
    selected=selection.get("selected_model")
    if arm not in {"uniform","hard_negative"} or not isinstance(selected,dict):
        raise Exp002Error("Confirmation remains sealed because development selected no eligible model")
    model_path=Path(selected["path"])
    if not model_path.is_file() or sha256_file(model_path)!=selected["sha256"]:
        raise Exp002Error("Frozen selected-model bytes do not match selection manifest")
    encoder_manifest=mpath(root,"encoder_confirmation_logits.json")
    if not encoder_manifest.is_file(): raise Exp002Error("Confirmation requires post-selection encoder logits")
    train=json.loads(mpath(root,"training_full.json").read_text())
    assignments=pq.read_table(json.loads(mpath(root,"splits.json").read_text())["assignments_path"]).to_pylist()
    identities={str(x["identity"]) for x in assignments if x["cohort"]=="confirmation"}
    schema_path=mpath(root,"feature_schema_confirmation.json")
    if not schema_path.is_file():
        _save_full_records(config,cohort="confirmation",filename="confirmation_full_v2.npz",manifest_name="feature_schema_confirmation.json",identities=identities,encoder_manifest_name="encoder_confirmation_logits.json")
    records=np.load(Path(json.loads(schema_path.read_text())["path"]),allow_pickle=True)["records"]
    expected={(identity,regime) for identity in identities for regime in ("R1","R2")}
    if {(str(r[0]),str(r[1])) for r in records}!=expected or len(records)!=len(expected):
        raise Exp002Error("Confirmation feature records do not cover the sealed cohort exactly")
    models={"A":joblib.load(train["author_reference"]["path"]),"T":joblib.load(model_path)}
    if arm=="hard_negative": models["U"]=joblib.load(train["models"]["uniform"]["path"])
    result={}; details=[]; integrity={"feature_dimension":25,"duplicate_candidate_identities":0,"nonfinite_feature_matrices":0,"same_candidate_membership_across_arms":True}
    for regime in ("R1","R2"):
        rows=sorted((r for r in records if r[1]==regime),key=lambda r:str(r[0])); values={"F":[],**{key:[] for key in models}}; ranks={key:[] for key in values}; elapsed={key:0. for key in values}; full_seconds={key:[] for key in values}
        for identity,_,ids,x,_,detail in rows:
            if np.asarray(x).shape[1:] != (25,) or not np.isfinite(x).all(): integrity["nonfinite_feature_matrices"]+=1; raise Exp002Error(f"Invalid confirmation features for {identity}")
            if len(set(np.asarray(ids,dtype=str).tolist()))!=len(ids): integrity["duplicate_candidate_identities"]+=1; raise Exp002Error(f"Duplicate confirmation candidate identity for {identity}")
            scores={"F":x[:,15] if len(x) else np.empty(0,np.float32)}; score_seconds={"F":0.}
            for key,model in models.items():
                started=time.monotonic(); scores[key]=model.predict_proba(x)[:,1] if len(x) else np.empty(0,np.float32); score_seconds[key]=time.monotonic()-started; elapsed[key]+=score_seconds[key]
            entry={"identity":identity,"regime":regime,**detail,"candidate_count":int(len(ids))}
            for key,score in scores.items():
                value,rank=_rank_mrr(ids,score,identity); values[key].append(value); ranks[key].append(rank); entry[f"{key}_rank"]=rank; entry[f"{key}_mrr"]=value; full_seconds[key].append(float(detail.get("feature_seconds",0.))+score_seconds[key])
            entry["score_seconds"]=score_seconds; entry["full_seconds"]={key:full_seconds[key][-1] for key in values}; details.append(entry)
        metrics={key:_summary(values[key],ranks[key]) for key in values}
        if len({metrics[key]["candidate_answer_survival"] for key in values})!=1: integrity["same_candidate_membership_across_arms"]=False; raise Exp002Error("Confirmation candidate membership differs across arms")
        comparisons={"T_minus_F":_paired(values["F"],values["T"],int(config["seed"])),"T_minus_A":_paired(values["A"],values["T"],int(config["seed"]))}
        if "U" in values: comparisons["H_minus_U"]=_paired(values["U"],values["T"],int(config["seed"]))
        medians={key:float(np.median(full_seconds[key])) if full_seconds[key] else float("inf") for key in values}
        result[regime]={"metrics":metrics,"comparisons":comparisons,"score_seconds":elapsed,"median_full_seconds":medians,"runtime_ratio_vs_author":medians["T"]/medians["A"] if medians["A"] else float("inf")}
    gate=config["selection"]; r1=result["R1"]; r2=result["R2"]; r2tf=r2["comparisons"]["T_minus_F"]; r2ta=r2["comparisons"]["T_minus_A"]; r1ta=r1["comparisons"]["T_minus_A"]
    checks={"r2_delta_vs_raw":r2tf["delta_mrr_at_25"]>=gate["confirmation_min_r2_delta_vs_raw"],"r2_delta_vs_author":r2ta["delta_mrr_at_25"]>=gate["confirmation_min_r2_delta_vs_author"],"r2_raw_ci_lower_positive":r2tf["low"]>gate["confirmation_r2_paired_ci_lower_gt"],"r2_author_ci_lower_positive":r2ta["low"]>gate["confirmation_r2_paired_ci_lower_gt"],"r1_author_ci_lower":r1ta["low"]>gate["confirmation_r1_paired_ci_lower_vs_author_gt"],"runtime":r2["runtime_ratio_vs_author"]<=gate["max_runtime_ratio_vs_author"],"integrity":not integrity["nonfinite_feature_matrices"] and not integrity["duplicate_candidate_identities"] and integrity["same_candidate_membership_across_arms"]}
    dest=output_root(config)/"evaluations"; dest.mkdir(parents=True,exist_ok=True); detail_path=dest/"confirmation_full.json"; atomic_json(detail_path,{"details":details})
    payload={"stage":"evaluate_confirmation","created_utc":utc_now(),"cohort":"confirmation","identities":len(identities),"selected_arm":arm,"selection_manifest_sha256":sha256_file(selection_path),"feature_schema_sha256":sha256_file(schema_path),"regimes":result,"integrity":integrity,"gate_checks":checks,"gate_passed":all(checks.values()),"submission_permitted":all(checks.values()),"detail_path":str(detail_path),"detail_sha256":sha256_file(detail_path)}
    atomic_json(mpath(root,"confirmation_evaluation.json"),payload); _record(root,"evaluate_confirmation","completed",manifest_sha256=sha256_file(mpath(root,"confirmation_evaluation.json")))
    return payload


def stage_freeze(config: dict[str, Any], config_path: Path) -> dict[str, Any]:
    root=root_from_config(config); development=json.loads(mpath(root,"development_evaluation.json").read_text()); r1=development["regimes"]["R1"]; r2=development["regimes"]["R2"]
    eligible=[]; sel=config["selection"]
    for arm,key in (("uniform","U"),("hard_negative","H")):
        m=r2["metrics"][key]["mrr_at_25"]; raw=r2["metrics"]["F"]["mrr_at_25"]; author=r2["metrics"]["A"]["mrr_at_25"]
        r1loss=r1["metrics"][key]["mrr_at_25"]-r1["metrics"]["A"]["mrr_at_25"]
        eligible.append((arm,m>=raw+sel["development_min_r2_delta_vs_raw"] and m>=author+sel["development_min_r2_delta_vs_author"] and r1loss>=-sel["development_max_r1_loss_vs_author"] and r2["runtime_ratio_vs_author"][key]<=sel["max_runtime_ratio_vs_author"],m))
    good=[x for x in eligible if x[1]]
    chosen=None if not good else ("uniform" if len(good)==2 and abs(good[0][2]-good[1][2])<=sel["development_tie_margin"] else max(good,key=lambda x:x[2])[0])
    train=json.loads(mpath(root,"training_full.json").read_text()); selected=None if chosen is None else train["models"][chosen]
    payload={"stage":"freeze","created_utc":utc_now(),"development_manifest_sha256":sha256_file(mpath(root,"development_evaluation.json")),"eligible": [{"arm":a,"passes":p,"r2_mrr":m} for a,p,m in eligible],"selected_arm":chosen,"selected_model":selected,"confirmation_sealed":chosen is None,"submission_permitted":False}
    atomic_json(mpath(root,"selection.json"),payload); _record(root,"freeze","completed",manifest_sha256=sha256_file(mpath(root,"selection.json")))
    return payload


def stage_package(config: dict[str, Any], config_path: Path) -> dict[str, Any]:
    """Build the immutable private Kaggle payload after the confirmation gate.

    This intentionally reuses the preserved v2 inference notebook only for the
    public catalog/reference/feature implementation.  Its in-notebook fit is
    replaced by the selected, byte-pinned EXP002 HGB model.  Packaging cannot
    alter the fitted model or open the confirmation cohort again.
    """
    root=root_from_config(config)
    confirmation_path=mpath(root,"confirmation_evaluation.json")
    if not confirmation_path.is_file():
        raise Exp002Error("Package requires a completed confirmation evaluation")
    confirmation=json.loads(confirmation_path.read_text())
    if not confirmation.get("submission_permitted") or not confirmation.get("gate_passed"):
        raise Exp002Error("Package is forbidden because the confirmation gate did not pass")
    selection=json.loads(mpath(root,"selection.json").read_text())
    selected=selection.get("selected_model")
    if selection.get("selected_arm")!="hard_negative" or not isinstance(selected,dict):
        raise Exp002Error("Package requires the exact frozen hard-negative selection")
    model_path=Path(selected["path"])
    if not model_path.is_file() or sha256_file(model_path)!=selected.get("sha256"):
        raise Exp002Error("Frozen model bytes changed before packaging")
    schema_path=mpath(root,"feature_schema_train.json")
    if not schema_path.is_file():
        raise Exp002Error("Package requires the full 25-feature schema")
    destination=root/config["paths"]["submission_dir"]
    package_root=output_root(config)/"kaggle_private_model_package"
    if package_root.exists():
        existing=package_root/"model_manifest.json"
        if not existing.is_file() or json.loads(existing.read_text()).get("model_sha256")!=selected.get("sha256"):
            raise Exp002Error("Refusing to overwrite a nonmatching EXP002 Kaggle model package")
    else:
        package_root.mkdir(parents=True)
    destination.mkdir(parents=True,exist_ok=True)
    bits=Path(config["paths"]["external_assets_root"])/"public_analogue/2026-09-17/coconut_candidates/fp_bits.npy"
    if not bits.is_file():
        raise Exp002Error("Pinned fingerprint bit index is unavailable for packaging")
    # The model package is private and deliberately minimal: the notebook
    # reconstructs official-train structures from the competition attachment.
    for source,target in ((model_path,package_root/model_path.name),(bits,package_root/bits.name),
                          (schema_path,package_root/"feature_schema_train.json")):
        if not target.exists(): shutil.copy2(source,target)
    runtime_archive=package_root/"sklearn-1.9.1-runtime-py312-hgb.tar.gz"
    if not runtime_archive.exists():
        site=Path(sys.prefix)/"lib"/"python3.12"/"site-packages"
        runtime_paths=[site/"sklearn",site/"scikit_learn-1.9.1.dist-info",site/"scikit_learn.libs"]
        if not all(path.exists() for path in runtime_paths):
            raise Exp002Error("The pinned scikit-learn 1.9.1 runtime is unavailable for packaging")
        with tarfile.open(runtime_archive,"w:gz") as archive:
            for path in runtime_paths: archive.add(path,arcname=path.name)
            # HGB deserialization imports ``sklearn.ensemble`` first.  The
            # stock convenience initializer eagerly imports unrelated forest
            # and pairwise-reduction extensions, which Kaggle may omit when it
            # expands a private archive.  Export only the exact estimator used
            # by this immutable package; its implementation files remain the
            # pinned 1.9.1 bytes above.
            source=("from ._hist_gradient_boosting.gradient_boosting import "
                    "HistGradientBoostingClassifier, HistGradientBoostingRegressor\n"
                    "__all__ = ['HistGradientBoostingClassifier', 'HistGradientBoostingRegressor']\n").encode()
            info=tarfile.TarInfo("sklearn/ensemble/__init__.py"); info.size=len(source)
            archive.addfile(info,io.BytesIO(source))
    model_manifest={
        "experiment":"EXP002", "selected_arm":selection["selected_arm"],
        "model_file":model_path.name, "model_sha256":sha256_file(model_path),
        "feature_dimension":25, "feature_schema_sha256":sha256_file(schema_path),
        "fp_bits_sha256":sha256_file(bits), "sklearn_version":"1.9.1",
        "joblib_version":"1.6.0", "sklearn_runtime_archive":runtime_archive.name,
        "sklearn_runtime_archive_sha256":sha256_file(runtime_archive),
        "confirmation_manifest_sha256":sha256_file(confirmation_path),
        "deployment_note":"Uses all permitted train reference spectra; local R1/R2 source exclusions are validation-only.",
    }
    atomic_json(package_root/"model_manifest.json",model_manifest)
    atomic_json(package_root/"dataset-metadata.json",{
        "title":"CASMI EXP002 frozen reranker v2", "id":config["execution"]["kaggle_model_dataset_slug"],
        "licenses":[{"name":"other"}], "subtitle":"Private exact frozen 25-feature reranker",
        "description":"Private competition dependency: exact EXP002 fitted model and immutable feature assets.",
        "isPrivate":True,
    })
    # Start from the reviewed complete v2 notebook.  The only modelling change
    # is replacing its author-archive fit with our exact confirmation-approved
    # model.  Keeping the feature cells avoids a divergent deployment adapter.
    baseline=json.loads(subprocess.check_output([
        "git","show",f"{config['features']['implementation_source_commit']}:kaggle_submission/exp001_public_analogue_reproduction.ipynb"],cwd=root,text=True))
    import joblib
    fitted=joblib.load(model_path)
    trees=[iteration[0].nodes for iteration in fitted._predictors]
    if any(np.any(tree["is_categorical"]) for tree in trees):
        raise Exp002Error("Portable HGB packaging supports only the expected numeric feature trees")
    lengths=np.asarray([len(tree) for tree in trees],dtype=np.int16)
    nodes=np.concatenate(trees)
    # Store only fields required for raw numerical traversal.  This makes the
    # notebook small enough for the Code API while preserving every branch
    # threshold and leaf value exactly.
    portable=io.BytesIO()
    np.savez_compressed(portable,baseline=np.asarray(fitted._baseline_prediction,dtype=np.float64),
                        lengths=lengths,value=nodes["value"],feature=nodes["feature_idx"].astype(np.int8),
                        threshold=nodes["num_threshold"],missing=nodes["missing_go_to_left"],
                        left=nodes["left"].astype(np.uint8),right=nodes["right"].astype(np.uint8),
                        leaf=nodes["is_leaf"])
    portable_b64=base64.b64encode(portable.getvalue()).decode("ascii")
    load_cell=f'''# EXP002: exact model bytes are hash-checked; prediction is a verified portable HGB export.\nimport base64, hashlib, io\nMODEL_PATH = find('{model_path.name}')\nwith open(MODEL_PATH, 'rb') as _h: assert hashlib.sha256(_h.read()).hexdigest() == '{selected["sha256"]}'\n_PORTABLE = np.load(io.BytesIO(base64.b64decode({portable_b64!r})))\n_TREES = [_PORTABLE[f'tree_{{i:03d}}'] for i in range({len(trees)})]\n_BASELINE = float(_PORTABLE['baseline'].ravel()[0]); _LR = float(_PORTABLE['learning_rate'][0]); NFEAT = 25\ndef portable_predict_proba(X):\n    X = np.asarray(X, dtype=np.float64); raw = np.full(len(X), _BASELINE, dtype=np.float64)\n    for nodes in _TREES:\n        at = np.zeros(len(X), dtype=np.int64)\n        while True:\n            branch = nodes['is_leaf'][at] == 0\n            if not branch.any(): break\n            rows = np.flatnonzero(branch); feature = nodes['feature_idx'][at[rows]]\n            value = X[rows, feature]; missing = ~np.isfinite(value)\n            left = missing * (nodes['missing_go_to_left'][at[rows]] != 0) + (~missing) * (value <= nodes['num_threshold'][at[rows]])\n            at[rows] = np.where(left, nodes['left'][at[rows]], nodes['right'][at[rows]])\n        raw += _LR * nodes['value'][at]\n    return 1.0 / (1.0 + np.exp(-raw))\nprint('loaded exact frozen EXP002 hard-negative model bytes; portable 25-feature predictor ready')\n'''
    load_cell=f'''# EXP002: exact model bytes are hash-checked; prediction is a verified portable HGB export.\nimport base64, hashlib, io\nMODEL_PATH = find('{model_path.name}')\nwith open(MODEL_PATH, 'rb') as _h: assert hashlib.sha256(_h.read()).hexdigest() == '{selected["sha256"]}'\n_PORTABLE = np.load(io.BytesIO(base64.b64decode({portable_b64!r})))\n_BASELINE = float(_PORTABLE['baseline'].ravel()[0]); _LENGTHS = _PORTABLE['lengths']; NFEAT = 25\ndef portable_predict_proba(X):\n    X = np.asarray(X, dtype=np.float64); raw = np.full(len(X), _BASELINE, dtype=np.float64); start = 0\n    for length in _LENGTHS:\n        end = start + int(length); at = np.zeros(len(X), dtype=np.int64)\n        while True:\n            absolute = start + at; branch = _PORTABLE['leaf'][absolute] == 0\n            if not branch.any(): break\n            rows = np.flatnonzero(branch); node = absolute[rows]; value = X[rows, _PORTABLE['feature'][node]]; missing = ~np.isfinite(value)\n            left = missing * (_PORTABLE['missing'][node] != 0) + (~missing) * (value <= _PORTABLE['threshold'][node])\n            at[rows] = np.where(left, _PORTABLE['left'][node], _PORTABLE['right'][node])\n        raw += _PORTABLE['value'][start + at]; start = end\n    return 1.0 / (1.0 + np.exp(-raw))\nprint('loaded exact frozen EXP002 hard-negative model bytes; portable 25-feature predictor ready')\n'''
    baseline["cells"][20]["source"]=load_cell.splitlines(keepends=True)
    run_cell="".join(baseline["cells"][21]["source"])
    expected="p   = RANKER.predict_proba(X)[:, 1]"
    if run_cell.count(expected)!=1: raise Exp002Error("Could not replace the preserved notebook ranker call exactly")
    baseline["cells"][21]["source"]=run_cell.replace(expected,"p   = portable_predict_proba(X)").splitlines(keepends=True)
    baseline["cells"][0]["source"]=("# EXP002 — frozen P1 trained reranker\\n\\n"
        "Private gated deployment of the exact local hard-negative 25-feature HGB model. "
        "The model is loaded, hash-checked, and never fitted in this notebook.\\n").splitlines(keepends=True)
    baseline["metadata"]["exp002_model_manifest"]=model_manifest
    atomic_json(destination/"exp002_p1_trained_ranker.ipynb",baseline)
    metadata={
        "id":config["execution"]["kaggle_notebook_slug"], "title":"EXP002 P1 Frozen Trained Reranker",
        "code_file":"exp002_p1_trained_ranker.ipynb", "language":"python", "kernel_type":"notebook",
        "is_private":True, "enable_gpu":True, "enable_tpu":False, "enable_internet":False,
        "keywords":[],
        "dataset_sources":["prvsiyan/casmi26-fp-model-best","prvsiyan/coconut-casmi26-candidates",
                           "prvsiyan/rdkit-wheel-offline",config["execution"]["kaggle_model_dataset_slug"]],
        "kernel_sources":[], "competition_sources":[config["competition"]], "model_sources":[],
        "docker_image":"gcr.io/kaggle-images/python@sha256:dafd4ce5668bbf1ad422e4c109e0f18c9623c3a7c7f48b0235f13142755c40b9",
        "machine_shape":"None",
    }
    atomic_json(destination/"kernel-metadata.json",metadata)
    payload={"stage":"package","created_utc":utc_now(),"submission_dir":str(destination),
             "private_model_package":str(package_root),"model_manifest":model_manifest,
             "notebook_sha256":sha256_file(destination/"exp002_p1_trained_ranker.ipynb"),
             "metadata_sha256":sha256_file(destination/"kernel-metadata.json"),
             "model_package_files":{p.name:sha256_file(p) for p in sorted(package_root.iterdir()) if p.is_file()},
             "submission_permitted":True}
    atomic_json(mpath(root,"package.json"),payload)
    _record(root,"package","completed",manifest_sha256=sha256_file(mpath(root,"package.json")))
    return payload


def main() -> None:
    stages={"preflight":stage_preflight,"split":stage_split,"assets":stage_assets,"encoder_logits":stage_encoder_logits,
            "encoder_logits_confirmation":stage_encoder_logits_confirmation,
            "features_pilot":stage_features_pilot,"features_pilot_full":stage_features_pilot_full,"train_pilot":stage_train_pilot,
            "train_pilot_full":stage_train_pilot_full,"merge_features_pilot":stage_merge_features_pilot,"evaluate_pilot":stage_evaluate_pilot,"features_train":stage_features_train,
            "features_train_shard":stage_features_train_shard,"merge_features_train":stage_merge_features_train,
            "features_confirmation_shard":stage_features_confirmation_shard,"merge_features_confirmation":stage_merge_features_confirmation,
            "train":stage_train,"evaluate_development":stage_evaluate_development,"freeze":stage_freeze,
            "evaluate_confirmation":stage_evaluate_confirmation,"package":stage_package}
    ap=argparse.ArgumentParser(); ap.add_argument("--stage",required=True,choices=sorted(stages)); ap.add_argument("--config",type=Path,required=True); args=ap.parse_args(); config=load_config(args.config)
    fn=stages[args.stage]
    try:
        result=fn(config,args.config); print(json.dumps({"stage":args.stage,"status":"completed","summary":result},default=str))
    except Exception as exc:
        _record(root_from_config(config),args.stage,"failed",error=f"{type(exc).__name__}: {exc}"); raise

if __name__ == "__main__": main()
