# EXP027 proxy profile (A0 on the proxy sets)

Public hidden profile (EXP021 / EXP026): rank 1 = 91% of credit, weak band = 67%, no-core adducts .007 of .477.

| set | queries | identities | MRR@25 [95% identity-cluster CI] | rank-1 share | weak-band share | in-list headroom | truth in A0 25 | truth in CAT set |
|---|---|---|---|---|---|---|---|---|
| CAT2 | 224 | 112 | 0.776 [0.717, 0.829] | 0.858 | 0.978 | 0.110 | 1.000 | 1.000 |
| CAT2_SHADOW | 112 | 112 | 0.784 [0.726, 0.840] | 0.854 | 0.977 | 0.114 | 1.000 | 1.000 |
| CAT2_BENCH | 112 | 112 | 0.767 [0.702, 0.825] | 0.861 | 0.979 | 0.107 | 1.000 | 1.000 |
| ABS | 97 | 59 | 0.000 [0.000, 0.000] | n/a | n/a | 0.000 | 0.000 | 0.000 |
| NPX | 250 | 250 | 0.943 [0.918, 0.965] | 0.972 | 0.093 | 0.027 | 0.996 | 0.972 |

## Acceptance on CAT2 (fixed in PLAN Q5)

| check | value | pass |
|---|---|---|
| rank1_share_in_[.75,.97] | 0.858 | yes |
| weak_band_share_>=.50 | 0.978 | yes |
| headroom_>=.02 | 0.110 | yes |

**Proxy accepted as hidden-like: True.**
