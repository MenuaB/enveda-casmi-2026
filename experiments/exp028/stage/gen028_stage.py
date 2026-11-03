"""EXP028 Part C: the generation stage of P-GEN / Arm G (standalone; runs in the notebook as a subprocess under the vendored cp313 wheels, and locally on the proxy sets).

    python gen028_stage.py CONFIG.json

For every molecule, in order of A0's library similarity (lowest first = weakest A0 first): formula hypothesis (EXP020 Part A scorer, the first `hyps` of them) -> <= `max_spectra`
MIST-supported spectra -> MIST-ours fingerprint -> FRIGID decoder under the formula (released-style filter, `max_attempts`, `n_required`) -> pooled by official key, ranked by frequency
(DECISIONS 4) -> **novelty filter** (official key not in the universe index, not among A0's 25 rows, not among engine 1 / engine 2 / PubChem-channel rows) -> first 25.
Fail open per molecule: a molecule that errors or is not reached before the budget has no entry (the caller writes fillers; no A0 row is ever put back). Lists are written every
`flush` molecules and at the end (gen_lists.json), with progress breadcrumbs, and a receipt (gen_receipt.json) with counts, seconds per phase, settings and asset hashes. Labels are never read.

CONFIG keys (absolute paths): test, dump, a0_rows (json: molecule_id -> A0's 25 SMILES), universe, formula_model, v3code, keys_sorted, mist_ckpt, mist_kind, dlm_ckpt, token_model, threshold,
optional encoder 'e1' (default) | 'e2' | 'ee' with e2_ckpt and e2_precision ('fp32' on the Kaggle T4; DECISIONS 31) and fusion 'pool' (default) | 'mean' (as gen/evaluate.py: one run from the mean of the per-spectrum probabilities),
code_dirs (list of sys.path entries: vendored site, FRIGID src, exp028 prep / gen, repo), out, budget_s, settings {max_attempts, n_required, hyps, max_spectra, keep}, device, order, max_molecules, flush.
"""
from __future__ import annotations

import hashlib
import json
import os
import pickle
import sys
import time
import traceback
from pathlib import Path

T0 = time.time()


def log(*a):
    print(f"[gen028 {time.time() - T0:7.1f}s]", *a, flush=True)


def sha(path, block=1 << 22):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(block), b""):
            h.update(b)
    return h.hexdigest()


def main(cfg: dict) -> dict:
    out = Path(cfg["out"])
    out.mkdir(parents=True, exist_ok=True)
    st = cfg["settings"]
    receipt = dict(stage="exp028-gen-stage", started_utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), settings=st, budget_s=cfg["budget_s"], order=cfg.get("order"), molecules=0, reached=0,
                   no_hypothesis=0, no_spectrum=0, no_novel=0, failed_open=0, not_reached=0, errors={}, phases={}, runs=0, stopped_by_budget=False, candidates_before_novelty=0, candidates_after_novelty=0)
    results: dict = {}

    def flush():
        (out / "gen_lists.json").write_text(json.dumps(results))

    try:
        for d in cfg["code_dirs"]:
            if d not in sys.path:
                sys.path.insert(0, d)
        import numpy as np
        import pandas as pd
        import torch
        import gen_lib as G                      # noqa: E402
        import mf_stage as M                     # noqa: E402  (EXP020 Part A scorer; pure functions used: Universe, formula_scores)
        import genlib as GL                      # noqa: E402  (official_key, KeySet)
        import subform as S                      # noqa: E402
        sys.path.insert(0, cfg["v3code"])
        from casmi import chem
        deadline = T0 + cfg["budget_s"]
        t = time.time()
        te = pd.read_parquet(cfg["test"])
        te["nm"] = chem.neutral_mass(te.precursor_mz.values.astype(float), te.adduct.values)
        spectra = {}
        for r in te.itertuples(index=False):
            spectra.setdefault(str(r.molecule_id), []).append(dict(mz=np.asarray(r.ms2_mzs, float), it=np.asarray(r.ms2_normalized_intensities, float), prec=float(r.precursor_mz), adduct=r.adduct,
                                                                     positive=(r.ionization_mode == "positive"), nm=float(r.nm)))
        dump = pickle.load(open(cfg["dump"], "rb"))
        base, pcd, eng = dump["BASE"], dump["PC"], dump["ENG"]
        lists = {mid: {"PC": (pcd.get(mid) or {}).get("pc", []), "ENG": ((eng.get(mid) or {}).get("smiles") or [])[:40], "BASE": list((base.get(mid) or [[]])[0][:60])} for mid in spectra}
        a0_rows = json.loads(Path(cfg["a0_rows"]).read_text())
        mids = sorted(spectra)
        if cfg.get("order", "lib_max") == "lib_max":
            mids = sorted(mids, key=lambda m: ((base.get(m) or [None, None, 1.0])[2], m))
        if cfg.get("max_molecules"):
            mids = mids[: cfg["max_molecules"]]
        receipt["molecules"] = len(mids)
        M._G.update(cfg=dict(cfg), spectra=spectra, lists=lists, form_of=dump.get("FORM", {}), chem=chem, U=M.Universe(Path(cfg["universe"])), fm=json.loads(Path(cfg["formula_model"]).read_text()))
        chem._rdkit()
        universe_keys = GL.KeySet(np.load(cfg["keys_sorted"], mmap_mode="r"))
        gen = G.Generator(cfg.get("mist_ckpt"), cfg["dlm_ckpt"], cfg["token_model"], cfg["threshold"], device=cfg.get("device", "cuda"),
                          enc_kw=G.OURS_ENC_KW if cfg.get("mist_kind", "ours") == "ours" else G.RELEASED_ENC_KW,
                          encoder=cfg.get("encoder", "e1"), e2_ckpt=cfg.get("e2_ckpt"), e2_precision=cfg.get("e2_precision", "bf16"))
        fusion = cfg.get("fusion", "pool")
        if fusion not in ("pool", "mean"):
            raise ValueError(f"fusion must be pool or mean, got {fusion!r}")
        receipt["encoder"], receipt["fusion"] = cfg.get("encoder", "e1"), fusion
        receipt["phases"]["setup_s"] = round(time.time() - t, 1)
        log("setup done", receipt["phases"]["setup_s"], "s;", len(mids), "molecules")
        keycache: dict = {}

        def key(s):
            if s not in keycache:
                keycache[s] = GL.official_key(s, timeout_s=5)
            return keycache[s]

        t_hyp = t_gen = t_nov = 0.0
        for i, mid in enumerate(mids):
            if time.time() > deadline - 90:
                receipt["stopped_by_budget"] = True
                break
            try:
                t = time.time()
                h = M.formula_scores(mid)
                formulas = []
                if h is not None:
                    hh = h[0]
                    order = np.argsort(-hh.fscore.to_numpy(), kind="stable")
                    formulas = [hh.formula.iat[j] for j in order[: st["hyps"]]]
                t_hyp += time.time() - t
                if not formulas:
                    receipt["no_hypothesis"] += 1
                    continue
                rows = te[te.molecule_id.astype(str) == mid]
                rows = rows[[S.ion_name(x) is not None for x in rows.adduct]].copy()
                if not len(rows):
                    receipt["no_spectrum"] += 1
                    continue
                rows["_pri"] = rows.adduct.map(G.ADDUCT_PRIORITY).fillna(9)
                rows["_ord"] = np.arange(len(rows))
                rows = rows.sort_values(["_pri", "_ord"], kind="mergesort").head(st["max_spectra"])
                t = time.time()
                runs = []
                for hr, form in enumerate(formulas):
                    items, sids = [], []
                    for si, r in enumerate(rows.itertuples(index=False)):
                        it = gen.spectrum_item(form, np.asarray(r.ms2_mzs, float), np.asarray(r.ms2_normalized_intensities, float), r.precursor_mz, r.adduct, r.instrument_type)
                        if it is not None:
                            items.append(it)
                            sids.append(si)
                    fps = gen.predict_fp(items)
                    if fusion == "mean" and len(fps):
                        seed = int(hashlib.sha256(f"{mid}:{sids[0]}:{hr}".encode()).hexdigest()[:8], 16)      # the seed of the first selected spectrum, as gen/evaluate.py
                        smis, _info = gen.run(fps.mean(axis=0), form, seed, n_required=st["n_required"], max_attempts=st["max_attempts"])
                        runs.append((hr, smis))
                        receipt["runs"] += 1
                        continue
                    for si, fp in zip(sids, fps):
                        seed = int(hashlib.sha256(f"{mid}:{si}:{hr}".encode()).hexdigest()[:8], 16)
                        smis, _info = gen.run(fp, form, seed, n_required=st["n_required"], max_attempts=st["max_attempts"])
                        runs.append((hr, smis))
                        receipt["runs"] += 1
                t_gen += time.time() - t
                t = time.time()
                ranked = G.pool_rank(runs, key)
                blocked = {key(s) for s in a0_rows.get(mid, [])}
                for s in lists[mid]["BASE"]:
                    blocked.add(key(s.split("|")[0]))
                for s in lists[mid]["ENG"] + lists[mid]["PC"]:
                    blocked.add(key(s))
                blocked.discard(None)
                keys = [r[1] for r in ranked]
                in_u = universe_keys.contains([k or "" for k in keys]) if keys else []
                keep = [r for r, iu in zip(ranked, in_u) if not iu and r[1] not in blocked][: st["keep"]]
                receipt["candidates_before_novelty"] += len(ranked)
                receipt["candidates_after_novelty"] += len(keep)
                t_nov += time.time() - t
                if keep:
                    results[mid] = {"smiles": [r[0] for r in keep], "freq": [r[2] for r in keep], "formulas": formulas, "n_runs": len(runs)}
                    receipt["reached"] += 1
                else:
                    receipt["no_novel"] += 1
            except Exception as e:
                receipt["failed_open"] += 1
                receipt["errors"][mid] = repr(e)[:200]
            if (i + 1) % cfg.get("flush", 8) == 0:
                flush()
                log(f"{i + 1}/{len(mids)} molecules, reached {receipt['reached']}, runs {receipt['runs']}, hyp {t_hyp:.0f}s gen {t_gen:.0f}s novelty {t_nov:.0f}s")
        receipt["phases"].update(hypotheses_s=round(t_hyp, 1), generation_s=round(t_gen, 1), novelty_s=round(t_nov, 1))
        receipt["not_reached"] = len(mids) - receipt["reached"] - receipt["no_hypothesis"] - receipt["no_spectrum"] - receipt["no_novel"] - receipt["failed_open"]
        receipt["assets"] = {k: sha(cfg[k]) for k in ("mist_ckpt", "e2_ckpt", "dlm_ckpt", "token_model", "formula_model") if cfg.get(k) and Path(cfg[k]).is_file()}
        receipt["versions"] = dict(python=sys.version.split()[0], torch=torch.__version__, numpy=np.__version__, gpu=torch.cuda.get_device_name(0) if torch.cuda.is_available() else None)
    except BaseException as e:          # never raise out of the stage: the caller writes fillers for whatever has no entry
        receipt["fatal"] = repr(e)[:400]
        receipt["tb"] = traceback.format_exc()[-1500:]
        log("FATAL (fail open):", receipt["fatal"])
    try:
        flush()
    except Exception:
        pass
    receipt["total_s"] = round(time.time() - T0, 1)
    (out / "gen_receipt.json").write_text(json.dumps(receipt, indent=1, default=str))
    return receipt


if __name__ == "__main__":
    cfg_in = json.loads(Path(sys.argv[1]).read_text())
    r = main(cfg_in)
    log("done", {k: r.get(k) for k in ("molecules", "reached", "no_hypothesis", "no_novel", "failed_open", "not_reached", "runs", "total_s", "fatal")})
