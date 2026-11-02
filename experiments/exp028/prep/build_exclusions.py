"""EXP028 A3: the exclusion-key set (identities that never enter a training set, decoder corpus or fitted model).

    build_exclusions.py        (CPU job; harness venv, RDKit 2026.03.3 checked)

Seed sets (official InChIKey14 under the official identity, plus first-block keys where only those exist):
  ABS 59, NPX 250, CAT2 112      EXP027 `proxy/exclusion_keys.json`
  NP_EXAMPLES                    harness structures flagged `is_np_examples` (the NPX library; EXP027 prep_pools does the same)
  MSG_TEST, MSG_VAL              MassSpecGym 1.5 `fold` in {test, val}: official key of the SMILES and the file's inchikey block
  FRIGID_LIST                    FRIGID `data/exclude_inchikeys.csv` (first-block keys of FRIGID's MSG / CANOPUS test and val)
  HOLD_FOLD                      harness `fold_scaffold == 0` (G-HOLD lives there)
Key twins: union-find over (official_key, shipped_key14) of every train row of `packed_v1/meta.parquet` plus the harness
`twin` partner column; every key in a component that holds a seed key is excluded as well.
Outputs (data tree, big): prep/exclusions.json (key lists by set, twin expansion, `all`, `eval_only` = all minus HOLD_FOLD seeds)
and (git, small) manifests/exclusions.json (counts, sha256, RDKit version).
"""
from __future__ import annotations

import json
import sys
from collections import defaultdict
from multiprocessing import Pool
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import *  # noqa: E402,F401,F403
from casmi_harness import identity  # noqa: E402


def _key(smi):
    return identity.official_key(smi, timeout_s=20)


def official_keys(smiles: list[str]) -> dict:
    with Pool(WORKERS) as p:
        keys = p.map(_key, smiles, chunksize=200)
    return dict(zip(smiles, keys))


class UF:
    def __init__(self):
        self.p = {}

    def find(self, x):
        p = self.p
        p.setdefault(x, x)
        while p[x] != x:
            p[x] = p[p[x]]
            x = p[x]
        return x

    def union(self, a, b):
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.p[ra] = rb


def main():
    identity.require_official_rdkit()
    ex27 = json.loads(EXCL27.read_text())
    seeds: dict[str, set] = {k: set(ex27[k]) for k in ("ABS", "NPX", "CAT2")}

    st = pd.read_parquet(STRUCTS, columns=["key", "twin", "fold_scaffold", "is_np_examples"])
    seeds["NP_EXAMPLES"] = set(st.loc[st.is_np_examples.fillna(False), "key"])
    seeds["HOLD_FOLD"] = set(st.loc[st.fold_scaffold == 0, "key"])

    msg = pd.read_csv(MSG_TSV, sep="\t", usecols=["smiles", "inchikey", "fold"])
    uniq = sorted(msg.smiles.unique())
    print(f"MSG: {len(msg)} rows, {len(uniq)} unique smiles; computing official keys with {WORKERS} workers", flush=True)
    k_of = official_keys(uniq)
    msg["okey"] = msg.smiles.map(k_of)
    msg["ikey14"] = msg.inchikey.str.strip().str.upper().str.split("-").str[0]
    n_none = int(msg.okey.isna().sum())
    for fold, name in (("test", "MSG_TEST"), ("val", "MSG_VAL")):
        sub = msg[msg.fold == fold]
        seeds[name] = set(sub.okey.dropna()) | set(sub.ikey14.dropna())
    seeds["FRIGID_LIST"] = set(pd.read_csv(FRIGID / "data/exclude_inchikeys.csv")["inchi"].astype(str).str.strip().str.upper())
    # MSG train-fold keys are kept for the later training index (official key per MSG smiles)
    msg_keys = msg[["smiles", "okey", "ikey14", "fold"]].drop_duplicates()
    PREP.mkdir(parents=True, exist_ok=True)
    msg_keys.to_parquet(PREP / "msg_keys.parquet", index=False)

    meta = pd.read_parquet(PACKED_META, columns=["spec_id", "official_key", "shipped_key14"])
    meta = meta[meta.spec_id.str.startswith("train:")]
    uf = UF()
    pairs = meta[["official_key", "shipped_key14"]].dropna().drop_duplicates()
    for a, b in zip(pairs.official_key, pairs.shipped_key14):
        uf.union(a, b)
    part = st.dropna(subset=["twin"])
    for a, b in zip(part.key, part.twin):
        uf.union(a, b)
    print(f"twin graph: {len(uf.p)} keys, {len(pairs)} official<->shipped pairs, {len(part)} harness twin pairs", flush=True)

    comp_members = defaultdict(set)
    for k in list(uf.p):
        comp_members[uf.find(k)].add(k)

    def expand(keys: set) -> set:
        out = set(keys)
        for k in keys:
            if k in uf.p:
                out |= comp_members[uf.find(k)]
        return out

    expanded = {name: expand(keys) for name, keys in seeds.items()}
    allk = set().union(*expanded.values())
    eval_only = set().union(*[v for n, v in expanded.items() if n != "HOLD_FOLD"])
    out = {
        "seeds": {n: sorted(v) for n, v in seeds.items()},
        "expanded": {n: sorted(v) for n, v in expanded.items()},
        "all": sorted(allk),
        "eval_only": sorted(eval_only),
        "twin_components": {"keys_in_graph": len(uf.p), "components": len(comp_members)},
        "rdkit": __import__("rdkit").__version__,
        "msg_official_key_failures": n_none,
    }
    (PREP / "exclusions.json").write_text(json.dumps(out))
    man = {
        "rdkit": out["rdkit"],
        "seed_counts": {n: len(v) for n, v in seeds.items()},
        "expanded_counts": {n: len(v) for n, v in expanded.items()},
        "all": len(allk),
        "eval_only": len(eval_only),
        "msg_unique_smiles": len(uniq),
        "msg_official_key_failures": n_none,
        "twin_graph_keys": len(uf.p),
        "sources": {"exp027_exclusion_keys": str(EXCL27), "exp027_exclusion_keys_sha256": sha256(EXCL27),
                    "frigid_exclude_inchikeys_sha256": sha256(FRIGID / "data/exclude_inchikeys.csv"),
                    "msg_tsv_sha256": sha256(MSG_TSV), "structures_sha256": sha256(STRUCTS),
                    "packed_meta_sha256": sha256(PACKED_META)},
        "prep_exclusions_json": str(PREP / "exclusions.json"),
        "prep_exclusions_sha256": sha256(PREP / "exclusions.json"),
    }
    write_json(MAN / "exclusions.json", man)
    print(json.dumps(man, indent=1))


if __name__ == "__main__":
    main()
