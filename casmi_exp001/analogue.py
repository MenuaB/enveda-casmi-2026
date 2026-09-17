"""Bounded learned fingerprint-ranker evaluation for Exp001 bridge cohorts.

This uses a public pretrained spectrum-to-fingerprint checkpoint, public COCONUT
fingerprints, and a small local calibration reranker fitted on bridge_development
before one disjoint bridge_confirmation evaluation.  It intentionally omits the
public notebook's library, analogue-spectrum and fragmentation channels.
"""
from __future__ import annotations

import json
import pickle
import time
import multiprocessing as mp
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping, Sequence

import numpy as np

from .adducts import AdductError, neutral_mass_from_precursor_mz
from .evaluation import (aggregate_molecule_scores, decompose_mrr_by_candidate_survival,
                         paired_bootstrap_mrr_difference, score_ranked_identities)
from .normalization import NormalizationError, normalize_identity, require_official_rdkit_version
from .util import atomic_json, sha256_file, sha256_text, utc_now

ANALOGUE_STAGE_VERSION = "public-fp-local-calibration-bridge-v1"
TOP_K = 25
MASS_WINDOW_PPM = 10.0

class AnalogueError(RuntimeError):
    pass

@dataclass(frozen=True)
class CandidatePool:
    packed: np.ndarray
    masses: np.ndarray
    identities: np.ndarray
    memberships: np.ndarray
    nbits: int
    def window(self, mass: float, query_source: str) -> np.ndarray:
        tol = mass * MASS_WINDOW_PPM / 1e6
        raw = np.arange(np.searchsorted(self.masses, mass-tol, "left"),
                        np.searchsorted(self.masses, mass+tol, "right"), dtype=np.int64)
        # R1/P0 source exclusion: retain a structure only when it was measured
        # by a source other than the held-out query source.
        return np.asarray([i for i in raw if any(source != query_source for source in self.memberships[int(i)])], dtype=np.int64)
    def fp(self, indices: np.ndarray) -> np.ndarray:
        return np.unpackbits(self.packed[indices], axis=1)[:, :self.nbits].astype(np.float32)

def _paths(root: Path) -> dict[str, Path]:
    base=root / "data/external/public_analogue/2026-09-17"
    paths={"checkpoint":base/"fp_model/fp_model_s2.pt", "fp":base/"coconut_candidates/coco_fp.npy",
           "mass":base/"coconut_candidates/coco_mass.npy", "meta":base/"coconut_candidates/coco_meta.pkl",
           "bits":base/"coconut_candidates/fp_bits.npy"}
    missing=[key for key,path in paths.items() if not path.is_file()]
    if missing: raise AnalogueError(f"Missing public analogue assets: {missing}")
    return paths

def _fp_worker_init(bits: np.ndarray) -> None:
    global _FP_BITS, _FP_M2, _FP_M3, _FP_RK
    from rdkit.Chem import rdFingerprintGenerator
    _FP_BITS = bits
    _FP_M2 = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=4096)
    _FP_M3 = rdFingerprintGenerator.GetMorganGenerator(radius=3, fpSize=4096)
    _FP_RK = rdFingerprintGenerator.GetRDKitFPGenerator(fpSize=2048, maxPath=6)

def _fp_worker(smiles: str) -> np.ndarray | None:
    from rdkit import Chem
    from rdkit.Chem import MACCSkeys
    molecule = Chem.MolFromSmiles(smiles)
    if molecule is None:
        return None
    try:
        bits = np.concatenate([_FP_M2.GetFingerprintAsNumPy(molecule).astype(np.uint8),
                               _FP_M3.GetFingerprintAsNumPy(molecule).astype(np.uint8),
                               _FP_RK.GetFingerprintAsNumPy(molecule).astype(np.uint8),
                               np.asarray(MACCSkeys.GenMACCSKeys(molecule), dtype=np.uint8)])[_FP_BITS]
        return np.packbits(bits)
    except Exception:
        return None

def _pool(root: Path) -> tuple[CandidatePool, dict[str,str]]:
    """Build/reuse public-train P0 fingerprints in Weka, never whole COCONUT scoring."""
    import pyarrow.parquet as pq
    paths = _paths(root)
    bits = np.load(paths["bits"])
    splits = json.loads((root/"manifests/splits_manifest.json").read_text())
    snapshot = Path(splits["p0_source_snapshot"])
    snapshot_hash = sha256_file(snapshot)
    key = sha256_text(f"p0-fp-v1|{snapshot_hash}|{sha256_file(paths['bits'])}")[:24]
    cache = root/"data"/"processed"/f"analogue-p0-fp-{key}"
    packed_path, meta_path, manifest_path = cache/"packed.npy", cache/"metadata.parquet", cache/"manifest.json"
    if not (packed_path.is_file() and meta_path.is_file() and manifest_path.is_file()):
        table = pq.read_table(snapshot, columns=["identity","source","canonical_tautomer_smiles","neutral_mass"])
        states: dict[str,dict[str,Any]] = {}
        for row in table.to_pylist():
            identity = str(row["identity"])
            state = states.setdefault(identity, {"sources":set(),"smiles":set(),"masses":set()})
            state["sources"].add(str(row["source"]))
            if row["canonical_tautomer_smiles"]: state["smiles"].add(str(row["canonical_tautomer_smiles"]))
            if row["neutral_mass"] is not None: state["masses"].add(float(row["neutral_mass"]))
        rows=[]
        for identity,state in sorted(states.items()):
            if len(state["smiles"]) == 1 and len(state["masses"]) == 1:
                rows.append((identity, next(iter(state["smiles"])), next(iter(state["masses"])), sorted(state["sources"])))
        # A cache is promoted only after every requested structure has a packed
        # fingerprint and manifest.  It lives under the project-specific Weka data root.
        cache.mkdir(parents=True, exist_ok=True)
        with mp.get_context("fork").Pool(processes=8, initializer=_fp_worker_init, initargs=(bits,)) as workers:
            results = list(workers.imap(_fp_worker, [row[1] for row in rows], chunksize=250))
        keep=[i for i,value in enumerate(results) if value is not None]
        packed=np.stack([results[i] for i in keep])
        payload=[{"identity":rows[i][0],"neutral_mass":rows[i][2],"sources_json":json.dumps(rows[i][3],separators=(",",":"))} for i in keep]
        np.save(packed_path, packed)
        pq.write_table(__import__("pyarrow").Table.from_pylist(payload), meta_path, compression="zstd")
        atomic_json(manifest_path,{"version":"p0-fingerprint-cache-v1","snapshot":str(snapshot),"snapshot_sha256":snapshot_hash,"fp_bits_sha256":sha256_file(paths["bits"]),"entries":len(payload),"packed_sha256":sha256_file(packed_path),"metadata_sha256":sha256_file(meta_path)})
    metadata=pq.read_table(meta_path).to_pylist(); packed=np.load(packed_path,mmap_mode="r")
    masses=np.asarray([row["neutral_mass"] for row in metadata],dtype=np.float64); order=np.argsort(masses,kind="mergesort")
    pool=CandidatePool(packed[order],masses[order],np.asarray([row["identity"] for row in metadata],dtype=object)[order],np.asarray([frozenset(json.loads(row["sources_json"])) for row in metadata],dtype=object)[order],int(len(bits)))
    return pool,{"checkpoint":sha256_file(paths["checkpoint"]),"fp_bits":sha256_file(paths["bits"]),"p0_snapshot":snapshot_hash,"p0_fingerprint_manifest":sha256_file(manifest_path)}

def _train_path(root: Path) -> Path:
    manifest=json.loads((root/"manifests/data_manifest.json").read_text())
    found=[Path(str(x["path"])) for x in manifest["records"] if x.get("role")=="official_labeled_training"]
    if len(found)!=1 or not found[0].is_file(): raise AnalogueError("Validated train parquet missing from manifest")
    return found[0]

def _requests(root: Path) -> dict[int, tuple[str,str,str]]:
    import pyarrow.parquet as pq
    splits=json.loads((root/"manifests/splits_manifest.json").read_text())
    q=pq.read_table(splits["query_spectra_path"]).to_pandas(); a=pq.read_table(splits["row_assignment_path"]).to_pandas()
    cohorts=("bridge_development","bridge_confirmation")
    expected={c:set(a.loc[a.cohort==c,"identity"].astype(str)) for c in cohorts}
    if expected[cohorts[0]] & expected[cohorts[1]]: raise AnalogueError("Bridge identity cohorts overlap")
    q=q[q.cohort.isin(cohorts) & (q.view_rank==0)]
    result={int(x.row_index):(str(x.cohort),str(x.identity),str(x.query_source)) for x in q.itertuples(index=False)}
    actual={c:sum(v[0]==c for v in result.values()) for c in cohorts}
    if actual != {c:len(expected[c]) for c in cohorts}: raise AnalogueError("Frozen bridge primary views mismatch assignments")
    return result

def _rows(root: Path, requests: Mapping[int,tuple[str,str,str]]) -> list[dict[str,Any]]:
    import pyarrow.parquet as pq
    columns=["normalized_smiles","ingest_lib","precursor_mz","adduct","ms2_mzs","ms2_normalized_intensities","collision_energy_ev","ionization_mode","instrument_type"]
    pf=pq.ParquetFile(_train_path(root)); result=[]; start=0
    for group in range(pf.num_row_groups):
        count=pf.metadata.row_group(group).num_rows; local=sorted(i-start for i in requests if start <= i < start+count)
        if local:
            table=pf.read_row_group(group,columns=columns).take(np.asarray(local,dtype=np.int64))
            for offset,row in zip(local,table.to_pylist(),strict=True):
                index=start+offset; cohort,answer,query_source=requests[index]
                if str(row["ingest_lib"]) != query_source: raise AnalogueError(f"Frozen source mismatch at train row {index}")
                actual=normalize_identity(row["normalized_smiles"],require_official_version=True)
                if actual != answer: raise AnalogueError(f"Frozen answer mismatch at train row {index}")
                result.append({**row,"identity":actual,"cohort":cohort,"row_index":index,"query_source":query_source})
        start+=count
    if len(result)!=len(requests): raise AnalogueError("Failed to hydrate all requested bridge rows")
    return sorted(result,key=lambda x:(x["cohort"],x["identity"]))

# Transcribed structural architecture from pinned public notebook; torch imports stay lazy.
def _model(root: Path, nbits: int):
    import math, torch
    import torch.nn as nn
    import torch.nn.functional as F
    class SinEmb(nn.Module):
        def __init__(self,d):
            super().__init__(); n=d//2; wav=torch.pow(10.,(3.2+2.)*torch.linspace(0,1,n)-2.); self.register_buffer("inv",2*math.pi/wav)
        def forward(self,x):
            a=x.unsqueeze(-1)*self.inv; return torch.cat([torch.sin(a),torch.cos(a)],-1)
    class Block(nn.Module):
        def __init__(self,d):
            super().__init__(); self.n1=nn.LayerNorm(d); self.qkv=nn.Linear(d,3*d); self.o=nn.Linear(d,d); self.n2=nn.LayerNorm(d); self.ff=nn.Sequential(nn.Linear(d,4*d),nn.GELU(),nn.Dropout(.1),nn.Linear(4*d,d)); self.drop=nn.Dropout(.1)
        def forward(self,x,pad):
            b,n,d=x.shape; q,k,v=self.qkv(self.n1(x)).view(b,n,3,8,d//8).permute(2,0,3,1,4); a=F.scaled_dot_product_attention(q,k,v,attn_mask=(~pad)[:,None,None,:]); x=x+self.drop(self.o(a.transpose(1,2).reshape(b,n,d))); return x+self.drop(self.ff(self.n2(x)))
    class FPNet(nn.Module):
        def __init__(self,bits,d,layers):
            super().__init__(); self.mz_emb=SinEmb(d); self.nl_emb=SinEmb(d); self.pk=nn.Linear(2*d+1,d); self.prec_emb=SinEmb(d); self.ad=nn.Embedding(26,d); self.ins=nn.Embedding(5,d); self.gl=nn.Linear(d+3,d); self.blocks=nn.ModuleList([Block(d) for _ in range(layers)]); self.norm=nn.LayerNorm(d); self.head=nn.Sequential(nn.Linear(2*d,2048),nn.GELU(),nn.Dropout(.1),nn.Linear(2048,bits))
        def forward(self,mz,it,pad,prec,ad,ins,ce,mode):
            nl=(prec[:,None]-mz).clamp(min=0); p=self.pk(torch.cat([self.mz_emb(mz),self.nl_emb(nl),it.unsqueeze(-1)],-1)); g=self.gl(torch.cat([self.prec_emb(prec),(ce/100).unsqueeze(-1),mode.unsqueeze(-1),torch.log1p(prec).unsqueeze(-1)/10],-1))+self.ad(ad)+self.ins(ins); x=torch.cat([g.unsqueeze(1),p],1); pad=torch.cat([torch.zeros(len(pad),1,dtype=torch.bool,device=pad.device),pad],1)
            for block in self.blocks: x=block(x,pad)
            x=self.norm(x); m=(~pad[:,1:]).float().unsqueeze(-1); mean=(x[:,1:]*m).sum(1)/m.sum(1).clamp(min=1); return self.head(torch.cat([x[:,0],mean],-1))
    ck=torch.load(_paths(root)["checkpoint"],map_location="cpu",weights_only=False)
    if int(ck["nbits"])!=nbits: raise AnalogueError("Checkpoint/candidate nbits mismatch")
    device=torch.device("cuda" if torch.cuda.is_available() else "cpu"); net=FPNet(nbits,int(ck["d"]),int(ck["layers"])).to(device).eval(); net.load_state_dict(ck["model"],strict=True)
    return net,device,{"torch_version":torch.__version__,"device":str(device),"checkpoint_step":ck.get("step")}

ADDUCTS=["[M+H]+","[M+NH4]+","[M+Na]+","[M+K]+","[M-H2O+H]+","[M-2H2O+H]+","[M]+","[M-H]-","[M-H2O-H]-","[M+CH2O2-H]-","[M+C2H4O2-H]-","[M+Cl]-","[M]-","[M+2H]2+","[M-2H]-","[2M+H]+","[2M+Na]+","[2M+NH4]+","[2M-H]-","[2M+K]+","[2M+CH2O2-H]-","[2M+C2H4O2-H]-","[2M+Na-2H]-","[M+Na-2H]-","[M-H2O]+","<unk>"]
ADDUCT_IX={x:i for i,x in enumerate(ADDUCTS)}
def _instrument(x: object) -> int:
    s="" if x is None else str(x).lower()
    if "timstof" in s:return 0
    if any(x in s for x in ("orbitrap","qft","ftms","hybrid ft","itft","exactive")):return 1
    if "tof" in s:return 2
    if "trap" in s or "qq" in s:return 3
    return 4
def _ce(x: object) -> float:
    try:
        a=np.asarray(x,dtype=float)
        if a.size and np.isfinite(a).any():return float(np.nanmean(a))
    except (TypeError,ValueError):pass
    return 25.
def _prep(mz: object,it: object,prec: float) -> tuple[np.ndarray,np.ndarray]:
    mz=np.asarray(mz,dtype=float); it=np.nan_to_num(np.asarray(it,dtype=float),nan=0.,posinf=0.,neginf=0.); keep=mz <= prec+1.5; mz,it=mz[keep],it[keep]
    if not len(mz) or it.max()<=0:return np.zeros(0,np.float32),np.zeros(0,np.float32)
    mz,it=mz[it>=1e-3*it.max()],it[it>=1e-3*it.max()]
    if len(mz)>128:
        order=np.argsort(-it); selected=[]; counts={}
        for i in order:
            bucket=int(mz[i]//50.)
            if counts.get(bucket,0)<8: counts[bucket]=counts.get(bucket,0)+1; selected.append(int(i))
        if len(selected)<128: selected.extend(int(i) for i in order if int(i) not in set(selected))
        selected=np.asarray(selected[:128]); mz,it=mz[selected],it[selected]
    order=np.argsort(mz); mz,it=mz[order],it[order]; return mz.astype(np.float32),np.sqrt(it/it.max()).astype(np.float32)
def _logits(model,device,rows: Sequence[Mapping[str,Any]]) -> dict[str,np.ndarray]:
    import torch
    prep=[(r,*_prep(r["ms2_mzs"],r["ms2_normalized_intensities"],float(r["precursor_mz"]))) for r in rows]
    if any(not len(x[1]) for x in prep):raise AnalogueError("A bridge spectrum has no usable peaks after public preprocessing")
    result={}
    with torch.no_grad():
        for start in range(0,len(prep),32):
            chunk=prep[start:start+32]; width=max(len(x[1]) for x in chunk); mz=np.zeros((len(chunk),width),np.float32); it=np.zeros_like(mz); pad=np.ones((len(chunk),width),bool)
            for j,(_,m,v) in enumerate(chunk):mz[j,:len(m)]=m;it[j,:len(v)]=v;pad[j,:len(m)]=False
            args=(torch.as_tensor(mz,device=device),torch.as_tensor(it,device=device),torch.as_tensor(pad,device=device),torch.as_tensor([float(x[0]["precursor_mz"]) for x in chunk],device=device),torch.as_tensor([ADDUCT_IX.get(str(x[0]["adduct"]),25) for x in chunk],device=device),torch.as_tensor([_instrument(x[0]["instrument_type"]) for x in chunk],device=device),torch.as_tensor([_ce(x[0]["collision_energy_ev"]) for x in chunk],device=device),torch.as_tensor([1. if str(x[0]["ionization_mode"]).lower()=="positive" else -1. for x in chunk],device=device))
            for (r,_,_),z in zip(chunk,model(*args).float().cpu().numpy(),strict=True):result[str(r["identity"])]=z.astype(np.float32)
    if len(result)!=len(rows):raise AnalogueError("Missing model outputs")
    return result

def _features(row:Mapping[str,Any], logits:np.ndarray,pool:CandidatePool,cache:dict[int,str|None]):
    try: mass=neutral_mass_from_precursor_mz(float(row["precursor_mz"]),row["adduct"])
    except (AdductError,TypeError,ValueError):return np.empty((0,4),np.float32),[],{"mass_status":"unsupported_adduct_or_precursor","window_candidates":0}
    idx=pool.window(mass,str(row["query_source"]))
    if not len(idx):return np.empty((0,4),np.float32),[],{"mass_status":"empty_10ppm_window_after_source_exclusion","window_candidates":0,"neutral_mass":mass}
    fp=pool.fp(idx); raw=fp@logits; corrected=raw/np.sqrt(np.maximum(fp.sum(1),1)); ppm=np.abs((pool.masses[idx]-mass)/mass*1e6); order=np.argsort(-raw,kind="mergesort"); rank=np.empty(len(raw),np.float32);rank[order]=np.arange(len(raw),dtype=np.float32)/max(1,len(raw)-1)
    return np.column_stack([raw,corrected,ppm,rank]).astype(np.float32),[str(pool.identities[int(i)]) for i in idx],{"mass_status":"supported","window_candidates":int(len(idx)),"neutral_mass":mass}
def _rank(scores:np.ndarray,ids:Sequence[str|None])->list[str]:
    result=[];seen=set()
    for i in np.argsort(-scores,kind="mergesort"):
        x=ids[int(i)]
        if x is not None and x not in seen: seen.add(x);result.append(x)
        if len(result)==TOP_K:break
    return result

def run_analogue_bridge(*,root:Path,config:dict[str,Any],config_path:Path,run:Any,cohort:str,regime:str)->dict[str,Any]:
    if cohort!="bridge" or regime!="not-applicable":raise AnalogueError("Run analogue only with --cohort bridge and default regime")
    require_official_rdkit_version(); started=time.perf_counter(); pool,hashes=_pool(root); rows=_rows(root,_requests(root)); train=[x for x in rows if x["cohort"]=="bridge_development"]; test=[x for x in rows if x["cohort"]=="bridge_confirmation"]
    model,device,model_info=_model(root,pool.nbits); logits=_logits(model,device,rows); cache={}; train_x=[];train_y=[];support=0
    for r in train:
        x,ids,_=_features(r,logits[r["identity"]],pool,cache);y=np.asarray([z==r["identity"] for z in ids],dtype=np.int8)
        if y.any():support+=1;train_x.append(x);train_y.append(y)
    if support<10:raise AnalogueError(f"Only {support} bridge-development answers are candidate-supported")
    from sklearn.ensemble import HistGradientBoostingClassifier
    x=np.concatenate(train_x);y=np.concatenate(train_y);reranker=HistGradientBoostingClassifier(max_depth=3,max_iter=100,learning_rate=.05,min_samples_leaf=20,l2_regularization=1.,class_weight="balanced",random_state=int(config["seed"])).fit(x,y)
    raw={};cal={};details={}
    for r in test:
        ident=str(r["identity"]);f,ids,diagnostic=_features(r,logits[ident],pool,cache);raw_ids=_rank(f[:,0] if len(f) else np.empty(0),ids);cal_ids=_rank(reranker.predict_proba(f)[:,1] if len(f) else np.empty(0),ids);raw[ident]=score_ranked_identities(ident,ident,raw_ids);cal[ident]=score_ranked_identities(ident,ident,cal_ids);details[ident]={"identity":ident,"row_index":int(r["row_index"]),**diagnostic,"answer_in_local_normalized_window":ident in set(z for z in ids if z is not None),"raw_ranked_identities":raw_ids,"calibrated_ranked_identities":cal_ids,"raw_answer_rank":raw[ident].answer_rank,"calibrated_answer_rank":cal[ident].answer_rank,"raw_reciprocal_rank":raw[ident].reciprocal_rank,"calibrated_reciprocal_rank":cal[ident].reciprocal_rank}
    survive={k:bool(v["answer_in_local_normalized_window"]) for k,v in details.items()}; checked=0;matches=0
    payload={"stage_version":ANALOGUE_STAGE_VERSION,"created_utc":utc_now(),"scope":"public pretrained fingerprint predictor plus locally trained four-feature calibration reranker; no library, analogue, fragmentation channel or submission","cohorts":{"fit":"bridge_development","evaluation":"bridge_confirmation","fit_identities":len(train),"evaluation_identities":len(test)},"candidate_pool":{"kind":"source-excluded P0 public-train structures with local RDKit fingerprints","entries":len(pool.masses),"ppm_window":MASS_WINDOW_PPM,"top_k":TOP_K,"identity":"validated audit identity; candidates are source-excluded per query"},"assets_sha256":hashes,"model":model_info,"fit":{"candidate_supported_identities":support,"samples":int(len(y)),"positive_samples":int(y.sum()),"negative_samples":int((1-y).sum()),"model":"HistGradientBoostingClassifier(max_depth=3,max_iter=100,learning_rate=0.05,min_samples_leaf=20,l2=1,class_weight=balanced)"},"evaluation":{"raw_fingerprint_dot":aggregate_molecule_scores(raw.values()).as_dict(),"local_calibration_reranker":aggregate_molecule_scores(cal.values()).as_dict(),"raw_decomposition":decompose_mrr_by_candidate_survival(raw.values(),survive).__dict__,"calibrated_decomposition":decompose_mrr_by_candidate_survival(cal.values(),survive).__dict__,"paired_calibrated_minus_raw":paired_bootstrap_mrr_difference(raw.values(),cal.values(),n_resamples=2000,seed=int(config["seed"])).__dict__,"answer_survival":{"n":len(survive),"survived":int(sum(survive.values())),"coverage":float(np.mean(list(survive.values())))},"candidate_identity_provenance":{"validated_P0_identities":True,"external_COCONUT_not_used_in_this_ranking_run":True}},"wall_time_seconds":time.perf_counter()-started}
    output=run.directory/"analogue_bridge_results.json";detail=run.directory/"analogue_bridge_per_identity.jsonl";atomic_json(output,payload);detail.write_text("".join(json.dumps(details[k],sort_keys=True)+"\n" for k in sorted(details)))
    return {"artifacts":[output,detail],"metrics_path":output,"n_identities_attempted":len(rows),"n_identities_scored":len(test),"summary":payload["evaluation"]}
