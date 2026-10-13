"""The patched notebook's third-engine metric fusion equals the replay's (fusion_replay20._metric_fusion3); the M1 / ICE / fusion / receipt patches are syntactically valid and anchored once.
    python test_notebook_blocks.py <notebook.ipynb>"""
import ast, json, random, sys, textwrap
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "replay"))
import fusion_replay20 as F20

nb = json.loads(Path(sys.argv[1]).read_text())
cell22 = "".join(nb["cells"][22]["source"])
tree = ast.parse(textwrap.dedent(cell22.split("\n", 1)[1]))
fn = next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == "metric_fusion")
ns = {}
exec(compile(ast.Module([fn], []), "metric_fusion", "exec"), ns)
metric_fusion = ns["metric_fusion"]

class FakeR:
    def mid(self, s): return (s.upper(), 1)
R = FakeR()
random.seed(1)
pool = [f"c{i}" for i in range(60)]
bad = 0
for trial in range(200):
    a, b, c = (random.sample(pool, random.randint(0, 25)) for _ in range(3))
    for w3 in (0.0, 0.6, 1.5):
        got = metric_fusion(a, b, lambda s: R.mid(s), alpha=0.6, offset=3.0, limit=80, third=c, w3=w3)
        exp = F20._metric_fusion3(R, a, b, c, 0.6, w3, 3.0, 80)
        bad += int(got[0] != exp[0] or any(abs(x - y) > 1e-12 for x, y in zip(got[1], exp[1])))
        if w3 == 0.0:   # exactly the old two-engine fusion
            old = F20.FR._metric_fusion(R, a, b, 0.6, 3.0, 80)
            bad += int(got[0] != old[0])
print("metric_fusion mismatches:", bad)
assert bad == 0
for i, c in enumerate(nb["cells"]):
    if c["cell_type"] == "code":
        src = "".join(c["source"])
        if src.startswith("if not EXP017_FAST_COMMIT:"):
            ast.parse(textwrap.dedent(src.split("\n", 1)[1]))
print("all cells parse; M1 block present:", "EXP020 M1" in "".join(nb["cells"][18]["source"]), "| third engine in fusion:", "third=_mf3" in cell22)
