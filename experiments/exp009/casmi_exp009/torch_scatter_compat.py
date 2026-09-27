"""Small native-torch replacement for the reductions GLACIER imports."""

from __future__ import annotations

import torch


def _expanded_index(index: torch.Tensor, source: torch.Tensor, dim: int) -> tuple[torch.Tensor, int]:
    if dim < 0:
        dim += source.ndim
    while index.ndim < source.ndim:
        index = index.unsqueeze(-1)
    return index.expand_as(source), dim


def scatter(source, index, dim=-1, out=None, dim_size=None, reduce="sum"):
    index, dim = _expanded_index(index, source, dim)
    if dim_size is None:
        dim_size = int(index.max()) + 1 if index.numel() else 0
    shape = list(source.shape)
    shape[dim] = dim_size
    reduction = {"add": "sum", "max": "amax", "min": "amin"}.get(reduce, reduce)
    if out is None:
        if reduction == "amin":
            out = torch.full(shape, torch.inf, dtype=source.dtype, device=source.device)
        else:
            out = torch.zeros(shape, dtype=source.dtype, device=source.device)
    result = out.scatter_reduce(dim, index, source, reduce=reduction, include_self=True)
    if reduction == "amin":
        result = torch.where(torch.isinf(result), torch.zeros_like(result), result)
    return result


def _with_unused_arg(reduction, source, index, dim=-1, out=None, dim_size=None):
    value = scatter(source, index, dim, out, dim_size, reduction)
    arg = torch.full(value.shape, -1, dtype=torch.long, device=value.device)
    return value, arg


def scatter_max(source, index, dim=-1, out=None, dim_size=None):
    return _with_unused_arg("max", source, index, dim, out, dim_size)


def scatter_min(source, index, dim=-1, out=None, dim_size=None):
    return _with_unused_arg("min", source, index, dim, out, dim_size)
