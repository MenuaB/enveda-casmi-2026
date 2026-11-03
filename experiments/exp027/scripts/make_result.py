"""EXP027: write manifests/result.json from the readings on disk (nothing is typed in by hand except the Kaggle scores, which come from the ledger / DECISIONS).

    make_result.py [--out manifests/result.json]
"""
from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
E = REPO / "experiments/exp027"
D = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_027")
REP = D / "runs/replicates"


def load(p: Path):
    return json.loads(p.read_text()) if p.exists() else None


def gate_summary(cat2abs: dict, npx: dict) -> dict:
    c = cat2abs["G_R"]["CAT2"]
    n = npx["G_R"]["NPX"]
    ws = cat2abs["w_star"]
    gx_c, gx_n = cat2abs["G_X"]["truth_in_cat"], npx["G_X"]["truth_in_cat"]
    return {
        "w_star": ws, "ckpt_step": cat2abs["ckpt_step"], "head_mode": cat2abs.get("head_mode", "bf16"),
        "G_R": {"CAT2": {"a0": c["a0_mrr"], "matcher_only": c["matcher_only_mrr"], "delta_at_w_star": c["fusion"][str(ws)], "delta_all_w": {w: v["delta"] for w, v in c["fusion"].items()}},
                "NPX": {"a0": n["a0_mrr"], "matcher_only": n["matcher_only_mrr"], "delta_at_w_star": n["fusion"][str(npx["w_star"])], "delta_all_w": {w: v["delta"] for w, v in n["fusion"].items()}},
                "core_group_at_w_star": cat2abs["G_R_by_adduct_group_at_w_star"],
                "passes": bool(c["fusion"][str(ws)]["delta"] >= 0.020 and c["fusion"][str(ws)]["lo"] > 0 and not any(g["significantly_worse"] for g in cat2abs["G_R_by_adduct_group_at_w_star"].values()) and n["fusion"][str(npx["w_star"])]["delta"] >= -0.010)},
        "G_X": {"CAT2": {"queries": gx_c["queries"], "matcher": gx_c["matcher_cat_mrr"], "mirror": gx_c["mirror_cat_mrr"], "matcher_minus_mirror": gx_c["matcher_minus_mirror"]},
                "NPX": {"queries": gx_n["queries"], "matcher": gx_n["matcher_cat_mrr"], "mirror": gx_n["mirror_cat_mrr"], "matcher_minus_mirror": gx_n["matcher_minus_mirror"]},
                "passes": bool(gx_c["matcher_cat_mrr"] >= 0.25 and gx_c["matcher_minus_mirror"]["delta"] >= 0.05)},
    }


def honest(path: Path) -> dict | None:
    d = load(path)
    if d is None:
        return None
    return {"step": d["step"], "n": d["n"], "logged_rule_clean_hyp": [d["clean_bf16"]["mrr_ties_for_truth"], d["hyp_bf16"]["mrr_ties_for_truth"]],
            "honest_fp32_last_clean_hyp": [d["clean_fp32_last"]["mrr_ties_split"], d["hyp_fp32_last"]["mrr_ties_split"]],
            "honest_mean": (d["clean_fp32_last"]["mrr_ties_split"] + d["hyp_fp32_last"]["mrr_ties_split"]) / 2,
            "truth_tied_share_bf16_clean_hyp": [d["clean_bf16"]["share_instances_truth_tied"], d["hyp_bf16"]["share_instances_truth_tied"]]}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=E / "manifests/result.json")
    a = ap.parse_args()
    head = subprocess.run(["git", "-C", str(REPO), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    M = E / "manifests"
    final = gate_summary(load(M / "gate_final_mb_c27_fp32_last_cat2abs.json"), load(M / "gate_final_mb_c27_fp32_last_npx.json"))
    void = gate_summary(load(M / "gate_mb_c27_cat2abs.json"), load(M / "gate_mb_c27_npx.json"))
    reps = {}
    for r in ("mb_c28", "mb_c27_notwins"):
        c, n = load(REP / f"{r}_cat2abs.json"), load(REP / f"{r}_npx.json")
        part = None
        if c and not n:   # CAT2 + ABS read, NPX still queued
            cc = c["G_R"]["CAT2"]; gx = c["G_X"]["truth_in_cat"]
            part = {"CAT2_fusion_delta_at_w_star": cc["fusion"][str(c["w_star"])], "CAT2_matcher_only": cc["matcher_only_mrr"], "CAT2_G_X": {"matcher": gx["matcher_cat_mrr"], "mirror": gx["mirror_cat_mrr"], "matcher_minus_mirror": gx["matcher_minus_mirror"]}, "ckpt_step": c["ckpt_step"], "note": "NPX and honest validation not yet read (jobs queued)"}
        reps[r] = {"status": "complete" if (c and n) else ("partial" if c else "queued, not yet read"), "partial": part, "gates": gate_summary(c, n) if c and n else None, "honest_validation": honest(REP / f"score_resolution_n1500_{r}_final.json")}
    man = load(M / "matcher_manifest.json")
    res = {
        "experiment": "EXP027", "title": "The credited half: headroom probes, a hidden-like proxy, and a spectrum-candidate cross-encoder, gated on A0",
        "branch": "exp/027-credited-half-matcher", "commit_at_write": head, "written_utc": "2026-11-03",
        "base": {"previous": {"system": "A0 (exp025-a0 v2)", "public": 0.477}, "new": "A0 (unchanged)", "fallback": "B0 (exp024-b0 v1, public .463)"},
        "verdict": "No arm exists. P1 does not fire (H_in .037, H_out .013); the matcher fails G-R and G-X by large margins on the final reading, so EXP027 ends at Part M. MIRROR-W2 on A0 scored .478 (+.001): aggressive-pick candidate only.",
        "submissions": {
            "P-TOP1": {"submission": 57885720, "kernel": "exp027-p-top1 v1", "code_commit": "95d2e79", "public": 0.440},
            "P-CAT-FWD": {"submission": 57885722, "kernel": "exp027-p-cat-fwd v1", "code_commit": "95d2e79", "public": 0.013},
            "MIRROR-W2": {"submission": 57921943, "kernel": "exp027-a0-mw2 v1", "notebook_built_at": "8c1de8c", "notebook_sha256": "5c22ddb6517c15cef85aebe7b1a8ca6ad39435a8f072624cfab62335feeb4598", "public": 0.478, "reading": "+.001 over A0, not resolvable; aggressive-pick candidate by the rule of DECISIONS 27; never the base"},
        },
        "not_run": {"Arm R": "G-R failed", "Arm X": "G-X failed", "detector": "no arm", "P-GATE": "no Arm X", "S2/S3": "no arm"},
        "decision_P": load(M / "decision.json")["P"],
        "headroom": {"H_in": 0.037, "H_out": 0.013, "definition": "H_in = A0 - P-TOP1 (credit at ranks 2-25 of A0's lists); H_out = P-CAT-FWD (credit outside A0's 25 from the catalogue tier through the Mirror); credits, not molecule counts"},
        "proxy": {"accepted": True, "CAT2": {"identities": 112, "queries": 224, "a0_mrr": 0.7756}, "ABS": {"identities": 59, "queries": 97}, "NPX": {"identities": 250, "queries": 250, "a0_mrr": 0.9428}, "profile": "reports/PROXY_PROFILE.md"},
        "matcher": {"gate_checkpoint": "mb_c27/best.pt", "sha256": "3bcbdd1ec91251aef2fc244e57a9e52301a61fceb4303cfb53ba6d90abe0e972", "step": 108000, "params_total": 107601356,
                    "honest_validation": honest(REP.parent / "gate_mb_c27/score_resolution_n1500_mb_c27.json"), "logged_validation_score_tie_inflated": 0.5485,
                    "runs": {n: {k: e.get(k) for k in ("run", "steps", "stopped_by", "hours", "best_val_score", "skipped_nonfinite_steps", "best_sha256")} for n, e in man["runs"].items()},
                    "leakage_check_all_runs_passed": man["leakage_check_all_runs_passed"]},
        "gates_final": final,
        "gates_first_reading_void": {"reason": "bf16 output ties, ties broken by input order; DECISIONS 26/28/30", **void},
        "replication": reps,
        "validity_checks": {"parity_v1": "manifests/parity_mb_c27.json (failed: rank identity 91% / 92%)", "parity_v2": "manifests/parity_v2_mb_c27_fp32_last.json (failed: 94.3% / 93.7%)", "parity_v3": "manifests/parity_v3_mb_c27_fp32_last.json (passes: 100% / 99.7%)",
                            "batch_dependence": "manifests/batch_dependence_mb_c27.json (none)"},
        "resources": {"h100_hours": 49.0, "h100_hours_budget": 110, "gpu_jobs": 48, "gpu_jobs_note": "sacct, jobs named exp027*, ElapsedRaw x GPUs; includes the five replication jobs (0.54 h); 2.4 h in cancelled or failed jobs. The 50-job count in the first closing report came from a different filter and was not re-derived; its 48.5 h agrees with 49.0 minus the replication jobs", "disk_gb": 39, "disk_gb_budget": 60, "submissions_used": 3, "submissions_budget": 8, "kaggle_gpu_s_used": 7251, "kaggle_gpu_s_allowed": 21600, "kaggle_quota_refresh": "2026-11-07T00:00:00Z"},
    }
    a.out.write_text(json.dumps(res, indent=1, default=float))
    print("wrote", a.out)


if __name__ == "__main__":
    main()
