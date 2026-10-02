# EXP010 correction v1 report

## Terminal result

- Incumbent EXP009 G: **.357** (submission 56675553).
- Original EXP010 C: **.285** (submission 56746372), preserved.
- Corrected C public result: **0.294**.
- Decision: **retain EXP009 G .357 and close EXP010 C scorer recipe**.

## Corrected behavior

- Exposed development replay — G 0.6877; legacy-order C 0.7305; corrected-order C 0.7510; ordering changed 804 rows.
- Exposed confirmation replay — G 0.6656; legacy-order C 0.7009; corrected-order C 0.7123; ordering changed 788 rows.

## Fresh confirmation

- R1: G 0.7286; C 0.7831; delta 0.0545 (95% [0.0350, 0.0741]); identities 512.
- R2: G 0.6598; C 0.7385; delta 0.0787 (95% [0.0590, 0.0988]); identities 512.

## Corrected bottleneck accounting

- Query-regime denominator: 2048; buckets: `{"absent_from_legitimate_catalog": 32, "invalid_query": 4, "mass_filter_loss": 86, "outside_top32": 67, "success": 1716, "supported_top32_rank_error": 6, "unsupported_inside_top32": 137}`.
- G/C/oracle MRR: 0.6953 / 0.7712 / 0.8879.
- The oracle preserves G credit outside movable supported positions and is asserted by the corrected assessment to be no lower than G.

## Provenance and resources

- Model SHA-256: `b50786d027e33b06d133432322434cbf56972ed469d89af7d169945e730354c5`; selected trees: 450.
- Packaged notebook SHA-256: `1e6ded64bc405b338437af6d1ce5624e6c868e195c351d00e7fbde1e057d5380`; private kernel: `menoobedrosian/exp010-c-correction-v1-evidence-ranker`.
- Added H100 use: 5.3792 hours of the 16-hour correction cap; cumulative accounted H100 use: 15.9092 hours. The 1.8564 RTX replay hours are recorded separately.
- Coverage uses the parent full-catalog deployment policy. Query-source-only local structures are a separately reported policy caveat, not treated as independent catalog absence.

```text
306019_0|COMPLETED|00:30:23|billing=8,cpu=8,gres/gpu=1,mem=40G,node=1
306019_0.batch|COMPLETED|00:30:23|cpu=8,gres/gpu=1,mem=40G,node=1
306023_1|COMPLETED|00:26:12|billing=8,cpu=8,gres/gpu=1,mem=40G,node=1
306023_1.batch|COMPLETED|00:26:12|cpu=8,gres/gpu=1,mem=40G,node=1
306023_2|COMPLETED|00:28:02|billing=8,cpu=8,gres/gpu=1,mem=40G,node=1
306023_2.batch|COMPLETED|00:28:02|cpu=8,gres/gpu=1,mem=40G,node=1
306023_3|COMPLETED|00:26:46|billing=8,cpu=8,gres/gpu=1,mem=40G,node=1
306023_3.batch|COMPLETED|00:26:46|cpu=8,gres/gpu=1,mem=40G,node=1
306030_0|COMPLETED|01:12:59|billing=28,cpu=8,gres/gpu:h100=1,gres/gpu=1,mem=48G,node=1
306030_0.batch|COMPLETED|01:12:59|cpu=8,gres/gpu:h100=1,gres/gpu=1,mem=48G,node=1
306030_1|COMPLETED|01:20:53|billing=28,cpu=8,gres/gpu:h100=1,gres/gpu=1,mem=48G,node=1
306030_1.batch|COMPLETED|01:20:53|cpu=8,gres/gpu:h100=1,gres/gpu=1,mem=48G,node=1
306030_2|COMPLETED|01:15:39|billing=28,cpu=8,gres/gpu:h100=1,gres/gpu=1,mem=48G,node=1
306030_2.batch|COMPLETED|01:15:39|cpu=8,gres/gpu:h100=1,gres/gpu=1,mem=48G,node=1
306030_3|COMPLETED|01:33:14|billing=28,cpu=8,gres/gpu:h100=1,gres/gpu=1,mem=48G,node=1
306030_3.batch|COMPLETED|01:33:14|cpu=8,gres/gpu:h100=1,gres/gpu=1,mem=48G,node=1
```
