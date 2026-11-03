"""EXP028 B4: generate candidates for an evaluation set (FRIGID venv, one GPU; labels are read ONLY to set the oracle formula and nowhere else).

    evaluate.py --set g_abs --hyp stage --mist PATH --mist-kind ours|released --dlm PATH --token-model PATH --threshold 0.2 --out DIR [--shard I --nshards N]

Per molecule: positive MIST-ion spectra (<= 4, adduct priority then file order) x formula hypotheses (oracle: the truth formula; stage: the first two of
hyp/hyp_<set>.json) -> one released-style run each (n_required 10, max_attempts 100, batch 16, temp 1.0, randomness 10) -> pooled by official key, ranked by
frequency (DECISIONS 4). Output DIR/cands_<shard>.jsonl, one line per molecule, resumable; `score.py` reads it with the labels.

`--fusion pool` (default) is the run above. `--fusion mean` (DECISIONS 27d) averages, per molecule and per formula hypothesis, the per-spectrum fingerprint PROBABILITIES over the selected spectra
and decodes ONE run from the binarised mean (one run per hypothesis instead of one per spectrum x hypothesis; seed = that of the first selected spectrum, so a single spectrum reproduces `pool`),
pooled over hypotheses as before. `--encoder e1|e2|ee` (DECISIONS 31, default e1) chooses the fingerprint encoder: E2 = `--e2 best.pt` (formula-free), EE = the mean of E1 and E2 with the fall-back of fp_metrics.py; non-e1 records carry `"encoder"`, e1 records are unchanged, one encoder per output directory. `mean` records carry `"fusion": "mean"` (and `n_fused`, `spectra` in the run); `pool` records are unchanged and carry no fusion key. One mode per output directory.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(HERE))
import gen_lib as G  # noqa: E402
import subform as S  # noqa: E402
from casmi_harness import identity  # noqa: E402

D28 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_028")
_KEYS: dict = {}


def key_fn(smi: str):
    if smi not in _KEYS:
        _KEYS[smi] = identity.official_key(smi, timeout_s=20)
    return _KEYS[smi]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--set", required=True)
    ap.add_argument("--hyp", choices=["oracle", "stage"], required=True)
    ap.add_argument("--mist", default=None, help="E1 checkpoint (not read with --encoder e2)")
    ap.add_argument("--mist-kind", choices=["ours", "released"], default="ours")
    ap.add_argument("--encoder", choices=["e1", "e2", "ee"], default="e1", help="fingerprint encoder (DECISIONS 27b / 31): E1 = MIST, E2 = DreaMS-initialised, EE = mean with fall-back")
    ap.add_argument("--e2", default=None, help="E2 best.pt (needed for --encoder e2 / ee)")
    ap.add_argument("--dlm", required=True)
    ap.add_argument("--token-model", required=True)
    ap.add_argument("--threshold", type=float, required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--nshards", type=int, default=1)
    ap.add_argument("--max-molecules", type=int, default=0)
    ap.add_argument("--max-spectra", type=int, default=4)
    ap.add_argument("--max-hyps", type=int, default=2)
    ap.add_argument("--n-required", type=int, default=10)
    ap.add_argument("--max-attempts", type=int, default=100)
    ap.add_argument("--keep", type=int, default=100)
    ap.add_argument("--fusion", choices=["pool", "mean"], default="pool")
    ap.add_argument("--device", default="cuda")
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    te = pd.read_parquet(D28 / f"evalsets/{a.set}/test.parquet")
    lab = pd.read_parquet(D28 / f"evalsets/{a.set}/labels.parquet").set_index("molecule_id")
    hyps = json.loads((D28 / f"hyp/hyp_{a.set}.json").read_text()) if a.hyp == "stage" else None
    mids = list(dict.fromkeys(te.molecule_id))
    if a.max_molecules:
        mids = mids[:a.max_molecules]
    mids = [m for i, m in enumerate(mids) if i % a.nshards == a.shard]
    path = out / f"cands_{a.shard}.jsonl"
    done = set()
    if path.exists():
        old = [json.loads(l) for l in path.read_text().splitlines() if l.strip()]
        done = {r["mid"] for r in old}
        if any(r.get("fusion", "pool") != a.fusion for r in old):
            raise SystemExit(f"{path} holds records of another fusion mode than --fusion {a.fusion}: one mode per output directory")
        if any(r.get("encoder", "e1") != a.encoder for r in old):
            raise SystemExit(f"{path} holds records of another encoder than --encoder {a.encoder}: one encoder per output directory")
    if a.encoder != "e2" and not a.mist:
        raise SystemExit(f"--encoder {a.encoder} needs --mist")
    gen = G.Generator(a.mist, a.dlm, a.token_model, a.threshold, device=a.device, enc_kw=G.OURS_ENC_KW if a.mist_kind == "ours" else G.RELEASED_ENC_KW, encoder=a.encoder, e2_ckpt=a.e2)
    t0 = time.time()
    with open(path, "a") as f:
        for n, mid in enumerate(mids):
            if mid in done:
                continue
            ts = time.time()
            rows = te[te.molecule_id == mid]
            rows = rows[[S.ion_name(x) is not None for x in rows.adduct]].copy()
            rows["_pri"] = rows.adduct.map(G.ADDUCT_PRIORITY).fillna(9)
            rows["_ord"] = np.arange(len(rows))
            rows = rows.sort_values(["_pri", "_ord"], kind="mergesort").head(a.max_spectra)
            formulas = [lab.loc[mid, "formula"]] if a.hyp == "oracle" else [h["formula"] for h in (hyps.get(mid, {}).get("hyps") or [])[:a.max_hyps]]
            rec = {"mid": mid, "n_spectra_supported": int(len(rows)), "formulas": formulas, "runs": [], "cands": [], "status": "ok"}
            if a.fusion != "pool":
                rec["fusion"] = a.fusion
            if a.encoder != "e1":
                rec["encoder"] = a.encoder
            if not len(rows) or not formulas:
                rec["status"] = "unreached: " + ("no MIST-supported spectrum" if not len(rows) else "no formula hypothesis")
            else:
                try:
                    runs, meta = [], []
                    for hr, form in enumerate(formulas):
                        items, idx = [], []
                        for si, r in enumerate(rows.itertuples(index=False)):
                            it = gen.spectrum_item(form, np.asarray(r.ms2_mzs, float), np.asarray(r.ms2_normalized_intensities, float), r.precursor_mz, r.adduct, r.instrument_type)
                            if it is not None:
                                items.append(it)
                                idx.append((si, r.spectrum_id))
                        fps = gen.predict_fp(items)
                        if a.fusion == "mean" and len(fps):
                            seed = int(hashlib.sha256(f"{mid}:{idx[0][0]}:{hr}".encode()).hexdigest()[:8], 16)
                            smis, info = gen.run(fps.mean(axis=0), form, seed, n_required=a.n_required, max_attempts=a.max_attempts)
                            runs.append((hr, smis))
                            meta.append({"hyp": hr, "formula": form, "spectrum": "mean", "fusion": "mean", "n_fused": len(idx), "spectra": [str(sid) for _, sid in idx], **info})
                            continue
                        for (si, sid), fp in zip(idx, fps):
                            seed = int(hashlib.sha256(f"{mid}:{si}:{hr}".encode()).hexdigest()[:8], 16)
                            smis, info = gen.run(fp, form, seed, n_required=a.n_required, max_attempts=a.max_attempts)
                            runs.append((hr, smis))
                            meta.append({"hyp": hr, "formula": form, "spectrum": str(sid), **info})
                    rec["runs"] = meta
                    rank = G.pool_rank(runs, key_fn)
                    rec["cands"] = [list(x) for x in rank[:a.keep]]
                    if not runs:
                        rec["status"] = "unreached: no spectrum produced MIST peaks"
                except Exception as e:
                    rec["status"] = "error: " + repr(e)[:300]
            rec["secs"] = round(time.time() - ts, 2)
            f.write(json.dumps(rec) + "\n")
            f.flush()
            if (n + 1) % 10 == 0:
                print(f"[{a.set}/{a.hyp} shard {a.shard}] {n + 1}/{len(mids)} molecules, {time.time() - t0:.0f}s", flush=True)
    print("finished", a.set, a.hyp, a.shard, round(time.time() - t0), "s", flush=True)


if __name__ == "__main__":
    main()
