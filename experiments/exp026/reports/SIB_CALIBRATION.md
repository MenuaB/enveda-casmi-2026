# SIB calibration (Part C): tau_c, anchors

**tau_c = None** (smallest grid value with BENCH edge precision ≥ 0.6 and ≤ 10% of the visible fixture's molecules connected); usable network: False.

| tau_c | BENCH edges (cos / table) | BENCH edge precision | BENCH connected | visible edges | visible connected | share |
|---:|---:|---:|---:|---:|---:|---:|
| 0.5 | 3838 (3128 / 710) | 0.090 | 887 / 1135 | 435 | 245 / 400 | 0.613 |
| 0.6 | 1913 (1372 / 541) | 0.148 | 768 / 1135 | 199 | 174 / 400 | 0.435 |
| 0.7 | 993 (595 / 398) | 0.222 | 622 / 1135 | 109 | 120 / 400 | 0.300 |
| 0.8 | 596 (303 / 293) | 0.307 | 479 / 1135 | 72 | 80 / 400 | 0.200 |
| 0.9 | 356 (116 / 240) | 0.393 | 339 / 1135 | 38 | 50 / 400 | 0.125 |

Anchors (`lib_max` ≥ 0.9, B0 BENCH lists, one read): 72 of 1135 molecules; rank-1 correct for 31 (precision 0.4305555555555556). The ≥ .9 target is the plan's; if the measured precision is lower, that is recorded and the rule is not changed (DECISIONS.md item 15).
