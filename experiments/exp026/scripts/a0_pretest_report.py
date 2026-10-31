"""EXP026 Part A0, phase 3 (CPU): the SHADOW pre-test report and rule A0.4.

Reads $D26/pretest/{sets.pkl, sids.json, mirror_scores.json}; writes manifests/pretest.json, reports/SHADOW_PRETEST.md and manifests/decision.json (the A0.4 branch). The rule is applied
mechanically as fixed in DECISIONS.md (2026-11-01, items 1 and 8): MRR@25 of the final MIR order over the molecules whose scored set has exactly 100 members; < .10 -> NC-RET demoted.

    python a0_pretest_report.py
"""
from __future__ import annotations

import json
import pickle
import time
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[3]
D26 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_026/pretest")
THRESH = 0.10
W_PRIOR = 0.5
COV_MIN = 0.95          # as noh_stage.combine: a half-scored molecule drops the forward evidence
rng = np.random.default_rng(26)


def z(x):
    x = np.where(np.isfinite(x), x, np.nan)
    if np.isnan(x).all():
        return np.zeros(len(x))
    return np.nan_to_num((x - np.nanmean(x)) / (np.nanstd(x) + 1e-9), nan=-10.0)


def rank_of(score, t):
    o = np.argsort(-score, kind="stable")
    return int(np.flatnonzero(o == t)[0]) + 1


def rr(rank, cap=25):
    return 1.0 / rank if rank <= cap else 0.0


def expected_random(n, cap=25):
    return sum(1.0 / r for r in range(1, min(cap, n) + 1)) / n


def metrics(ranks):
    r = np.asarray(ranks, float)
    if not len(r):
        return dict(n=0)
    return dict(n=int(len(r)), mrr25=float(np.mean([rr(x) for x in r])), mrr=float(np.mean(1.0 / r)), top1=float(np.mean(r <= 1)), top5=float(np.mean(r <= 5)), top25=float(np.mean(r <= 25)))


def boot(ranks, key="mrr25", n=1000):
    r = np.asarray(ranks, float)
    if not len(r):
        return [None, None]
    vals = []
    for _ in range(n):
        s = r[rng.integers(0, len(r), len(r))]
        vals.append(np.mean([rr(x) for x in s]) if key == "mrr25" else np.mean(1.0 / s))
    return [float(np.percentile(vals, 2.5)), float(np.percentile(vals, 97.5))]


def main():
    sets = pickle.load(open(D26 / "sets.pkl", "rb"))
    sids = json.loads((D26 / "sids.json").read_text())
    scores = json.loads((D26 / "mirror_scores.json").read_text())
    receipt = json.loads((D26 / "mirror_receipt.json").read_text())
    mol = json.loads((REPO / "experiments/exp026/manifests/pretest_molecules.json").read_text())
    n_sample = len(sets)
    status = {}
    for o in sets.values():
        status[o.get("status", "error")] = status.get(o.get("status", "error"), 0) + 1
    rows = []
    for mid, o in sorted(sets.items()):
        if o.get("status") != "ok":
            continue
        smiles = o["smiles"]
        n = len(smiles)
        S = np.full((n, len(sids.get(mid, []))), np.nan)
        for j, sid in enumerate(sids.get(mid, [])):
            row = scores.get(f"{mid}|{sid}") or {}
            S[:, j] = [np.nan if row.get(sm) is None else row[sm] for sm in smiles]
        with np.errstate(all="ignore"):
            fwd = np.nanmean(S, axis=1) if S.size else np.full(n, np.nan)
        cov = float(np.isfinite(fwd).mean()) if n else 0.0
        mirror_ok = cov >= COV_MIN
        prior = np.asarray(o["pop"], float) + 1.0 * np.asarray(o["cat"], float)
        t = o["truth_pos"]
        sub40 = np.asarray(o["sub40"], bool)
        rec = dict(mid=mid, n_set=n, n_full=o["n_full"], mirror_ok=mirror_ok, cov=round(cov, 3), n_spectra_scored=int((~np.isnan(S).all(axis=0)).sum()) if S.size else 0)
        for tag, mask in (("100", np.ones(n, bool)), ("40", sub40)):
            idx = np.flatnonzero(mask)
            tt = int(np.flatnonzero(idx == t)[0])
            f, p = fwd[idx], prior[idx]
            final = (z(f) if mirror_ok else np.zeros(len(idx))) + W_PRIOR * z(p)
            rec[f"rank_final_{tag}"] = rank_of(final, tt)
            rec[f"rank_prior_{tag}"] = rank_of(p, tt)
            rec[f"rank_mirror_{tag}"] = rank_of(z(f), tt) if mirror_ok else None
            rec[f"n_{tag}"] = int(len(idx))
        rows.append(rec)
    full100 = [r for r in rows if r["n_set"] == 100]
    small = [r for r in rows if r["n_set"] < 100]
    out = dict(generated_utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), seed=26, sample=n_sample, sample_manifest="manifests/pretest_molecules.json", status_counts=status,
               funnel=dict(sample=n_sample, truth_in_hypotheses=status.get("ok", 0) + status.get("truth not retrievable", 0), truth_in_scored_set=status.get("ok", 0),
                           formula_recall=round((status.get("ok", 0) + status.get("truth not retrievable", 0)) / n_sample, 4)),
               mirror=dict(items=receipt.get("items"), items_scored=receipt.get("items_scored"), total_s=receipt.get("total_s"), stopped_by_budget=receipt.get("stopped_by_budget", False),
                           fatal=receipt.get("fatal"), mirror_ok_molecules=int(sum(r["mirror_ok"] for r in rows)), in_set_molecules=len(rows)),
               groups={}, rule=dict(A0_4="MRR@25 of the final MIR order over molecules with a 100-member scored set; < .10 -> NC-RET demoted", threshold=THRESH))
    table = []

    def add(name, rs, size):
        for order in ("final", "mirror", "prior"):
            ranks = [r[f"rank_{order}_{size}"] for r in rs if r.get(f"rank_{order}_{size}") is not None]
            m = metrics(ranks)
            m.update(ci_mrr25=boot(ranks), ci_mrr=boot(ranks, "mrr"), order=order, group=name, size=size,
                     random_mrr25=float(np.mean([expected_random(r[f"n_{size}"]) for r in rs])) if rs else None)
            table.append(m)

    add("size-100 sets", full100, "100")
    add("size-100 sets, 40-subsample", full100, "40")
    add("all in-set (set size = min(100, same-formula set))", rows, "100")
    add("sets with ≤ 100 same-formula structures = the full set", small, "100")
    add("size-100 sets, Mirror-covered only", [r for r in full100 if r["mirror_ok"]], "100")
    out["table"] = table
    main_row = next(m for m in table if m["group"] == "size-100 sets" and m["order"] == "final")
    demoted = bool(main_row["mrr25"] < THRESH)
    out["a0_4"] = dict(mrr25_size100=main_row["mrr25"], ci=main_row["ci_mrr25"], n=main_row["n"], threshold=THRESH, demoted=demoted)
    (REPO / "experiments/exp026/manifests/pretest.json").write_text(json.dumps(out, indent=1))
    branch = ("NC-RET demoted: build Parts C and D first; S1 = P-NET-A0, P-COLL, P-NC-A0; the NC stage (Part A) only if >= 10 days remain before 2026-12-07" if demoted
              else "NC-RET proceeds as written: Part A, then S1 = P-NC-A0, P-NC-MIR, P-NC-FPM, P-COLL")
    (REPO / "experiments/exp026/manifests/decision.json").write_text(json.dumps(dict(A0_4=dict(reading="MRR@25, final MIR order, 100-member sets (DECISIONS.md items 1 and 8)", mrr25=main_row["mrr25"], ci95=main_row["ci_mrr25"],
                                                                                        n_molecules=main_row["n"], threshold=THRESH, demoted=demoted, branch=branch, decided_utc=out["generated_utc"])), indent=1))
    # report
    L = ["# SHADOW pre-test of the MIR scorer at catalogue set sizes (EXP026 Part A0)", ""]
    L += [f"**A0.4 reading: MIR MRR@25 at set size 100 = {main_row['mrr25']:.3f} (95% CI {main_row['ci_mrr25'][0]:.3f}–{main_row['ci_mrr25'][1]:.3f}, n = {main_row['n']} molecules); threshold {THRESH:.2f}; "
          f"{'DEMOTED' if demoted else 'NOT demoted'}.** Branch: {branch}.", ""]
    L += ["Random-order MRR@25 at set size 100 is .038 and at 40 is .095. SHADOW is drug-like Enamine chemistry whose truths are mostly outside the catalogue: this measures the ranker at catalogue set sizes, "
          "not catalogue coverage; it is a prior for the hidden probes, not a verdict, and nothing is tuned on it.", ""]
    f = out["funnel"]
    L += ["## Funnel (300 sampled water-loss-only molecules unseen by the Mirror)", "", "| Step | Molecules |", "|---|---:|",
          f"| sampled (seed 26) | {f['sample']} |", f"| truth formula inside the k ≤ 3 hypotheses (formula recall {f['formula_recall']:.3f}) | {f['truth_in_hypotheses']} |",
          f"| truth retrievable in the ±10 ppm eligible universe window (scored set) | {f['truth_in_scored_set']} |",
          f"| scored sets with 100 members | {len(full100)} |", f"| scored sets with fewer than 100 (whole same-formula set) | {len(small)} |",
          f"| Mirror-covered (≥ 95% of candidates scored) | {out['mirror']['mirror_ok_molecules']} |", ""]
    L += [f"Mirror job: {out['mirror']['items_scored']}/{out['mirror']['items']} runner items scored in {out['mirror']['total_s']} s; stopped by budget: {out['mirror']['stopped_by_budget']}; fatal: {out['mirror']['fatal']}.", ""]
    L += ["## Rank table (molecules whose truth is in the scored set; bootstrap 1,000 resamples over molecules)", "",
          "| Group | Order | n | MRR@25 (95% CI) | MRR (95% CI) | top-1 | top-5 | top-25 | random MRR@25 |", "|---|---|---:|---|---|---:|---:|---:|---:|"]
    for m in table:
        if not m["n"]:
            L.append(f"| {m['group']} | {m['order']} | 0 | | | | | | |")
            continue
        L.append(f"| {m['group']} | {m['order']} | {m['n']} | {m['mrr25']:.3f} ({m['ci_mrr25'][0]:.3f}–{m['ci_mrr25'][1]:.3f}) | {m['mrr']:.3f} ({m['ci_mrr'][0]:.3f}–{m['ci_mrr'][1]:.3f}) | "
                 f"{m['top1']:.3f} | {m['top5']:.3f} | {m['top25']:.3f} | {m['random_mrr25']:.3f} |")
    L += ["", "Final = z(Mirror) + 0.5·z(prior), prior = log1p(SID) + log1p(PMID) + 1.0 for COCONUT / LOTUS / NPAtlas membership; z-scores are recomputed inside each set. Mirror-only and prior-only orders are the other rows.",
          "The full same-formula set was scored only where it has ≤ 100 members (DECISIONS.md item 4).", "",
          "Receipts: `manifests/pretest.json`, `manifests/pretest_molecules.json`, `manifests/decision.json`; Mirror receipt `CASMI_Experiment_026/pretest/mirror_receipt.json`."]
    (REPO / "experiments/exp026/reports/SHADOW_PRETEST.md").write_text("\n".join(L) + "\n")
    print(json.dumps(out["a0_4"]), json.dumps(out["funnel"]))


if __name__ == "__main__":
    main()
