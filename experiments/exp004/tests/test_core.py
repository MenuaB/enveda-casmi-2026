import numpy as np

from casmi_exp004.core import agreement_features, average_tie_quality, sample_training_rows


def test_average_tie_quality_and_agreement_order():
    x = np.zeros((3, 25), np.float32)
    x[:, 0] = [1, 1, 0]
    x[:, 5] = [0, 2, 1]
    x[:, 15] = [3, 2, 1]
    q = average_tie_quality(x[:, 0])
    assert np.allclose(q, [0.75, 0.75, 0])
    augmented = agreement_features(x)
    assert augmented.shape == (3, 28)
    assert np.allclose(augmented[:, :25], x)
    # direct*analogue, direct*fingerprint, analogue*fingerprint
    assert augmented[0, 25] == 0
    assert augmented[0, 26] > 0


def test_constant_channel_is_zero_and_training_formula_is_scoped():
    x = np.zeros((3, 25), np.float32); x[:, 15] = [3, 2, 1]
    assert np.all(agreement_features(x)[:, 25:] == 0)
    ids = np.array(["truth", "one", "two"], object)
    take, audit = sample_training_rows(identity="truth", regime="R1", candidate_ids=ids, base=x,
                                       candidate_smiles=np.array(["CCO", "CCO", "CCC"], object), formula_preferred=True, seed=7)
    assert take[0] == 0 and audit["same_formula_available"]
