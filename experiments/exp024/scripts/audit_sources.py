"""Static audit of untrusted public notebooks (never executes them).

Reads each notebook as JSON, parses code cells with `ast` only, and reports:
  * hashes and sizes
  * leak indicators: visible molecule_ids / spectrum_ids, hard-coded `m_xxxxxx` ids, large literal
    collections of strings, SMILES / InChIKey literal counts, ID -> structure tables
  * risky calls: network, subprocess, eval/exec, pickle, base64/zlib decoding
  * every `/kaggle/input/...` path, pip installs, dataset sources, wheel tags
Run with `python -I audit_sources.py --visible-test <test.parquet> --out <json> <nb.ipynb> ...`.
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
import re
from collections import Counter
from pathlib import Path

ID_RE = re.compile(r"\bm_[0-9a-f]{6}\b")
SPEC_RE = re.compile(r"\bs_[0-9a-f]{8}\b")
IKEY_RE = re.compile(r"\b[A-Z]{14}-[A-Z]{10}-[A-Z]\b")
KAGGLE_PATH_RE = re.compile(r"/kaggle/input/[A-Za-z0-9_./\-]+")
SMILES_CHARS = set("CNOPSFIBrcl()[]=#@+-\\/0123456789%Hnos.")
RISKY = {
    "network": ["requests.", "urllib", "socket.", "http.client", "urlopen", "wget", "curl "],
    "subprocess": ["subprocess.", "os.system", "os.popen", "Popen("],
    "dynamic": ["eval(", "exec(", "compile(", "__import__", "importlib.import_module"],
    "pickle": ["pickle.load", "pickle.loads", "torch.load", "joblib.load", "dill."],
    "encoded": ["b64decode", "base64.", "zlib.decompress", "marshal.loads", "bz2.decompress", "lzma.decompress", "codecs.decode"],
}


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def clean_source(src: str) -> str:
    out = []
    for line in src.splitlines():
        s = line.lstrip()
        if s.startswith("!") or s.startswith("%"):
            out.append("pass  # magic: " + s[:80].replace("\n", " "))
        else:
            out.append(line)
    return "\n".join(out)


def looks_like_smiles(s: str) -> bool:
    return 8 <= len(s) <= 400 and " " not in s and set(s) <= SMILES_CHARS and any(ch in s for ch in "()=[]") and sum(ch.isalpha() for ch in s) >= 4


def big_literals(tree: ast.AST) -> list[dict]:
    found = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.List, ast.Tuple, ast.Set)):
            strs = [e.value for e in node.elts if isinstance(e, ast.Constant) and isinstance(e.value, str)]
            if len(strs) >= 30:
                found.append({"kind": type(node).__name__, "n": len(strs), "sample": strs[:3]})
        elif isinstance(node, ast.Dict):
            keys = [k.value for k in node.keys if isinstance(k, ast.Constant) and isinstance(k.value, str)]
            if len(keys) >= 30:
                found.append({"kind": "Dict", "n": len(keys), "sample": keys[:3]})
    return found


def long_strings(tree: ast.AST, minimum: int = 2000) -> list[dict]:
    out = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str) and len(node.value) >= minimum:
            out.append({"len": len(node.value), "head": node.value[:80]})
    return out


def audit(path: Path, visible_ids: set[str], visible_specs: set[str]) -> dict:
    raw = path.read_bytes()
    nb = json.loads(raw)
    cells = nb["cells"]
    code_cells = [(i, "".join(c.get("source", []))) for i, c in enumerate(cells) if c["cell_type"] == "code"]
    md_cells = [(i, "".join(c.get("source", []))) for i, c in enumerate(cells) if c["cell_type"] == "markdown"]
    code_all = "\n".join(s for _, s in code_cells)
    outputs = []
    for c in cells:
        for o in c.get("outputs", []) if c["cell_type"] == "code" else []:
            outputs.append(json.dumps(o)[:200000])
    outputs_text = "\n".join(outputs)

    res: dict = {
        "file": str(path), "sha256": sha(raw), "bytes": len(raw), "cells": len(cells),
        "code_cells": len(code_cells), "markdown_cells": len(md_cells),
        "code_sha256": sha(code_all.encode()), "has_saved_outputs": bool(outputs_text),
    }
    # leak: visible ids, hard-coded ids
    texts = {"code": code_all, "markdown": "\n".join(s for _, s in md_cells), "outputs": outputs_text}
    leak = {}
    for name, text in texts.items():
        ids = set(ID_RE.findall(text))
        specs = set(SPEC_RE.findall(text))
        leak[name] = {
            "mol_id_like": len(ids), "visible_mol_ids": len(ids & visible_ids),
            "spec_id_like": len(specs), "visible_spec_ids": len(specs & visible_specs),
            "inchikey_literals": len(set(IKEY_RE.findall(text))),
            "id_sample": sorted(ids)[:5],
        }
    res["leak_text"] = leak
    # AST based
    ast_fail = []
    smiles_lits = 0
    bigs, longs = [], []
    for i, src in code_cells:
        try:
            tree = ast.parse(clean_source(src))
        except SyntaxError as exc:
            ast_fail.append({"cell": i, "error": str(exc)[:100]})
            continue
        for node in ast.walk(tree):
            if isinstance(node, ast.Constant) and isinstance(node.value, str) and looks_like_smiles(node.value):
                smiles_lits += 1
        for b in big_literals(tree):
            bigs.append({"cell": i, **b})
        for l in long_strings(tree):
            longs.append({"cell": i, **l})
    res["ast_parse_failures"] = ast_fail
    res["smiles_like_string_literals"] = smiles_lits
    res["big_literal_collections"] = bigs
    res["long_string_literals_ge2000"] = longs
    # risky calls
    risky = {}
    for k, pats in RISKY.items():
        hits = []
        for i, src in code_cells:
            for p in pats:
                if p in src:
                    hits.append({"cell": i, "pattern": p})
        risky[k] = hits
    res["risky"] = risky
    # IO surface
    paths = Counter(KAGGLE_PATH_RE.findall(code_all))
    res["kaggle_input_paths"] = dict(paths.most_common(80))
    res["pip_installs"] = sorted(set(re.findall(r"pip['\", ]+install[^\n]{0,160}", code_all)))[:20]
    res["molecule_id_lines"] = [
        {"cell": i, "line": ln.strip()[:200]}
        for i, src in code_cells for ln in src.splitlines() if "molecule_id" in ln
    ][:80]
    res["spectrum_id_lines"] = [
        {"cell": i, "line": ln.strip()[:200]}
        for i, src in code_cells for ln in src.splitlines() if "spectrum_id" in ln
    ][:40]
    res["train_table_reads"] = sorted({
        ln.strip()[:200] for _, src in code_cells for ln in src.splitlines()
        if re.search(r"read_parquet|read_csv|np\.load|pq\.read", ln)
    })[:80]
    res["nb_metadata_keys"] = list(nb.get("metadata", {}).keys())
    return res


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--visible-test", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("notebooks", nargs="+", type=Path)
    args = ap.parse_args()
    import pyarrow.parquet as pq

    table = pq.read_table(args.visible_test, columns=["molecule_id", "spectrum_id"]).to_pandas()
    ids, specs = set(table["molecule_id"]), set(table["spectrum_id"])
    out = {"visible_mol_ids": len(ids), "visible_spec_ids": len(specs), "audits": {}}
    for nb in args.notebooks:
        out["audits"][str(nb)] = audit(nb, ids, specs)
    args.out.write_text(json.dumps(out, indent=2, sort_keys=True) + "\n")
    for k, v in out["audits"].items():
        print("==", k)
        print(" sha256", v["sha256"], "cells", v["cells"], "code", v["code_cells"], "ast_fail", len(v["ast_parse_failures"]))
        for name, d in v["leak_text"].items():
            print(f"  leak[{name}]: mol-id-like {d['mol_id_like']} (visible {d['visible_mol_ids']}), spec-id-like {d['spec_id_like']} (visible {d['visible_spec_ids']}), inchikeys {d['inchikey_literals']}")
        print("  smiles-like literals", v["smiles_like_string_literals"], "| big collections", len(v["big_literal_collections"]), "| long strings", len(v["long_string_literals_ge2000"]))
        print("  risky", {k2: len(h) for k2, h in v["risky"].items()})


if __name__ == "__main__":
    main()
