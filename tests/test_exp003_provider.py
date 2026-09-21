import inspect

import numpy as np

from casmi_exp002.reference import ReferenceLibrary
from casmi_exp003.provider import features_for_query
from casmi_exp003.reference import IndexedReferenceLibrary, SlowReferenceLibrary


def _library():
    base = ReferenceLibrary(
        identities=np.array(["A", "B", "C"], dtype=object),
        sources=np.array(["other", "query", "other"], dtype=object),
        content_hashes=np.array(["safe", "safe2", "blocked"], dtype=object),
        masses=np.array([100.0, 100.0, 150.0]), offsets=np.array([0, 2, 4, 6]),
        mz=np.array([20, 40, 20, 40, 25, 50], dtype=np.float32),
        intensity=np.array([1, .4, 1, .4, 1, .2], dtype=np.float32),
        identity_codes=np.array([0, 1, 2], dtype=np.int32),
        unique_identities=np.array(["A", "B", "C"], dtype=object),
    )
    order = np.argsort(base.masses, kind="mergesort")
    return IndexedReferenceLibrary(base, order, base.masses[order])


def test_shared_provider_does_not_accept_answer_identity():
    assert "identity" not in inspect.signature(features_for_query).parameters


def test_indexed_reference_applies_source_content_and_identity_exclusions_before_scoring():
    library = _library()
    rows = library.eligible_rows(target_mass=125, window_da=30, query_source="query",
                                 excluded_identities={"A"}, excluded_content={"blocked"})
    assert rows.tolist() == []


def test_indexed_reference_matches_preserved_exact_retrieval_on_same_rows():
    library = _library()
    spectra = [([20, 40], [1, .4])]
    eligible = library.eligible_rows(target_mass=100, window_da=200, query_source="query",
                                     excluded_identities=set(), excluded_content=set())
    slow_direct = library.base.direct_scores(target_mass=100, query_spectra=spectra, allowed_rows=eligible)
    fast_direct = library.direct_scores(target_mass=100, query_spectra=spectra, query_source="query",
                                        excluded_identities=set(), excluded_content=set())
    slow_analogue = library.base.analogue_scores(target_mass=100, query_spectra=spectra, allowed_rows=eligible)
    fast_analogue = library.analogue_scores(target_mass=100, query_spectra=spectra, query_source="query",
                                            excluded_identities=set(), excluded_content=set())
    assert slow_direct == fast_direct
    assert slow_analogue == fast_analogue


def test_slow_adapter_and_indexed_path_have_identical_contracts():
    library = _library(); slow = SlowReferenceLibrary(library.base); spectra = [([20, 40], [1, .4])]
    kwargs = dict(target_mass=100, query_spectra=spectra, query_source="query",
                  excluded_identities=set(), excluded_content=set())
    assert slow.direct_scores(**kwargs) == library.direct_scores(**kwargs)
    assert slow.analogue_scores(**kwargs) == library.analogue_scores(**kwargs)
