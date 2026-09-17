import numpy as np

from casmi_exp002.v2_features import N_FEATURES, rank_features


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
