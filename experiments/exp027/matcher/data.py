"""EXP027 Part M: training / validation instances for the matcher (M1/M2).

One instance = one structure (truth, column 0) with <= 8 of its train spectra and N_CAND - 1 negatives:
  <= 8 spectral twins (same formula, cosine >= .99 spectrum under another identity; prep_twins.py), 31 hard (drawn from the nearest 48 in training, the 31 nearest in validation; prep_pools.py),
  the rest random same-formula; with probability P_HYP (training; the validation_hyp set uses 1.0) 24 of the negatives are decoys of other formulas: CAT structures within 10 ppm of the neutral
  mass implied by one of the spectrum's alternative same-polarity adducts (a stand-in for the EXP020 formula model's hypothesis union, DECISIONS 15).
Source of spectra: train.parquet only (packed_v1 rows with source train*; MassSpecGym is not used in v1, DECISIONS 15). Folds: harness `fold_scaffold`; fold 0 = validation, never trained on;
the proxy identities (NPX + twins, CAT2, ABS) are in no pool, no truth list and no spectrum list (prep_pools.excluded_keys).
"""
from __future__ import annotations

import hashlib
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd
import torch

sys.path.insert(0, str(Path(__file__).resolve().parent))
REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO))
import features as FT  # noqa: E402
import prep_pools as PP  # noqa: E402
from casmi_harness import adducts as AD  # noqa: E402
from casmi_harness.counts import count_distribution  # noqa: E402
from casmi_harness.packed import Packed  # noqa: E402

N_CAND, N_TWIN, N_HARD, N_DECOY, P_HYP, N_INBATCH = 64, 8, 31, 24, 0.30, 4
CORE = {"[M+H]+", "[M-H]-"}
D27 = PP.D / "CASMI_Experiment_027" / "matcher"
SAME_POL = {1: ["[M+H]+", "[M+Na]+", "[M+K]+", "[M+NH4]+", "[M-H2O+H]+", "[M-2H2O+H]+", "[M]+"], -1: ["[M-H]-", "[M+Cl]-", "[M+CH2O2-H]-", "[M-H2O-H]-"]}


@lru_cache(maxsize=60000)
def cand_arrays(smiles: str):
    return FT.candidate_arrays(smiles)


def stable_rng(*parts) -> np.random.Generator:
    return np.random.default_rng(int(hashlib.sha256(":".join(map(str, parts)).encode()).hexdigest()[:8], 16))


class Store:
    """Everything the sampler needs, loaded once per process (workers fork it)."""

    def __init__(self, pools_dir: Path, twins_dir: Path | None, cat_dir: Path | None, seed: int = 27, dreams: bool = False):
        self.seed, self.dreams = seed, dreams
        self.pools = pd.read_parquet(pools_dir / "pools.parquet").set_index("key")
        cs = pd.read_parquet(pools_dir / "cand_smiles.parquet")
        self.row_smiles = dict(zip(cs.row.tolist(), cs.smiles.tolist()))
        st = pd.read_parquet(PP.STRUCTS, columns=["key", "smiles", "formula", "fold_scaffold"])
        self.smiles = dict(zip(st.key, st.smiles))
        self.formula = dict(zip(st.key, st.formula))
        self.fold = dict(zip(st.key, st.fold_scaffold))
        self.twins = {}
        if twins_dir is not None and (twins_dir / "twins.parquet").exists():
            tw = pd.read_parquet(twins_dir / "twins.parquet")
            self.twins = {k: list(t) for k, t in zip(tw.key, tw.twins)}
        self.packed = Packed()
        meta = self.packed.meta
        tm = meta[meta.source.str.startswith("train") & ~meta.flag_adduct_bad & ~meta.flag_isf]
        tm = tm[tm.official_key.isin(self.pools.index)]
        self.meta = meta
        self.m_adduct, self.m_pol = meta.adduct.to_numpy(), meta.polarity.to_numpy()
        self.m_inst, self.m_pmz, self.m_ce = meta.instrument_class.to_numpy(), meta.precursor_mz.to_numpy(), meta.ce_ev.to_numpy()
        self.rows_of = {k: g.index.to_numpy() for k, g in tm.groupby("official_key")}
        self.cat = None
        if cat_dir is not None and (cat_dir / "cat_table.parquet").exists():
            c = pd.read_parquet(cat_dir / "cat_table.parquet", columns=["mass", "formula", "smiles"])
            self.cat = (c.mass.to_numpy(), c.formula.to_numpy(), c.smiles.to_numpy())
        self.ks, self.kp = count_distribution(3.0, 1, FT.MAX_SPEC)

    def keys(self, fold0: bool) -> list:
        ok = [k for k in self.pools.index if k in self.rows_of and k in self.smiles]
        return sorted(k for k in ok if (self.fold[k] == 0) == fold0)

    def spectra(self, key, rng):
        rows = self.rows_of[key]
        n = int(min(rng.choice(self.ks, p=self.kp), len(rows)))
        w = np.where(np.isin(self.m_adduct[rows], ["[M+H]+", "[M-H]-"]), 3.0, 1.0)
        pick = rng.choice(rows, size=n, replace=False, p=w / w.sum())
        out = []
        for r in pick:
            r = int(r)
            mz, it = self.packed.peaks(r)
            sp = FT.spectrum_arrays(mz, it, self.m_pmz[r], self.m_adduct[r], int(self.m_pol[r]), self.m_inst[r], self.m_ce[r])
            if sp is not None:
                out.append((sp[0], sp[1], self.m_adduct[r], int(self.m_pol[r]), float(self.m_pmz[r]),
                            FT.dreams_tensor(mz, it, self.m_pmz[r]) if self.dreams else None))
        return out

    def decoys(self, specs, truth_formula, rng, n):
        if self.cat is None or not specs or n <= 0:
            return []
        mass, formula, smiles = self.cat
        found = []
        for _, _, adduct, pol, pmz, _d in specs[:3]:
            for alt in SAME_POL[1 if pol > 0 else -1]:
                if alt == adduct:
                    continue
                m = AD.neutral_from_mz(pmz, alt)
                if m is None or m <= 0:
                    continue
                lo, hi = np.searchsorted(mass, [m - m * 1e-5, m + m * 1e-5])
                if hi > lo:
                    found.extend(range(lo, hi))
        found = [i for i in set(found) if formula[i] != truth_formula]
        if not found:
            return []
        take = rng.choice(found, size=min(n, len(found)), replace=False)
        return [smiles[i] for i in take]

    def negatives(self, key, rng, hard_nearest: bool, hyp: bool, specs):
        pool = self.pools.loc[key]
        hard = [self.row_smiles[int(r)] for r in pool.hard]
        rand = [self.row_smiles[int(r)] for r in pool.rand]
        tw = [self.smiles[t] for t in self.twins.get(key, []) if t in self.smiles]
        twins = list(rng.permutation(tw)[:N_TWIN]) if tw else []
        decoy = self.decoys(specs, self.formula[key], rng, N_DECOY) if hyp else []
        n_hard = N_HARD if not hyp else N_HARD - len(decoy) // 2
        h = hard[:N_HARD] if hard_nearest else list(rng.permutation(hard[:48])[:N_HARD])
        h = h[:max(n_hard, 0)]
        neg = []
        seen = {self.smiles[key]}
        for s in list(twins) + h + decoy + list(rng.permutation(rand)) + list(hard[N_HARD:]):
            if s not in seen:
                seen.add(s)
                neg.append(s)
            if len(neg) >= N_CAND - 1:
                break
        return neg

    def instance(self, key, rng, hard_nearest=False, hyp=False):
        specs = self.spectra(key, rng)
        if not specs:
            return None
        neg = self.negatives(key, rng, hard_nearest, hyp, specs)
        return {"key": key, "specs": specs, "cands": [self.smiles[key]] + neg}


def collate(instances, rng=None, n_inbatch=N_INBATCH):
    """list of instance dicts -> tensors (numpy). Each instance gets n_inbatch truths of other instances as extra (easy) negatives; invalid columns are masked."""
    B = len(instances)
    C = N_CAND + n_inbatch
    S = max(len(i["specs"]) for i in instances)
    peaks = np.zeros((B, S, FT.MAX_PEAKS, 4), np.float32)
    meta = np.zeros((B, S, 8), np.float32)
    smask = np.zeros((B, S), bool)
    dspec = np.zeros((B, S, 61, 2), np.float32) if instances[0]["specs"][0][5] is not None else None
    for b, ins in enumerate(instances):
        for s, (pk, mt, *rest) in enumerate(ins["specs"][:S]):
            peaks[b, s], meta[b, s], smask[b, s] = pk, mt, True
            if dspec is not None:
                dspec[b, s] = rest[3]
    items, valid = [], np.zeros((B, C), bool)
    for b, ins in enumerate(instances):
        row = [cand_arrays(s) for s in ins["cands"][:N_CAND]]
        row += [None] * (N_CAND - len(row))
        extra = [cand_arrays(instances[(b + 1 + j) % B]["cands"][0]) if B > 1 else None for j in range(n_inbatch)]
        row += extra
        items.extend(row)
        valid[b] = [r is not None for r in row]
    # the truth must be valid: an instance whose truth failed to featurise is a data error, fail loudly
    for b in range(B):
        if not valid[b, 0]:
            raise ValueError(f"truth {instances[b]['key']} does not featurise")
    cand = FT.collate_candidates(items)
    return {"peaks": peaks, "meta": meta, "smask": smask, "cand": cand, "valid": valid, "keys": [i["key"] for i in instances], "dspec": dspec}


def identity(x):
    """DataLoader(batch_size=None) would convert numpy arrays to tensors by default; the batch stays numpy until to_device."""
    return x


def to_device(batch, device):
    def t(x, dt=None):
        y = torch.from_numpy(x)
        return (y.to(dt) if dt is not None else y).to(device, non_blocking=True)
    c = batch["cand"]
    return {"peaks": t(batch["peaks"]), "meta": t(batch["meta"]), "smask": t(batch["smask"]), "valid": t(batch["valid"]), "dspec": t(batch["dspec"]) if batch.get("dspec") is not None else None,
            "cand": {"atom": t(c["atom"]), "amask": t(c["amask"]), "src": t(c["src"]), "dst": t(c["dst"]), "bond": t(c["bond"]), "formula": t(c["formula"]),
                     "mass": t(c["mass"], torch.float64), "fp": t(c["fp"])}}


class TrainStream(torch.utils.data.IterableDataset):
    def __init__(self, store: Store, batch: int, seed: int, rank: int = 0, world: int = 1):
        self.store, self.batch, self.seed, self.rank, self.world = store, batch, seed, rank, world
        self.keys = store.keys(fold0=False)

    def __iter__(self):
        info = torch.utils.data.get_worker_info()
        wid, nw = (info.id, info.num_workers) if info else (0, 1)
        rng = np.random.default_rng([self.seed, self.rank, wid])
        while True:
            ins = []
            while len(ins) < self.batch:
                k = self.keys[int(rng.integers(len(self.keys)))]
                x = self.store.instance(k, rng, hard_nearest=False, hyp=bool(rng.random() < P_HYP))
                if x is not None and cand_arrays(x["cands"][0]) is not None:
                    ins.append(x)
            yield collate(ins)


def validation_set(store: Store, n: int, hyp: bool, seed: int = 27):
    keys = store.keys(fold0=True)
    keys = list(stable_rng("val", seed).permutation(keys)[:n])
    out = []
    for k in keys:
        x = store.instance(k, stable_rng("valinst", seed, k, hyp), hard_nearest=True, hyp=hyp)
        if x is not None and cand_arrays(x["cands"][0]) is not None:
            out.append(x)
    return out
