"""replay20 with every EXP020 field off reproduces EXP019's R lists (eval/lists/R.json) exactly; a third engine with weight 0 changes nothing."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "replay"))
import state20 as S20  # noqa: E402

ids, sc, raw, state = S20.load()
R = S20.resolver()
ref = json.loads((S20.RA.LISTS / "R.json").read_text())
lists, st, _ = S20.F20.replay20(state, S20.F20.settings20(S20.R_OVERRIDES), R)
bad = [m for m in ids if lists[m] != ref[m]]
print("R reproduced:", len(ids) - len(bad), "/", len(ids), "mismatches:", bad[:5])
S = S20.F20.settings20(S20.R_OVERRIDES)
S.eng3, S.eng3_w = {m: (lists[m], None) for m in ids}, 0.0
l2, _, _ = S20.F20.replay20(state, S, R)
print("eng3 weight 0 identical:", all(l2[m] == lists[m] for m in ids))
# third engine = R's own list at weight 1: must run and change something
S.eng3_w = 1.0
l3, st3, _ = S20.F20.replay20(state, S, R)
print("eng3 active stats:", st3["stage3"], "changed lists:", sum(l3[m] != lists[m] for m in ids))
assert not bad
