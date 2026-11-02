"""EXP028 B1: MIST-ours data (FRIGID venv): subformula shards + identity fingerprints -> the batch dict `SpectraEncoderGrowing` expects.

Mirrors `mist.data.featurizers.PeakFormula._featurize` / `collate_fn` and the HDF5 variant's augmentation (random peak removal weighted by exp(intensity),
random intensity rescale), but reads flat arrays instead of one JSON per spectrum. Fingerprint target = Morgan radius 2, 4096 bits, binary, stereo-free SMILES
(the decoder's conditioning and the benchmark's `compute_morgan_fingerprint`).
Instrument index (DECISIONS 3): MIST's one-hot has 6 slots (5 types + 1 spare); fticr 0, iontrap 1, orbitrap 2, qtof 3, unknown 4 (QqQ and other), timsTOF 5 (the spare slot).
"""
from __future__ import annotations

import glob
import json
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from torch.utils.data import Dataset

from mist import utils as mu

D28 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_028")
INSTR_IDX = {"IonTrap": 1, "Orbitrap": 2, "QTOF": 3, "QqQ": 4, "other": 4, "timsTOF": 5, "unknown": 4}
CAT = {"frags": 0, "loss": 1, "ab_loss": 2, "cls": 3}
ELEMENT_MASS = None


def instrument_idx(name: str) -> int:
    return INSTR_IDX.get(name, 4)


def morgan_bits(smiles: str, n_bits=4096, radius=2) -> np.ndarray | None:
    from rdkit import Chem, DataStructs
    from rdkit.Chem import AllChem
    mol = Chem.MolFromSmiles(smiles)
    if mol is None:
        return None
    fp = AllChem.GetMorganFingerprintAsBitVect(mol, radius, nBits=n_bits)
    arr = np.zeros((n_bits,), dtype=np.uint8)
    DataStructs.ConvertToNumpyArray(fp, arr)
    return arr


def build_fingerprints(identities: pd.DataFrame, out: Path):
    """packed uint8 [n_identities, 512]; rows that fail get all-zero + recorded in `bad`."""
    packed = np.zeros((len(identities), 512), dtype=np.uint8)
    bad = []
    for i, smi in enumerate(identities.smiles):
        a = morgan_bits(smi)
        if a is None:
            bad.append(i)
        else:
            packed[i] = np.packbits(a)
    np.save(out, packed)
    return bad


def collate(items: list[dict]) -> dict:
    lens = np.array([len(it["inten"]) for it in items])
    L = int(lens.max())
    B = len(items)
    form = torch.zeros(B, L, mu.ELEMENT_DIM)
    inten = torch.zeros(B, L)
    types = torch.zeros(B, L, dtype=torch.long)
    ions = torch.zeros(B, L)
    for b, it in enumerate(items):
        n = len(it["inten"])
        form[b, :n] = torch.from_numpy(it["form_vec"])
        inten[b, :n] = torch.from_numpy(it["inten"])
        types[b, :n] = torch.from_numpy(it["types"])
        ions[b, :n] = float(it["ion"])
    batch = {"types": types, "form_vec": form, "ion_vec": ions, "intens": inten, "num_peaks": torch.from_numpy(lens).long(),
             "instruments": torch.tensor([it["instrument"] for it in items], dtype=torch.float32)}
    if "fp" in items[0]:
        batch["mols"] = torch.from_numpy(np.stack([it["fp"] for it in items])).float()
    return batch


def peak_item(form_vec: np.ndarray, inten: np.ndarray, root_vec: np.ndarray, ion_idx: int, instrument: int, cls_type="ms1") -> dict:
    n = len(inten)
    fv = np.vstack([form_vec.astype(np.float32), root_vec[None, :].astype(np.float32)])
    it = np.append(inten, 1.0).astype(np.float32)
    types = np.array([CAT["frags"]] * n + [CAT["cls"]], dtype=np.int64)
    return {"form_vec": fv, "inten": it, "types": types, "ion": ion_idx, "instrument": instrument}


def augment(form_vec: np.ndarray, inten: np.ndarray, rng: np.random.Generator, remove_prob=0.5, inten_prob=0.1):
    n = len(inten)
    if n == 0:
        return form_vec, inten
    keep = max(1, int(rng.binomial(n, 1 - remove_prob)))
    p = np.exp(inten + 1e-5)
    p = p / p.sum()
    idx = rng.choice(n, size=keep, replace=False, p=p)
    fv, it = form_vec[idx], inten[idx]
    scale = rng.normal(1.0, 1.0, size=len(it))
    scale[scale <= 0] = 0
    scale[rng.random(len(it)) >= inten_prob] = 1.0
    it = it * scale
    it = it / (it.max() + 1e-12)
    return fv, it.astype(np.float32)


class MistStore:
    """Shard arrays concatenated once: positions in train_index, offsets, peaks."""

    def __init__(self, shard_dir=D28 / "subform", prep=D28 / "prep"):
        files = sorted(glob.glob(str(Path(shard_dir) / "shard_*.npz")))
        idx, off, fv, it = [], [0], [], []
        for f in files:
            z = np.load(f)
            idx.append(z["index"])
            fv.append(z["form_vec"])
            it.append(z["inten"])
            off.extend((z["off"][1:] + off[-1]).tolist())
        self.pos = np.concatenate(idx)
        self.off = np.array(off, dtype=np.int64)
        self.form_vec = np.concatenate(fv)
        self.inten = np.concatenate(it)
        ti = pd.read_parquet(prep / "train_index.parquet")
        final = pd.read_parquet(prep / "train_index_final.parquet", columns=["shard_pos"])
        ident = pd.read_parquet(prep / "identities.parquet")
        # rows removed by the peak-level exclusion (DECISIONS 9) stay in the shards but never enter `entries`
        self.entries = np.flatnonzero(np.isin(self.pos, final.shard_pos.to_numpy()))
        self.ti = ti.iloc[self.pos].reset_index(drop=True)
        self.identity = self.ti.identity.to_numpy()
        self.ion_idx = np.array([mu.ion_to_idx[i] for i in self.ti.ion], dtype=np.int64)
        self.instr = np.array([instrument_idx(c) for c in self.ti.instrument_class], dtype=np.int64)
        self.root_vec = np.stack([mu.formula_to_dense(f) for f in ident.formula]).astype(np.uint8)
        self.fp = np.load(prep / "fingerprints_packed.npy")
        self.n_ident = len(ident)

    def __len__(self):
        return len(self.pos)


class MistTrainSet(Dataset):
    def __init__(self, store: MistStore, indices: np.ndarray, train: bool, seed=28, augment_prob=0.5):
        self.s, self.idx, self.train, self.seed, self.aug_p = store, indices, train, seed, augment_prob
        self._rng = None

    def __len__(self):
        return len(self.idx)

    def __getitem__(self, i):
        if self._rng is None:
            info = torch.utils.data.get_worker_info()
            self._rng = np.random.default_rng([self.seed, info.id if info else 0, int(torch.initial_seed() % 2**31)])
        k = int(self.idx[i])
        s = self.s
        a, b = s.off[k], s.off[k + 1]
        fv, it = s.form_vec[a:b], s.inten[a:b]
        if self.train and self._rng.random() < self.aug_p:
            fv, it = augment(fv, it, self._rng)
        item = peak_item(fv, it, s.root_vec[s.identity[k]], int(s.ion_idx[k]), int(s.instr[k]))
        item["fp"] = np.unpackbits(s.fp[s.identity[k]])
        return item


def collate_fn(items):
    return collate(items)
