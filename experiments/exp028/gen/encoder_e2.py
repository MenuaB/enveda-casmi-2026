"""EXP028 E2: DreaMS-initialised fingerprint encoder. Model, featuriser and inference class (the training script imports everything from here).

    from encoder_e2 import E2
    enc = E2("CASMI_Experiment_028/e2/run1/best.pt", device="cuda")
    item = enc.spectrum_item(None, mz, inten, precursor_mz, adduct, instrument)   # same call shape as gen_lib.Generator.spectrum_item (the formula is NOT used)
    probs = enc.predict_fp([item, ...])                                           # float32 [n, 4096] probabilities, Morgan radius 2, 4096 bits

Inputs per spectrum: the peak list (m/z, intensity), the precursor m/z, the adduct string and the instrument string. Nothing else: no formula, no label.
Peaks are cleaned exactly as `casmi_harness.packed._clean` (>= 0.5 % of the base peak, <= 128 strongest, i.e. the training store) and then reduced to the 60 most
intense, sorted by m/z, intensity / max, precursor token (m/z, 1.1) first: DreaMS's input format, 61 tokens. Raw competition-format spectra and the packed training spectra
therefore give the same tensor.

The backbone is a standalone copy of the DreaMS SSL encoder (github.com/pluskal-lab/DreaMS, MIT licence, Copyright (c) 2024 Roman Bushuiev; `dreams/models/dreams/dreams.py`, `layers.py`,
`layers/feed_forward.py`, `layers/fourier_features.py`), reduced to the configuration of the EXP016 SSL checkpoint (95.5 M parameters). It does not import `dreams`, `msml` or plotly.
Numerics (the lessons of EXP027 Part M):
  * the Fourier phase 2*pi*mz*b reaches 3e7 rad; it is computed in fp32 element-wise with autocast off (a bf16 / TF32 matmul would turn it into noise),
  * the graphormer attention bias (difference of the summed Fourier features) is kept in fp32, the softmax runs in fp32,
  * the output layer (2048 -> 4096) runs in fp32 with autocast off; predictions are returned as fp32 probabilities and checked finite,
  * attention is DreaMS's explicit softmax(QK^T) (no torch SDPA is called); every CUDA forward is nevertheless wrapped in `sdpa_kernel(EFFICIENT_ATTENTION)` so that no cuDNN SDPA kernel
    can ever be selected by a layer added later (cuDNN SDPA backward gave NaN gradients in bf16 on masked batches).
Faithfulness note: in the original, the padding mask is applied to the query rows of the attention matrix (`masked_fill_(mask[:, None, :, None])`), so padded KEY tokens stay visible.
The checkpoint was trained that way and every spectrum here has a fixed length of 61 tokens, so the copy keeps this behaviour unchanged.
"""
from __future__ import annotations

import contextlib
import math
import sys
import types
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F

DREAMS_CKPT = "/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_016/models/dreams/ssl_model.ckpt"
N_PEAKS, N_TOK, N_BITS, MAX_MZ = 60, 61, 4096, 1000.0
# the binarisation grid of gen/train_mist.py (fp_metrics.py asserts it still equals train_mist.THRESH)
THRESH_GRID = [0.1, 0.15, 0.187, 0.2, 0.25, 0.3, 0.4]

ADDUCTS = ["[M+H]+", "[M+Na]+", "[M+NH4]+", "[M+K]+", "[M-H2O+H]+", "[M]+", "[M-2H2O+H]+"]      # the positive MIST ions present in the training index; id 0 = other / unknown
ADDUCT_ID = {a: i + 1 for i, a in enumerate(ADDUCTS)}
ADDUCT_ALIAS = {"[M+H3N+H]+": "[M+NH4]+", "[M+H-H2O]+": "[M-H2O+H]+", "[M-H4O2+H]+": "[M-2H2O+H]+", "[M+H-2H2O]+": "[M-2H2O+H]+", "[M+Na]": "[M+Na]+"}
INSTR_IDX = {"IonTrap": 1, "Orbitrap": 2, "QTOF": 3, "QqQ": 4, "other": 4, "timsTOF": 5, "unknown": 4}   # mist_data.INSTR_IDX (E1's slots); 4 doubles as "unknown"
N_ADDUCT, N_INSTR = len(ADDUCTS) + 1, 6


def adduct_id(adduct) -> int:
    a = ADDUCT_ALIAS.get(str(adduct).strip(), str(adduct).strip())
    return ADDUCT_ID.get(a, 0)


def instrument_class(name) -> str:
    """Identical to gen_lib.instrument_class (copied so that this file stands alone; fp_metrics.py checks the two agree on every G-HOLD instrument string)."""
    n = str(name).lower()
    if "tims" in n:
        return "timsTOF"
    if "orbitrap" in n or "ft" in n:
        return "Orbitrap"
    if "tof" in n:
        return "QTOF"
    if "trap" in n:
        return "IonTrap"
    return "other"


def instrument_idx(name) -> int:
    return INSTR_IDX.get(str(name), 4)


# ------------------------------------------------------------------------------------------------------------------------------------------- featuriser
def clean_peaks(mz, inten, min_rel=0.005, max_peaks=128):
    """casmi_harness.packed._clean: keep peaks >= min_rel x base peak, at most max_peaks strongest, sorted by m/z. Idempotent."""
    mz = np.asarray(mz, dtype=np.float64)
    it = np.asarray(inten, dtype=np.float32)
    if len(it) == 0:
        return mz, it
    m = it >= min_rel * it.max()
    mz, it = mz[m], it[m]
    if len(it) > max_peaks:
        top = np.argsort(-it)[:max_peaks]
        top.sort()
        mz, it = mz[top], it[top]
    return mz, it


def spectrum_tensor(mz, inten, precursor_mz, n_peaks=N_PEAKS) -> np.ndarray:
    """(n_peaks + 1, 2) float32: row 0 = (precursor m/z, 1.1); then the n_peaks most intense peaks (m/z <= 1000) sorted by m/z, intensity / max; zero rows are padding."""
    mz = np.asarray(mz, dtype=np.float64)
    inten = np.asarray(inten, dtype=np.float64)
    keep = np.isfinite(mz) & np.isfinite(inten) & (mz > 0) & (inten > 0)
    mz, inten = clean_peaks(mz[keep], inten[keep])
    mz, inten = mz.astype(np.float32), inten.astype(np.float32)
    keep = (mz <= MAX_MZ)
    mz, inten = mz[keep], inten[keep]
    order = np.argsort(mz, kind="stable")                      # canonical order first, so that ties at the 60-peak cut resolve to the lower m/z whatever the input order was
    mz, inten = mz[order], inten[order]
    if len(mz) > n_peaks:
        take = np.sort(np.argsort(-inten, kind="stable")[:n_peaks])
        mz, inten = mz[take], inten[take]
    if len(inten):
        inten = inten / max(float(inten.max()), 1e-12)
    prec = float(precursor_mz) if precursor_mz is not None else float("nan")
    if not np.isfinite(prec) or prec <= 0:
        prec = float(mz.max()) if len(mz) else 1.0           # a deterministic finite proxy (as exp016 / exp027)
    out = np.zeros((n_peaks + 1, 2), dtype=np.float32)
    out[0] = (min(prec, MAX_MZ), 1.1)
    out[1:1 + len(mz), 0] = mz
    out[1:1 + len(mz), 1] = inten
    return out


def collate_items(items: list[dict]) -> dict:
    return {"spec": torch.from_numpy(np.stack([it["spec"] for it in items])), "adduct": torch.tensor([it["adduct"] for it in items], dtype=torch.long),
            "instr": torch.tensor([it["instr"] for it in items], dtype=torch.long)}


# ------------------------------------------------------------------------------------------------------------------------------------------- DreaMS backbone
class _FeedForward(nn.Module):
    """dreams.models.layers.feed_forward.FeedForward (Linear, Dropout, ReLU stack; act_last True)."""
    def __init__(self, in_dim, out_dim, hidden_dim, depth, dropout=0.0, bias=True):
        super().__init__()
        hid = [hidden_dim] * depth
        layers = []
        for l in range(depth):
            d1 = hid[l - 1] if l != 0 else in_dim
            d2 = hid[l] if l != depth - 1 else out_dim
            layers.append(nn.Linear(d1, d2, bias=bias))
            if l != depth - 1:
                layers.append(nn.Dropout(p=dropout))
            layers.append(nn.ReLU())
        self.ff = nn.Sequential(*layers)

    def forward(self, x):
        return self.ff(x)


class _FourierFeatures(nn.Module):
    """strategy 'lin_float_int', x_min = 1e-4, x_max = 1000, not trainable (5,997 frequencies); the phase is computed in fp32 with autocast off."""
    def __init__(self, x_min=1e-4, x_max=MAX_MZ):
        super().__init__()
        b = [1 / (x_min * i) for i in range(2, math.ceil(1 / x_min), 2)] + [1 / (1 * i) for i in range(2, math.ceil(x_max), 1)]
        self.register_buffer("b", torch.tensor(b).unsqueeze(0))

    def forward(self, x):                                      # x (B, T, 1) raw m/z
        with torch.autocast(x.device.type, enabled=False):
            ph = (2 * torch.pi * x.float()) * self.b           # element-wise == the original's (K = 1) matmul in fp32, immune to TF32 / bf16
            return torch.cat((torch.cos(ph), torch.sin(ph)), dim=-1)


class _MHA(nn.Module):
    def __init__(self, d, heads, att_dropout):
        super().__init__()
        self.d, self.h, self.p = d, heads, att_dropout
        self.hd = d // heads
        self.scale = self.hd ** -0.5
        self.weights = nn.Parameter(torch.empty(4 * d, d))      # q, k, v, o projections, no biases (no_transformer_bias)
        nn.init.normal_(self.weights, mean=0.0, std=(2 / (5 * d)) ** 0.5)

    def forward(self, x, mask, bias):
        B, n, d = x.shape
        q, k, v = F.linear(x, self.weights[:3 * d]).chunk(3, dim=-1)
        q, k, v = (t.reshape(B, n, self.h, self.hd).transpose(1, 2) for t in (q, k, v))
        w = torch.einsum("bhnd,bhdm->bhnm", q, k.transpose(-2, -1)) * self.scale
        w = w + bias                                           # fp32 graphormer bias (B, 1, n, n)
        w = w.masked_fill(mask.unsqueeze(1).unsqueeze(-1), -1e9)   # as in DreaMS: query rows (see the module docstring)
        w = F.dropout(F.softmax(w, dim=-1), p=self.p, training=self.training)
        o = torch.bmm(w.reshape(-1, n, n), v.reshape(B * self.h, n, self.hd))
        o = o.reshape(B, self.h, n, self.hd).transpose(1, 2).reshape(B, n, d)
        return F.linear(o, self.weights[3 * d:])


class _FF(nn.Module):
    def __init__(self, d, dropout):
        super().__init__()
        self.dropout = dropout
        self.in_proj, self.out_proj = nn.Linear(d, 4 * d, bias=False), nn.Linear(4 * d, d, bias=False)

    def forward(self, x):
        return self.out_proj(F.dropout(F.relu(self.in_proj(x)), p=self.dropout, training=self.training))


class _Encoder(nn.Module):
    def __init__(self, d, layers, heads, att_dropout, ff_dropout, residual_dropout):
        super().__init__()
        self.rd, self.n_layers = residual_dropout, layers
        self.atts = nn.ModuleList(_MHA(d, heads, att_dropout) for _ in range(layers))
        self.ffs = nn.ModuleList(_FF(d, ff_dropout) for _ in range(layers))
        self.scales = nn.ModuleList(nn.LayerNorm(d) for _ in range(2 * layers + 1))   # pre-norm

    def forward(self, x, mask, bias):
        x = F.dropout(x, p=self.rd, training=self.training)
        for i in range(self.n_layers):
            r = x
            x = self.atts[i](self.scales[2 * i](x), mask, bias)
            x = r + F.dropout(x, p=self.rd, training=self.training)
            r = x
            x = self.ffs[i](self.scales[2 * i + 1](x))
            x = r + F.dropout(x, p=self.rd, training=self.training)
        return self.scales[-1](x)


# hyper-parameters of the EXP016 SSL checkpoint that the copy hard-codes (asserted against the checkpoint's own args when it is loaded)
SSL_CFG = dict(d_fourier=980, d_peak=44, ff_peak_depth=1, ff_fourier_depth=5, ff_fourier_d=512, fourier_strategy="lin_float_int", fourier_trainable=False, d_mz_token=0,
               charge_feature=False, graphormer_mz_diffs=True, graphormer_parametrized=False, vanilla_transformer=False, pre_norm=True, scnorm=False, attn_mech="dot-product",
               no_transformer_bias=True, no_ffs_bias=False, n_heads=8, n_layers=7, dropout=0.1, att_dropout=0.1, residual_dropout=0.1, ff_dropout=0.1, d_model=1024)


class DreamsBackbone(nn.Module):
    """spec (B, 61, 2) [m/z, intensity] (zero m/z = padding) -> tokens (B, 61, 1024); token 0 is the precursor."""
    def __init__(self):
        super().__init__()
        c = SSL_CFG
        self.fourier_enc = _FourierFeatures()
        self.ff_fourier = _FeedForward(2 * 5997, c["d_fourier"], c["ff_fourier_d"], c["ff_fourier_depth"], c["dropout"])
        self.ff_peak = _FeedForward(2, c["d_peak"], c["d_peak"], c["ff_peak_depth"], c["dropout"])
        self.transformer_encoder = _Encoder(c["d_model"], c["n_layers"], c["n_heads"], c["att_dropout"], c["ff_dropout"], c["residual_dropout"])

    def forward(self, spec):
        mask = spec[:, :, 0] == 0
        peak = self.ff_peak(spec / spec.new_tensor([MAX_MZ, 1.0]))
        four = self.ff_fourier(self.fourier_enc(spec[..., [0]]))
        s = four.float().sum(-1)                               # sum_d (f_i - f_j) = s_i - s_j: the graphormer m/z-difference bias without the (B, T, T, 980) tensor
        bias = (s.unsqueeze(2) - s.unsqueeze(1)).unsqueeze(1)
        return self.transformer_encoder(torch.cat([peak, four], dim=-1), mask, bias)


def _install_ssl_stubs():
    """The SSL checkpoint pickles its argparse namespace, which refers to classes of the authors' private `msml` package: empty stand-ins let torch.load unpickle it."""
    for pkg in ("msml", "msml.utils"):
        m = types.ModuleType(pkg)
        m.__path__ = []
        sys.modules.setdefault(pkg, m)
    for module, name in (("msml.utils.data", "SpectrumPreprocessor"), ("msml.utils.dformats", "DataFormatA")):
        if module not in sys.modules:
            m = types.ModuleType(module)
            cls = type(name, (), {})
            cls.__module__ = module
            setattr(m, name, cls)
            sys.modules[module] = m


def load_ssl_into(backbone: DreamsBackbone, path=DREAMS_CKPT) -> dict:
    """Load the DreaMS SSL weights (strict: every backbone tensor, nothing else but the pretraining heads). Returns a small provenance dict."""
    _install_ssl_stubs()
    ck = torch.load(path, map_location="cpu", weights_only=False)
    args = vars(ck["hyper_parameters"]["args"])
    bad = {k: (args.get(k), v) for k, v in SSL_CFG.items() if args.get(k) != v}
    if bad:
        raise RuntimeError(f"the SSL checkpoint does not match the hard-coded DreaMS configuration: {bad}")
    sd = {k: v for k, v in ck["state_dict"].items() if not k.startswith(("ff_out.", "ro_out.", "fourier_enc.Fourier frequencies"))}
    ref_b = backbone.fourier_enc.b.clone()
    backbone.load_state_dict(sd, strict=True)
    assert torch.equal(ref_b, backbone.fourier_enc.b), "Fourier frequencies of the checkpoint differ from the recomputed ones"
    return {"ssl_ckpt": str(path), "ssl_global_step": int(ck.get("global_step", -1)), "n_tensors": len(sd)}


# ------------------------------------------------------------------------------------------------------------------------------------------- the fingerprint model
class E2Net(nn.Module):
    """DreaMS backbone -> [precursor token ; mean of the peak tokens] -> LayerNorm -> Linear(2048, 1024) + GELU, + adduct and instrument embeddings -> LayerNorm -> Linear(1024, hid) + GELU
    -> dropout -> Linear(hid, 4096) in fp32 (logits). The embeddings are the only place where the adduct and the instrument enter."""
    def __init__(self, hid=2048, dropout=0.1, n_bits=N_BITS):
        super().__init__()
        d = SSL_CFG["d_model"]
        self.arch = {"hid": hid, "dropout": dropout, "n_bits": n_bits}
        self.backbone = DreamsBackbone()
        self.pool_ln, self.mix = nn.LayerNorm(2 * d), nn.Linear(2 * d, d)
        self.adduct, self.instr = nn.Embedding(N_ADDUCT, d), nn.Embedding(N_INSTR, d)
        nn.init.normal_(self.adduct.weight, std=0.02)
        nn.init.normal_(self.instr.weight, std=0.02)
        self.head_ln, self.fc1, self.drop = nn.LayerNorm(d), nn.Linear(d, hid), nn.Dropout(dropout)
        self.out = nn.Linear(hid, n_bits)

    def init_output_bias(self, bit_freq: np.ndarray):
        p = np.clip(np.asarray(bit_freq, dtype=np.float64), 1e-4, 1 - 1e-4)
        with torch.no_grad():
            self.out.bias.copy_(torch.from_numpy(np.log(p / (1 - p))).float())

    def forward(self, spec, adduct, instr):
        tok = self.backbone(spec)
        valid = (spec[:, 1:, 0] > 0).unsqueeze(-1).to(tok.dtype)
        peaks = (tok[:, 1:] * valid).sum(1) / valid.sum(1).clamp(min=1.0)
        h = F.gelu(self.mix(self.pool_ln(torch.cat([tok[:, 0], peaks], dim=-1))))
        h = h + self.adduct(adduct) + self.instr(instr)
        h = self.drop(F.gelu(self.fc1(self.head_ln(h))))
        with torch.autocast(h.device.type, enabled=False):
            return self.out(h.float())                         # fp32 logits


def sdpa_guard(device) -> contextlib.AbstractContextManager:
    """Pin torch SDPA to the memory-efficient kernel on CUDA (EXP027 lesson 1); a no-op elsewhere."""
    if torch.device(device).type == "cuda":
        from torch.nn.attention import SDPBackend, sdpa_kernel
        return sdpa_kernel(SDPBackend.EFFICIENT_ATTENTION)
    return contextlib.nullcontext()


def amp_context(device, precision: str):
    if torch.device(device).type == "cuda" and precision == "bf16":
        return torch.autocast("cuda", dtype=torch.bfloat16)
    return contextlib.nullcontext()


def forward_logits(net: E2Net, batch: dict, device, precision="bf16") -> torch.Tensor:
    """The one forward used by training, validation and inference. batch: spec / adduct / instr tensors (any device)."""
    b = {k: v.to(device, non_blocking=True) for k, v in batch.items() if k in ("spec", "adduct", "instr")}
    with sdpa_guard(device), amp_context(device, precision):
        return net(b["spec"], b["adduct"], b["instr"]).float()


# ------------------------------------------------------------------------------------------------------------------------------------------- inference class
class E2:
    def __init__(self, ckpt, device="cuda", precision="bf16"):
        """ckpt = best.pt of train_fp_dreams.py ({'state_dict', 'arch', ...}). precision 'bf16' (CUDA autocast, as trained) or 'fp32'; CPU always runs fp32."""
        self.device = torch.device(device)
        self.precision = precision if self.device.type == "cuda" else "fp32"
        ck = torch.load(ckpt, map_location="cpu", weights_only=False)
        sd = ck["state_dict"] if isinstance(ck, dict) and "state_dict" in ck else ck
        bad = [k for k, v in sd.items() if not bool(torch.isfinite(v.float()).all())]
        if bad:
            raise RuntimeError(f"non-finite weights in {ckpt}: {bad[:3]}")
        self.net = E2Net(**(ck.get("arch") or {}))
        self.net.load_state_dict(sd, strict=True)
        self.net = self.net.to(self.device).eval()
        self.ckpt, self.meta = str(ckpt), {k: ck[k] for k in ("step", "best_cos", "format") if isinstance(ck, dict) and k in ck}

    # same call shape as gen_lib.Generator.spectrum_item; `formula` is accepted so that one call site serves E1 and E2, and is ignored
    def spectrum_item(self, formula, mz, inten, precursor_mz, adduct, instrument="unknown"):
        spec = spectrum_tensor(mz, inten, precursor_mz)
        if not (spec[1:, 0] > 0).any():
            return None
        return {"spec": spec, "adduct": adduct_id(adduct), "instr": instrument_idx(instrument_class(instrument))}

    @torch.no_grad()
    def predict_fp(self, items, batch=64):
        out = []
        for i in range(0, len(items), batch):
            logits = forward_logits(self.net, collate_items(items[i:i + batch]), self.device, self.precision)
            p = torch.sigmoid(logits)
            if not bool(torch.isfinite(p).all()):
                raise RuntimeError("E2 produced non-finite probabilities; refusing to continue (fail closed)")
            out.append(p.cpu().numpy())
        return np.concatenate(out) if out else np.zeros((0, N_BITS), np.float32)
