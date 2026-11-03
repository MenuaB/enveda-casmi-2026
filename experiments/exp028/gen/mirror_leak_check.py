"""EXP028 E(e): did the Mirror (EXP016 fine-tune of MassSpecGym GLACIER) see the identities / spectra of G-HOLD (harness fold_scaffold == 0)?

    python mirror_leak_check.py [--set g_hold] [--out JSON]       (harness venv, CPU, ~20 s; training-side labels only)

Reads: the evaluation set's labels.parquet (truth keys + train rows; refuses g_abs / g_npx / g_msg), the Mirror's fine-tuning subset
(CASMI_Experiment_016/arm_a/subset.parquet, the file EXP016's training read), the harness structures table (fold_scaffold, twin), the packed spectra meta
(train row -> packed row), and the MassSpecGym 1.5 key table prep/msg_keys.parquet restricted to the train and val folds at read time (the test fold is never loaded).
Question answered per channel (channel = a way the Mirror's weights could have seen the truth):
  A  EXP016 fine-tune subset: identity (official key), key twin, and the very spectrum (packed row)
  B  base weights = MassSpecGym GLACIER: identity in the MassSpecGym train / val fold (official key or first block of the MassSpecGym InChIKey)
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

DATA = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026")
D28, D16, A15 = DATA / "CASMI_Experiment_028", DATA / "CASMI_Experiment_016", DATA / "CASMI_Experiment_015"
FORBIDDEN = ("g_abs", "g_npx", "g_msg")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--set", default="g_hold")
    ap.add_argument("--out", default=str(D28 / "mirror/leak_check_g_hold.json"))
    a = ap.parse_args()
    if any(f in a.set.lower() for f in FORBIDDEN):
        sys.exit(f"refused: {a.set} is a hidden-like set (never read before the one deferred read)")
    lab = pd.read_parquet(D28 / f"evalsets/{a.set}/labels.parquet")
    keys = lab.truth_key.astype(str)
    H = set(keys)
    res: dict = {"set": a.set, "molecules": int(len(lab)), "identities": int(len(H))}

    # ---------------------------------------------------------------- the harness fold column (same file for EXP016 and EXP028)
    st = pd.read_parquet(A15 / "harness_v1/structures.parquet", columns=["key", "twin", "fold_scaffold"]).drop_duplicates("key")
    fold = st.set_index("key").fold_scaffold
    res["fold_scaffold_of_set"] = {int(k): int(v) for k, v in fold.reindex(list(H)).value_counts(dropna=False).items()}
    d16 = D16 / "harness_v1.2/structures.parquet"
    res["exp016_structures_is_same_file"] = bool(d16.resolve() == (A15 / "harness_v1/structures.parquet").resolve())

    # ---------------------------------------------------------------- channel A: the fine-tuning subset
    sub = pd.read_parquet(D16 / "arm_a/subset.parquet", columns=["row", "key", "split"])
    sk = set(sub.key)
    res["A_subset"] = {"spectra": int(len(sub)), "identities": int(len(sk)),
                       "subset_identities_with_fold_scaffold_0": int((fold.reindex(list(sk)) == 0).sum()),
                       "subset_identities_with_unknown_fold": int(fold.reindex(list(sk)).isna().sum())}
    tw = st.dropna(subset=["twin"])
    twins_of_H = set(tw[tw.key.isin(H)].twin) | set(tw[tw.twin.isin(H)].key)
    res["A_identity_overlap"] = int(len(H & sk))
    res["A_twin_overlap"] = int(len((twins_of_H - H) & sk))
    res["A_twins_of_set_checked"] = int(len(twins_of_H - H))
    meta_ids = pq.read_table(A15 / "packed_v1/meta.parquet", columns=["spec_id"]).column("spec_id").to_pylist()
    prow = {int(s[6:]): i for i, s in enumerate(meta_ids) if s.startswith("train:")}
    hp = {prow[int(r)] for r in lab.train_row.dropna() if int(r) in prow} if "train_row" in lab else set()
    res["A_spectrum_overlap"] = int(len(hp & set(sub.row)))
    res["A_set_spectra_mapped_to_packed"] = int(len(hp))

    # ---------------------------------------------------------------- channel B: MassSpecGym (base GLACIER weights), train and val folds only
    mk = pd.read_parquet(D28 / "prep/msg_keys.parquet", filters=[("fold", "in", ["train", "val"])], columns=["okey", "ikey14", "fold"])
    out_b: dict = {}
    for f in ("train", "val"):
        m = mk[mk.fold == f]
        ok, ik = set(m.okey.dropna()), set(m.ikey14.dropna())
        out_b[f] = {"msg_identities": int(len(ok)), "set_in_okey": int(len(H & ok)), "set_in_ikey14": int(len(H & ik)), "set_in_either": int(len(H & (ok | ik)))}
    tv_ok, tv_ik = set(mk.okey.dropna()), set(mk.ikey14.dropna())
    out_b["train_or_val"] = {"set_in_either": int(len(H & (tv_ok | tv_ik)))}
    # MassSpecGym v1.0 train fold (the version the published GLACIER weights were trained on is not recorded; v1.0 and 1.5 share the folds for old molecules): first block only, test rows dropped per chunk
    v1 = set()
    for ch in pd.read_csv(DATA / "external_v2/massspecgym/MassSpecGym.tsv", sep="\t", usecols=["inchikey", "fold"], chunksize=100_000):
        ch = ch[ch.fold.isin(["train", "val"])]
        v1 |= set(ch.inchikey.astype(str).str.strip().str.upper().str.split("-").str[0])
    out_b["msg_v1_train_val_first_block"] = {"msg_identities": int(len(v1)), "set_in_ikey14": int(len(H & v1))}
    res["B_massspecgym"] = out_b
    n = len(H)
    res["fractions"] = {"A_any": (res["A_identity_overlap"] + res["A_twin_overlap"]) / n, "B_msg_train_val_either": out_b["train_or_val"]["set_in_either"] / n}
    # per-molecule flags: score w on `mirror_clean` molecules (not in the fine-tune subset and not in MassSpecGym train / val)
    m_tr = mk[mk.fold.isin(["train", "val"])]
    msg_seen_keys = set(m_tr.okey.dropna()) | set(m_tr.ikey14.dropna())
    flags = pd.DataFrame({"molecule_id": lab.molecule_id.values, "truth_key": keys.values, "subset_seen": keys.isin(sk).values, "msg_seen": keys.isin(msg_seen_keys).values})
    flags["mirror_clean"] = ~(flags.subset_seen | flags.msg_seen)
    res["mirror_clean_molecules"] = int(flags.mirror_clean.sum())
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    flags.to_parquet(Path(a.out).with_name(f"{a.set}_mirror_flags.parquet"), index=False)
    Path(a.out).write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
