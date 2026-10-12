"""EXP019 U2: a gated, deeper PubChem channel (replay hook for fusion_replay19's `Settings.u2`).

Mechanism under test: the pipeline's PubChem channel lists 25 structures, and only ~20% of PubChem-only answers are in that list. The channel's own ranking is
a fingerprint score; a forward model (GLACIER where it scores, the Mirror otherwise: U1 routing) judges a candidate by how well its predicted spectrum matches the
measured one. For molecules where the library does not know the answer (`lib_max < gate`) and no pool candidate is already forward-model-confident, U2 looks
at the channel's ranks 26-200, and lets at most k of them in when the forward model rates them above both the pool and the channel's own top-25 by a margin.

Rule parameters (a small fixed grid, defined on half T only; frozen in manifests/u2_rules.json before half C is touched):
    gate    lib_max < gate                                            {.7, .9}
    c_max   a pool candidate with forward score >= c_max is "confident": U2 stays off for that molecule        {.40, inf}
    tau     a tail candidate must score >= tau                        {.40, .50, .60}
    delta   ... and exceed max(best pool score, best channel-top-25 score) by delta            {0, .10}
    k       at most k insertions                                      {1, 3}
    place   inserted at ranks 1..k ("top") or 2..k+1 ("after1")        {"after1"} (rank 1 is the pipeline's own best guess)
A molecule with no forward score for any tail candidate (blind adducts) is never touched. The list stays 25 long (the tail of the stage-2 list is pushed out).
"""

from __future__ import annotations

import itertools
import json
import math
from dataclasses import dataclass


@dataclass(frozen=True)
class Rule:
    gate: float = 0.9
    c_max: float = math.inf
    tau: float = 0.5
    delta: float = 0.0
    k: int = 3
    place: str = "after1"

    def name(self) -> str:
        return f"g{self.gate}_c{self.c_max}_t{self.tau}_d{self.delta}_k{self.k}_{self.place}"


GRID_V1 = [Rule(g, c, t, d, k) for g, c, t, d, k in itertools.product((0.7, 0.9), (0.40, math.inf), (0.40, 0.50, 0.60), (0.0, 0.10), (1, 3))]
# v2 (defined AFTER the v1 half-T result and the half-T diagnostic `u2_diag_T.json`, which showed the truth's median forward score is only ~.31, below v1's tau
# floor of .40; still half T only; both grids and all their half-T results are kept in manifests/u2_T*.csv): lower tau, a negative-to-positive margin over the
# best of the pool and the channel's own top-25, k in {1, 2, 3}, four confidence caps.
GRID_V2 = [Rule(g, c, t, d, k) for g, c, t, d, k in itertools.product((0.7, 0.9), (0.30, 0.40, 0.50, math.inf), (0.25, 0.30, 0.35, 0.40), (-0.05, 0.0, 0.05), (1, 2, 3))]
GRID = GRID_V1


class Context:
    """Label-free per-molecule inputs of the hook: lib_max, the channel's deep list, and forward scores (U1 routed means) for candidates."""

    def __init__(self, lib_max: dict, deep: dict, fwd: dict, base: dict, pc25: dict):
        # base: mid -> pool SMILES (the base list); pc25: mid -> the PIPELINE's own 25-long PubChem list (the deep list is a separate K=200 pass whose
        # first 25 differ from it by numerical noise in ~4% of molecules, so ranks beyond 25 are taken as "deep list minus the pipeline's 25")
        self.lib_max, self.deep, self.fwd, self.base, self.pc25 = lib_max, deep, fwd, base, pc25


class U2Hook:
    def __init__(self, rule: Rule, ctx: Context):
        self.rule, self.ctx = rule, ctx
        self.stats = {"molecules": 0, "gated": 0, "confident_pool": 0, "no_scores": 0, "inserted_molecules": 0, "inserted": 0}

    def __call__(self, mid, final_list, state, S, R):
        r, c = self.rule, self.ctx
        self.stats["molecules"] += 1
        lib_max = c.lib_max.get(mid)
        if lib_max is None or lib_max >= r.gate:
            return final_list
        self.stats["gated"] += 1
        sc = c.fwd.get(mid) or {}
        deep = c.deep.get(mid) or []
        if not sc or not deep:
            self.stats["no_scores"] += 1
            return final_list
        pool = set(c.base.get(mid, []))
        pc25 = set(c.pc25.get(mid, []))
        in_list = set(final_list)
        pool_scores = [sc[x] for x in pool if sc.get(x) is not None]
        pc_scores = [sc[x] for x in pc25 if sc.get(x) is not None]
        pool_best = max(pool_scores) if pool_scores else None
        if pool_best is not None and pool_best >= r.c_max:
            self.stats["confident_pool"] += 1
            return final_list
        ref = max([v for v in (pool_best, max(pc_scores) if pc_scores else None) if v is not None], default=0.0)
        keys_in = {R.sk(x) or x for x in final_list if x and x != "CCO"}
        tail = [(sc[x], i, x) for i, x in enumerate(deep[:200]) if sc.get(x) is not None and x not in in_list and x not in pc25]
        tail.sort(key=lambda t: (-t[0], t[1]))
        pick = []
        for v, _, x in tail:
            if v < r.tau or v < ref + r.delta or len(pick) >= r.k:
                break
            kx = R.sk(x) or x
            if kx in keys_in:
                continue
            keys_in.add(kx)
            pick.append(x)
        if not pick:
            return final_list
        at = 0 if r.place == "top" else min(1, len(final_list))
        out = list(final_list[:at]) + pick + list(final_list[at:])
        self.stats["inserted_molecules"] += 1
        self.stats["inserted"] += len(pick)
        return out[:25]


def rule_to_json(rule: Rule) -> dict:
    d = rule.__dict__.copy()
    d["c_max"] = None if math.isinf(rule.c_max) else rule.c_max
    return d


def rule_from_json(d: dict) -> Rule:
    d = dict(d)
    d["c_max"] = math.inf if d.get("c_max") is None else d["c_max"]
    return Rule(**d)
