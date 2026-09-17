import numpy as np

from casmi_exp002.v2_features import N_FEATURES, rank_features
from casmi_exp002.provider import features_for_query
from casmi_exp002.reference import ReferenceLibrary


def test_exp002_full_feature_schema_is_answer_free_and_fixed_width():
    fp = np.array([[1, 0, 1, 0], [1, 1, 0, 0], [0, 1, 0, 1]], dtype=np.float32)
    x = rank_features(
        fp,
        np.array([0.1, 0.7, 0.0], dtype=np.float32),
        np.array([[1, 0, 0, 1]], dtype=np.float32),
        np.array([0.8], dtype=np.float32),
        np.array([0.5, -0.2, 0.1, 0.3], dtype=np.float32),
        np.array([0.0, 0.4, 0.2], dtype=np.float32),
    )
    assert x.shape == (3, N_FEATURES)
    assert np.isfinite(x).all()
    # The candidate-list-relative ranks use a stable deterministic tie policy.
    assert np.all((x[:, 1] >= 0) & (x[:, 1] <= 1))
    assert np.all((x[:, 16] >= 0) & (x[:, 16] <= 1))


def test_full_provider_builds_features_before_answer_lookup():
    library = ReferenceLibrary(
        identities=np.array(["AAAAAAAAAAAAAA"], dtype=object),
        sources=np.array(["reference"], dtype=object),
        content_hashes=np.array(["ref-content"], dtype=object),
        masses=np.array([46.0418648]), offsets=np.array([0, 2]),
        mz=np.array([31.018, 45.033], dtype=np.float32),
        intensity=np.array([1.0, .4], dtype=np.float32),
    )
    pool = {"identity": np.array(["AAAAAAAAAAAAAA"], dtype=object), "smiles": np.array(["CCO"], dtype=object),
            "mass": np.array([46.0418648]), "sources": np.array([None], dtype=object), "nbits": 4,
            "packed": np.packbits(np.array([[1, 0, 1, 0, 0, 0, 0, 0]], dtype=np.uint8), axis=1)}
    ids, x, detail = features_for_query(pool=pool, library=library, identity="AAAAAAAAAAAAAA", query_source="query",
        query_rows=[{"precursor_mz":47.0491413,"adduct":"[M+H]+","ms2_mzs":[31.018,45.033],"ms2_normalized_intensities":[1.,.4],"ionization_mode":"positive"}],
        logits=np.array([.2,.1,.3,.4],dtype=np.float32), reference_excluded_identities=set(), query_content_hashes=set())
    assert ids.tolist() == ["AAAAAAAAAAAAAA"]
    assert x.shape == (1, 25)
    assert detail["answer_survives"] is True


def test_reference_exclusion_removes_query_source_content_and_r2_identity():
    library = ReferenceLibrary(
        identities=np.array(["AAAAAAAAAAAAAA", "BBBBBBBBBBBBBB", "CCCCCCCCCCCCCC"], dtype=object),
        sources=np.array(["query", "other", "other"], dtype=object),
        content_hashes=np.array(["query-content", "copied-content", "safe"], dtype=object),
        masses=np.ones(3), offsets=np.array([0, 0, 0, 0]), mz=np.array([],dtype=np.float32), intensity=np.array([],dtype=np.float32),
    )
    allowed = library.allowed(excluded_identities={"CCCCCCCCCCCCCC"}, query_source="query", excluded_content={"copied-content"}, allow_other_identity_sources=True)
    assert allowed.tolist() == []
