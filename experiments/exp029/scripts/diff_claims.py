"""Diff the code cells of two pulled notebooks (read as JSON data, nothing executed). Prints a unified diff summary."""
import difflib
import json
import sys


def code(p):
    nb = json.load(open(p))
    out = []
    for i, c in enumerate(nb["cells"]):
        if c["cell_type"] == "code":
            src = "".join(c["source"]) if isinstance(c["source"], list) else c["source"]
            out += [f"## cell {i}"] + src.splitlines()
    return out


a, b = code(sys.argv[1]), code(sys.argv[2])
d = list(difflib.unified_diff(a, b, "source", "claim", n=0, lineterm=""))
adds = [x for x in d if x.startswith("+") and not x.startswith("+++")]
rems = [x for x in d if x.startswith("-") and not x.startswith("---")]
print(f"lines source {len(a)}  claim {len(b)}  added {len(adds)}  removed {len(rems)}")
for x in d[:int(sys.argv[3]) if len(sys.argv) > 3 else 120]:
    print(x[:220])
