# EXP005 report: frozen direct-evidence routing

## Decision

Stop EXP005 after S1. Neither predeclared route passed the combined
retrospective feasibility screen. The protocol therefore closes fresh
development, selection, one-time confirmation, deployment packaging, and the
matched Kaggle comparison. No thresholds, models, candidates, or scientific arms
were changed after reading router outcomes.

## Validated inputs and scope

S0 pinned the frozen EXP003 A/H2 bytes and official scorer, checked the 25-column
schema and raw column-zero `direct_library` contract, validated every reused
feature-cache hash with an available historical hash, and checked the 256 broad,
250 NP, and 512 sealed-confirmation denominators. The broad/NP retrospective
sets are disjoint from the sealed confirmation; it was neither hydrated nor
scored. Recomputed A/H2 controls reproduced the saved metrics within the
protocol's 1e-10 absolute tolerance (the displayed broad CSV's 10-decimal
rounding accounts for the largest observed difference of 4.37e-11).

The sole execution repair was operational, not scientific: the first evaluator
wrongly assumed a three-view draw could not change a route. Because direct
features are recomputed for each view set, a draw-specific route can legitimately
change; the evaluator now preserves each decision and averages identity MRR only
after scoring. The failed attempt remains in the ledger.

## Primary all-view result

| Cohort/regime | A | H2 | G_any | G_top |
| --- | ---: | ---: | ---: | ---: |
| Broad R1, n=256 | .32963 | .33396 | .32963 | .33995 |
| Broad R2, n=256 | .29513 | .32479 | .29513 | .30656 |
| NP R1, n=250 | .84263 | .56108 | .84263 | .82947 |
| NP R2, n=250 | .66728 | .66186 | .66588 | .62057 |

G_any's broad all-view R2 delta versus A was exactly 0.00000, below the required
+0.005. It passed all four NP loss checks but is not promotable. G_top's broad
all-view R2 gain was +0.01143 and its broad R1 delta was +0.01032, but its NP
all-view losses were −0.01315 (R1) and −0.04672 (R2), both beyond the −0.010
veto. Its three-view NP deltas also failed (R1 −0.01509; R2 −0.03474).

The five prescribed three-view draws were evaluated independently and averaged
within canonical identity. They do not rescue either route: broad R2 deltas are
+0.00065 (G_any) and +0.01289 (G_top), while G_top's NP losses remain outside
the tolerance. The complete metrics and descriptive paired intervals are in
[retrospective metrics](../tables/retrospective_metrics.csv) and
[intervals](../tables/retrospective_intervals.csv).

Answer-admitted conditional metrics (which never control promotion), every
source/ion/admitted stratum meeting the prespecified 30-identity minimum, and
an explicitly labelled per-identity A/H2 oracle ceiling are in
[conditional metrics](../tables/answer_admitted_conditional.csv) and
[strata](../tables/retrospective_strata.csv). The oracle is diagnostic only:
it is neither a route nor an eligible arm.

## Route and availability diagnostics

On all-view broad R2, G_any chose A for 202/256 identities and G_top for 49/256;
on NP R2 the analogous A-route counts were 238/250 and 51/250. Thus the stricter
top-evidence rule explains the broad lift, but it sends most NP R2 identities to
H2, including enough losses to trigger the safety veto. Positive direct evidence
was frequently on a wrong candidate: on all-view broad R2, 202 identities had
positive direct support without positive direct evidence for the answer. This is
why the route is not interpreted as a source or identity label. Full route
counts, disagreements, and wins/losses are in
[route diagnostics](../tables/route_diagnostics.csv).

Routing leaves candidate membership untouched. The frozen corrected broad
all-view availability audit therefore remains applicable: 142 source exclusions,
6 true mass-window misses, 14 unusable encoder/view cases, 1 full-pool absence,
2 ranks over 25, 24 ranks 2–25, and 67 rank-1 A hits. The reproduced
cache-level taxonomy is retained in
[cache failure taxonomy](../tables/cache_failure_taxonomy.csv); the source-aware
breakdown above is the authoritative one because candidate-source eligibility is
tested before interpreting a missing candidate as a mass miss.

## Gates and execution outcome

| Gate | G_any | G_top |
| --- | --- | --- |
| Broad all-view R2 gain >= +.005 | Fail (+.00000) | Pass (+.01143) |
| Broad all-view R1 loss >= −.010 | Pass (+.00000) | Pass (+.01032) |
| NP R1/R2, all/three-view losses <= .010 | Pass | Fail (four checks) |
| Advance to fresh development | No | No |

No S2–S5 resources were used: 0 local GPU-hours, 0 Slurm jobs, 0 fresh
predictions, 0 Kaggle notebook runs, and 0 scored submissions. The cache-only
S0/S1 commands, launch/terminal ledger, and final resource accounting are in
[resource receipt](../manifests/resource_receipt.json). A persistent
single-controller Slurm watcher was implemented with a lock, state/event cursor,
and accounting reconciliation, but was not started because no scheduled job was
scientifically authorized after S1.

## Reproduction

```bash
PYTHONPATH="$PWD/experiments/exp005:$PWD" .uv-analogue/bin/python \
  -m casmi_exp005.run --stage preflight --config experiments/exp005/configs/exp005.yaml
PYTHONPATH="$PWD/experiments/exp005:$PWD" .uv-analogue/bin/python \
  -m casmi_exp005.run --stage retrospective --config experiments/exp005/configs/exp005.yaml
```

The final state is recorded in [STATUS.md](../STATUS.md) and the immutable
receipt is [retrospective.json](../manifests/retrospective.json). No remote
backup was configured; the final commit is local only.
