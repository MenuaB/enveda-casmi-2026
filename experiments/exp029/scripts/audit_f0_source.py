"""EXP029 Part A3: static leak audit of the candidate notebooks (never executes them).

    python -I audit_f0_source.py --out manifests/source_audit.json NB.ipynb [NB.ipynb ...]

Runs EXP024's `audit_sources.audit` (AST + string scan of every code cell: visible molecule / spectrum ids, InChIKey and SMILES literals, big literal collections,
risky calls, every /kaggle/input path) on each notebook, then for the primary source decodes, without executing anything, the strings the notebook embeds:
the frozen pipeline (base64; sha256 compared with A0's audited d1e757c2...), the pinned helper modules (compared with A0's MODULE_SHA256), the v8 cell's two
source strings (_RR8_FEATURES, _RR8_OVERLAY: AST-scanned like code) and its zlib model blob (_RR8_MODEL_Z: decompressed in memory, its type sniffed, and its
printable strings scanned for ids / InChIKeys / SMILES-like tokens; never unpickled). Output: one JSON with every reading.
"""
from __future__ import annotations

import argparse
import ast
import base64
import hashlib
import json
import re
import sys
import zlib
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "experiments/exp024/scripts"))
import audit_sources as AS  # noqa: E402

VISIBLE_TEST = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_017/kaggle_served_competition/test.parquet")
A0_FROZEN_SHA = "d1e757c2b71b46e6e8a5777f14302a4737d0fdbcd56d8365093c039b93c5fd88"
A0_SOURCE = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_025/sources/busyaprime/lb-0-477-two-0-472-fixes-merged-the-right-way.ipynb")


def cell_text(c: dict) -> str:
    return "".join(c["source"]) if isinstance(c["source"], list) else c["source"]


def top_constants(text: str) -> dict:
    out = {}
    for n in ast.parse(text).body:
        if isinstance(n, ast.Assign) and len(n.targets) == 1:
            key = ast.unparse(n.targets[0])
            if isinstance(n.value, ast.Constant):
                out[key] = n.value.value
            elif isinstance(n.value, ast.Dict):
                try:
                    out[key] = ast.literal_eval(n.value)
                except ValueError:
                    pass
    return out


def scan_text(text: str, ids: set, specs: set) -> dict:
    mol = set(AS.ID_RE.findall(text))
    sp = set(AS.SPEC_RE.findall(text))
    toks = re.findall(r"[A-Za-z0-9@+\-\[\]\(\)=#$%/\\.]{8,400}", text)
    return {"mol_id_like": len(mol), "visible_mol_ids": len(mol & ids), "spec_id_like": len(sp), "visible_spec_ids": len(sp & specs),
            "inchikey_literals": len(set(AS.IKEY_RE.findall(text))), "smiles_like_tokens": sum(AS.looks_like_smiles(t) for t in toks)}


def scan_source_string(src: str, ids: set, specs: set) -> dict:
    tree = ast.parse(src)
    lits = sum(1 for n in ast.walk(tree) if isinstance(n, ast.Constant) and isinstance(n.value, str) and AS.looks_like_smiles(n.value))
    risky = {k: sorted({p for p in pats if p in src}) for k, pats in AS.RISKY.items()}
    return {"sha256": hashlib.sha256(src.encode()).hexdigest(), "chars": len(src), "smiles_like_literals": lits, "big_literal_collections": len(AS.big_literals(tree)),
            "risky": risky, **scan_text(src, ids, specs)}


def embedded(nb_path: Path, ids: set, specs: set) -> dict:
    nb = json.loads(nb_path.read_text())
    code = [cell_text(c) for c in nb["cells"] if c["cell_type"] == "code"]
    res: dict = {}
    pinned = next((t for t in code if "FROZEN_B64 = " in t), None)
    if pinned:
        consts = top_constants(pinned)
        raw = base64.b64decode(consts["FROZEN_B64"])
        res["frozen_pipeline"] = {"sha256": hashlib.sha256(raw).hexdigest(), "equals_a0_audited": hashlib.sha256(raw).hexdigest() == A0_FROZEN_SHA,
                                  "declared_sha256": consts.get("FROZEN_SHA256")}
        mods = {k.split("'")[1]: v for k, v in consts.items() if k.startswith("MODULES[")}
        a0 = json.loads(A0_SOURCE.read_text())
        a0_pinned = next(cell_text(c) for c in a0["cells"] if c["cell_type"] == "code" and "FROZEN_B64 = " in cell_text(c))
        a0_mods = {k.split("'")[1]: v for k, v in top_constants(a0_pinned).items() if k.startswith("MODULES[")}
        res["modules"] = {name: {"sha256": hashlib.sha256(src.encode()).hexdigest(), "equals_a0": a0_mods.get(name) == src} for name, src in sorted(mods.items())}
        res["model_pins"] = consts.get("MODEL_PINS")
    v8 = next((t for t in code if "_RR8_MODEL_Z = " in t), None)
    if v8:
        consts = top_constants(v8)
        for name in ("_RR8_FEATURES", "_RR8_OVERLAY"):
            res[name] = scan_source_string(consts[name], ids, specs)
        blob = zlib.decompress(base64.b64decode(consts["_RR8_MODEL_Z"]))
        kind = "pickle" if blob[:1] == b"\x80" else ("zip" if blob[:2] == b"PK" else ("json" if blob[:1] in b"{[" else "other"))
        printable = " ".join(m.decode("latin-1") for m in re.findall(rb"[\x20-\x7e]{6,}", blob))
        res["_RR8_MODEL_Z"] = {"compressed_chars": len(consts["_RR8_MODEL_Z"]), "decompressed_bytes": len(blob), "sha256": hashlib.sha256(blob).hexdigest(),
                               "kind": kind, "head": blob[:24].hex(), "printable_strings_sample": printable[:400], **scan_text(printable, ids, specs),
                               "executed": "never (RR8 is off at V8 = 'MASS'; this audit does not unpickle)"}
    return res


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--primary", type=Path, default=None, help="notebook whose embedded strings are decoded (default: the first)")
    ap.add_argument("notebooks", nargs="+", type=Path)
    a = ap.parse_args()
    import pyarrow.parquet as pq
    t = pq.read_table(VISIBLE_TEST, columns=["molecule_id", "spectrum_id"]).to_pandas()
    ids, specs = set(t.molecule_id.astype(str)), set(t.spectrum_id.astype(str))
    out = {"visible_test_sha256": hashlib.sha256(VISIBLE_TEST.read_bytes()).hexdigest(), "visible_mol_ids": len(ids), "visible_spec_ids": len(specs), "audits": {}, "embedded": {}}
    for nb in a.notebooks:
        r = AS.audit(nb, ids, specs)
        out["audits"][str(nb)] = r
        print("==", nb.name, "| code cells", r["code_cells"], "| ast fail", len(r["ast_parse_failures"]), "| smiles literals", r["smiles_like_string_literals"],
              "| big collections", len(r["big_literal_collections"]), "| leak", {k: (v["visible_mol_ids"], v["visible_spec_ids"], v["inchikey_literals"]) for k, v in r["leak_text"].items()})
    primary = a.primary or a.notebooks[0]
    out["embedded"][str(primary)] = embedded(primary, ids, specs)
    print(json.dumps(out["embedded"][str(primary)], indent=1, default=str)[:4000])
    a.out.write_text(json.dumps(out, indent=1, sort_keys=True, default=str) + "\n")


if __name__ == "__main__":
    main()
