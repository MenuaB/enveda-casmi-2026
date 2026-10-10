"""DreaMS-initialised spectrum-set / molecular-graph contrastive Judge."""
from __future__ import annotations

import sys
import types
from collections import OrderedDict
from pathlib import Path

import numpy as np
import torch
from torch import nn
import torch.nn.functional as F
from rdkit import Chem


def _install_dreams_stubs():
    """Avoid optional plotting/OpenMS imports; checkpoint only needs these class names."""
    draw = types.ModuleType("rdkit.Chem.Draw")
    draw.rdMolDraw2D = types.SimpleNamespace()
    sys.modules.setdefault("rdkit.Chem.Draw", draw)
    for module, name in (("dreams.utils.data", "SpectrumPreprocessor"),
                         ("msml.utils.data", "SpectrumPreprocessor"),
                         ("msml.utils.dformats", "DataFormatA")):
        if module not in sys.modules:
            m = types.ModuleType(module)
            cls = type(name, (), {})
            cls.__module__ = module
            setattr(m, name, cls)
            sys.modules[module] = m


def load_ssl_backbone(path: str | Path):
    _install_dreams_stubs()
    from dreams.models.dreams.dreams import DreaMS
    ckpt = torch.load(path, map_location="cpu", weights_only=False)
    args = ckpt["hyper_parameters"]["args"]
    args.dformat = types.SimpleNamespace(max_mz=1000.0, max_prec_mz=1000.0, max_tbxic_stdev=1e-4)
    spec_preproc = types.SimpleNamespace(n_highest_peaks=60)
    model = DreaMS(args, spec_preproc)
    model.load_state_dict(ckpt["state_dict"], strict=True)
    for attr in ("ff_out", "ff_out_intens", "mz_masking_loss", "ro_out"):
        if hasattr(model, attr):
            delattr(model, attr)
    # Upstream DreaMS relies on LightningModule.device/dtype inside a private
    # helper. When it is moved as a child of JudgeModel (rather than by a
    # Lightning Trainer), that bookkeeping can remain on CPU. The spectrum is
    # the authoritative placement and dtype in both DDP and inference.
    def normalize_spec(this, spec):
        return spec / spec.new_tensor([this.dformat.max_mz, 1.0])
    model._DreaMS__normalize_spec = types.MethodType(normalize_spec, model)
    return model


def spectrum_tensor(mz, inten, precursor_mz, n_peaks=60):
    mz = np.asarray(mz, dtype=np.float32)
    inten = np.asarray(inten, dtype=np.float32)
    keep = np.isfinite(mz) & np.isfinite(inten) & (mz > 0) & (mz <= 1000) & (inten > 0)
    mz, inten = mz[keep], inten[keep]
    if len(mz) > n_peaks:
        take = np.argpartition(inten, -n_peaks)[-n_peaks:]
        mz, inten = mz[take], inten[take]
    order = np.argsort(mz)
    mz, inten = mz[order], inten[order]
    if len(inten):
        inten = inten / max(float(inten.max()), 1e-12)
    precursor_mz = float(precursor_mz)
    if not np.isfinite(precursor_mz) or precursor_mz <= 0:
        # 1,683 allowed training spectra lack precursor_mz. Preserve them with
        # a deterministic finite proxy rather than poisoning the transformer.
        precursor_mz = float(mz.max()) if len(mz) else 1.0
    out = np.zeros((n_peaks + 1, 2), dtype=np.float32)
    out[0] = (min(precursor_mz, 1000.0), 1.1)
    out[1:1 + len(mz), 0] = mz
    out[1:1 + len(mz), 1] = inten
    return out


def graph_arrays(smiles: str, max_atoms=128):
    mol = Chem.MolFromSmiles(smiles)
    if mol is None:
        mol = Chem.MolFromSmiles("C")
    n = min(mol.GetNumAtoms(), max_atoms)
    z = np.zeros(max_atoms, dtype=np.int64)
    x = np.zeros((max_atoms, 5), dtype=np.float32)
    adj = np.zeros((max_atoms, max_atoms), dtype=np.float32)
    mask = np.zeros(max_atoms, dtype=bool)
    mask[:n] = True
    for i, atom in enumerate(list(mol.GetAtoms())[:n]):
        z[i] = min(atom.GetAtomicNum(), 118)
        x[i] = (atom.GetDegree() / 6.0, atom.GetFormalCharge() / 4.0,
                float(atom.GetIsAromatic()), atom.GetTotalNumHs() / 4.0,
                float(atom.IsInRing()))
        adj[i, i] = 1.0
    for bond in mol.GetBonds():
        i, j = bond.GetBeginAtomIdx(), bond.GetEndAtomIdx()
        if i < n and j < n:
            w = float(bond.GetBondTypeAsDouble())
            adj[i, j] = adj[j, i] = w
    denom = np.maximum(adj.sum(1, keepdims=True), 1.0)
    adj /= denom
    return z, x, adj, mask


def collate_graphs(smiles):
    parts = [graph_arrays(s) for s in smiles]
    return {"z": torch.from_numpy(np.stack([p[0] for p in parts])),
            "x": torch.from_numpy(np.stack([p[1] for p in parts])),
            "adj": torch.from_numpy(np.stack([p[2] for p in parts])),
            "mask": torch.from_numpy(np.stack([p[3] for p in parts]))}


class GraphEncoder(nn.Module):
    def __init__(self, dim=256, layers=4, out=256):
        super().__init__()
        self.atom = nn.Embedding(119, dim)
        self.inp = nn.Linear(dim + 5, dim)
        self.layers = nn.ModuleList([nn.Sequential(nn.Linear(2 * dim, 2 * dim), nn.GELU(),
                                                   nn.Linear(2 * dim, dim), nn.LayerNorm(dim)) for _ in range(layers)])
        self.pool = nn.Linear(dim, 1)
        self.out = nn.Sequential(nn.Linear(dim, out), nn.LayerNorm(out))

    def forward(self, g):
        h = self.inp(torch.cat([self.atom(g["z"]), g["x"]], -1))
        for layer in self.layers:
            msg = torch.bmm(g["adj"], h)
            h = h + layer(torch.cat([h, msg], -1))
        a = self.pool(h).squeeze(-1).masked_fill(~g["mask"], -1e4).softmax(-1)
        return F.normalize(self.out((h * a[..., None]).sum(1)), dim=-1)


class JudgeModel(nn.Module):
    def __init__(self, backbone, dim=256):
        super().__init__()
        self.backbone = backbone
        self.spec_proj = nn.Sequential(nn.Linear(1024, 512), nn.GELU(), nn.Linear(512, dim), nn.LayerNorm(dim))
        self.spec_attn = nn.Linear(dim, 1)
        self.mol = GraphEncoder(out=dim)
        self.log_temperature = nn.Parameter(torch.tensor(-2.3))

    def encode_spectra(self, spectra, set_mask):
        b, n, p, d = spectra.shape
        flat = spectra.reshape(b * n, p, d)
        valid = set_mask.reshape(-1)
        out = torch.zeros(b * n, 1024, device=spectra.device, dtype=spectra.dtype)
        if valid.any():
            tokens = self.backbone(flat[valid])
            out[valid] = tokens[:, 0]
        z = self.spec_proj(out.float()).reshape(b, n, -1)
        a = self.spec_attn(z).squeeze(-1).masked_fill(~set_mask, -1e4).softmax(-1)
        return F.normalize((z * a[..., None]).sum(1), dim=-1)

    def encode_molecules(self, graph):
        return self.mol(graph)

    def loss(self, spectra, set_mask, truth_graph, hard_graph):
        zs = self.encode_spectra(spectra, set_mask)
        zt = self.encode_molecules(truth_graph)
        zh = self.encode_molecules(hard_graph)
        temp = self.log_temperature.exp().clamp(0.02, 1.0)
        candidates = torch.cat([zt, zh], 0)
        labels = torch.arange(len(zs), device=zs.device)
        s2m = F.cross_entropy(zs @ candidates.T / temp, labels)
        m2s = F.cross_entropy(zt @ zs.T / temp, labels)
        return 0.5 * (s2m + m2s), {"s2m": s2m.detach(), "m2s": m2s.detach(),
                                  "acc": (torch.argmax(zs @ candidates.T, 1) == labels).float().mean().detach()}

    def forward(self, spectra, set_mask, truth_graph, hard_graph):
        return self.loss(spectra, set_mask, truth_graph, hard_graph)


def move_graph(g, device):
    return {k: v.to(device, non_blocking=True) for k, v in g.items()}


class JudgeRanker:
    name = "B_Judge_dreams"

    def __init__(self, checkpoint, ssl_checkpoint, device="cuda", shortlist=1000):
        self.checkpoint = str(checkpoint)
        self.ssl_checkpoint = str(ssl_checkpoint)
        self.device = device
        self.shortlist = shortlist
        self.model = None
        self.graph_cache = OrderedDict()

    def fit(self, view):
        if view.regime != "C2" or view.fold != 0:
            raise ValueError("EXP016 Judge is fitted only for C2 fold 0")
        assert view.audit()
        self.view = view
        if self.model is None:
            backbone = load_ssl_backbone(self.ssl_checkpoint)
            self.model = JudgeModel(backbone)
            state = torch.load(self.checkpoint, map_location="cpu", weights_only=True)
            self.model.load_state_dict(state["state"])
            self.model.to(self.device).eval()

    @torch.inference_mode()
    def _query(self, q):
        arr = [spectrum_tensor(m, i, p) for m, i, p in zip(q.mz, q.inten, q.precursor_mz)]
        x = torch.from_numpy(np.stack(arr))[None].to(self.device)
        mask = torch.ones(1, len(arr), dtype=torch.bool, device=self.device)
        with torch.autocast(device_type="cuda", dtype=torch.bfloat16):
            return self.model.encode_spectra(x, mask).float()[0]

    @torch.inference_mode()
    def _molecules(self, keys, smiles):
        missing = [i for i, k in enumerate(keys) if k not in self.graph_cache]
        for start in range(0, len(missing), 256):
            take = missing[start:start + 256]
            g = move_graph(collate_graphs([smiles[i] for i in take]), self.device)
            with torch.autocast(device_type="cuda", dtype=torch.bfloat16):
                z = self.model.encode_molecules(g).float().cpu().numpy().astype(np.float16)
            for i, v in zip(take, z):
                self.graph_cache[keys[i]] = v
        # Cap cached shortlists to about 1.5 GB.
        while len(self.graph_cache) > 1_000_000:
            self.graph_cache.popitem(last=False)
        return torch.from_numpy(np.stack([self.graph_cache[k] for k in keys]).astype(np.float32)).to(self.device)

    def scores(self, q, c):
        from casmi_harness.baselines import prior_score
        base = prior_score(c)
        order = np.argsort(-base, kind="stable")
        take = order[: min(self.shortlist, len(order))]
        keys = list(c.keys[take])
        smiles = list(c.U.smiles_of(c.idx[take]))
        zq = self._query(q)
        zm = self._molecules(keys, smiles)
        judge = (zm @ zq).float().cpu().numpy()
        return base, order, take, judge

    def rank(self, q, c):
        base, prior_order, take, judge = self.scores(q, c)
        short = take[np.argsort(-judge, kind="stable")]
        used = np.zeros(len(c), dtype=bool)
        used[take] = True
        return np.r_[short, prior_order[~used[prior_order]]]
