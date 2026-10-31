"""EXP026: derive stage/nc_stage.py from EXP025's stage/noh_stage.py by exact, asserted text replacements (the diff against the NOH stage is this file).

    python make_nc_stage.py
"""
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
src = (REPO / "experiments/exp025/stage/noh_stage.py").read_text()


def replace_once(t, old, new, what):
    assert t.count(old) == 1, (what, t.count(old))
    return t.replace(old, new)


i = src.index('"""')
j = src.index('"""', i + 3) + 3
header = '''"""EXP026 NC stage = the EXP025 NOH stage (EXP020 mf_stage) restricted to CATALOGUE candidates, for molecules WITH NO CORE ADDUCT (no [M+H]+ and no [M-H]- spectrum).

Per molecule (label-free): formula hypotheses (frozen EXP020 model; votes from A0's own engine lists) -> same-formula candidates of the universe view restricted to the tier CAT (pipeline pool | train library |
COCONUT | LOTUS / NPAtlas | ChEBI / LIPID MAPS) or CAT+ (+ PubChemLite) -> preselection to N_max (prior only for MIR; fingerprint + prior for FPM) -> per-spectrum Mirror scores on the native adducts ->
final = z(Mirror) + 0.5 z(prior) [+ 4 z(fingerprint) for FPM]; prior = log1p(SID) + log1p(PMID) + 1.0 for COCONUT / LOTUS / NPAtlas membership. Never PubChem-only structures.
Writes nc_lists.json (top 60 per molecule + counts) and nc_receipt.json. FAIL OPEN: a molecule that errors or is not reached before the budget has no entry (the caller keeps A0's row); the script never raises out
of main().

    python nc_stage.py CONFIG.json
CONFIG keys (absolute paths): mids, test, dump (pickle BASE / PC / ENG), universe, tier (tier.npy aligned to the universe rows), tier_mode ("CAT" | "CATPLUS"), scorer ("MIR" | "FPM"), fp_bits, v3code, v3models,
probe_core, runner_pkg, site, wheels, formula_model, out, budget_s, nmax, a0 (preselection prior weight), prior_w (0.5), cat_bonus (1.0), fp_w (4.0, FPM only), agg, workers, order, device, max_spectra, group.
Labels are never read.
"""'''
src = src[:i] + header + src[j:]
src = replace_once(src, 'print(f"[mf {time.time() - T0:7.1f}s]", *a, flush=True)', 'print(f"[nc {time.time() - T0:7.1f}s]", *a, flush=True)', "log")
src = replace_once(src, "FLAG_NEUTRAL, FLAG_COCONUT, FLAG_PUBCHEM, FLAG_NP, FLAG_POOL, FLAG_TRAIN, FLAG_ELIG = 1, 2, 4, 8, 16, 32, 64\n",
                   "FLAG_NEUTRAL, FLAG_COCONUT, FLAG_PUBCHEM, FLAG_NP, FLAG_POOL, FLAG_TRAIN, FLAG_ELIG = 1, 2, 4, 8, 16, 32, 64\n"
                   "FLAG_CATALOGUE = FLAG_COCONUT | FLAG_NP                      # COCONUT / LOTUS / NPAtlas membership (the prior bonus)\n"
                   "FLAG_CAT_VIEW = FLAG_COCONUT | FLAG_NP | FLAG_POOL | FLAG_TRAIN   # catalogue tier CAT, view part (ChEBI / LIPID MAPS = tier.npy bit 0; PubChemLite = bit 1 for CAT+)\n", "flags")
src = replace_once(src, '    _G.update(cfg=cfg, spectra=spectra, lists=lists, form_of=form_of, logits=logits, chem=chem, U=Universe(Path(cfg["universe"])))\n',
                   '    _G.update(cfg=cfg, spectra=spectra, lists=lists, form_of=form_of, logits=logits, chem=chem, U=Universe(Path(cfg["universe"])), tier=np.load(cfg["tier"], mmap_mode="r"))\n', "init_a")

a = src.index("def prepare(mid: str):")
b = src.index("# ------------------------------------------------------------------------------------------------------------- phase B (runner)")
PREPARE = '''def tier_masks(fl: np.ndarray, tr: np.ndarray):
    cat = ((fl & FLAG_CAT_VIEW) > 0) | ((tr & 1) > 0)
    return cat, cat | ((tr & 2) > 0)


def prepare(mid: str):
    """phase A for one molecule -> dict(mid, smiles (preselected, order), prior, ...) or dict(mid, error)."""
    t0 = time.time()
    try:
        cfg, U, chem = _G["cfg"], _G["U"], _G["chem"]
        r = formula_scores(mid)
        if r is None:
            return dict(mid=mid, error="no window / formulas")
        h, a, b, target = r
        s = h.fscore.to_numpy()
        order = np.argsort(-s, kind="stable")
        p = np.exp(s[order] - s[order].max()); p /= p.sum()
        k = int(min(3, np.searchsorted(np.cumsum(p), 0.99) + 1))
        sel = h.iloc[order[:k]]
        fid = np.asarray(U.fid[a:b]); fl = np.asarray(U.flags[a:b]); tr = np.asarray(_G["tier"][a:b])
        okm = ((fl & FLAG_ELIG) > 0) & np.isin(fid, sel.fid.values)
        cat, catp = tier_masks(fl, tr)
        n_all, n_cat, n_catp = int(okm.sum()), int((okm & cat).sum()), int((okm & catp).sum())
        use = okm & (catp if cfg["tier_mode"] == "CATPLUS" else cat)
        rows = a + np.flatnonzero(use)
        if not len(rows):
            return dict(mid=mid, error="no catalogue candidates", n_all=n_all, n_cat=n_cat, n_cat_plus=n_catp)
        smis = U.smiles(rows)
        flr = np.asarray(U.flags[rows])
        prior = np.asarray(U.pop[rows]).astype(float) + cfg["cat_bonus"] * ((flr & FLAG_CATALOGUE) > 0)
        fz = np.full(len(rows), -np.inf, np.float32)
        fpm = cfg["scorer"] == "FPM"
        if fpm:
            z_ = _G["logits"].get(mid)
            if z_ is None:
                return dict(mid=mid, error="no logits", n_all=n_all, n_cat=n_cat, n_cat_plus=n_catp)
            bits = _G["bits"]
            for i, sm in enumerate(smis):
                fp = chem.raw_fingerprint(sm)
                if fp is not None:
                    fz[i] = float((fp[bits].astype(np.float32) * z_).sum())
        if len(rows) > cfg["nmax"]:
            pre = (z(fz.astype(float)) if fpm else 0.0) + cfg["a0"] * z(prior)
            top = np.argsort(-pre, kind="stable")[: cfg["nmax"]]
        else:
            top = np.arange(len(rows))
        return dict(mid=mid, smiles=[smis[i] for i in top], fz=fz[top], prior=prior[top], n_formulas=int(k), n_all=n_all, n_cat=n_cat, n_cat_plus=n_catp, n_scored=int(len(top)),
                    formulas=sel.formula.tolist(), secs=round(time.time() - t0, 2))
    except Exception as e:
        return dict(mid=mid, error=repr(e)[:300], tb=traceback.format_exc()[-600:])


'''
src = src[:a] + PREPARE + src[b:]

a = src.index("def combine(prep: dict, scores: dict, sids: list, cfg: dict) -> dict:")
b = src.index("# ------------------------------------------------------------------------------------------------------------- main")
COMBINE = '''def combine(prep: dict, scores: dict, sids: list, cfg: dict) -> dict:
    smiles = prep["smiles"]
    S = np.full((len(smiles), len(sids)), np.nan)
    for j, sid in enumerate(sids):
        row = scores.get(f"{prep['mid']}|{sid}", {})
        S[:, j] = [np.nan if row.get(sm) is None else row[sm] for sm in smiles]
    covered = int((~np.isnan(S).all(axis=0)).sum())
    with np.errstate(all="ignore"):
        fwd = np.nanmean(S, axis=1) if cfg["agg"] == "mean" else np.nanmax(S, axis=1)
    cov = float(np.isfinite(fwd).mean()) if len(fwd) else 0.0
    forward_ok = cov >= 0.95                      # a budget stop can leave a molecule half scored; a molecule with no Mirror-scorable spectrum gets the prior order (PLAN A3)
    s = (z(fwd) if forward_ok else np.zeros(len(fwd))) + cfg["prior_w"] * z(prep["prior"].astype(float))
    if cfg["scorer"] == "FPM":
        s = s + cfg["fp_w"] * z(prep["fz"].astype(float))
    o = np.argsort(-s, kind="stable")[:60]
    return dict(smiles=[smiles[i] for i in o], score=[float(s[i]) for i in o], n_scored=int(len(smiles)), n_sp=int(len(sids)), n_sp_covered=covered, has_fwd=bool(forward_ok), fwd_coverage=round(cov, 4),
                formulas=prep["formulas"], n_all=prep["n_all"], n_cat=prep["n_cat"], n_cat_plus=prep["n_cat_plus"])


'''
src = src[:a] + COMBINE + src[b:]

src = replace_once(src, 'receipt = dict(stage="exp020-mf-stage", started_utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), budget_s=cfg["budget_s"], nmax=cfg["nmax"], a0=cfg["a0"], a=cfg["a"], b=cfg["b"], agg=cfg["agg"],\n                   molecules=0, prepared=0, scored=0, failed_open=0, not_reached=0, errors={}, phases={})',
                   'receipt = dict(stage="exp026-nc-stage", started_utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), budget_s=cfg["budget_s"], nmax=cfg["nmax"], scorer=cfg["scorer"], tier_mode=cfg["tier_mode"], agg=cfg["agg"],\n'
                   '                   prior_w=cfg["prior_w"], cat_bonus=cfg["cat_bonus"], fp_w=cfg.get("fp_w"), molecules=0, prepared=0, scored=0, failed_open=0, not_reached=0, errors={}, phases={}, per_molecule={})', "receipt")
src = replace_once(src, "        logits = logits_for(cfg, te, mids)\n", '        logits = logits_for(cfg, te, mids) if cfg["scorer"] == "FPM" else {}\n', "logits")
src = replace_once(src, '                    if "error" in p:\n                        receipt["errors"][p["mid"]] = p["error"]\n                        receipt["failed_open"] += 1\n',
                   '                    if "error" in p:\n                        receipt["errors"][p["mid"]] = p["error"]\n                        receipt["failed_open"] += 1\n'
                   '                        receipt["per_molecule"][p["mid"]] = {k_: p.get(k_) for k_ in ("error", "n_all", "n_cat", "n_cat_plus")}\n', "per-mol error")
src = replace_once(src, '                            results[mid] = combine(b_, scores, sids.get(mid, []), cfg)\n                            receipt["scored"] += 1\n',
                   '                            results[mid] = combine(b_, scores, sids.get(mid, []), cfg)\n                            receipt["scored"] += 1\n'
                   '                            receipt["per_molecule"][mid] = {k_: results[mid][k_] for k_ in ("n_all", "n_cat", "n_cat_plus", "n_scored", "n_sp", "n_sp_covered", "has_fwd", "fwd_coverage")}\n', "per-mol ok")
src = replace_once(src, '(out_dir / "mf_lists.json").write_text(json.dumps(results))', '(out_dir / "nc_lists.json").write_text(json.dumps(results))', "lists name")
src = replace_once(src, '(out_dir / "mf_receipt.json").write_text(json.dumps(receipt, indent=1, default=str))', '(out_dir / "nc_receipt.json").write_text(json.dumps(receipt, indent=1, default=str))', "receipt name")
src = replace_once(src, '                    if cfg.get("forward", True):\n', "                    if True:                                # the NC stage always runs the Mirror\n", "forward")
import ast  # noqa: E402

ast.parse(src)
(REPO / "experiments/exp026/stage/nc_stage.py").write_text(src)
print("nc_stage.py written", len(src.splitlines()), "lines")
