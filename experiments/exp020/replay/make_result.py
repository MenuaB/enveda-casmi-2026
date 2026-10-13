"""EXP020: write manifests/result.json from the manifests (and the public scores when known).  python make_result.py [--public '{"57150200": .xxx, ...}'] [--times '{"57150200": "h", ...}']"""
import argparse, json, subprocess
from pathlib import Path
M = Path(__file__).resolve().parents[1] / "manifests"
ap = argparse.ArgumentParser(); ap.add_argument("--public", default="{}"); ap.add_argument("--times", default="{}"); ap.add_argument("--decision", default="pending"); a = ap.parse_args()
pub, times = json.loads(a.public), json.loads(a.times)
acc = {n: json.loads((M / f"accept_{n}.json").read_text()) for n in ("MF", "FP")}
subs = [json.loads(l) for l in Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_020/runs_submitted.jsonl").read_text().splitlines()]
def v(n): return acc[n]["verdict"]
out = {
    "experiment": "EXP020", "title": "Mirror-first retrieval over the whole same-formula candidate set", "branch": "exp/020-mirror-first-20261013", "base": "R (exp019-r v1, public .439)",
    "commit": subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True, cwd=M).stdout.strip(),
    "hidden_run_limit": "9 h GPU notebook (competition page, Code Requirements)",
    "part_A": {"formula_recall_cv_T": "manifests/formula_score_T.json (full_noR) and formula_k_T.json", "rule": "posterior >= .99, kmax 3", "recall": {"all": .982, "PUBCHEM": .980}, "k1_recall": .917, "leak_fixed": "manifests/leak_check_has_spectra.json"},
    "part_B": {"table": "manifests/part_b_T_N500_twostep.json", "pubchem_clean_T": {"n": 224, "mirror_first_mrr_nonpool": .336, "channel_mrr": .273, "diff": .063, "ci": [.034, .095], "recall25": [.442, .402]}},
    "part_C": {"grid": "manifests/c3_grid_T_N1000_ICE.csv", "chosen": "I3 (lib_max<.7) + I2 (w3 1.5, k 25)", "T_pubchem_gain": .0514, "ablation_no_forward": .0449},
    "acceptance_half_C": {n: {"numeric_rules_pass": v(n)["numeric_rules_pass"], "pubchem": v(n)["pubchem"], "lib_diff": v(n)["lib_diff"], "harm_strata": v(n)["harm_strata"]} for n in acc},
    "accepted": [n for n in acc if v(n)["numeric_rules_pass"]], "ledger": "manifests/c_ledger.jsonl",
    "runtime": {"t4_bench": "manifests/t4_bench.json", "t4_stage_test": "manifests/t4_stage_test.json", "model": "manifests/runtime_model_T4.json", "stage_budget_s": 9000},
    "submissions": subs, "public_scores": pub, "hidden_run_hours": times, "decision": a.decision,
    "resources": {"h100_hours_approx": 11, "max_gpus_at_once": 4, "disk_gb": 17, "kaggle_versions": ["exp020-t4-bench v1", "exp020-t4-stage-test v1", "exp020-manifest-check v1", "exp020-fp1 v1", "exp020-mf1 v1", "exp020-gf1 v1"], "submissions": 3},
}
(M / "result.json").write_text(json.dumps(out, indent=1, default=str) + "\n"); print("written", list(out))
