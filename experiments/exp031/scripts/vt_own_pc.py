"""EXP031: the PubChem flag of our own virtual tier (vt_pc.npy: 1 = the row is also a PubChem compound).

Rule (it reproduces the public tier's flag on 154 mass runs, 5,985 of 5,985 flagged rows, checked 2026-11-28): a row is flagged when its identity
(InChIKey block 1 of its SMILES, build_vt_own.raw_key) is the identity of a row of the pipeline's PubChem tier (Kaggle dataset
ahmedberatozer/casmi26-pubchem-tier: pc_mass / pc_off / pc_smiles, 105,875,489 structures of 150 - 1250 Da). Canonical-SMILES equality alone finds
97.7 % of them. The reader uses the flag only under cfg SKIP_PC (default off) and copies it into its output record; it never enters a score.

Shortcut and its cost: a PubChem row is compared only with the tier rows within 1e-4 Da of its mass (TOL), so only those PubChem rows get a key
(85.3 of 105.9 million). The PubChem tier's mass of an ion includes the electron mass (0.00055 Da per charge) and RDKit's does not, so tier rows
with a net charge are not found. Measured against the public flag on all 47,702,392 rows: equal on 99.9989 %, 526 of its 500,265 flagged rows
missed, 7 extra. TOL = 2e-3 would close this (not done: the flag is unused). No test-set file is read; nothing is imported from or written into
an input root.

  vt_own_pc.py --part I --of N      PubChem rows of part I (I = 'env': SLURM_ARRAY_TASK_ID) -> <aux>/pc_parts/part_IIIofNNN.npy (tier rows that match)
  vt_own_pc.py --apply --of N       all parts -> <out>/vt_pc.npy, MANIFEST.json updated (file hash, PubChem input, licence notes);
                                    --expect-key-sha256: refuse when <aux>/vt_key.npy is not the file the parts were made for
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True

import numpy as np  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_vt_own as B  # noqa: E402

PC_DIR = B.D31 / "inputs/n2m_mini/casmi26-pubchem-popularity-prior/casmi26-pubchem-tier"
TOL = 1e-4
PC_LICENCE = ("Kaggle dataset ahmedberatozer/casmi26-pubchem-tier (card licence 'Other': use under the source licences, non-commercial, with attribution), "
              "a prepared subset of NCBI PubChem structures (PubChem data are largely public domain; contributor-specific restrictions can apply). "
              "Used for the flag only: no PubChem structure is added to the tier.")
LICENCE_NOTES = [
    "Train structures: CASMI 2026 competition data (competition rules; CC BY-NC components) - NON-COMMERCIAL.",
    "COCONUT: CC BY 4.0.",
    "LOTUS: CC0 1.0 through Wikidata; the frozen Zenodo exports are CC BY 4.0.",
    "Pool and transform table reach us through Kaggle datasets by ahmedberatozer (casmi26-v2-pool, casmi26-v3-models; card licence 'Other': "
    "non-commercial, with attribution).",
    "The tier is a derivative of the pool, so the non-commercial restriction carries over. No NIST data. No test-set data.",
]
_W: dict = {}


def _load(a):
    _W["P"] = {k: np.load(Path(a.pc_dir) / f"pc_{k}.npy", allow_pickle=False, mmap_mode="r") for k in ("mass", "off", "smiles")}
    _W["mass"] = np.load(Path(a.out) / "vt_mass.npy", mmap_mode="r"); _W["key"] = np.load(Path(a.aux) / "vt_key.npy", mmap_mode="r")
    assert len(_W["mass"]) == len(_W["key"])


def _chunk(rng):
    a0, b0 = rng; P = _W["P"]; om = _W["mass"]; ok = _W["key"]
    pm = np.asarray(P["mass"][a0:b0]); lo = np.searchsorted(om, pm - TOL, "left"); hi = np.searchsorted(om, pm + TOL, "right")
    cand = np.flatnonzero(hi > lo); hits = []; nkey = 0
    if len(cand):
        off = np.asarray(P["off"][a0:b0 + 1]).astype(np.int64); raw = bytes(P["smiles"][off[0]:off[-1]]); base = off[0]; cur = None; d = {}
        for i in cand:
            k = B.raw_key(raw[off[i] - base:off[i + 1] - base].decode("ascii"))[0]
            if k is None:
                continue
            nkey += 1; w = (int(lo[i]), int(hi[i]))
            if w != cur:                         # the tier rows of this mass, by identity
                cur = w; d = {x: w[0] + j for j, x in enumerate(np.asarray(ok[w[0]:w[1]]).tolist())}
            r = d.get(k.encode())
            if r is not None:
                hits.append(r)
    return b0 - a0, len(cand), nkey, np.array(hits, np.int64)


def part_path(a, i):
    return Path(a.aux) / "pc_parts" / f"part_{i:03d}of{a.of:03d}.npy"


def part(a):
    import multiprocessing as mp
    i = int(os.environ["SLURM_ARRAY_TASK_ID"]) if a.part == "env" else int(a.part)
    out = part_path(a, i); out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists() and out.with_suffix(".json").exists():
        print("exists:", out); return
    _load(a); n = len(_W["P"]["mass"]); a0, b0 = n * i // a.of, n * (i + 1) // a.of; t0 = time.time()
    tasks = [(c, min(b0, c + a.chunk)) for c in range(a0, b0, a.chunk)]; tot = np.zeros(3, np.int64); hits = []
    print(f"part {i}/{a.of}: PubChem rows {a0}..{b0}, {len(tasks)} chunks, {B._workers()} workers", flush=True)
    with mp.get_context("fork").Pool(B._workers(), initializer=B._init, initargs=(None, 64)) as P:
        for j, r in enumerate(P.imap_unordered(_chunk, tasks)):
            tot += np.array(r[:3]); hits.append(r[3])
            if (j + 1) % 50 == 0 or j + 1 == len(tasks):
                print(f"  {j + 1}/{len(tasks)} chunks, rows {tot[0]}, in a tier mass window {tot[1]}, keyed {tot[2]}, hits {sum(map(len, hits))}, {time.time() - t0:.0f}s", flush=True)
    h = np.unique(np.concatenate(hits)) if hits else np.zeros(0, np.int64)
    tmp = out.with_suffix(".tmp.npy"); np.save(tmp, h); os.replace(tmp, out)
    out.with_suffix(".json").write_text(json.dumps(dict(part=i, of=a.of, rows=int(tot[0]), candidates=int(tot[1]), keyed=int(tot[2]), tier_rows_hit=int(len(h)),
                                                        tol=TOL, seconds=round(time.time() - t0, 1))))


def apply(a):
    out = Path(a.out); N = len(np.load(out / "vt_mass.npy", mmap_mode="r")); st = [json.loads(part_path(a, i).with_suffix(".json").read_text()) for i in range(a.of)]
    n_pc = len(np.load(Path(a.pc_dir) / "pc_mass.npy", mmap_mode="r")); assert sum(s["rows"] for s in st) == n_pc and all(s["of"] == a.of for s in st)
    ks = B.sha256(Path(a.aux) / "vt_key.npy")       # the parts hold row numbers: the rows must be the ones the parts were made for
    assert not a.expect_key_sha256 or ks == a.expect_key_sha256, "the tier's rows changed since the parts were made: run the parts again"
    pc = np.zeros(N, np.uint8)
    for i in range(a.of):
        pc[np.load(part_path(a, i))] = 1
    np.save(out / "vt_pc.npy", pc)
    man = json.loads((out / "MANIFEST.json").read_text()); f = out / "vt_pc.npy"
    man["files"]["vt_pc.npy"] = dict(bytes=f.stat().st_size, sha256=B.sha256(f))
    man["vt_pc"] = (f"1 = the row's identity is the identity of a row of the pipeline's PubChem tier ({n_pc} structures); {int(pc.sum())} rows flagged "
                    f"({pc.mean():.4%}). Built by vt_own_pc.py after the merge; the flag never enters a score (reader: cfg SKIP_PC only). "
                    f"Limit: a PubChem row is compared only with tier rows within {TOL} Da of its mass, so net-charged rows are missed "
                    "(against the public flag: 526 of 500,265 missed, 7 extra).")
    man["inputs"]["pubchem_tier"] = dict(path=str(a.pc_dir), rows=n_pc, licence=PC_LICENCE, sha256={k: B.sha256(Path(a.pc_dir) / k) for k in ("pc_mass.npy", "pc_off.npy", "pc_smiles.npy")},
                                         keyed_rows=int(sum(s["keyed"] for s in st)), mass_tolerance=TOL, vt_key_sha256=ks)
    man["licence_notes"] = LICENCE_NOTES
    man["code_sha256"][Path(__file__).name] = B.sha256(Path(__file__).resolve())
    (out / "MANIFEST.json").write_text(json.dumps(man, indent=1))
    print(f"vt_pc: {int(pc.sum())} of {N} rows flagged ({pc.mean():.4%}); manifest updated", flush=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--part"); ap.add_argument("--apply", action="store_true"); ap.add_argument("--of", type=int, default=12); ap.add_argument("--chunk", type=int, default=20000)
    ap.add_argument("--out", default=str(B.ROOT / "v1")); ap.add_argument("--aux", default=None); ap.add_argument("--pc-dir", default=str(PC_DIR)); ap.add_argument("--expect-key-sha256")
    a = ap.parse_args(); a.aux = a.aux or a.out.rstrip("/") + "_aux"
    if a.part is not None:
        part(a)
    if a.apply:
        apply(a)


if __name__ == "__main__":
    main()
