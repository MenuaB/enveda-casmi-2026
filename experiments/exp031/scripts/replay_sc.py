"""EXP031: the 48-molecule CPU replay for variants that change the neural scorer layer (cell 18's private-model choice and its average with the public model).

The EXP030 replay (replay_n1_post.py, used by replay_var.py) replaces the frozen pipeline, the two neural passes and the consensus by a stub, so "the z-average
itself is not exercised". Here the two neural passes and the notebook's own averaging block run for real, on CPU, on the candidates of A0's 48-molecule run:

  cell 18 prefix (materialise_sources, `_swap_to_ours`)          as in the notebook
  `score_final_lists`                                            the notebook's module `neural_scores.py` in a subprocess, as the notebook calls it,
                                                                 with device 'cpu' in place of 'cuda' (the only difference)
  the block `BUNDLE = PUB_BUNDLE ... print('ENSEMBLE neural')`   the notebook's own text
  pipeline, outsider scoring, consensus                          still the stub (A0's files): the final lists of the replay do not react to the neural scores

So it proves that the edited scorer code runs and passes its receipt, and it measures how far the neural order moves against the source's 50/50 average; it does
not measure the effect on the final lists. Every later cell runs for real, as in the EXP030 replay.

    replay_sc.py --notebook NB --input-root CASMI_Experiment_030/inputs/n1b_mini --out CASMI_Experiment_031/runs/replay48_<name>
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "exp030/scripts"))
import replay_n1_post as RP  # noqa: E402

START = "BUNDLE = PUB_BUNDLE\n"
END_MARK = "print('ENSEMBLE neural"
STUB_HEAD = """# ---- REPLAY (not in the notebook): the frozen pipeline is A0's 48-molecule run; the neural passes below are real, on CPU ----
import shutil as _rs, subprocess as _rsub
PIPELINE_DONE = True
def score_final_lists():   # the notebook's own call of its module, device 'cpu' in place of 'cuda'
    _rsub.run([sys.executable, str(CODE / 'neural_scores.py'), str(BUNDLE), 'final_model.pt', str(ROOT / 'frozen_candidate_evidence.parquet'),
               str(ROOT / 'effective_query_spectra.parquet'), str(ROOT / 'neural_candidate_features.parquet'), 'cpu'], check=True)
    return True
# ---- the notebook's own block: two passes and the average ----
"""
STUB_TAIL = """
# ---- REPLAY (not in the notebook): outsider scoring and the consensus stay A0's files ----
assert (ROOT / 'neural_public.parquet').is_file() and (ROOT / 'neural_ours.parquet').is_file(), 'the notebook block did not write both passes'
BUNDLE = OURS_BUNDLE
OUTSIDERS_OK, CONSENSUS_OK, SUBMITTED = True, True, 'CUSTOM'
_rs.copyfile(ROOT / 'submission_control_V2.csv', ROOT / 'submission.csv')
STAGES.append(('REPLAY: real neural passes on CPU; stub for the frozen pipeline + outsiders + consensus (A0 a0_mini files)', 0.0, 'stub'))
print('REPLAY neural layer done', PUB_BUNDLE, OURS_BUNDLE, flush=True)
"""


def build_script(notebook: Path, input_root: Path, out: Path):
    nb = json.loads(Path(notebook).read_text())
    blocks, used = [], []
    for i, c in enumerate(nb["cells"]):
        if c["cell_type"] != "code":
            continue
        s = RP.code(c)
        if "OURS_BUNDLE = _swap_to_ours(PUB_BUNDLE)" in s:
            assert s.startswith("if not "), "cell 18 is expected under the fast-path switch"
            body = "\n".join(l[4:] if l.startswith("    ") else l for l in s.split("\n", 1)[1].splitlines())
            prefix, rest = body.split("PIPELINE_DONE = run_public_pipeline()")
            lines = rest.split("\n")
            a = next(k for k, l in enumerate(lines) if l.strip() + "\n" == START)
            b = next(k for k, l in enumerate(lines) if l.strip().startswith(END_MARK))
            ind = len(lines[a]) - len(lines[a].lstrip())
            assert all((not l.strip()) or l.startswith(" " * ind) for l in lines[a:b + 1]), "the neural block is not one indented block"
            block = "\n".join(l[ind:] for l in lines[a:b + 1])
            blocks.append(f"\n# ===== NOTEBOOK CELL {i} (prefix up to the pipeline call) =====\n{prefix}\n{STUB_HEAD}{block}\n{STUB_TAIL}\n")
            used.append((i, "prefix + real neural block + stub"))
            continue
        blocks.append(f"\n# ===== NOTEBOOK CELL {i} =====\n{s}\n")
        used.append((i, "as is"))
    return "".join(blocks).replace("/kaggle/input", str(Path(input_root).resolve())).replace("/kaggle/working", str(out)), used


def neural_shift(out: Path) -> dict:
    """How far the variant's neural order is from the source's 0.5*z(public) + 0.5*z(private-v80-or-other) order, on the replay's molecules."""
    import pandas as pd
    a = pd.read_parquet(out / "neural_public.parquet").set_index(["molecule_id", "smiles"])
    b = pd.read_parquet(out / "neural_ours.parquet").set_index(["molecule_id", "smiles"]).reindex(a.index)
    f = pd.read_parquet(out / "neural_candidate_features.parquet").set_index(["molecule_id", "smiles"]).reindex(a.index)

    def z(s):
        g = s.groupby(level=0)
        return (s - g.transform("mean")) / g.transform(lambda x: x.std(ddof=0)).clip(lower=1e-6)
    src = 0.5 * z(a.neural_score.fillna(0.0)) + 0.5 * z(b.neural_score.fillna(0.0))
    n = top1 = order = 0
    for mid, g in f.groupby(level=0, sort=False):
        if len(g) < 2:
            continue
        n += 1
        o_new = g.neural_score.sort_values(ascending=False, kind="stable").index.tolist()
        o_src = src.loc[g.index].sort_values(ascending=False, kind="stable").index.tolist()
        top1 += o_new[0] != o_src[0]
        order += o_new != o_src
    return {"molecules": n, "neural_top1_differs_from_source_average": int(top1), "neural_order_differs_from_source_average": int(order),
            "private_ok_rows": int(b.neural_ok.fillna(False).sum()), "public_ok_rows": int(a.neural_ok.sum()), "rows": int(len(a))}


REFERENCE = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_031/runs/replay48sc_n1b")   # this replay of N1b's own notebook


def vs_base(out: Path) -> dict:
    """Against N1b's own scorer replay: molecules whose neural top candidate differs, and final replay lists that differ (the consensus is stubbed, so the
    final lists react only through the cells after it)."""
    import pandas as pd
    if not (REFERENCE / "neural_candidate_features.parquet").is_file() or out.resolve() == REFERENCE.resolve():
        return {"reference": False}
    x = pd.read_parquet(out / "neural_candidate_features.parquet").set_index(["molecule_id", "smiles"]).neural_score
    y = pd.read_parquet(REFERENCE / "neural_candidate_features.parquet").set_index(["molecule_id", "smiles"]).neural_score.reindex(x.index)
    top = lambda s: s.groupby(level=0, sort=False).idxmax()
    a, b = (pd.read_csv(d / "submission.csv", dtype=str, keep_default_na=False).set_index("molecule_id").smiles for d in (out, REFERENCE))
    b = b.reindex(a.index)
    return {"reference": True, "molecules": int(x.index.get_level_values(0).nunique()), "neural_top1_differs_from_n1b": int((top(x) != top(y)).sum()),
            "final_lists_differ_from_n1b": int((a != b).sum()), "final_rank1_differs_from_n1b": int((a.str.split(";").str[0] != b.str.split(";").str[0]).sum())}


RP.build_script = build_script

if __name__ == "__main__":
    out = Path(sys.argv[sys.argv.index("--out") + 1]).resolve()
    if "--compare-only" in sys.argv:      # an existing replay folder: recompute the two comparisons (the reference replay may be newer than the run)
        sys.argv.remove("--compare-only")
    else:
        RP.main()
    summ = json.loads((out / "replay_summary.json").read_text())
    summ["neural_shift"], summ["vs_n1b_scorer_replay"] = neural_shift(out), vs_base(out)
    (out / "replay_summary.json").write_text(json.dumps(summ, indent=1, default=str) + "\n")
    print("neural shift", json.dumps(summ["neural_shift"]), "| vs N1b", json.dumps(summ["vs_n1b_scorer_replay"]))
