"""EXP031: site-aware transfer of an analogue's measured spectrum (site_transfer.py), on small made-up peak lists."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
pytest.importorskip("rdkit")
import site_transfer as ST  # noqa: E402
from rdkit import Chem  # noqa: E402

A = "OCCc1ccc(O)cc1"                      # tyrosol: an aliphatic and a phenolic hydroxyl
C_ALI, C_ARO = "COCCc1ccc(O)cc1", "OCCc1ccc(OC)cc1"   # the methyl on one or the other


def frag_mz(an, smarts):
    """[M+H]+-style m/z of the analogue fragment matched by `smarts` (a connected atom set)."""
    idx = an.mol.GetSubstructMatch(Chem.MolFromSmarts(smarts))
    assert idx
    return sum(an.am[i] for i in idx) + ST.PROTON


def test_fragments_hold_the_single_cuts():
    an = ST.Analogue(A)
    fr = ST.fragments(an.mol, 2)
    assert fr[(1 << an.n) - 1] == 0
    ring = an.mol.GetSubstructMatch(Chem.MolFromSmarts("c1ccc(O)cc1"))
    mask = sum(1 << i for i in ring)
    assert fr[mask] == 1                                   # the phenol ring is one cut away
    assert all(k <= 2 for k in fr.values())


def test_a_peak_shifts_only_for_the_candidate_that_holds_the_site():
    an = ST.Analogue(A)
    ring_mz = frag_mz(an, "c1ccc(O)cc1")                   # holds the phenolic oxygen, not the aliphatic one
    chain_mz = frag_mz(an, "OCC")                          # holds the aliphatic oxygen only
    a_peaks = sorted([(ring_mz, 1.0), (chain_mz, 0.6), (an.mass + ST.PROTON, 0.3)])
    ch2 = 14.01565
    # a query that behaves like the aromatic methyl ether: the ring peak moved, the chain peak stayed
    q_aro = sorted([(ring_mz + ch2, 1.0), (chain_mz, 0.6), (an.mass + ST.PROTON + ch2, 0.3)])
    q_ali = sorted([(ring_mz, 1.0), (chain_mz + ch2, 0.6), (an.mass + ST.PROTON + ch2, 0.3)])
    (s_ali, n1), (s_aro, n2) = ST.score_candidates(an, a_peaks, q_aro, [C_ALI, C_ARO])
    assert n1 == n2 == 3 and s_aro > 0.99 and s_ali < 0.6
    (s_ali, _), (s_aro, _) = ST.score_candidates(an, a_peaks, q_ali, [C_ALI, C_ARO])
    assert s_ali > 0.99 and s_aro < 0.8


def test_removal_and_unrelated_candidates():
    big = ST.Analogue(C_ARO)                               # the analogue carries the methyl; the candidate lost it
    ring_mz = frag_mz(big, "c1ccc(OC)cc1")
    a_peaks = sorted([(ring_mz, 1.0), (big.mass + ST.PROTON, 0.4)])
    ch2 = 14.01565
    q = sorted([(ring_mz - ch2, 1.0), (big.mass + ST.PROTON - ch2, 0.4)])
    (s, n), (none, _) = ST.score_candidates(big, a_peaks, q, [A, "CCCCN"])
    assert s > 0.99 and n == 2 and none is None            # no mapping, no score


def test_cosine_and_clean():
    assert ST.cosine([(100.0, 1.0)], [(100.004, 1.0)]) == pytest.approx(1.0)
    assert ST.cosine([(100.0, 1.0)], [(100.5, 1.0)]) == 0.0
    pk = ST.clean([50.0, 100.0, 300.0], [1.0, 0.001, 5.0], precursor_mz=200.0)
    assert pk == [(50.0, 1.0)]                             # above the precursor and below the floor are dropped
