"""Small pygmtools compatibility surface required by GLACIER."""

from __future__ import annotations

import torch
from scipy.optimize import linear_sum_assignment


def _batch_counts(counts, batch_size: int, default: int) -> list[int]:
    if counts is None:
        return [default] * batch_size
    values = torch.as_tensor(counts).detach().cpu().reshape(-1).tolist()
    if len(values) == 1:
        values *= batch_size
    if len(values) != batch_size:
        raise ValueError(f"Expected {batch_size} assignment counts, got {len(values)}")
    return [int(value) for value in values]


def hungarian(scores, n1=None, n2=None, backend="pytorch", **_):
    """Return maximum-score linear assignments with pygmtools-compatible shape."""
    if backend != "pytorch":
        raise ValueError(f"Unsupported backend: {backend}")
    if not isinstance(scores, torch.Tensor) or scores.ndim not in (2, 3):
        raise ValueError("scores must be a 2D or batched 3D torch tensor")
    squeeze = scores.ndim == 2
    batched = scores.unsqueeze(0) if squeeze else scores
    batch_size, rows, columns = batched.shape
    row_counts = _batch_counts(n1, batch_size, rows)
    column_counts = _batch_counts(n2, batch_size, columns)
    assignment = torch.zeros_like(batched)
    for batch_index, (row_count, column_count) in enumerate(zip(row_counts, column_counts)):
        if not 0 <= row_count <= rows or not 0 <= column_count <= columns:
            raise ValueError(
                f"Invalid assignment size ({row_count}, {column_count}) "
                f"for matrix ({rows}, {columns})"
            )
        if row_count == 0 or column_count == 0:
            continue
        matrix = batched[batch_index, :row_count, :column_count].detach().cpu().numpy()
        row_ids, column_ids = linear_sum_assignment(matrix, maximize=True)
        assignment[batch_index, row_ids, column_ids] = 1
    return assignment[0] if squeeze else assignment


def sinkhorn(scores, n1=None, n2=None, tau=1.0, backend="pytorch", max_iter=20, **_):
    if backend != "pytorch":
        raise ValueError(f"Unsupported backend: {backend}")
    scaled = scores / tau
    rows, columns = scaled.shape[-2:]
    row_ids = torch.arange(rows, device=scores.device)[None, :, None]
    col_ids = torch.arange(columns, device=scores.device)[None, None, :]
    if n1 is None:
        n1 = torch.full((scores.shape[0],), rows, device=scores.device)
    if n2 is None:
        n2 = torch.full((scores.shape[0],), columns, device=scores.device)
    valid = (row_ids < n1[:, None, None]) & (col_ids < n2[:, None, None])
    log_prob = scaled.masked_fill(~valid, -torch.inf)
    for _ in range(max_iter):
        log_prob = log_prob - torch.logsumexp(log_prob, dim=-1, keepdim=True)
        log_prob = log_prob.masked_fill(~valid, -torch.inf)
        log_prob = log_prob - torch.logsumexp(log_prob, dim=-2, keepdim=True)
        log_prob = log_prob.masked_fill(~valid, -torch.inf)
    return log_prob.exp().masked_fill(~valid, 0)
