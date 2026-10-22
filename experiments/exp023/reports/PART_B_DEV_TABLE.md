### BENCH ABSENT (59; forward-model-clean, timsTOF, drug-like)

One-edit reach ceiling with the true formula and no scorer: NP-database + pool + train-library seeds 2/59; NP databases only (COCONUT / LOTUS / NPAtlas, EXP015's definition) n/a (not run); PubChem seeds (top 2,000 by popularity) 2.

| Variant | run | reached | truth in pool | top-1 | top-10 | top-25 | MRR@25 | MRR@25 (Mirror-clean) | mean pool |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| V1 | V1_r1 | 4 | 1 | 0 | 1 | 1 | 0.002 | 0.000 (n=37) | 0.5 |
| V2 | V2_r1 | 59 | 0 | 0 | 0 | 0 | 0.000 | 0.000 (n=37) | 387.8 |
| V3 | V3_r1 | 59 | 0 | 0 | 0 | 0 | 0.000 | 0.000 (n=37) | 400.0 |
| V4 | V4_r2 | 59 | 1 | 0 | 1 | 1 | 0.003 | 0.000 (n=37) | 528.8 |
| V5 | V5_r1 | 59 | 0 | 0 | 0 | 0 | 0.000 | 0.000 (n=37) | 387.8 |

### C3-time (228; train-library sources, NP-like, post-cutoff structures)

One-edit reach ceiling with the true formula and no scorer: NP-database + pool + train-library seeds 72/228; NP databases only (COCONUT / LOTUS / NPAtlas, EXP015's definition) 26; PubChem seeds (top 2,000 by popularity) 36.

| Variant | run | reached | truth in pool | top-1 | top-10 | top-25 | MRR@25 | MRR@25 (Mirror-clean) | mean pool |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| V1 | V1_r1 | 65 | 52 | 38 | 50 | 52 | 0.187 | 0.206 (n=127) | 3.1 |
| V2 | V2_r1 | 225 | 78 | 50 | 69 | 75 | 0.249 | 0.244 (n=127) | 277.6 |
| V3 | V3_r1 | 228 | 82 | 52 | 72 | 80 | 0.262 | 0.276 (n=127) | 398.3 |
| V4 | V4_r2 | 225 | 101 | 41 | 70 | 81 | 0.223 | 0.216 (n=127) | 460.5 |
| V5 | V5_r1 | 225 | 110 | 57 | 94 | 106 | 0.310 | 0.315 (n=127) | 324.2 |

### C3-absent (344; train-library sources, NP-like, no PubChem record)

One-edit reach ceiling with the true formula and no scorer: NP-database + pool + train-library seeds 176/344; NP databases only (COCONUT / LOTUS / NPAtlas, EXP015's definition) 19; PubChem seeds (top 2,000 by popularity) 33.

| Variant | run | reached | truth in pool | top-1 | top-10 | top-25 | MRR@25 | MRR@25 (Mirror-clean) | mean pool |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| V1 | V1_r1 | 126 | 62 | 53 | 62 | 62 | 0.165 | 0.172 (n=229) | 5.2 |
| V2 | V2_r1 | 340 | 188 | 107 | 170 | 180 | 0.378 | 0.345 (n=229) | 284.1 |
| V3 | V3_r1 | 344 | 193 | 113 | 174 | 186 | 0.390 | 0.369 (n=229) | 396.5 |
| V4 | V4_r1 | 341 | 210 | 93 | 165 | 183 | 0.341 | 0.321 (n=229) | 725.7 |
| V5 | V5_r1 | 341 | 207 | 117 | 189 | 200 | 0.414 | 0.380 (n=229) | 314.4 |

