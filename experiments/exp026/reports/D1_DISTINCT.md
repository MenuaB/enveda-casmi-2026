# D1: DISTINCT collision rule on BENCH (B0 lists, reorder-only)

**D1 DOES NOT PASS**: ΔMRR@25 = -0.0009 (95% CI -0.0022 to +0.0000) over 1135 molecules; base 0.3139, rule 0.3130; groups significantly worse: none.

Rank-1 collision groups 15 (32 molecules); resolved by lib_max gap ≥ 0.1: 5; unresolved (unchanged): 10; rows changed: 5; molecules better 0 / worse 2. Evidence is `lib_max` only: A0's neural margin and fragment check have no BENCH run (DECISIONS.md item 10).

| Group | n | ΔMRR@25 | 95% CI | rows changed |
|---|---:|---:|---|---:|
| stratum=ABSENT | 59 | +0.0000 | +0.0000 to +0.0000 | 0 |
| stratum=LIB | 83 | -0.0120 | -0.0301 to +0.0000 | 2 |
| stratum=POOL | 112 | +0.0000 | +0.0000 to +0.0000 | 0 |
| stratum=PUBCHEM | 881 | +0.0000 | +0.0000 to +0.0000 | 0 |
| adduct_group=core | 635 | -0.0016 | -0.0039 to +0.0000 | 2 |
| adduct_group=v7_other | 343 | +0.0000 | +0.0000 to +0.0000 | 0 |
| adduct_group=waterloss_only | 157 | +0.0000 | +0.0000 to +0.0000 | 0 |
