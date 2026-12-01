"""EXP031: the EXP030 48-molecule CPU replay (experiments/exp030/scripts/replay_n1_post.py, logic unchanged) with one correction for notebooks that embed module
texts under a run-time hash check (the R1 stage): the replay's /kaggle path substitution must not touch the `_EXP030_R1_SRC = {...}` line. On Kaggle no substitution
happens, so the notebook itself is unaffected; without this the replay reads "module text differs: n1c_audited.py" (first seen 2026-11-17, jobs 391737 / 391739).

    replay_var.py --notebook NB --input-root CASMI_Experiment_030/inputs/n1b_mini --out CASMI_Experiment_031/runs/replay48_<name>
"""
import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "exp030/scripts"))
import replay_n1_post as RP  # noqa: E402

_orig = RP.build_script


def build_script(notebook: Path, input_root: Path, out: Path):
    script, used = _orig(notebook, input_root, out)
    nb = json.loads(Path(notebook).read_text())
    keep = [l for c in nb["cells"] if c["cell_type"] == "code" for l in RP.code(c).split("\n") if l.lstrip().startswith("_EXP030_R1_SRC = ")]
    for l in keep:
        sub = l.replace("/kaggle/input", str(Path(input_root).resolve())).replace("/kaggle/working", str(out))
        if sub != l:
            assert script.count(sub) == 1, "hash-checked line not found exactly once"
            script = script.replace(sub, l)
    # EXP031 N2V: the public tier cell starts one worker per CPU of the machine (`os.cpu_count()`), and a Slurm node reports all of its cores. The replay caps the
    # count at the job's 8 CPUs. On Kaggle the cell is unchanged.
    cap = "str(os.cpu_count() or 4)"
    if script.count(cap) == 1 and "def _vt_overlay(is_rerun):" in script:
        script = script.replace(cap, "'8'")
    # EXP031 FWD: the cell reuses the scores the main stage wrote in the same run (ice_work/ice_out.json, gl_work/gl_out.json). On the replay the main stage is
    # A0's 48-molecule H100 rehearsal (RP.A0RUN), so its two score files are put where the cell looks for them (once; nothing is overwritten).
    if "# ===== EXP031 FWD: forward-model re-rank of the final lists =====" in script:
        for rel in ("ice_work/ice_out.json", "gl_work/gl_out.json"):
            dst = Path(out) / rel
            if Path(out).is_dir() and not dst.exists():
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(RP.A0RUN / rel, dst)
    return script, used


RP.build_script = build_script

if __name__ == "__main__":
    RP.main()
