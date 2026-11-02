"""EXP027 Part M: spectrum-candidate cross-encoder (M-A: random init spectrum encoder; M-B swaps in the DreaMS SSL encoder through `SpecEncoder.external`).

  SpecEncoder  : per spectrum 1 meta token + up to 64 peak tokens (Fourier features of m/z and of the loss to the precursor, sqrt intensity), spectrum-index embedding, self-attention
                 layers over all tokens of the instance (<= 8 spectra x 65 = 520 tokens). Runs once per instance, not per pair.
  CandEncoder  : atom / bond embeddings -> 6 GINE layers over the candidate graph; extra tokens: graph (mean pool + Morgan-count projection), formula (element counts + mass), mass
                 consistency (asinh ppm error of the candidate's exact mass to the neutral mass implied by each spectrum's adduct).
  CrossScorer  : 4 blocks (candidate self-attention, cross-attention of all candidate tokens of an instance to its spectrum tokens, FFN); the graph token is read out to one score.
Per-pair parameters (candidate encoder + scorer) are kept <= 30 M; the spectrum encoder is amortised over the candidates.
"""
from __future__ import annotations

import math

import torch
import torch.nn.functional as F
from torch import nn
from torch.nn.attention import SDPBackend, sdpa_kernel

from features import FP_BITS, MAX_PEAKS, ELEMENTS


class Fourier(nn.Module):
    def __init__(self, n_freq=16, lo=0.01, hi=2.0):
        super().__init__()
        self.register_buffer("w", 2 * math.pi / torch.logspace(math.log10(lo), math.log10(hi), n_freq))

    def forward(self, x):  # x (...,) -> (..., 2 n_freq); inputs are m/z / 1000
        a = x.unsqueeze(-1) * self.w
        return torch.cat([a.sin(), a.cos()], -1)


class Block(nn.Module):
    """pre-LN transformer block; `cross` adds a cross-attention sub-layer."""
    def __init__(self, d, heads, cross=False, ff=4):
        super().__init__()
        self.h, self.d, self.cross = heads, d, cross
        self.ln1, self.qkv, self.o1 = nn.LayerNorm(d), nn.Linear(d, 3 * d), nn.Linear(d, d)
        if cross:
            self.ln2, self.q2, self.kv2, self.o2 = nn.LayerNorm(d), nn.Linear(d, d), nn.Linear(d, 2 * d), nn.Linear(d, d)
        self.ln3, self.ff = nn.LayerNorm(d), nn.Sequential(nn.Linear(d, ff * d), nn.GELU(), nn.Linear(ff * d, d))

    def _sdpa(self, q, k, v, mask):
        B, Lq, _ = q.shape
        q, k, v = (t.view(t.shape[0], t.shape[1], self.h, self.d // self.h).transpose(1, 2) for t in (q, k, v))
        if q.is_cuda:
            # DECISIONS 18: PyTorch's default CUDA choice here is the cuDNN attention kernel, whose bf16 backward returns NaN gradients on some masked batches (replayed from the dumped batches: 159 of
            # 159 parameters non-finite with the default and with CUDNN, 0 with EFFICIENT_ATTENTION or MATH). The memory-efficient kernel is pinned for every CUDA call, training and scoring alike.
            with sdpa_kernel(SDPBackend.EFFICIENT_ATTENTION):
                o = F.scaled_dot_product_attention(q, k, v, attn_mask=mask)
        else:
            o = F.scaled_dot_product_attention(q, k, v, attn_mask=mask)
        return o.transpose(1, 2).reshape(B, Lq, self.d)

    def forward(self, x, xmask, mem=None, mmask=None, group=1):
        """x (N, T, d) tokens, xmask (N, T) True = valid. For cross: mem (N // group, Lm, d), mmask (N // group, Lm); the `group` consecutive rows of x share one mem row."""
        q, k, v = self.qkv(self.ln1(x)).chunk(3, -1)
        am = xmask[:, None, None, :]
        x = x + self.o1(self._sdpa(q, k, v, am))
        if self.cross:
            N, T, d = x.shape
            B = N // group
            xq = self.q2(self.ln2(x)).reshape(B, group * T, d)
            k2, v2 = self.kv2(mem).chunk(2, -1)
            x = x + self.o2(self._sdpa(xq, k2, v2, mmask[:, None, None, :]).reshape(N, T, d))
        return x + self.ff(self.ln3(x))


class SpecEncoder(nn.Module):
    external = None  # M-B: a callable (peaks, meta, smask) -> (tokens, mask, d_ext) is set by the DreaMS wrapper

    def __init__(self, d=384, layers=4, heads=6, n_freq=16):
        super().__init__()
        self.d, self.fm = d, Fourier(n_freq)
        self.peak = nn.Linear(2 * 2 * n_freq + 2, d)
        self.adduct, self.inst = nn.Embedding(24, d), nn.Embedding(8, d)
        self.meta = nn.Linear(6, d)
        self.sidx = nn.Embedding(8, d)
        self.layers = nn.ModuleList(Block(d, heads) for _ in range(layers))
        self.ln = nn.LayerNorm(d)

    def forward(self, peaks, meta, smask, dspec=None):
        """peaks (B, S, P, 4), meta (B, S, 8), smask (B, S) -> tokens (B, S*(P+1), d), mask (B, S*(P+1)). dspec is only used by DreamsSpecEncoder."""
        B, S, P, _ = peaks.shape
        pt = self.peak(torch.cat([self.fm(peaks[..., 0]), self.fm(peaks[..., 1]), peaks[..., 2:3], peaks[..., 3:4]], -1))
        m = meta.clone()
        mt = (self.adduct(m[..., 0].long().clamp(0, 23)) + self.inst(m[..., 2].long().clamp(0, 7))
              + self.meta(torch.stack([m[..., 1], m[..., 3], m[..., 4], m[..., 5], m[..., 6], m[..., 7]], -1)))
        tok = torch.cat([mt.unsqueeze(2), pt], 2) + self.sidx(torch.arange(S, device=peaks.device)).view(1, S, 1, -1)
        valid = torch.cat([smask.unsqueeze(2), (peaks[..., 3] > 0) & smask.unsqueeze(2)], 2)
        tok, valid = tok.reshape(B, S * (P + 1), self.d), valid.reshape(B, S * (P + 1))
        for l in self.layers:
            tok = l(tok, valid)
        return self.ln(tok), valid


class DreamsSpecEncoder(nn.Module):
    """M-B: per spectrum the DreaMS SSL encoder (95.5 M parameters, EXP016 checkpoint, MIT code) gives 61 tokens of 1024 (precursor token first), projected to d; the same meta token as SpecEncoder
    is prepended, spectrum-index embedding added. No further self-attention layers: the cross-attention blocks read these tokens."""
    def __init__(self, backbone, d=384, n_freq=16):
        super().__init__()
        self.d, self.backbone = d, backbone
        self.proj, self.ln = nn.Linear(1024, d), nn.LayerNorm(d)
        self.adduct, self.inst, self.meta, self.sidx = nn.Embedding(24, d), nn.Embedding(8, d), nn.Linear(6, d), nn.Embedding(8, d)

    def forward(self, peaks, meta, smask, dspec):
        B, S, T, _ = dspec.shape
        flat = dspec.reshape(B * S, T, 2)
        valid_s = smask.reshape(-1)
        tok = torch.zeros(B * S, T, 1024, device=dspec.device, dtype=torch.float32)
        if valid_s.any():
            tok[valid_s] = self.backbone(flat[valid_s]).float()
        pt = self.proj(tok).reshape(B, S, T, self.d)
        m = meta
        mt = (self.adduct(m[..., 0].long().clamp(0, 23)) + self.inst(m[..., 2].long().clamp(0, 7))
              + self.meta(torch.stack([m[..., 1], m[..., 3], m[..., 4], m[..., 5], m[..., 6], m[..., 7]], -1)))
        x = torch.cat([mt.unsqueeze(2), pt], 2) + self.sidx(torch.arange(S, device=dspec.device)).view(1, S, 1, -1)
        peak_valid = torch.cat([torch.ones(B, S, 1, dtype=torch.bool, device=dspec.device), dspec[..., 1:, 1] > 0], 2)
        valid = torch.cat([smask.unsqueeze(2), peak_valid & smask.unsqueeze(2)], 2)
        return self.ln(x.reshape(B, S * (T + 1), self.d)), valid.reshape(B, S * (T + 1))


class CandEncoder(nn.Module):
    def __init__(self, d=384, dg=256, layers=6):
        super().__init__()
        self.z, self.deg, self.chg, self.nh, self.ring, self.hyb = (nn.Embedding(100, dg), nn.Embedding(7, dg), nn.Embedding(5, dg), nn.Embedding(5, dg),
                                                                     nn.Embedding(4, dg), nn.Embedding(4, dg))
        self.bt, self.bc, self.br = nn.Embedding(5, dg), nn.Embedding(2, dg), nn.Embedding(2, dg)
        self.msg = nn.ModuleList(nn.Sequential(nn.Linear(dg, dg), nn.GELU(), nn.Linear(dg, dg)) for _ in range(layers))
        self.ln = nn.ModuleList(nn.LayerNorm(dg) for _ in range(layers))
        self.eps = nn.Parameter(torch.zeros(layers))
        self.out = nn.Linear(dg, d)
        self.fp = nn.Linear(FP_BITS, d)
        self.form = nn.Linear(len(ELEMENTS) + 1 + 1, d)
        self.massf = nn.Sequential(nn.Linear(8 + 8 + 2, d), nn.GELU(), nn.Linear(d, d))
        self.gtok = nn.Linear(d, d)

    def forward(self, g, ppm_feats):
        """g: dict of tensors from features.collate_candidates (flattened over B*C); ppm_feats (N, 18). -> tokens (N, A+3, d), mask (N, A+3); token A = graph, A+1 formula, A+2 mass."""
        a = g["atom"].long()
        N, A, _ = a.shape
        h = (self.z(a[..., 0]) + self.deg(a[..., 1]) + self.chg(a[..., 2]) + self.nh(a[..., 3]) + self.ring(a[..., 4]) + self.hyb(a[..., 5])).reshape(N * A, -1)
        e = self.bt(g["bond"][:, 0]) + self.bc(g["bond"][:, 1]) + self.br(g["bond"][:, 2]) if len(g["src"]) else None
        for l, (m, ln) in enumerate(zip(self.msg, self.ln)):
            if e is not None:
                msg = F.relu(h[g["src"]] + e)
                agg = torch.zeros_like(h).index_add_(0, g["dst"], msg)
            else:
                agg = torch.zeros_like(h)
            h = ln(h + m((1 + self.eps[l]) * h + agg))
        at = self.out(h).reshape(N, A, -1)
        am = g["amask"]
        pooled = (at * am.unsqueeze(-1)).sum(1) / am.sum(1, keepdim=True).clamp(min=1)
        gt = self.gtok(pooled + self.fp(g["fp"]))
        ft = self.form(torch.cat([g["formula"], (g["mass"].float() / 1000.0).unsqueeze(-1)], -1))
        mt = self.massf(ppm_feats)
        tok = torch.cat([at, gt.unsqueeze(1), ft.unsqueeze(1), mt.unsqueeze(1)], 1)
        mask = torch.cat([am, torch.ones(N, 3, dtype=torch.bool, device=am.device)], 1)
        return tok, mask


def ppm_features(cand_mass, neutral, smask):
    """cand_mass (B, C), neutral (B, S) neutral masses implied by each spectrum (0 when unknown), smask (B, S) -> (B*C, 18): asinh(ppm/5) per spectrum slot, validity per slot, mean |ppm| / 10 and
    the share of valid spectra within 10 ppm."""
    B, C = cand_mass.shape
    S = neutral.shape[1]
    ok = (smask & (neutral > 0)).unsqueeze(1)                       # (B, 1, S)
    ppm = (cand_mass.unsqueeze(-1) - neutral.unsqueeze(1)) / neutral.unsqueeze(1).clamp(min=1.0) * 1e6
    ppm = torch.where(ok, ppm, torch.zeros_like(ppm))
    f = torch.zeros(B, C, 8, device=cand_mass.device)
    f[..., :S] = torch.asinh(ppm / 5.0)
    v = torch.zeros(B, C, 8, device=cand_mass.device)
    v[..., :S] = ok.expand(B, C, S).float()
    n = ok.float().sum(-1).clamp(min=1.0)
    mean_abs = (ppm.abs() * ok).sum(-1) / n
    within = ((ppm.abs() <= 10.0) & ok).float().sum(-1) / n
    return torch.cat([f.float(), v.float(), (mean_abs / 10.0).float().unsqueeze(-1), within.float().unsqueeze(-1)], -1).reshape(B * C, 18)


class Matcher(nn.Module):
    def __init__(self, d=384, heads=6, spec_layers=4, blocks=4, gnn_layers=6, backbone=None):
        super().__init__()
        self.spec = SpecEncoder(d, spec_layers, heads) if backbone is None else DreamsSpecEncoder(backbone, d)
        self.use_dspec = backbone is not None
        self.cand = CandEncoder(d, 256, gnn_layers)
        self.blocks = nn.ModuleList(Block(d, heads, cross=True) for _ in range(blocks))
        self.head = nn.Sequential(nn.LayerNorm(d), nn.Linear(d, d), nn.GELU(), nn.Linear(d, 1))
        self.d = d
        self.head_mode = "bf16"                                     # "bf16" | "fp32_last" | "fp32_all"; a plain attribute, never saved: training is unchanged

    def n_pair_params(self):
        return sum(p.numel() for m in (self.cand, self.blocks, self.head) for p in m.parameters())

    def encode_spec(self, batch):
        return self.spec(batch["peaks"], batch["meta"], batch["smask"], batch.get("dspec"))

    def score_with_mem(self, batch, mem, mmask):
        """batch: peaks/meta/smask (B,S,...) + cand dict (N=B*C) + valid (B,C); mem, mmask from encode_spec. -> scores (B, C), invalid = -inf."""
        B, C = batch["valid"].shape
        ppm = ppm_features(batch["cand"]["mass"].view(B, C), batch["meta"][..., 6] * 1000.0, batch["smask"])
        x, xmask = self.cand(batch["cand"], ppm)
        for blk in self.blocks:
            x = blk(x, xmask, mem, mmask, group=C)
        gi = batch["cand"]["amask"].shape[1]                        # graph token position = A
        h = x[:, gi]
        if self.head_mode == "bf16":                                # as trained (the output is rounded to bf16 under autocast; DECISIONS 30: it ties, the scores sit near -175 with a spread of 3-7)
            s = self.head(h)
        else:
            with torch.autocast(h.device.type, enabled=False):
                if self.head_mode == "fp32_all":
                    s = self.head(h.float())
                elif self.head_mode == "fp32_last":
                    with torch.autocast(h.device.type, enabled=h.is_cuda, dtype=torch.bfloat16):
                        h1 = self.head[:3](h)
                    s = self.head[3](h1.float())
                else:
                    raise ValueError(self.head_mode)
        return s.view(B, C).masked_fill(~batch["valid"], float("-inf"))

    def forward(self, batch):
        mem, mmask = self.encode_spec(batch)
        return self.score_with_mem(batch, mem, mmask)


def listwise_loss(scores, target=None):
    """Softmax cross-entropy with the truth at column 0 (all other columns negatives; -inf columns ignored). Returns loss, mrr, top1."""
    B = scores.shape[0]
    tgt = torch.zeros(B, dtype=torch.long, device=scores.device) if target is None else target
    s = scores.float()
    loss = F.cross_entropy(s, tgt)
    st = s.gather(1, tgt.unsqueeze(1))
    # fail closed: a NaN score (or a NaN truth score) never counts as a win; a NaN column outranks the truth
    rank = ((s > st) | torch.isnan(s)).sum(1) + 1
    rank = torch.where(torch.isfinite(st.squeeze(1)), rank, torch.full_like(rank, s.shape[1] + 1))
    return loss, (1.0 / rank.float()).mean(), (rank == 1).float().mean()
