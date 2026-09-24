# EXP005 short report — stopped at retrospective gate

EXP005 evaluated only the two frozen, label-free A/H2 routers on verified EXP004
caches. Neither passed S1, so no fresh cohorts were sampled or predicted, the
EXP004 confirmation remained sealed, and no Kaggle artifacts or submissions were
created.

| Router | Broad all-view R2 − A | NP all-view R1 − A | NP all-view R2 − A | S1 outcome |
| --- | ---: | ---: | ---: | --- |
| G_any | +.00000 | +.00000 | −.00140 | Fail: broad gain < +.005 |
| G_top | +.01143 | −.01315 | −.04672 | Fail: NP losses exceed −.010 |

G_any almost always retained A when direct support existed and yielded no useful
broad all-view lift. G_top improved broad all-view R2 but routed enough
reference-rich NP cases to H2 to fail all four NP safety checks. This is a
negative result under the frozen protocol, not a rationale to tune a threshold.

Full evidence: [REPORT.md](REPORT.md). Metrics and gate receipts:
[retrospective metrics](../tables/retrospective_metrics.csv),
[route diagnostics](../tables/route_diagnostics.csv), and
[S1 manifest](../manifests/retrospective.json).
