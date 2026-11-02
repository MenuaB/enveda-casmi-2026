"""EXP028 A5: the decoder corpus for G-B (FRIGID venv; SAFE strings, stereo removed).

    build_corpus.py        -> CASMI_Experiment_028/corpus/{corpus.parquet, corpus.safe.txt, corpus_manifest.json}

Sources (all structure-only; no spectra, nothing from the v4g bundle):
  np        EXP015 universe rows in COCONUT 2026 / LOTUS 2022 / NPAtlas (`in_coconut_2026 | in_lotus_2022 | in_npatlas`)       CC0 / CC0 / CC BY 4.0 per the register
  pubchemlite  universe rows `in_pubchemlite`                                                                                 PubChem CC0
  train     every structure of the harness table (the train.parquet / MassBank / Enveda-180 identities)                       competition data, "treat as open source"
  rand      a seeded 1.5 % hash sample of the other single-fragment PubChem rows inside the mass window (regulariser: the NP databases alone hold ~470 k
            structures, the plan targets 2-4 M)                                                                              PubChem CC0
Rules: official key outside prep/exclusions.json `all` AND plain InChIKey14 outside it (the collator's exclusion file uses plain keys) and outside the plain
keys of the excluded sets' structures; single fragment; elements within the SAFE/MIST vocabulary; mass window 160-636 Da (200-530 +-20 %) kept, outside it
a 20 % hash sample is kept; SAFE encodable; <= 256 tokens (the decoder's max_position_embeddings). Dedup by official key.
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import *  # noqa: E402,F401,F403

OUT = D28 / "corpus"
WIN = (160.0, 636.0)
P_RAND = 0.015
P_OUT_WINDOW = 0.20
OK_EL = {"C", "H", "N", "O", "P", "S", "F", "Cl", "Br", "I", "B", "Si", "Se", "As"}
G = {}


def h(s: str, salt: str) -> float:
    return int.from_bytes(hashlib.sha256(f"{SEED}:{salt}:{s}".encode()).digest()[:4], "big") / 2**32


def init():
    from dlm.utils.utils_chem import smiles_to_safe
    from dlm.utils.utils_data import get_tokenizer
    from rdkit import Chem, RDLogger
    RDLogger.DisableLog("rdApp.*")
    G.update(Chem=Chem, safe=smiles_to_safe, tok=get_tokenizer(str(D28 / "hf_home/hub")))


def convert(item):
    key, smi = item
    Chem = G["Chem"]
    try:
        mol = Chem.MolFromSmiles(smi)
        if mol is None:
            return key, None
        plain = Chem.MolToInchiKey(mol)[:14]
        s = G["safe"](smi)
        if not s:
            return key, None
        n = len(G["tok"](s)["input_ids"])
        return key, (plain, s, n)
    except Exception:
        return key, None


def main():
    t0 = time.time()
    ex = json.loads((PREP / "exclusions.json").read_text())
    E_all = set(ex["all"])
    sets = {n: set(v) for n, v in ex["expanded"].items()}
    # plain InChIKey14 of the excluded sets' structures (labels of the proxy sets, MSG test/val smiles, hold-fold structures)
    from rdkit import Chem, RDLogger
    RDLogger.DisableLog("rdApp.*")
    plain_ex = set()
    lab = pd.concat([pd.read_parquet(PROXY27 / "cat2abs/labels.parquet", columns=["truth_smiles"]), pd.read_parquet(PROXY27 / "npx/labels.parquet", columns=["truth_smiles"])])
    msg = pd.read_csv(MSG_TSV, sep="\t", usecols=["smiles", "fold"])
    st = pd.read_parquet(STRUCTS, columns=["key", "smiles", "formula", "mass", "fold_scaffold", "n_frag"]).drop_duplicates("key")
    smis = set(lab.truth_smiles) | set(msg[msg.fold.isin(["test", "val"])].smiles) | set(st[st.fold_scaffold == 0].smiles)
    for s in smis:
        if not isinstance(s, str):
            continue
        m = Chem.MolFromSmiles(s)
        if m is not None:
            plain_ex.add(Chem.MolToInchiKey(m)[:14])
    plain_ex |= E_all
    print(f"plain-key exclusion set {len(plain_ex)} ({time.time() - t0:.0f}s)", flush=True)

    # ---- candidate structures
    cand: dict = {}      # key -> (smiles, formula, mass, src)
    counts = {"universe_rows": 0, "np": 0, "pubchemlite": 0, "rand_sampled": 0, "train": 0}
    pf = pq.ParquetFile(str(A15 / "universe_v1/universe.parquet"))
    cols = ["key", "smiles", "formula", "mass", "n_frag", "in_pubchem", "in_coconut_2026", "in_lotus_2022", "in_npatlas", "in_pubchemlite"]
    for b in pf.iter_batches(batch_size=2_000_000, columns=cols):
        df = b.to_pandas()
        counts["universe_rows"] += len(df)
        npf = (df.in_coconut_2026.fillna(False) | df.in_lotus_2022.fillna(False) | df.in_npatlas.fillna(False)).to_numpy()
        plf = df.in_pubchemlite.fillna(False).to_numpy() & ~npf
        single = (df.n_frag.fillna(1) == 1).to_numpy()
        inwin = ((df.mass >= WIN[0]) & (df.mass <= WIN[1])).to_numpy()
        rnd_pool = df.in_pubchem.fillna(False).to_numpy() & ~npf & ~plf & single & inwin
        rnd = np.zeros(len(df), bool)
        idx = np.flatnonzero(rnd_pool)
        if len(idx):
            keys = df.key.to_numpy()[idx]
            rnd[idx] = np.fromiter((h(k, "rand") < P_RAND for k in keys), bool, len(idx))
        sel = (npf | plf | rnd) & single
        sub = df[sel]
        src = np.where(npf[sel], "np", np.where(plf[sel], "pubchemlite", "rand"))
        for k, s, f, m, sr in zip(sub.key, sub.smiles, sub.formula, sub.mass, src):
            cand.setdefault(k, (s, f, float(m), sr))
        counts["np"] += int(npf[sel].sum()); counts["pubchemlite"] += int(plf[sel].sum()); counts["rand_sampled"] += int(rnd.sum())
        print(f"  universe batch: {counts['universe_rows']} rows, candidates {len(cand)} ({time.time() - t0:.0f}s)", flush=True)
    for k, s, f, m, nf in zip(st.key, st.smiles, st.formula, st.mass, st.n_frag):
        if nf is not None and nf > 1:
            continue
        if k not in cand:
            cand[k] = (s, f, float(m), "train")
            counts["train"] += 1
    counts["candidates_before_rules"] = len(cand)

    # ---- rules before conversion
    drops = {"excluded_official_key": 0, "bad_element": 0, "outside_window_dropped": 0}
    keep = []
    for k, (s, f, m, sr) in cand.items():
        if k in E_all:
            drops["excluded_official_key"] += 1
            continue
        if not isinstance(f, str) or any(e not in OK_EL for e, _ in re.findall(r"([A-Z][a-z]?)(\d*)", f)) or "." in s:
            drops["bad_element"] += 1
            continue
        if not (WIN[0] <= m <= WIN[1]) and h(k, "outwin") >= P_OUT_WINDOW:
            drops["outside_window_dropped"] += 1
            continue
        keep.append((k, s))
    print(f"to convert: {len(keep)} ({time.time() - t0:.0f}s)", flush=True)
    with Pool(WORKERS, initializer=init) as pool:
        res = dict(pool.imap_unordered(convert, keep, chunksize=2000))
    rows, d2 = [], {"unconvertible": 0, "excluded_plain_key": 0, "too_long": 0}
    for k, _ in keep:
        r = res.get(k)
        if r is None:
            d2["unconvertible"] += 1
            continue
        plain, safe_s, n = r
        if plain in plain_ex:
            d2["excluded_plain_key"] += 1
            continue
        if n > 256:
            d2["too_long"] += 1
            continue
        s, f, m, sr = cand[k]
        rows.append((k, plain, f, m, safe_s, n, sr))
    drops.update(d2)
    c = pd.DataFrame(rows, columns=["key", "plain_key", "formula", "mass", "safe", "n_tokens", "src"])
    c = c.sample(frac=1.0, random_state=SEED).reset_index(drop=True)
    OUT.mkdir(parents=True, exist_ok=True)
    c.to_parquet(OUT / "corpus.parquet", index=False)
    with open(OUT / "corpus.safe.txt", "w") as f:
        for s in c.safe:
            f.write(s + "\n")
    inwin = int(((c.mass >= 200) & (c.mass <= 530)).sum())
    man = {"structures": int(len(c)), "by_src": c.src.value_counts().to_dict(), "in_200_530": inwin, "counts": counts, "drops": drops,
           "mass_window_kept": WIN, "p_rand": P_RAND, "p_outside_window": P_OUT_WINDOW, "seed": SEED,
           "n_tokens": {"mean": float(c.n_tokens.mean()), "p95": float(c.n_tokens.quantile(.95)), "max": int(c.n_tokens.max())},
           "exclusion_check": {"official_key_in_E_all": int(c.key.isin(E_all).sum()), "plain_key_in_exclusion_plain_set": int(c.plain_key.isin(plain_ex).sum())},
           "sha256": {"corpus.parquet": sha256(OUT / "corpus.parquet"), "corpus.safe.txt": sha256(OUT / "corpus.safe.txt")}, "seconds": round(time.time() - t0)}
    write_json(MAN / "corpus_manifest.json", man)
    write_json(OUT / "corpus_manifest.json", man)
    print(json.dumps(man, indent=1))


if __name__ == "__main__":
    main()
