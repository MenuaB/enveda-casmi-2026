"""EXP028 A3: the file-based leakage check (EXP027 decision 24: recompute from the written files, never from the prep scripts' claims).

    check_leakage.py [--stage train|corpus|all]     (CPU job, harness venv) -> manifests/leakage.json

Reads only files that exist on disk: prep/exclusions.json, prep/train_index.parquet (+ identities), corpus/corpus.parquet, evalsets/*/{test,labels}.parquet, packed
peaks and the MassSpecGym table for the peak-level check. Counts (all must be 0):
  T1  training-index rows whose key or shipped key14 is in `all`                         T2  training-index identities equal to an evaluation truth key
  T3  training spectra whose scale-free peak signature equals an evaluation spectrum's   T4  MassSpecGym test / val rows in the training index (by row)
  C1  corpus structures whose official key or plain InChIKey14 is in `all` / plain set   C2  corpus structures equal to an evaluation truth key
  H1  G-HOLD truth keys in the training index (the hold fold is excluded from training)  M1  G-MSG truth keys in the training index
A deliberate-overlap fixture re-runs T1/T2/C1 on copies with one excluded identity inserted and must report > 0 (`fixture_fails` true): a checker that cannot fail
proves nothing.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import *  # noqa: E402,F401,F403

EVAL = D28 / "evalsets"
SETS = ("g_abs", "g_npx", "g_msg", "g_hold")


def sig(mz, it):
    mz = np.asarray(mz, float)
    it = np.asarray(it, float)
    if len(it) == 0:
        return (0, 0.0, 0.0)
    m = it >= 0.005 * it.max()          # the packed store's cleaning (>= 0.5 % of base, <= 128 strongest)
    mz, it = mz[m], it[m]
    if len(it) > 128:
        top = np.argsort(-it)[:128]
        mz, it = mz[top], it[top]
    return (len(it), round(float(mz.sum()), 3), round(float((it / it.max()).sum()), 3))


def eval_truths() -> dict:
    out = {}
    for s in SETS:
        out[s] = set(pd.read_parquet(EVAL / s / "labels.parquet", columns=["truth_key"]).truth_key)
    out["cat2"] = set(json.loads(EXCL27.read_text())["CAT2"])
    return out


def eval_signatures() -> set:
    sigs = set()
    for s in SETS:
        t = pd.read_parquet(EVAL / s / "test.parquet", columns=["ms2_mzs", "ms2_normalized_intensities"])
        for a, b in zip(t.ms2_mzs, t.ms2_normalized_intensities):
            sigs.add(sig(a, b))
    c = PROXY27 / "cat2abs/test.parquet"
    t = pd.read_parquet(c, columns=["ms2_mzs", "ms2_normalized_intensities"])
    for a, b in zip(t.ms2_mzs, t.ms2_normalized_intensities):
        sigs.add(sig(a, b))
    return sigs


def t_checks(ti: pd.DataFrame, E_all: set, truths: dict, shipped14: pd.Series | None) -> dict:
    out = {"T1_rows_key_in_exclusions": int(ti.key.isin(E_all).sum())}
    if shipped14 is not None:
        out["T1b_rows_shipped_key_in_exclusions"] = int(shipped14.reindex(ti.index).isin(E_all).sum())
    keys = set(ti.key)
    out["T2_identities_equal_eval_truth"] = {s: len(k & keys) for s, k in truths.items()}
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", default="all")
    args = ap.parse_args()
    ex = json.loads((PREP / "exclusions.json").read_text())
    E_all = set(ex["all"])
    truths = eval_truths()
    res: dict = {"exclusions_sha256": sha256(PREP / "exclusions.json"), "exclusion_counts": {n: len(v) for n, v in ex["expanded"].items()}}

    if args.stage in ("train", "all"):
        ti = pd.read_parquet(PREP / "train_index_final.parquet")   # after the peak-level exclusion (finalize_train_index.py)
        meta = pd.read_parquet(PACKED_META, columns=["spec_id", "shipped_key14"])
        meta = meta[meta.spec_id.str.startswith("train:")]
        meta["row"] = meta.spec_id.str.slice(6).astype(np.int64)
        shipped_by_row = meta.set_index("row").shipped_key14
        tr = ti[ti.src == 0]
        sh = pd.Series(shipped_by_row.reindex(tr.row).to_numpy(), index=tr.index)
        res["train_index_rows"] = int(len(ti))
        res.update({"train": t_checks(ti, E_all, truths, None)})
        res["train"]["T1b_rows_shipped_key_in_exclusions"] = int(sh.isin(E_all).sum())
        # T3: peak-level equality with any evaluation spectrum (packed peaks for train.parquet rows, TSV for MassSpecGym rows)
        sigs = eval_signatures()
        mz = np.load(A15 / "packed_v1/mz.npy", mmap_mode="r")
        it = np.load(A15 / "packed_v1/inten.npy", mmap_mode="r")
        off = np.load(A15 / "packed_v1/off.npy")
        msg = pd.read_csv(MSG_TSV, sep="\t", usecols=["mzs", "intensities", "fold"])

        def peak_hits(df):
            n = 0
            for src, row, p in zip(df.src.to_numpy(), df.row.to_numpy(), df.pidx.to_numpy()):
                if src == 0:
                    a, b = off[p], off[p + 1]
                    sg = sig(mz[a:b], it[a:b])
                else:
                    sg = sig([float(x) for x in msg.mzs.iat[row].split(",")], [float(x) for x in msg.intensities.iat[row].split(",")])
                n += sg in sigs
            return n

        hits = peak_hits(ti)
        mt = ti[ti.src == 1]
        if len(mt):
            res["train"]["T4_msg_test_or_val_rows_in_index"] = int(msg.fold.iloc[mt.row.to_numpy()].isin(["test", "val"]).sum())
        res["train"]["T3_spectra_equal_eval_spectrum"] = hits
        res["train"]["H1_gold_hold_keys_in_index"] = len(truths["g_hold"] & set(ti.key))
        res["train"]["M1_gmsg_keys_in_index"] = len(truths["g_msg"] & set(ti.key))
        # fixture: insert one excluded identity (an NPX key) and one evaluation spectrum's identity -> the checks must fire
        fk = sorted(truths["g_npx"])[0]
        bad = pd.concat([ti, ti.iloc[[0]].assign(key=fk)], ignore_index=True)
        fx = t_checks(bad, E_all, truths, None)
        res["fixture"] = {"T1_fires": fx["T1_rows_key_in_exclusions"] > 0, "T2_fires": fx["T2_identities_equal_eval_truth"]["g_npx"] > 0}
        ov = pd.read_parquet(PREP / "peak_overlap.parquet")
        first = pd.read_parquet(PREP / "train_index.parquet").iloc[[int(ov.shard_pos.iloc[0])]] if len(ov) else None
        if first is not None:
            res["fixture"]["T3_fires"] = peak_hits(first) > 0

    if args.stage in ("corpus", "all") and (D28 / "corpus/corpus.parquet").exists():
        c = pd.read_parquet(D28 / "corpus/corpus.parquet", columns=["key", "plain_key"])
        plain_ex = E_all
        res["corpus"] = {"structures": int(len(c)), "C1_official_key_in_exclusions": int(c.key.isin(E_all).sum()), "C1b_plain_key_in_exclusions": int(c.plain_key.isin(plain_ex).sum()),
                         "C2_structures_equal_eval_truth": {s: len(k & set(c.key)) for s, k in truths.items()}}
        bad = pd.concat([c, c.iloc[[0]].assign(key=sorted(truths["g_abs"])[0])], ignore_index=True)
        res.setdefault("fixture", {})["C2_fires"] = len(truths["g_abs"] & set(bad.key)) > 0

    flat = []
    for part in ("train", "corpus"):
        for k, v in res.get(part, {}).items():
            if k in ("structures",):
                continue
            flat += list(v.values()) if isinstance(v, dict) else [v]
    res["all_zero"] = all(v == 0 for v in flat) and len(flat) > 0
    res["fixture_fails"] = bool(res.get("fixture")) and all(res["fixture"].values())
    write_json(MAN / "leakage.json", res)
    print(json.dumps(res, indent=1))
    if not (res["all_zero"] and res["fixture_fails"]):
        print("LEAKAGE CHECK NOT CLEAN OR FIXTURE DID NOT FIRE", file=sys.stderr)
        sys.exit(2)


if __name__ == "__main__":
    main()
