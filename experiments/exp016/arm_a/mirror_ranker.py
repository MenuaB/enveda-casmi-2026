"""Online bipolar Mirror scorer and B1-top-100 C2 ranker."""
from __future__ import annotations

import sys
import types
from collections import OrderedDict
from pathlib import Path

import numpy as np
import torch
from torch.utils.data import DataLoader

EXP009 = Path("/mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001/experiments/exp009")
PRIVATE = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_009")
if str(EXP009) not in sys.path: sys.path.insert(0, str(EXP009))
if str(PRIVATE / "sources/ms-pred/src") not in sys.path: sys.path.insert(0, str(PRIVATE / "sources/ms-pred/src"))
sys.modules.setdefault("rdkit.Chem.Draw", types.ModuleType("rdkit.Chem.Draw"))
from casmi_exp009 import pygmtools_compat, torch_scatter_compat
sys.modules.setdefault("torch_scatter", torch_scatter_compat)
sys.modules.setdefault("pygmtools", pygmtools_compat)

import ms_pred.common as common
from ms_pred.glacier import dataset as gd, joint_model
from ms_pred.glacier.predict_smis_joint import GraphormerFeatDataset, _batch_to_device, collate_predict
from rdkit import Chem

from casmi_harness.baselines import prior_score
from casmi_harness.entropy import entropy_sim, prep


INST_MAP = {"timsTOF": "QTOF", "QTOF": "QTOF", "Orbitrap": "Orbitrap",
            "IonTrap": "IT-FT", "IT-FT": "IT-FT"}


class OnlineMirror:
    def __init__(self, checkpoint, device="cuda:0", cache_size=300_000):
        self.device = device; self.cache_size = cache_size; self.cache = OrderedDict()
        self.model = joint_model.JointModel.load_from_checkpoint(str(checkpoint), map_location="cpu")
        self.model.eval()
        self.model.freeze()
        self.model.to(device)
        self.proc = gd.TreeProcessor(pe_embed_k=self.model.pe_embed_k, root_encode="graphormer",
                                     embed_elem_group=self.model.embed_elem_group,
                                     multi_hop_max_dist=self.model.multi_hop_max_dist)
        self.valid_atoms = set(common.chem_utils.VALID_ATOM_NUM)
        self.supported = set(common.ion2onehot_pos)

    def canon(self, smi):
        try:
            m = Chem.MolFromSmiles(smi)
            if m is None or m.GetNumHeavyAtoms() > 100: return None
            if any(a.GetAtomicNum() not in self.valid_atoms for a in m.GetAtoms()): return None
            return Chem.MolToSmiles(Chem.RemoveHs(m))
        except Exception: return None

    @torch.inference_mode()
    def _predict_missing(self, requests):
        missing = [r for r in requests if r not in self.cache and r[1] is not None and r[2] in self.supported]
        for start in range(0, len(missing), 2048):
            chunk = missing[start:start + 2048]
            entries = [(smi, str(i), ce, adduct, instrument, key)
                       for i, (key, smi, adduct, instrument, ce) in enumerate(chunk)]
            data = GraphormerFeatDataset(entries, self.proc, sort_for_batching=True, feat_cache_size=2048)
            loader = DataLoader(data, batch_size=64, num_workers=0, collate_fn=collate_predict, shuffle=False)
            pred_by_i = {}
            for batch in loader:
                batch = _batch_to_device(batch, self.device)
                out = self.model.predict_inten_frag_batch_sparse(batch, sparse_k=200)
                for name, mz, inten, count in zip(batch["pred_names"], out["masses"], out["intens"], out["counts"]):
                    count = int(count); mz = np.asarray(mz[:count]); inten = np.asarray(inten[:count])
                    keep = inten > 0; order = np.argsort(mz[keep])
                    pred_by_i[int(name)] = prep(mz[keep][order], inten[keep][order])
            for i, request in enumerate(chunk):
                if i in pred_by_i: self.cache[request] = pred_by_i[i]
        while len(self.cache) > self.cache_size: self.cache.popitem(last=False)

    def score(self, q, keys, smiles):
        csmi = [self.canon(s) for s in smiles]
        requests = []
        for key, smi in zip(keys, csmi):
            for adduct, inst, ce in zip(q.adduct, q.instrument, q.ce_ev):
                requests.append((str(key), smi, str(adduct), INST_MAP.get(str(inst), "Unknown"),
                                 float(ce) if np.isfinite(ce) else 30.0))
        self._predict_missing(requests)
        out = np.full(len(keys), -1.0, dtype=np.float32)
        for i, (key, smi) in enumerate(zip(keys, csmi)):
            scores = []
            for mz, inten, adduct, inst, ce in zip(q.mz, q.inten, q.adduct, q.instrument, q.ce_ev):
                req = (str(key), smi, str(adduct), INST_MAP.get(str(inst), "Unknown"),
                       float(ce) if np.isfinite(ce) else 30.0)
                pred = self.cache.get(req)
                if pred is None: continue
                keep = np.asarray(inten) > 0; order = np.argsort(np.asarray(mz)[keep])
                scores.append(entropy_sim(pred, prep(np.asarray(mz)[keep][order], np.asarray(inten)[keep][order])))
            if scores: out[i] = float(np.mean(scores))
        return out


class MirrorRanker:
    name = "A_Mirror_glacier"
    def __init__(self, checkpoint, shortlist=100):
        self.checkpoint = checkpoint; self.shortlist = shortlist; self.scorer = None
    def fit(self, view):
        if view.regime != "C2" or view.fold != 0: raise ValueError("EXP016 Mirror is C2 fold 0 only")
        assert view.audit(); self.view = view
        if self.scorer is None: self.scorer = OnlineMirror(self.checkpoint)
    def component_scores(self, q, c, take):
        return self.scorer.score(q, c.keys[take], c.U.smiles_of(c.idx[take]))
    def rank(self, q, c):
        base = prior_score(c); order = np.argsort(-base, kind="stable")
        take = order[:min(self.shortlist, len(order))]
        score = self.component_scores(q, c, take)
        short = take[np.argsort(-score, kind="stable")]
        used = np.zeros(len(c), dtype=bool); used[take] = True
        return np.r_[short, order[~used[order]]]
