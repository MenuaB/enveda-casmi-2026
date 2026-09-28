import pytest

torch = pytest.importorskip("torch")

from casmi_exp009.pygmtools_compat import hungarian


def test_hungarian_maximizes_each_batched_assignment_with_variable_columns():
    scores = torch.tensor([
        [[9.0, 1.0, 0.0], [2.0, 8.0, 0.0], [0.0, 0.0, 7.0]],
        [[1.0, 6.0, 99.0], [5.0, 2.0, 99.0], [0.0, 0.0, 99.0]],
    ])

    assignment = hungarian(scores, n2=torch.tensor([3, 2]))

    assert torch.equal(assignment[0], torch.eye(3))
    assert torch.equal(
        assignment[1],
        torch.tensor([[0.0, 1.0, 0.0], [1.0, 0.0, 0.0], [0.0, 0.0, 0.0]]),
    )


def test_hungarian_preserves_2d_shape_and_rejects_other_backends():
    scores = torch.tensor([[1.0, 4.0], [3.0, 2.0]])
    assert torch.equal(hungarian(scores), torch.tensor([[0.0, 1.0], [1.0, 0.0]]))
    with pytest.raises(ValueError, match="Unsupported backend"):
        hungarian(scores, backend="numpy")
