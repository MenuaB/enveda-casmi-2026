"""EXP028 B6 + B7: the decoder selection on G-HOLD and gate G1, from score files only (stdlib; the rule is code so that no judgement enters after a score is read).

    decide_g1.py --b4 CASMI_Experiment_028/b4 [--chosen gA|gB]    -> prints the selection and G1; writes manifests/decision.json["G1"], manifests/generator_eval.json
Selection (PLAN B6): the decoder with the higher G-HOLD top-25 identity count (G-HOLD: 2,000 identities, deployed settings, oracle formula); ties -> G-A.
G1 (PLAN B7), read at the deployed settings (DECISIONS 18) for the chosen decoder X: G-ABS identities with the truth in the top 25 >= 3 of 59 AND G-NPX >= 25 of 250 (stage hypotheses).
"""
import argparse, json
from pathlib import Path
ap = argparse.ArgumentParser()
ap.add_argument("--b4", required=True)
ap.add_argument("--chosen")
ap.add_argument("--manifests", default="/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp028/experiments/exp028/manifests")
a = ap.parse_args()
b4, man = Path(a.b4), Path(a.manifests)
def load(tag):
    p = b4 / tag / "score_main.json"
    return json.loads(p.read_text()) if p.exists() else None
hold = {t: load(f"{t}_hold") for t in ("gA", "gB")}
t25 = {t: (h["identities"]["top25"] if h else None) for t, h in hold.items()}
if a.chosen:
    chosen, why = a.chosen, "forced by argument"
elif hold["gB"] is None:
    chosen, why = "gA", "no G-B result (G-B not trained or not evaluated): G-A"
else:
    chosen = "gB" if t25["gB"] > t25["gA"] else "gA"
    why = f"G-HOLD top-25 identities: G-A {t25['gA']}, G-B {t25['gB']} of {hold['gA']['identities']['n']}"
reads = {k: load(f"{chosen}_{k}") for k in ("g_abs_stage_dep", "g_npx_stage_dep", "g_abs_oracle_dep", "g_npx_oracle_dep", "g_msg_oracle_dep", "g_abs_stage_full", "g_npx_stage_full", "g_msg_oracle_full")}
g1 = {"chosen_decoder": chosen, "selection": why, "hold_top25_identities": t25}
if reads["g_abs_stage_dep"] and reads["g_npx_stage_dep"]:
    abs_hit, abs_n = reads["g_abs_stage_dep"]["identities"]["top25"], reads["g_abs_stage_dep"]["identities"]["n"]
    npx_hit, npx_n = reads["g_npx_stage_dep"]["identities"]["top25"], reads["g_npx_stage_dep"]["identities"]["n"]
    g1.update(g_abs_top25_identities=abs_hit, g_abs_identities=abs_n, g_npx_top25=npx_hit, g_npx_n=npx_n, thresholds={"g_abs": 3, "g_npx": 25},
              passed=bool(abs_hit >= 3 and npx_hit >= 25), setting="deployed (max_attempts 50, 1 hypothesis, <= 2 spectra, stage hypotheses)")
else:
    g1.update(passed=None, note="decisive reads missing")
def brief(r):
    return None if r is None else {"molecules": r["molecules"], "identities": r["identities"], "by_group": r["by_group"]}
ev = {"selection": g1, "reads": {k: brief(v) for k, v in reads.items()}, "hold": {t: brief(h) for t, h in hold.items()}}
(man / "generator_eval.json").write_text(json.dumps(ev, indent=1))
dec = json.loads((man / "decision.json").read_text()) if (man / "decision.json").exists() else {}
dec["G1"] = g1
(man / "decision.json").write_text(json.dumps(dec, indent=1))
print(json.dumps(g1, indent=1))
