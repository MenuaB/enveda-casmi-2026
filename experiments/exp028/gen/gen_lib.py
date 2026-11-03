"""EXP028 generator library (FRIGID venv locally; the same file runs in the Kaggle stage under the vendored wheels).

G = MIST fingerprint encoder -> FRIGID masked-diffusion decoder under a formula -> pooled, frequency-ranked candidates (DECISIONS 4).

  Generator(mist_ckpt, dlm_ckpt, token_model, threshold, device, enc_kw, encoder='e1'|'e2'|'ee', e2_ckpt)   (encoder='e1' is the default and the only mode before DECISIONS 31)
      .spectrum_item(formula, mz, inten, precursor_mz, adduct, instrument)   -> MIST item or None (unsupported ion / no peak assigned)
      .predict_fp(items)                                                      -> probabilities [n, 4096]
      .run(fp_prob, formula, seed, n_required=10, max_attempts=100, batch_size=16) -> candidate SMILES of one (spectrum, formula) run, formula-matched only,
                                                                                    in the released order (Tanimoto to the predicted fingerprint, descending)
  pool_rank(runs)  -> [(smiles, official_key, frequency, hyp_rank, first_pos)] ranked by frequency desc, hypothesis rank, first position, SMILES
Labels are never an argument of anything here.
"""
from __future__ import annotations

import json
import random
import sys
import time
from pathlib import Path

import numpy as np
import torch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "prep"))
sys.path.insert(0, str(HERE))
import mist_data as MD  # noqa: E402
import subform as S  # noqa: E402
from mist import utils as mu  # noqa: E402
from mist.models import SpectraEncoderGrowing  # noqa: E402
from dlm.sampler import Sampler  # noqa: E402
from dlm.utils.benchmark_utils import generate_with_formula_filter, load_token_model, normalize_formula  # noqa: E402

# DLM.forward wraps its body in `torch.amp.autocast('cuda', dtype=torch.float32)` (released numerics), which silently overrides any outer autocast: the fp16 option works by
# turning that inner float32 autocast into float16 while `_FP16['on']` is set. Off by default; recorded in DECISIONS 18.
_FP16 = {"on": False}
_orig_autocast = torch.amp.autocast


class _AutocastOverride(_orig_autocast):
    def __init__(self, device_type, dtype=None, enabled=True, cache_enabled=None):
        if _FP16["on"] and device_type == "cuda" and dtype == torch.float32:
            dtype = torch.float16
        super().__init__(device_type, dtype=dtype, enabled=enabled, cache_enabled=cache_enabled)


torch.amp.autocast = _AutocastOverride


def enable_fp16(flag: bool):
    _FP16["on"] = bool(flag)


RELEASED_ENC_KW = dict(form_embedder="pos-cos", output_size=4096, hidden_size=640, spectra_dropout=0.1, peak_attn_layers=2, num_heads=8, set_pooling="cls", refine_layers=4,
                       pairwise_featurization=True, embed_instrument=False, inten_transform="float", magma_modulo=2048, inten_prob=0.1, remove_prob=0.5, cls_type="ms1",
                       spec_features="peakformula", mol_features="fingerprint", top_layers=1)
OURS_ENC_KW = dict(RELEASED_ENC_KW, embed_instrument=True)
ADDUCT_PRIORITY = {"[M+H]+": 0, "[M+NH4]+": 1, "[M+Na]+": 3, "[M-H2O+H]+": 4, "[M+K]+": 5, "[M]+": 7, "[M-2H2O+H]+": 8}   # mf_stage.ADDUCT_PRIORITY restricted to MIST's ions


def instrument_class(name: str) -> str:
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


def formula_of(smiles: str):
    from rdkit import Chem
    from rdkit.Chem import rdMolDescriptors
    m = Chem.MolFromSmiles(smiles)
    return normalize_formula(rdMolDescriptors.CalcMolFormula(m)) if m is not None else None


class Generator:
    encoder_mode = "e1"           # class default so that subclasses that bypass __init__ (fp_metrics._E1) keep the E1-only behaviour
    e2 = None

    def __init__(self, mist_ckpt, dlm_ckpt, token_model, threshold, device="cuda", enc_kw=None, sigma_lambda=3.0, precision="fp32", encoder="e1", e2_ckpt=None, e2_precision="bf16"):
        """encoder: 'e1' = MIST-ours / released MIST (`mist_ckpt`), 'e2' = the DreaMS-initialised encoder (`e2_ckpt`; `mist_ckpt` is not read), 'ee' = mean of both probability vectors with
        E2 alone where E1 cannot read a spectrum and E1 alone where E2 cannot (the rule of fp_metrics.py, DECISIONS 30)."""
        if encoder not in ("e1", "e2", "ee"):
            raise ValueError(f"encoder must be e1, e2 or ee, got {encoder!r}")
        if encoder != "e1" and not e2_ckpt:
            raise ValueError(f"encoder {encoder} needs e2_ckpt")
        self.encoder_mode = encoder
        self.device = torch.device(device)
        self.precision = precision          # 'fp16': decoder forward under torch.autocast(float16) (T4 has no usable bf16); encoder always fp32
        self.enc_kw = enc_kw or RELEASED_ENC_KW
        if encoder != "e2":
            enc = SpectraEncoderGrowing(**self.enc_kw)
            ck = torch.load(mist_ckpt, map_location="cpu", weights_only=False)
            sd = ck["state_dict"] if isinstance(ck, dict) and "state_dict" in ck else ck
            sd = {k.replace("encoder.", "", 1) if k.startswith("encoder.") else k: v for k, v in sd.items()}
            missing, unexpected = enc.load_state_dict(sd, strict=False)
            assert not [k for k in missing if "instrument_embedder" not in k], missing
            self.encoder = enc.to(self.device).eval()
        if encoder != "e1":
            from encoder_e2 import E2          # lazy: the default E1 path imports nothing new
            self.e2 = E2(e2_ckpt, device=device, precision=e2_precision)      # 'bf16' as trained (H100); the Kaggle T4 has no usable bf16: the stage passes 'fp32'
        self.sampler = Sampler(dlm_ckpt)
        self.token_model, self.token_features, self.is_ngboost = load_token_model(token_model)
        self.threshold = float(threshold)
        self.sigma_lambda = sigma_lambda
        self.embed_instrument = bool(self.enc_kw.get("embed_instrument"))

    # ------------------------------------------------------------------ spectra -> fingerprint
    def spectrum_item(self, formula, mz, inten, precursor_mz, adduct, instrument="unknown"):
        """e1: the MIST item; e2: the E2 item (`formula` ignored); ee: the pair (E1 item or None, E2 item or None), None when neither can read the spectrum."""
        if self.encoder_mode == "e1":
            return self._e1_item(formula, mz, inten, precursor_mz, adduct, instrument)
        i2 = self.e2.spectrum_item(formula, mz, inten, precursor_mz, adduct, instrument)
        if self.encoder_mode == "e2":
            return i2
        i1 = self._e1_item(formula, mz, inten, precursor_mz, adduct, instrument)
        return None if i1 is None and i2 is None else (i1, i2)

    def _e1_item(self, formula, mz, inten, precursor_mz, adduct, instrument="unknown"):
        o = S.assign(formula, mz, inten, float(precursor_mz), adduct)
        if o is None:
            return None
        inst = MD.instrument_idx(instrument_class(instrument)) if self.embed_instrument else MD.instrument_idx("unknown")
        return MD.peak_item(o["form_vec"], o["inten"], mu.formula_to_dense(formula).astype(np.float32), mu.ion_to_idx[o["ion"]], inst)

    def predict_fp(self, items, batch=64):
        if self.encoder_mode == "e1":
            return self._e1_predict(items, batch)
        if self.encoder_mode == "e2":
            return self.e2.predict_fp(items, batch)
        i1 = [i for i, (a, _) in enumerate(items) if a is not None]
        i2 = [i for i, (_, b) in enumerate(items) if b is not None]
        p1 = dict(zip(i1, self._e1_predict([items[i][0] for i in i1], batch)))
        p2 = dict(zip(i2, self.e2.predict_fp([items[i][1] for i in i2], batch)))
        out = [0.5 * (p1[i] + p2[i]) if i in p1 and i in p2 else (p2[i] if i in p2 else p1[i]) for i in range(len(items))]
        return np.stack(out).astype(np.float32) if out else np.zeros((0, 4096), np.float32)

    @torch.no_grad()
    def _e1_predict(self, items, batch=64):
        out = []
        for i in range(0, len(items), batch):
            b = MD.collate(items[i:i + batch])
            b = {k: v.to(self.device) for k, v in b.items() if k != "mols"}
            p, _ = self.encoder(b)
            out.append(p.float().cpu().numpy())
        return np.concatenate(out) if out else np.zeros((0, 4096), np.float32)

    # ------------------------------------------------------------------ decoder
    def run(self, fp_prob, formula, seed, n_required=10, max_attempts=100, batch_size=16, softmax_temp=1.0, randomness=10.0):
        random.seed(seed)
        np.random.seed(seed % 2**32)
        torch.manual_seed(seed)
        fp_bin = (np.asarray(fp_prob) >= self.threshold).astype(np.float32)
        target = normalize_formula(formula)
        enable_fp16(self.precision == "fp16" and self.device.type == "cuda")
        matched, sims, tot_gen, tot_valid, tot_match, _, last_valid, gen_time = generate_with_formula_filter(
            sampler=self.sampler, fingerprint_array=fp_bin, target_formula=target, target_smiles="", n_required=n_required, max_attempts=max_attempts,
            batch_size=batch_size, softmax_temp=softmax_temp, randomness=randomness, fp_bits=4096, fp_radius=2, token_model=self.token_model,
            token_features=self.token_features, is_ngboost=self.is_ngboost, sigma_lambda=self.sigma_lambda)
        enable_fp16(False)
        # the released function pads with formula-mismatched samples when fewer than n_required matches exist: keep matches only
        keep = [s for s in matched if formula_of(s) == target]
        return keep, {"generated": tot_gen, "valid": tot_valid, "formula_matched": tot_match, "n_kept": len(keep), "gen_time": gen_time, "on_bits": int(fp_bin.sum())}


def pool_rank(runs, key_fn):
    """runs = list of (hyp_rank, [smiles in released order]). Frequency = number of runs that produced the official key."""
    info: dict = {}
    for hyp_rank, smis in runs:
        seen = set()
        for pos, s in enumerate(smis):
            k = key_fn(s)
            if k is None or k in seen:
                continue
            seen.add(k)
            e = info.setdefault(k, {"smiles": s, "freq": 0, "hyp": hyp_rank, "pos": pos})
            e["freq"] += 1
            if (hyp_rank, pos) < (e["hyp"], e["pos"]):
                e["hyp"], e["pos"], e["smiles"] = hyp_rank, pos, s
    rows = [(e["smiles"], k, e["freq"], e["hyp"], e["pos"]) for k, e in info.items()]
    rows.sort(key=lambda r: (-r[2], r[3], r[4], r[0]))
    return rows
