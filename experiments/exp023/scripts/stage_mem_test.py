"""EXP023: run gen_stage.py standalone on a saved notebook state (runs/<run>/gen/{dump.pkl,cfg.json}) with different settings while sampling whole-tree PSS (the stage's memory next to a notebook that holds ~10 GB).
    stage_mem_test.py --run repro_v2 --tag A --opt group=24 --opt runner_workers=3
Output: runs/<run>/stage_mem_<tag>/{gen_lists.json, gen_receipt.json, mem.json}"""
import argparse, ast, json, os, subprocess, sys, threading, time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dev_common as C  # noqa: E402


def tree(root):
    kids = {}
    for e in os.listdir("/proc"):
        if e.isdigit():
            try:
                kids.setdefault(int(open(f"/proc/{e}/stat").read().rsplit(")", 1)[1].split()[1]), []).append(int(e))
            except Exception:
                pass
    out, st = [], [root]
    while st:
        p = st.pop(); out.append(p); st.extend(kids.get(p, []))
    return out


def pss(pid):
    try:
        for l in open(f"/proc/{pid}/smaps_rollup"):
            if l.startswith("Pss:"):
                return int(l.split()[1]) / 1024
    except Exception:
        pass
    return 0.0


ap = argparse.ArgumentParser()
ap.add_argument("--run", required=True)
ap.add_argument("--tag", required=True)
ap.add_argument("--opt", action="append", default=[])
ap.add_argument("--python", default=C.GPU_PY)
a = ap.parse_args()
run = C.D23 / "runs" / a.run
cfg = json.loads((run / "gen/cfg.json").read_text())
# the notebook's paths are the local input-root paths of that run: keep them; only output and options change
out = run / f"stage_mem_{a.tag}"
out.mkdir(exist_ok=True)
cfg.update(out=str(out), device="cuda")
for kv in a.opt:
    k, v = kv.split("=", 1)
    cfg[k] = ast.literal_eval(v)
(out / "cfg.json").write_text(json.dumps(cfg))
samples, stop = [], threading.Event()
proc = subprocess.Popen([a.python, str(C.STAGE_DIR / "gen_stage.py"), str(out / "cfg.json")], stdout=open(out / "stage.log", "w"), stderr=subprocess.STDOUT, env=dict(os.environ, PYTHONPATH=str(C.STAGE_DIR)))
t0 = time.time()
def sample():
    while not stop.is_set():
        pids = tree(proc.pid)
        samples.append((time.time() - t0, sum(pss(p) for p in pids), len(pids)))
        stop.wait(2.0)
th = threading.Thread(target=sample, daemon=True); th.start()
rc = proc.wait(); stop.set(); th.join()
peak = max(samples, key=lambda x: x[1])
res = {"tag": a.tag, "opts": a.opt, "returncode": rc, "wall_s": round(time.time() - t0), "peak_pss_mb": round(peak[1]), "peak_at_s": round(peak[0]), "peak_procs": peak[2],
       "mean_pss_mb": round(sum(x[1] for x in samples) / len(samples)), "samples": len(samples)}
(out / "mem.json").write_text(json.dumps(res, indent=1)); print(json.dumps(res))
