"""Torch-only Sinkhorn operation used by GLACIER's contrastive loss."""

from __future__ import annotations

import torch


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
