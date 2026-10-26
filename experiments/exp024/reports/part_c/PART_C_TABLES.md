# EXP024 Part C: paired BENCH v1 contrasts

Molecules 1135; groups {'HAS_H': 555, 'NH4_WL': 416, 'NEG_ONLY': 113, 'OTHER': 51}; Mirror-covered no-[M+H]+ molecules 498.

MRR: {"B0": 0.3139, "B1": 0.316, "B2": 0.3163, "B1W05": 0.3145, "B1W20": 0.3132}; top-1: {"B0": 0.2388, "B1": 0.2414, "B2": 0.2414, "B1W05": 0.2396, "B1W20": 0.2361}

## B1-B0, population CLEAN

| axis | level | n | mrr_a | mrr_b | diff | lo_mol | hi_mol | lo_clu | hi_clu | changed | harm | benefit |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | all | 543 | 0.2486 | 0.2494 | 0.0008 | -0.0011 | 0.0033 | -0.0010 | 0.0033 | 6 | False | False |
| stratum | LIB | 35 | 0.9071 | 0.9057 | -0.0014 | -0.0043 | 0.0000 | -0.0052 | 0.0000 | 1 | False | False |
| stratum | POOL | 26 | 0.6968 | 0.6872 | -0.0096 | -0.0288 | 0.0000 | -0.0263 | 0.0000 | 1 | False | False |
| stratum | PUBCHEM | 445 | 0.1913 | 0.1929 | 0.0016 | -0.0001 | 0.0045 | -0.0001 | 0.0046 | 4 | False | False |
| stratum | ABSENT | 37 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| group | HAS_H | 229 | 0.5241 | 0.5241 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| group | NH4_WL | 251 | 0.0148 | 0.0151 | 0.0002 | -0.0005 | 0.0013 | -0.0005 | 0.0013 | 2 | False | False |
| group | NEG_ONLY | 40 | 0.2812 | 0.2904 | 0.0092 | -0.0150 | 0.0417 | -0.0153 | 0.0417 | 4 | False | False |
| group | OTHER | 23 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| group | NO_H | 314 | 0.0477 | 0.0490 | 0.0014 | -0.0019 | 0.0055 | -0.0018 | 0.0056 | 6 | False | False |
| mirror_covered | covered_no_H | 250 | 0.0559 | 0.0576 | 0.0017 | -0.0023 | 0.0071 | -0.0024 | 0.0069 | 6 | False | False |

<details><summary>stratum x group cells (CLEAN)</summary>

| axis | level | n | mrr_a | mrr_b | diff | lo_mol | hi_mol | lo_clu | hi_clu | changed | harm | benefit |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| stratum_x_group | LIB|HAS_H | 27 | 0.9074 | 0.9074 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum_x_group | LIB|NEG_ONLY | 8 | 0.9062 | 0.9000 | -0.0062 | -0.0187 | 0.0000 | -0.0214 | 0.0000 | 1 | False | False |
| stratum_x_group | POOL|HAS_H | 24 | 0.7132 | 0.7132 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum_x_group | PUBCHEM|HAS_H | 170 | 0.4612 | 0.4612 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum_x_group | PUBCHEM|NH4_WL | 226 | 0.0165 | 0.0167 | 0.0003 | -0.0006 | 0.0014 | -0.0006 | 0.0014 | 2 | False | False |
| stratum_x_group | PUBCHEM|NEG_ONLY | 26 | 0.1154 | 0.1410 | 0.0256 | 0.0000 | 0.0705 | 0.0000 | 0.0705 | 2 | False | False |
| stratum_x_group | PUBCHEM|OTHER | 23 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum_x_group | ABSENT|HAS_H | 8 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum_x_group | ABSENT|NH4_WL | 25 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |

</details>

## B1-B0, population ALL

| axis | level | n | mrr_a | mrr_b | diff | lo_mol | hi_mol | lo_clu | hi_clu | changed | harm | benefit |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | all | 1135 | 0.3139 | 0.3160 | 0.0021 | -0.0007 | 0.0051 | -0.0006 | 0.0052 | 18 | False | False |
| stratum | LIB | 83 | 0.8252 | 0.8367 | 0.0114 | -0.0012 | 0.0301 | -0.0013 | 0.0272 | 3 | False | False |
| stratum | POOL | 112 | 0.7739 | 0.7614 | -0.0125 | -0.0275 | -0.0014 | -0.0257 | -0.0015 | 5 | True | False |
| stratum | PUBCHEM | 881 | 0.2283 | 0.2315 | 0.0032 | 0.0006 | 0.0066 | 0.0006 | 0.0065 | 10 | False | True |
| stratum | ABSENT | 59 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| group | HAS_H | 555 | 0.5657 | 0.5657 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| group | NH4_WL | 416 | 0.0094 | 0.0115 | 0.0021 | -0.0002 | 0.0063 | -0.0002 | 0.0061 | 3 | False | False |
| group | NEG_ONLY | 113 | 0.3401 | 0.3533 | 0.0131 | -0.0110 | 0.0403 | -0.0098 | 0.0414 | 15 | False | False |
| group | OTHER | 51 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| group | NO_H | 580 | 0.0730 | 0.0771 | 0.0040 | -0.0012 | 0.0101 | -0.0013 | 0.0101 | 18 | False | False |
| mirror_covered | covered_no_H | 498 | 0.0830 | 0.0878 | 0.0047 | -0.0015 | 0.0118 | -0.0014 | 0.0117 | 18 | False | False |

<details><summary>stratum x group cells (ALL)</summary>

| axis | level | n | mrr_a | mrr_b | diff | lo_mol | hi_mol | lo_clu | hi_clu | changed | harm | benefit |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| stratum_x_group | LIB|HAS_H | 67 | 0.8171 | 0.8171 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum_x_group | LIB|NEG_ONLY | 16 | 0.8594 | 0.9187 | 0.0594 | -0.0062 | 0.1531 | -0.0067 | 0.1441 | 3 | False | False |
| stratum_x_group | POOL|HAS_H | 88 | 0.7693 | 0.7693 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum_x_group | POOL|NEG_ONLY | 24 | 0.7907 | 0.7323 | -0.0584 | -0.1238 | -0.0093 | -0.0988 | -0.0148 | 5 | True | False |
| stratum_x_group | PUBCHEM|HAS_H | 386 | 0.4961 | 0.4961 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum_x_group | PUBCHEM|NH4_WL | 377 | 0.0104 | 0.0127 | 0.0023 | -0.0002 | 0.0069 | -0.0002 | 0.0069 | 3 | False | False |
| stratum_x_group | PUBCHEM|NEG_ONLY | 69 | 0.0827 | 0.1108 | 0.0280 | 0.0040 | 0.0627 | 0.0039 | 0.0631 | 7 | False | True |
| stratum_x_group | PUBCHEM|OTHER | 49 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum_x_group | ABSENT|HAS_H | 14 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum_x_group | ABSENT|NH4_WL | 39 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |

</details>

## B1-B0, population SEEN

| axis | level | n | mrr_a | mrr_b | diff | lo_mol | hi_mol | lo_clu | hi_clu | changed | harm | benefit |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | all | 592 | 0.3738 | 0.3771 | 0.0032 | -0.0015 | 0.0088 | -0.0017 | 0.0089 | 12 | False | False |
| stratum | LIB | 48 | 0.7655 | 0.7863 | 0.0208 | 0.0000 | 0.0521 | 0.0000 | 0.0431 | 2 | False | False |
| stratum | POOL | 86 | 0.7972 | 0.7838 | -0.0134 | -0.0310 | -0.0008 | -0.0303 | -0.0009 | 4 | True | False |
| stratum | PUBCHEM | 436 | 0.2661 | 0.2708 | 0.0047 | 0.0003 | 0.0111 | 0.0003 | 0.0108 | 6 | False | True |
| stratum | ABSENT | 22 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| group | HAS_H | 326 | 0.5949 | 0.5949 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| group | NH4_WL | 165 | 0.0012 | 0.0061 | 0.0048 | 0.0000 | 0.0145 | 0.0000 | 0.0145 | 1 | False | False |
| group | NEG_ONLY | 73 | 0.3724 | 0.3877 | 0.0153 | -0.0185 | 0.0556 | -0.0168 | 0.0574 | 11 | False | False |
| group | OTHER | 28 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| group | NO_H | 266 | 0.1030 | 0.1102 | 0.0072 | -0.0035 | 0.0196 | -0.0036 | 0.0196 | 12 | False | False |
| mirror_covered | covered_no_H | 248 | 0.1104 | 0.1181 | 0.0077 | -0.0038 | 0.0209 | -0.0039 | 0.0207 | 12 | False | False |

<details><summary>stratum x group cells (SEEN)</summary>

| axis | level | n | mrr_a | mrr_b | diff | lo_mol | hi_mol | lo_clu | hi_clu | changed | harm | benefit |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| stratum_x_group | LIB|HAS_H | 40 | 0.7561 | 0.7561 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum_x_group | LIB|NEG_ONLY | 8 | 0.8125 | 0.9375 | 0.1250 | 0.0000 | 0.3125 | 0.0000 | 0.2500 | 2 | False | False |
| stratum_x_group | POOL|HAS_H | 64 | 0.7904 | 0.7904 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum_x_group | POOL|NEG_ONLY | 22 | 0.8172 | 0.7648 | -0.0524 | -0.1206 | -0.0032 | -0.0941 | -0.0056 | 4 | True | False |
| stratum_x_group | PUBCHEM|HAS_H | 216 | 0.5236 | 0.5236 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum_x_group | PUBCHEM|NH4_WL | 151 | 0.0013 | 0.0066 | 0.0053 | 0.0000 | 0.0159 | 0.0000 | 0.0159 | 1 | False | False |
| stratum_x_group | PUBCHEM|NEG_ONLY | 43 | 0.0630 | 0.0925 | 0.0295 | 0.0006 | 0.0782 | 0.0006 | 0.0775 | 5 | False | True |
| stratum_x_group | PUBCHEM|OTHER | 26 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum_x_group | ABSENT|NH4_WL | 14 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |

</details>

## B2-B0, population CLEAN

| axis | level | n | mrr_a | mrr_b | diff | lo_mol | hi_mol | lo_clu | hi_clu | changed | harm | benefit |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | all | 543 | 0.2486 | 0.2507 | 0.0021 | -0.0007 | 0.0059 | -0.0007 | 0.0059 | 8 | False | False |
| stratum | LIB | 35 | 0.9071 | 0.9048 | -0.0024 | -0.0071 | 0.0000 | -0.0086 | 0.0000 | 1 | False | False |
| stratum | POOL | 26 | 0.6968 | 0.6872 | -0.0096 | -0.0288 | 0.0000 | -0.0263 | 0.0000 | 1 | False | False |
| stratum | PUBCHEM | 445 | 0.1913 | 0.1946 | 0.0033 | 0.0002 | 0.0078 | 0.0002 | 0.0077 | 6 | False | True |
| stratum | ABSENT | 37 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| group | HAS_H | 229 | 0.5241 | 0.5241 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| group | NH4_WL | 251 | 0.0148 | 0.0180 | 0.0031 | -0.0005 | 0.0098 | -0.0005 | 0.0095 | 4 | False | False |
| group | NEG_ONLY | 40 | 0.2812 | 0.2896 | 0.0083 | -0.0167 | 0.0417 | -0.0163 | 0.0407 | 4 | False | False |
| group | OTHER | 23 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| group | NO_H | 314 | 0.0477 | 0.0513 | 0.0036 | -0.0012 | 0.0101 | -0.0013 | 0.0101 | 8 | False | False |
| mirror_covered | covered_no_H | 250 | 0.0559 | 0.0604 | 0.0045 | -0.0016 | 0.0125 | -0.0016 | 0.0126 | 8 | False | False |

<details><summary>stratum x group cells (CLEAN)</summary>

| axis | level | n | mrr_a | mrr_b | diff | lo_mol | hi_mol | lo_clu | hi_clu | changed | harm | benefit |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| stratum_x_group | LIB|HAS_H | 27 | 0.9074 | 0.9074 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum_x_group | LIB|NEG_ONLY | 8 | 0.9062 | 0.8958 | -0.0104 | -0.0312 | 0.0000 | -0.0357 | 0.0000 | 1 | False | False |
| stratum_x_group | POOL|HAS_H | 24 | 0.7132 | 0.7132 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum_x_group | PUBCHEM|HAS_H | 170 | 0.4612 | 0.4612 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum_x_group | PUBCHEM|NH4_WL | 226 | 0.0165 | 0.0200 | 0.0035 | -0.0005 | 0.0105 | -0.0005 | 0.0105 | 4 | False | False |
| stratum_x_group | PUBCHEM|NEG_ONLY | 26 | 0.1154 | 0.1410 | 0.0256 | 0.0000 | 0.0705 | 0.0000 | 0.0705 | 2 | False | False |
| stratum_x_group | PUBCHEM|OTHER | 23 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum_x_group | ABSENT|HAS_H | 8 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum_x_group | ABSENT|NH4_WL | 25 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |

</details>

## B2-B0, population ALL

| axis | level | n | mrr_a | mrr_b | diff | lo_mol | hi_mol | lo_clu | hi_clu | changed | harm | benefit |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | all | 1135 | 0.3139 | 0.3163 | 0.0024 | -0.0003 | 0.0054 | -0.0003 | 0.0053 | 20 | False | False |
| stratum | LIB | 83 | 0.8252 | 0.8363 | 0.0110 | -0.0020 | 0.0301 | -0.0022 | 0.0269 | 3 | False | False |
| stratum | POOL | 112 | 0.7739 | 0.7614 | -0.0125 | -0.0275 | -0.0014 | -0.0257 | -0.0015 | 5 | True | False |
| stratum | PUBCHEM | 881 | 0.2283 | 0.2319 | 0.0036 | 0.0011 | 0.0069 | 0.0011 | 0.0067 | 12 | False | True |
| stratum | ABSENT | 59 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| group | HAS_H | 555 | 0.5657 | 0.5657 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| group | NH4_WL | 416 | 0.0094 | 0.0132 | 0.0038 | -0.0001 | 0.0094 | -0.0002 | 0.0093 | 5 | False | False |
| group | NEG_ONLY | 113 | 0.3401 | 0.3502 | 0.0101 | -0.0112 | 0.0321 | -0.0105 | 0.0333 | 15 | False | False |
| group | OTHER | 51 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| group | NO_H | 580 | 0.0730 | 0.0777 | 0.0047 | -0.0006 | 0.0105 | -0.0005 | 0.0105 | 20 | False | False |
| mirror_covered | covered_no_H | 498 | 0.0830 | 0.0885 | 0.0055 | -0.0006 | 0.0121 | -0.0005 | 0.0122 | 20 | False | False |

<details><summary>stratum x group cells (ALL)</summary>

| axis | level | n | mrr_a | mrr_b | diff | lo_mol | hi_mol | lo_clu | hi_clu | changed | harm | benefit |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| stratum_x_group | LIB|HAS_H | 67 | 0.8171 | 0.8171 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum_x_group | LIB|NEG_ONLY | 16 | 0.8594 | 0.9167 | 0.0573 | -0.0104 | 0.1510 | -0.0111 | 0.1422 | 3 | False | False |
| stratum_x_group | POOL|HAS_H | 88 | 0.7693 | 0.7693 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum_x_group | POOL|NEG_ONLY | 24 | 0.7907 | 0.7323 | -0.0584 | -0.1238 | -0.0093 | -0.0988 | -0.0148 | 5 | True | False |
| stratum_x_group | PUBCHEM|HAS_H | 386 | 0.4961 | 0.4961 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum_x_group | PUBCHEM|NH4_WL | 377 | 0.0104 | 0.0146 | 0.0042 | -0.0002 | 0.0105 | -0.0002 | 0.0103 | 5 | False | False |
| stratum_x_group | PUBCHEM|NEG_ONLY | 69 | 0.0827 | 0.1063 | 0.0236 | 0.0059 | 0.0471 | 0.0056 | 0.0462 | 7 | False | True |
| stratum_x_group | PUBCHEM|OTHER | 49 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum_x_group | ABSENT|HAS_H | 14 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum_x_group | ABSENT|NH4_WL | 39 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |

</details>

## B2-B0, population SEEN

| axis | level | n | mrr_a | mrr_b | diff | lo_mol | hi_mol | lo_clu | hi_clu | changed | harm | benefit |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | all | 592 | 0.3738 | 0.3765 | 0.0027 | -0.0015 | 0.0075 | -0.0017 | 0.0074 | 12 | False | False |
| stratum | LIB | 48 | 0.7655 | 0.7863 | 0.0208 | 0.0000 | 0.0521 | 0.0000 | 0.0431 | 2 | False | False |
| stratum | POOL | 86 | 0.7972 | 0.7838 | -0.0134 | -0.0310 | -0.0008 | -0.0303 | -0.0009 | 4 | True | False |
| stratum | PUBCHEM | 436 | 0.2661 | 0.2701 | 0.0040 | 0.0005 | 0.0091 | 0.0005 | 0.0088 | 6 | False | True |
| stratum | ABSENT | 22 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| group | HAS_H | 326 | 0.5949 | 0.5949 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| group | NH4_WL | 165 | 0.0012 | 0.0061 | 0.0048 | 0.0000 | 0.0145 | 0.0000 | 0.0145 | 1 | False | False |
| group | NEG_ONLY | 73 | 0.3724 | 0.3834 | 0.0110 | -0.0191 | 0.0421 | -0.0169 | 0.0423 | 11 | False | False |
| group | OTHER | 28 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| group | NO_H | 266 | 0.1030 | 0.1090 | 0.0060 | -0.0036 | 0.0164 | -0.0036 | 0.0166 | 12 | False | False |
| mirror_covered | covered_no_H | 248 | 0.1104 | 0.1169 | 0.0065 | -0.0038 | 0.0179 | -0.0038 | 0.0176 | 12 | False | False |

<details><summary>stratum x group cells (SEEN)</summary>

| axis | level | n | mrr_a | mrr_b | diff | lo_mol | hi_mol | lo_clu | hi_clu | changed | harm | benefit |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| stratum_x_group | LIB|HAS_H | 40 | 0.7561 | 0.7561 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum_x_group | LIB|NEG_ONLY | 8 | 0.8125 | 0.9375 | 0.1250 | 0.0000 | 0.3125 | 0.0000 | 0.2500 | 2 | False | False |
| stratum_x_group | POOL|HAS_H | 64 | 0.7904 | 0.7904 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum_x_group | POOL|NEG_ONLY | 22 | 0.8172 | 0.7648 | -0.0524 | -0.1206 | -0.0032 | -0.0941 | -0.0056 | 4 | True | False |
| stratum_x_group | PUBCHEM|HAS_H | 216 | 0.5236 | 0.5236 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum_x_group | PUBCHEM|NH4_WL | 151 | 0.0013 | 0.0066 | 0.0053 | 0.0000 | 0.0159 | 0.0000 | 0.0159 | 1 | False | False |
| stratum_x_group | PUBCHEM|NEG_ONLY | 43 | 0.0630 | 0.0853 | 0.0223 | 0.0031 | 0.0489 | 0.0029 | 0.0483 | 5 | False | True |
| stratum_x_group | PUBCHEM|OTHER | 26 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum_x_group | ABSENT|NH4_WL | 14 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |

</details>

## B2-B1, population CLEAN

| axis | level | n | mrr_a | mrr_b | diff | lo_mol | hi_mol | lo_clu | hi_clu | changed | harm | benefit |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | all | 543 | 0.2494 | 0.2507 | 0.0013 | -0.0002 | 0.0040 | -0.0002 | 0.0041 | 4 | False | False |
| stratum | LIB | 35 | 0.9057 | 0.9048 | -0.0010 | -0.0029 | 0.0000 | -0.0034 | 0.0000 | 1 | False | False |
| stratum | POOL | 26 | 0.6872 | 0.6872 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum | PUBCHEM | 445 | 0.1929 | 0.1946 | 0.0016 | -0.0001 | 0.0049 | -0.0001 | 0.0050 | 3 | False | False |
| stratum | ABSENT | 37 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| group | HAS_H | 229 | 0.5241 | 0.5241 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| group | NH4_WL | 251 | 0.0151 | 0.0180 | 0.0029 | -0.0002 | 0.0088 | -0.0002 | 0.0088 | 3 | False | False |
| group | NEG_ONLY | 40 | 0.2904 | 0.2896 | -0.0008 | -0.0025 | 0.0000 | -0.0026 | 0.0000 | 1 | False | False |
| group | OTHER | 23 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| group | NO_H | 314 | 0.0490 | 0.0513 | 0.0022 | -0.0003 | 0.0069 | -0.0003 | 0.0071 | 4 | False | False |
| mirror_covered | covered_no_H | 250 | 0.0576 | 0.0604 | 0.0028 | -0.0004 | 0.0086 | -0.0004 | 0.0087 | 4 | False | False |

<details><summary>stratum x group cells (CLEAN)</summary>

| axis | level | n | mrr_a | mrr_b | diff | lo_mol | hi_mol | lo_clu | hi_clu | changed | harm | benefit |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| stratum_x_group | LIB|HAS_H | 27 | 0.9074 | 0.9074 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum_x_group | LIB|NEG_ONLY | 8 | 0.9000 | 0.8958 | -0.0042 | -0.0125 | 0.0000 | -0.0143 | 0.0000 | 1 | False | False |
| stratum_x_group | POOL|HAS_H | 24 | 0.7132 | 0.7132 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum_x_group | PUBCHEM|HAS_H | 170 | 0.4612 | 0.4612 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum_x_group | PUBCHEM|NH4_WL | 226 | 0.0167 | 0.0200 | 0.0032 | -0.0002 | 0.0096 | -0.0002 | 0.0097 | 3 | False | False |
| stratum_x_group | PUBCHEM|NEG_ONLY | 26 | 0.1410 | 0.1410 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum_x_group | PUBCHEM|OTHER | 23 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum_x_group | ABSENT|HAS_H | 8 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum_x_group | ABSENT|NH4_WL | 25 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |

</details>

## B2-B1, population ALL

| axis | level | n | mrr_a | mrr_b | diff | lo_mol | hi_mol | lo_clu | hi_clu | changed | harm | benefit |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | all | 1135 | 0.3160 | 0.3163 | 0.0003 | -0.0011 | 0.0020 | -0.0011 | 0.0019 | 8 | False | False |
| stratum | LIB | 83 | 0.8367 | 0.8363 | -0.0004 | -0.0012 | 0.0000 | -0.0014 | 0.0000 | 1 | False | False |
| stratum | POOL | 112 | 0.7614 | 0.7614 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum | PUBCHEM | 881 | 0.2315 | 0.2319 | 0.0005 | -0.0013 | 0.0026 | -0.0014 | 0.0026 | 7 | False | False |
| stratum | ABSENT | 59 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| group | HAS_H | 555 | 0.5657 | 0.5657 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| group | NH4_WL | 416 | 0.0115 | 0.0132 | 0.0017 | -0.0001 | 0.0052 | -0.0001 | 0.0054 | 3 | False | False |
| group | NEG_ONLY | 113 | 0.3533 | 0.3502 | -0.0030 | -0.0131 | 0.0032 | -0.0139 | 0.0032 | 5 | False | False |
| group | OTHER | 51 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| group | NO_H | 580 | 0.0771 | 0.0777 | 0.0007 | -0.0021 | 0.0039 | -0.0021 | 0.0039 | 8 | False | False |
| mirror_covered | covered_no_H | 498 | 0.0878 | 0.0885 | 0.0008 | -0.0024 | 0.0044 | -0.0025 | 0.0044 | 8 | False | False |

<details><summary>stratum x group cells (ALL)</summary>

| axis | level | n | mrr_a | mrr_b | diff | lo_mol | hi_mol | lo_clu | hi_clu | changed | harm | benefit |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| stratum_x_group | LIB|HAS_H | 67 | 0.8171 | 0.8171 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum_x_group | LIB|NEG_ONLY | 16 | 0.9187 | 0.9167 | -0.0021 | -0.0063 | 0.0000 | -0.0067 | 0.0000 | 1 | False | False |
| stratum_x_group | POOL|HAS_H | 88 | 0.7693 | 0.7693 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum_x_group | POOL|NEG_ONLY | 24 | 0.7323 | 0.7323 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum_x_group | PUBCHEM|HAS_H | 386 | 0.4961 | 0.4961 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum_x_group | PUBCHEM|NH4_WL | 377 | 0.0127 | 0.0146 | 0.0019 | -0.0001 | 0.0057 | -0.0001 | 0.0058 | 3 | False | False |
| stratum_x_group | PUBCHEM|NEG_ONLY | 69 | 0.1108 | 0.1063 | -0.0045 | -0.0210 | 0.0055 | -0.0211 | 0.0054 | 4 | False | False |
| stratum_x_group | PUBCHEM|OTHER | 49 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum_x_group | ABSENT|HAS_H | 14 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum_x_group | ABSENT|NH4_WL | 39 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |

</details>

## B2-B1, population SEEN

| axis | level | n | mrr_a | mrr_b | diff | lo_mol | hi_mol | lo_clu | hi_clu | changed | harm | benefit |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | all | 592 | 0.3771 | 0.3765 | -0.0005 | -0.0025 | 0.0006 | -0.0025 | 0.0006 | 4 | False | False |
| stratum | LIB | 48 | 0.7863 | 0.7863 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum | POOL | 86 | 0.7838 | 0.7838 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum | PUBCHEM | 436 | 0.2708 | 0.2701 | -0.0007 | -0.0034 | 0.0009 | -0.0033 | 0.0009 | 4 | False | False |
| stratum | ABSENT | 22 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| group | HAS_H | 326 | 0.5949 | 0.5949 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| group | NH4_WL | 165 | 0.0061 | 0.0061 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| group | NEG_ONLY | 73 | 0.3877 | 0.3834 | -0.0042 | -0.0202 | 0.0052 | -0.0211 | 0.0053 | 4 | False | False |
| group | OTHER | 28 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| group | NO_H | 266 | 0.1102 | 0.1090 | -0.0012 | -0.0053 | 0.0014 | -0.0056 | 0.0014 | 4 | False | False |
| mirror_covered | covered_no_H | 248 | 0.1181 | 0.1169 | -0.0012 | -0.0060 | 0.0015 | -0.0061 | 0.0015 | 4 | False | False |

<details><summary>stratum x group cells (SEEN)</summary>

| axis | level | n | mrr_a | mrr_b | diff | lo_mol | hi_mol | lo_clu | hi_clu | changed | harm | benefit |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| stratum_x_group | LIB|HAS_H | 40 | 0.7561 | 0.7561 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum_x_group | LIB|NEG_ONLY | 8 | 0.9375 | 0.9375 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum_x_group | POOL|HAS_H | 64 | 0.7904 | 0.7904 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum_x_group | POOL|NEG_ONLY | 22 | 0.7648 | 0.7648 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum_x_group | PUBCHEM|HAS_H | 216 | 0.5236 | 0.5236 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum_x_group | PUBCHEM|NH4_WL | 151 | 0.0066 | 0.0066 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum_x_group | PUBCHEM|NEG_ONLY | 43 | 0.0925 | 0.0853 | -0.0072 | -0.0338 | 0.0089 | -0.0337 | 0.0087 | 4 | False | False |
| stratum_x_group | PUBCHEM|OTHER | 26 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum_x_group | ABSENT|NH4_WL | 14 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |

</details>

## B1W05-B1, population CLEAN

| axis | level | n | mrr_a | mrr_b | diff | lo_mol | hi_mol | lo_clu | hi_clu | changed | harm | benefit |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | all | 543 | 0.2494 | 0.2498 | 0.0004 | -0.0001 | 0.0014 | -0.0001 | 0.0014 | 2 | False | False |
| stratum | LIB | 35 | 0.9057 | 0.9057 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum | POOL | 26 | 0.6872 | 0.6968 | 0.0096 | 0.0000 | 0.0288 | 0.0000 | 0.0263 | 1 | False | False |
| stratum | PUBCHEM | 445 | 0.1929 | 0.1929 | -0.0001 | -0.0002 | 0.0000 | -0.0002 | 0.0000 | 1 | False | False |
| stratum | ABSENT | 37 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| group | HAS_H | 229 | 0.5241 | 0.5241 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| group | NH4_WL | 251 | 0.0151 | 0.0150 | -0.0001 | -0.0003 | 0.0000 | -0.0003 | 0.0000 | 1 | False | False |
| group | NEG_ONLY | 40 | 0.2904 | 0.2967 | 0.0063 | 0.0000 | 0.0187 | 0.0000 | 0.0192 | 1 | False | False |
| group | OTHER | 23 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| group | NO_H | 314 | 0.0490 | 0.0498 | 0.0007 | -0.0002 | 0.0024 | -0.0002 | 0.0024 | 2 | False | False |
| mirror_covered | covered_no_H | 250 | 0.0576 | 0.0585 | 0.0009 | -0.0003 | 0.0030 | -0.0003 | 0.0031 | 2 | False | False |

<details><summary>stratum x group cells (CLEAN)</summary>

| axis | level | n | mrr_a | mrr_b | diff | lo_mol | hi_mol | lo_clu | hi_clu | changed | harm | benefit |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| stratum_x_group | LIB|HAS_H | 27 | 0.9074 | 0.9074 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum_x_group | LIB|NEG_ONLY | 8 | 0.9000 | 0.9000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum_x_group | POOL|HAS_H | 24 | 0.7132 | 0.7132 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum_x_group | PUBCHEM|HAS_H | 170 | 0.4612 | 0.4612 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum_x_group | PUBCHEM|NH4_WL | 226 | 0.0167 | 0.0166 | -0.0001 | -0.0003 | 0.0000 | -0.0003 | 0.0000 | 1 | False | False |
| stratum_x_group | PUBCHEM|NEG_ONLY | 26 | 0.1410 | 0.1410 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum_x_group | PUBCHEM|OTHER | 23 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum_x_group | ABSENT|HAS_H | 8 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum_x_group | ABSENT|NH4_WL | 25 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |

</details>

## B1W05-B1, population ALL

| axis | level | n | mrr_a | mrr_b | diff | lo_mol | hi_mol | lo_clu | hi_clu | changed | harm | benefit |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | all | 1135 | 0.3160 | 0.3145 | -0.0015 | -0.0038 | 0.0002 | -0.0038 | 0.0002 | 8 | False | False |
| stratum | LIB | 83 | 0.8367 | 0.8367 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum | POOL | 112 | 0.7614 | 0.7636 | 0.0022 | 0.0000 | 0.0067 | 0.0000 | 0.0072 | 1 | False | False |
| stratum | PUBCHEM | 881 | 0.2315 | 0.2293 | -0.0022 | -0.0051 | -0.0001 | -0.0051 | -0.0001 | 7 | True | False |
| stratum | ABSENT | 59 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| group | HAS_H | 555 | 0.5657 | 0.5657 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| group | NH4_WL | 416 | 0.0115 | 0.0095 | -0.0020 | -0.0059 | 0.0000 | -0.0059 | 0.0000 | 2 | False | False |
| group | NEG_ONLY | 113 | 0.3533 | 0.3459 | -0.0073 | -0.0252 | 0.0046 | -0.0260 | 0.0045 | 6 | False | False |
| group | OTHER | 51 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| group | NO_H | 580 | 0.0771 | 0.0742 | -0.0028 | -0.0074 | 0.0004 | -0.0074 | 0.0005 | 8 | False | False |
| mirror_covered | covered_no_H | 498 | 0.0878 | 0.0844 | -0.0033 | -0.0086 | 0.0005 | -0.0086 | 0.0005 | 8 | False | False |

<details><summary>stratum x group cells (ALL)</summary>

| axis | level | n | mrr_a | mrr_b | diff | lo_mol | hi_mol | lo_clu | hi_clu | changed | harm | benefit |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| stratum_x_group | LIB|HAS_H | 67 | 0.8171 | 0.8171 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum_x_group | LIB|NEG_ONLY | 16 | 0.9187 | 0.9187 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum_x_group | POOL|HAS_H | 88 | 0.7693 | 0.7693 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum_x_group | POOL|NEG_ONLY | 24 | 0.7323 | 0.7427 | 0.0104 | 0.0000 | 0.0312 | 0.0000 | 0.0375 | 1 | False | False |
| stratum_x_group | PUBCHEM|HAS_H | 386 | 0.4961 | 0.4961 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum_x_group | PUBCHEM|NH4_WL | 377 | 0.0127 | 0.0105 | -0.0022 | -0.0065 | 0.0000 | -0.0065 | 0.0000 | 2 | False | False |
| stratum_x_group | PUBCHEM|NEG_ONLY | 69 | 0.1108 | 0.0952 | -0.0156 | -0.0430 | 0.0001 | -0.0439 | 0.0002 | 5 | False | False |
| stratum_x_group | PUBCHEM|OTHER | 49 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum_x_group | ABSENT|HAS_H | 14 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum_x_group | ABSENT|NH4_WL | 39 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |

</details>

## B1W05-B1, population SEEN

| axis | level | n | mrr_a | mrr_b | diff | lo_mol | hi_mol | lo_clu | hi_clu | changed | harm | benefit |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | all | 592 | 0.3771 | 0.3739 | -0.0032 | -0.0075 | -0.0001 | -0.0076 | -0.0001 | 6 | True | False |
| stratum | LIB | 48 | 0.7863 | 0.7863 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum | POOL | 86 | 0.7838 | 0.7838 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum | PUBCHEM | 436 | 0.2708 | 0.2665 | -0.0043 | -0.0103 | -0.0001 | -0.0101 | -0.0001 | 6 | True | False |
| stratum | ABSENT | 22 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| group | HAS_H | 326 | 0.5949 | 0.5949 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| group | NH4_WL | 165 | 0.0061 | 0.0012 | -0.0048 | -0.0145 | 0.0000 | -0.0145 | 0.0000 | 1 | False | False |
| group | NEG_ONLY | 73 | 0.3877 | 0.3729 | -0.0147 | -0.0411 | 0.0001 | -0.0437 | 0.0002 | 5 | False | False |
| group | OTHER | 28 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| group | NO_H | 266 | 0.1102 | 0.1031 | -0.0071 | -0.0167 | -0.0002 | -0.0169 | -0.0003 | 6 | True | False |
| mirror_covered | covered_no_H | 248 | 0.1181 | 0.1106 | -0.0076 | -0.0178 | -0.0003 | -0.0179 | -0.0002 | 6 | True | False |

<details><summary>stratum x group cells (SEEN)</summary>

| axis | level | n | mrr_a | mrr_b | diff | lo_mol | hi_mol | lo_clu | hi_clu | changed | harm | benefit |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| stratum_x_group | LIB|HAS_H | 40 | 0.7561 | 0.7561 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum_x_group | LIB|NEG_ONLY | 8 | 0.9375 | 0.9375 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum_x_group | POOL|HAS_H | 64 | 0.7904 | 0.7904 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum_x_group | POOL|NEG_ONLY | 22 | 0.7648 | 0.7648 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum_x_group | PUBCHEM|HAS_H | 216 | 0.5236 | 0.5236 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum_x_group | PUBCHEM|NH4_WL | 151 | 0.0066 | 0.0013 | -0.0053 | -0.0159 | 0.0000 | -0.0159 | 0.0000 | 1 | False | False |
| stratum_x_group | PUBCHEM|NEG_ONLY | 43 | 0.0925 | 0.0674 | -0.0250 | -0.0684 | 0.0003 | -0.0682 | 0.0002 | 5 | False | False |
| stratum_x_group | PUBCHEM|OTHER | 26 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum_x_group | ABSENT|NH4_WL | 14 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |

</details>

## B1W20-B1, population CLEAN

| axis | level | n | mrr_a | mrr_b | diff | lo_mol | hi_mol | lo_clu | hi_clu | changed | harm | benefit |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | all | 543 | 0.2494 | 0.2483 | -0.0011 | -0.0049 | 0.0027 | -0.0052 | 0.0030 | 9 | False | False |
| stratum | LIB | 35 | 0.9057 | 0.8740 | -0.0317 | -0.0745 | 0.0000 | -0.0791 | 0.0000 | 3 | False | False |
| stratum | POOL | 26 | 0.6872 | 0.6872 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum | PUBCHEM | 445 | 0.1929 | 0.1940 | 0.0011 | -0.0015 | 0.0049 | -0.0015 | 0.0049 | 6 | False | False |
| stratum | ABSENT | 37 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| group | HAS_H | 229 | 0.5241 | 0.5241 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| group | NH4_WL | 251 | 0.0151 | 0.0171 | 0.0020 | -0.0020 | 0.0083 | -0.0020 | 0.0083 | 4 | False | False |
| group | NEG_ONLY | 40 | 0.2904 | 0.2627 | -0.0277 | -0.0667 | 0.0029 | -0.0667 | 0.0030 | 5 | False | False |
| group | OTHER | 23 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| group | NO_H | 314 | 0.0490 | 0.0471 | -0.0019 | -0.0083 | 0.0048 | -0.0090 | 0.0050 | 9 | False | False |
| mirror_covered | covered_no_H | 250 | 0.0576 | 0.0552 | -0.0024 | -0.0104 | 0.0057 | -0.0113 | 0.0063 | 9 | False | False |

<details><summary>stratum x group cells (CLEAN)</summary>

| axis | level | n | mrr_a | mrr_b | diff | lo_mol | hi_mol | lo_clu | hi_clu | changed | harm | benefit |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| stratum_x_group | LIB|HAS_H | 27 | 0.9074 | 0.9074 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum_x_group | LIB|NEG_ONLY | 8 | 0.9000 | 0.7614 | -0.1386 | -0.3125 | -0.0136 | -0.2636 | -0.0156 | 3 | True | False |
| stratum_x_group | POOL|HAS_H | 24 | 0.7132 | 0.7132 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum_x_group | PUBCHEM|HAS_H | 170 | 0.4612 | 0.4612 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum_x_group | PUBCHEM|NH4_WL | 226 | 0.0167 | 0.0190 | 0.0022 | -0.0022 | 0.0092 | -0.0022 | 0.0093 | 4 | False | False |
| stratum_x_group | PUBCHEM|NEG_ONLY | 26 | 0.1410 | 0.1410 | -0.0000 | -0.0192 | 0.0192 | -0.0192 | 0.0192 | 2 | False | False |
| stratum_x_group | PUBCHEM|OTHER | 23 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum_x_group | ABSENT|HAS_H | 8 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum_x_group | ABSENT|NH4_WL | 25 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |

</details>

## B1W20-B1, population ALL

| axis | level | n | mrr_a | mrr_b | diff | lo_mol | hi_mol | lo_clu | hi_clu | changed | harm | benefit |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | all | 1135 | 0.3160 | 0.3132 | -0.0028 | -0.0056 | -0.0003 | -0.0058 | -0.0001 | 20 | True | False |
| stratum | LIB | 83 | 0.8367 | 0.8173 | -0.0194 | -0.0422 | -0.0013 | -0.0423 | -0.0013 | 4 | True | False |
| stratum | POOL | 112 | 0.7614 | 0.7486 | -0.0128 | -0.0304 | 0.0004 | -0.0292 | 0.0005 | 5 | False | False |
| stratum | PUBCHEM | 881 | 0.2315 | 0.2313 | -0.0001 | -0.0024 | 0.0022 | -0.0024 | 0.0021 | 11 | False | False |
| stratum | ABSENT | 59 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| group | HAS_H | 555 | 0.5657 | 0.5657 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| group | NH4_WL | 416 | 0.0115 | 0.0127 | 0.0012 | -0.0012 | 0.0050 | -0.0012 | 0.0051 | 4 | False | False |
| group | NEG_ONLY | 113 | 0.3533 | 0.3209 | -0.0324 | -0.0581 | -0.0110 | -0.0562 | -0.0106 | 16 | True | False |
| group | OTHER | 51 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| group | NO_H | 580 | 0.0771 | 0.0716 | -0.0054 | -0.0110 | -0.0002 | -0.0111 | -0.0001 | 20 | True | False |
| mirror_covered | covered_no_H | 498 | 0.0878 | 0.0814 | -0.0063 | -0.0129 | -0.0002 | -0.0128 | -0.0002 | 20 | True | False |

<details><summary>stratum x group cells (ALL)</summary>

| axis | level | n | mrr_a | mrr_b | diff | lo_mol | hi_mol | lo_clu | hi_clu | changed | harm | benefit |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| stratum_x_group | LIB|HAS_H | 67 | 0.8171 | 0.8171 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum_x_group | LIB|NEG_ONLY | 16 | 0.9187 | 0.8182 | -0.1006 | -0.2011 | -0.0136 | -0.1943 | -0.0128 | 4 | True | False |
| stratum_x_group | POOL|HAS_H | 88 | 0.7693 | 0.7693 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum_x_group | POOL|NEG_ONLY | 24 | 0.7323 | 0.6726 | -0.0597 | -0.1250 | 0.0028 | -0.1310 | 0.0019 | 5 | False | False |
| stratum_x_group | PUBCHEM|HAS_H | 386 | 0.4961 | 0.4961 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum_x_group | PUBCHEM|NH4_WL | 377 | 0.0127 | 0.0140 | 0.0013 | -0.0013 | 0.0053 | -0.0013 | 0.0055 | 4 | False | False |
| stratum_x_group | PUBCHEM|NEG_ONLY | 69 | 0.1108 | 0.1019 | -0.0089 | -0.0323 | 0.0068 | -0.0326 | 0.0069 | 7 | False | False |
| stratum_x_group | PUBCHEM|OTHER | 49 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum_x_group | ABSENT|HAS_H | 14 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum_x_group | ABSENT|NH4_WL | 39 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |

</details>

## B1W20-B1, population SEEN

| axis | level | n | mrr_a | mrr_b | diff | lo_mol | hi_mol | lo_clu | hi_clu | changed | harm | benefit |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | all | 592 | 0.3771 | 0.3728 | -0.0043 | -0.0088 | -0.0007 | -0.0086 | -0.0008 | 11 | True | False |
| stratum | LIB | 48 | 0.7863 | 0.7759 | -0.0104 | -0.0312 | 0.0000 | -0.0366 | 0.0000 | 1 | False | False |
| stratum | POOL | 86 | 0.7838 | 0.7672 | -0.0167 | -0.0397 | 0.0006 | -0.0373 | 0.0008 | 5 | False | False |
| stratum | PUBCHEM | 436 | 0.2708 | 0.2694 | -0.0014 | -0.0049 | 0.0006 | -0.0049 | 0.0006 | 5 | False | False |
| stratum | ABSENT | 22 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| group | HAS_H | 326 | 0.5949 | 0.5949 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| group | NH4_WL | 165 | 0.0061 | 0.0061 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| group | NEG_ONLY | 73 | 0.3877 | 0.3528 | -0.0349 | -0.0682 | -0.0066 | -0.0674 | -0.0071 | 11 | True | False |
| group | OTHER | 28 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| group | NO_H | 266 | 0.1102 | 0.1006 | -0.0096 | -0.0192 | -0.0017 | -0.0191 | -0.0017 | 11 | True | False |
| mirror_covered | covered_no_H | 248 | 0.1181 | 0.1079 | -0.0103 | -0.0207 | -0.0019 | -0.0205 | -0.0018 | 11 | True | False |

<details><summary>stratum x group cells (SEEN)</summary>

| axis | level | n | mrr_a | mrr_b | diff | lo_mol | hi_mol | lo_clu | hi_clu | changed | harm | benefit |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| stratum_x_group | LIB|HAS_H | 40 | 0.7561 | 0.7561 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum_x_group | LIB|NEG_ONLY | 8 | 0.9375 | 0.8750 | -0.0625 | -0.1875 | 0.0000 | -0.2143 | 0.0000 | 1 | False | False |
| stratum_x_group | POOL|HAS_H | 64 | 0.7904 | 0.7904 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum_x_group | POOL|NEG_ONLY | 22 | 0.7648 | 0.6996 | -0.0651 | -0.1364 | 0.0023 | -0.1471 | 0.0021 | 5 | False | False |
| stratum_x_group | PUBCHEM|HAS_H | 216 | 0.5236 | 0.5236 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum_x_group | PUBCHEM|NH4_WL | 151 | 0.0066 | 0.0066 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum_x_group | PUBCHEM|NEG_ONLY | 43 | 0.0925 | 0.0782 | -0.0143 | -0.0492 | 0.0063 | -0.0500 | 0.0064 | 5 | False | False |
| stratum_x_group | PUBCHEM|OTHER | 26 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum_x_group | ABSENT|NH4_WL | 14 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |

</details>

## B1W05-B0, population CLEAN

| axis | level | n | mrr_a | mrr_b | diff | lo_mol | hi_mol | lo_clu | hi_clu | changed | harm | benefit |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | all | 543 | 0.2486 | 0.2498 | 0.0012 | -0.0002 | 0.0036 | -0.0002 | 0.0036 | 6 | False | False |
| stratum | LIB | 35 | 0.9071 | 0.9057 | -0.0014 | -0.0043 | 0.0000 | -0.0052 | 0.0000 | 1 | False | False |
| stratum | POOL | 26 | 0.6968 | 0.6968 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum | PUBCHEM | 445 | 0.1913 | 0.1929 | 0.0016 | -0.0002 | 0.0044 | -0.0002 | 0.0045 | 5 | False | False |
| stratum | ABSENT | 37 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| group | HAS_H | 229 | 0.5241 | 0.5241 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| group | NH4_WL | 251 | 0.0148 | 0.0150 | 0.0002 | -0.0006 | 0.0012 | -0.0006 | 0.0013 | 3 | False | False |
| group | NEG_ONLY | 40 | 0.2812 | 0.2967 | 0.0154 | -0.0025 | 0.0458 | -0.0025 | 0.0457 | 3 | False | False |
| group | OTHER | 23 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| group | NO_H | 314 | 0.0477 | 0.0498 | 0.0021 | -0.0004 | 0.0061 | -0.0004 | 0.0061 | 6 | False | False |
| mirror_covered | covered_no_H | 250 | 0.0559 | 0.0585 | 0.0026 | -0.0005 | 0.0075 | -0.0005 | 0.0075 | 6 | False | False |

<details><summary>stratum x group cells (CLEAN)</summary>

| axis | level | n | mrr_a | mrr_b | diff | lo_mol | hi_mol | lo_clu | hi_clu | changed | harm | benefit |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| stratum_x_group | LIB|HAS_H | 27 | 0.9074 | 0.9074 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum_x_group | LIB|NEG_ONLY | 8 | 0.9062 | 0.9000 | -0.0062 | -0.0187 | 0.0000 | -0.0214 | 0.0000 | 1 | False | False |
| stratum_x_group | POOL|HAS_H | 24 | 0.7132 | 0.7132 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum_x_group | PUBCHEM|HAS_H | 170 | 0.4612 | 0.4612 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum_x_group | PUBCHEM|NH4_WL | 226 | 0.0165 | 0.0166 | 0.0002 | -0.0007 | 0.0013 | -0.0007 | 0.0014 | 3 | False | False |
| stratum_x_group | PUBCHEM|NEG_ONLY | 26 | 0.1154 | 0.1410 | 0.0256 | 0.0000 | 0.0705 | 0.0000 | 0.0705 | 2 | False | False |
| stratum_x_group | PUBCHEM|OTHER | 23 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum_x_group | ABSENT|HAS_H | 8 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum_x_group | ABSENT|NH4_WL | 25 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |

</details>

## B1W05-B0, population ALL

| axis | level | n | mrr_a | mrr_b | diff | lo_mol | hi_mol | lo_clu | hi_clu | changed | harm | benefit |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | all | 1135 | 0.3139 | 0.3145 | 0.0006 | -0.0013 | 0.0026 | -0.0013 | 0.0026 | 15 | False | False |
| stratum | LIB | 83 | 0.8252 | 0.8367 | 0.0114 | -0.0012 | 0.0301 | -0.0013 | 0.0272 | 3 | False | False |
| stratum | POOL | 112 | 0.7739 | 0.7636 | -0.0103 | -0.0243 | -0.0006 | -0.0233 | -0.0007 | 4 | True | False |
| stratum | PUBCHEM | 881 | 0.2283 | 0.2293 | 0.0010 | 0.0001 | 0.0025 | 0.0001 | 0.0025 | 8 | False | True |
| stratum | ABSENT | 59 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| group | HAS_H | 555 | 0.5657 | 0.5657 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| group | NH4_WL | 416 | 0.0094 | 0.0095 | 0.0001 | -0.0004 | 0.0008 | -0.0004 | 0.0008 | 3 | False | False |
| group | NEG_ONLY | 113 | 0.3401 | 0.3459 | 0.0058 | -0.0134 | 0.0255 | -0.0127 | 0.0260 | 12 | False | False |
| group | OTHER | 51 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| group | NO_H | 580 | 0.0730 | 0.0742 | 0.0012 | -0.0027 | 0.0052 | -0.0025 | 0.0050 | 15 | False | False |
| mirror_covered | covered_no_H | 498 | 0.0830 | 0.0844 | 0.0014 | -0.0031 | 0.0058 | -0.0028 | 0.0059 | 15 | False | False |

<details><summary>stratum x group cells (ALL)</summary>

| axis | level | n | mrr_a | mrr_b | diff | lo_mol | hi_mol | lo_clu | hi_clu | changed | harm | benefit |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| stratum_x_group | LIB|HAS_H | 67 | 0.8171 | 0.8171 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum_x_group | LIB|NEG_ONLY | 16 | 0.8594 | 0.9187 | 0.0594 | -0.0062 | 0.1531 | -0.0067 | 0.1441 | 3 | False | False |
| stratum_x_group | POOL|HAS_H | 88 | 0.7693 | 0.7693 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum_x_group | POOL|NEG_ONLY | 24 | 0.7907 | 0.7427 | -0.0480 | -0.1105 | -0.0029 | -0.0870 | -0.0046 | 4 | True | False |
| stratum_x_group | PUBCHEM|HAS_H | 386 | 0.4961 | 0.4961 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum_x_group | PUBCHEM|NH4_WL | 377 | 0.0104 | 0.0105 | 0.0001 | -0.0004 | 0.0009 | -0.0004 | 0.0008 | 3 | False | False |
| stratum_x_group | PUBCHEM|NEG_ONLY | 69 | 0.0827 | 0.0952 | 0.0125 | 0.0012 | 0.0302 | 0.0012 | 0.0300 | 5 | False | True |
| stratum_x_group | PUBCHEM|OTHER | 49 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum_x_group | ABSENT|HAS_H | 14 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum_x_group | ABSENT|NH4_WL | 39 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |

</details>

## B1W05-B0, population SEEN

| axis | level | n | mrr_a | mrr_b | diff | lo_mol | hi_mol | lo_clu | hi_clu | changed | harm | benefit |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | all | 592 | 0.3738 | 0.3739 | 0.0001 | -0.0033 | 0.0035 | -0.0033 | 0.0033 | 9 | False | False |
| stratum | LIB | 48 | 0.7655 | 0.7863 | 0.0208 | 0.0000 | 0.0521 | 0.0000 | 0.0431 | 2 | False | False |
| stratum | POOL | 86 | 0.7972 | 0.7838 | -0.0134 | -0.0310 | -0.0008 | -0.0303 | -0.0009 | 4 | True | False |
| stratum | PUBCHEM | 436 | 0.2661 | 0.2665 | 0.0004 | 0.0000 | 0.0011 | 0.0000 | 0.0010 | 3 | False | False |
| stratum | ABSENT | 22 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| group | HAS_H | 326 | 0.5949 | 0.5949 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| group | NH4_WL | 165 | 0.0012 | 0.0012 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| group | NEG_ONLY | 73 | 0.3724 | 0.3729 | 0.0005 | -0.0270 | 0.0275 | -0.0243 | 0.0270 | 9 | False | False |
| group | OTHER | 28 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| group | NO_H | 266 | 0.1030 | 0.1031 | 0.0001 | -0.0074 | 0.0077 | -0.0071 | 0.0073 | 9 | False | False |
| mirror_covered | covered_no_H | 248 | 0.1104 | 0.1106 | 0.0002 | -0.0079 | 0.0082 | -0.0077 | 0.0080 | 9 | False | False |

<details><summary>stratum x group cells (SEEN)</summary>

| axis | level | n | mrr_a | mrr_b | diff | lo_mol | hi_mol | lo_clu | hi_clu | changed | harm | benefit |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| stratum_x_group | LIB|HAS_H | 40 | 0.7561 | 0.7561 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum_x_group | LIB|NEG_ONLY | 8 | 0.8125 | 0.9375 | 0.1250 | 0.0000 | 0.3125 | 0.0000 | 0.2500 | 2 | False | False |
| stratum_x_group | POOL|HAS_H | 64 | 0.7904 | 0.7904 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum_x_group | POOL|NEG_ONLY | 22 | 0.8172 | 0.7648 | -0.0524 | -0.1206 | -0.0032 | -0.0941 | -0.0056 | 4 | True | False |
| stratum_x_group | PUBCHEM|HAS_H | 216 | 0.5236 | 0.5236 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum_x_group | PUBCHEM|NH4_WL | 151 | 0.0013 | 0.0013 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum_x_group | PUBCHEM|NEG_ONLY | 43 | 0.0630 | 0.0674 | 0.0045 | 0.0000 | 0.0101 | 0.0000 | 0.0101 | 3 | False | False |
| stratum_x_group | PUBCHEM|OTHER | 26 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum_x_group | ABSENT|NH4_WL | 14 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |

</details>

## B1W20-B0, population CLEAN

| axis | level | n | mrr_a | mrr_b | diff | lo_mol | hi_mol | lo_clu | hi_clu | changed | harm | benefit |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | all | 543 | 0.2486 | 0.2483 | -0.0003 | -0.0044 | 0.0041 | -0.0048 | 0.0044 | 11 | False | False |
| stratum | LIB | 35 | 0.9071 | 0.8740 | -0.0331 | -0.0760 | 0.0000 | -0.0806 | 0.0000 | 3 | False | False |
| stratum | POOL | 26 | 0.6968 | 0.6872 | -0.0096 | -0.0288 | 0.0000 | -0.0263 | 0.0000 | 1 | False | False |
| stratum | PUBCHEM | 445 | 0.1913 | 0.1940 | 0.0028 | -0.0005 | 0.0073 | -0.0005 | 0.0072 | 7 | False | False |
| stratum | ABSENT | 37 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| group | HAS_H | 229 | 0.5241 | 0.5241 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| group | NH4_WL | 251 | 0.0148 | 0.0171 | 0.0022 | -0.0020 | 0.0090 | -0.0020 | 0.0088 | 5 | False | False |
| group | NEG_ONLY | 40 | 0.2812 | 0.2627 | -0.0186 | -0.0646 | 0.0250 | -0.0633 | 0.0265 | 6 | False | False |
| group | OTHER | 23 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| group | NO_H | 314 | 0.0477 | 0.0471 | -0.0006 | -0.0078 | 0.0071 | -0.0082 | 0.0075 | 11 | False | False |
| mirror_covered | covered_no_H | 250 | 0.0559 | 0.0552 | -0.0007 | -0.0097 | 0.0088 | -0.0103 | 0.0093 | 11 | False | False |

<details><summary>stratum x group cells (CLEAN)</summary>

| axis | level | n | mrr_a | mrr_b | diff | lo_mol | hi_mol | lo_clu | hi_clu | changed | harm | benefit |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| stratum_x_group | LIB|HAS_H | 27 | 0.9074 | 0.9074 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum_x_group | LIB|NEG_ONLY | 8 | 0.9062 | 0.7614 | -0.1449 | -0.3125 | -0.0199 | -0.2699 | -0.0227 | 3 | True | False |
| stratum_x_group | POOL|HAS_H | 24 | 0.7132 | 0.7132 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum_x_group | PUBCHEM|HAS_H | 170 | 0.4612 | 0.4612 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum_x_group | PUBCHEM|NH4_WL | 226 | 0.0165 | 0.0190 | 0.0025 | -0.0022 | 0.0097 | -0.0022 | 0.0098 | 5 | False | False |
| stratum_x_group | PUBCHEM|NEG_ONLY | 26 | 0.1154 | 0.1410 | 0.0256 | 0.0000 | 0.0705 | 0.0000 | 0.0705 | 2 | False | False |
| stratum_x_group | PUBCHEM|OTHER | 23 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum_x_group | ABSENT|HAS_H | 8 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum_x_group | ABSENT|NH4_WL | 25 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |

</details>

## B1W20-B0, population ALL

| axis | level | n | mrr_a | mrr_b | diff | lo_mol | hi_mol | lo_clu | hi_clu | changed | harm | benefit |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | all | 1135 | 0.3139 | 0.3132 | -0.0007 | -0.0047 | 0.0033 | -0.0047 | 0.0031 | 29 | False | False |
| stratum | LIB | 83 | 0.8252 | 0.8173 | -0.0079 | -0.0340 | 0.0181 | -0.0372 | 0.0170 | 6 | False | False |
| stratum | POOL | 112 | 0.7739 | 0.7486 | -0.0253 | -0.0464 | -0.0079 | -0.0484 | -0.0061 | 9 | True | False |
| stratum | PUBCHEM | 881 | 0.2283 | 0.2313 | 0.0030 | -0.0004 | 0.0071 | -0.0003 | 0.0068 | 14 | False | False |
| stratum | ABSENT | 59 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| group | HAS_H | 555 | 0.5657 | 0.5657 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| group | NH4_WL | 416 | 0.0094 | 0.0127 | 0.0033 | -0.0008 | 0.0090 | -0.0003 | 0.0082 | 6 | False | False |
| group | NEG_ONLY | 113 | 0.3401 | 0.3209 | -0.0192 | -0.0544 | 0.0157 | -0.0535 | 0.0186 | 23 | False | False |
| group | OTHER | 51 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| group | NO_H | 580 | 0.0730 | 0.0716 | -0.0014 | -0.0091 | 0.0067 | -0.0088 | 0.0062 | 29 | False | False |
| mirror_covered | covered_no_H | 498 | 0.0830 | 0.0814 | -0.0016 | -0.0108 | 0.0076 | -0.0103 | 0.0072 | 29 | False | False |

<details><summary>stratum x group cells (ALL)</summary>

| axis | level | n | mrr_a | mrr_b | diff | lo_mol | hi_mol | lo_clu | hi_clu | changed | harm | benefit |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| stratum_x_group | LIB|HAS_H | 67 | 0.8171 | 0.8171 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum_x_group | LIB|NEG_ONLY | 16 | 0.8594 | 0.8182 | -0.0412 | -0.1761 | 0.0938 | -0.1773 | 0.0958 | 6 | False | False |
| stratum_x_group | POOL|HAS_H | 88 | 0.7693 | 0.7693 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum_x_group | POOL|NEG_ONLY | 24 | 0.7907 | 0.6726 | -0.1182 | -0.2063 | -0.0431 | -0.1842 | -0.0488 | 9 | True | False |
| stratum_x_group | PUBCHEM|HAS_H | 386 | 0.4961 | 0.4961 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum_x_group | PUBCHEM|NH4_WL | 377 | 0.0104 | 0.0140 | 0.0036 | -0.0009 | 0.0100 | -0.0003 | 0.0091 | 6 | False | False |
| stratum_x_group | PUBCHEM|NEG_ONLY | 69 | 0.0827 | 0.1019 | 0.0191 | -0.0146 | 0.0576 | -0.0150 | 0.0575 | 8 | False | False |
| stratum_x_group | PUBCHEM|OTHER | 49 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum_x_group | ABSENT|HAS_H | 14 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum_x_group | ABSENT|NH4_WL | 39 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |

</details>

## B1W20-B0, population SEEN

| axis | level | n | mrr_a | mrr_b | diff | lo_mol | hi_mol | lo_clu | hi_clu | changed | harm | benefit |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | all | 592 | 0.3738 | 0.3728 | -0.0011 | -0.0076 | 0.0058 | -0.0083 | 0.0058 | 18 | False | False |
| stratum | LIB | 48 | 0.7655 | 0.7759 | 0.0104 | -0.0208 | 0.0417 | -0.0256 | 0.0385 | 3 | False | False |
| stratum | POOL | 86 | 0.7972 | 0.7672 | -0.0301 | -0.0568 | -0.0070 | -0.0592 | -0.0065 | 8 | True | False |
| stratum | PUBCHEM | 436 | 0.2661 | 0.2694 | 0.0033 | -0.0025 | 0.0105 | -0.0025 | 0.0101 | 7 | False | False |
| stratum | ABSENT | 22 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| group | HAS_H | 326 | 0.5949 | 0.5949 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| group | NH4_WL | 165 | 0.0012 | 0.0061 | 0.0048 | 0.0000 | 0.0145 | 0.0000 | 0.0145 | 1 | False | False |
| group | NEG_ONLY | 73 | 0.3724 | 0.3528 | -0.0196 | -0.0683 | 0.0290 | -0.0687 | 0.0352 | 17 | False | False |
| group | OTHER | 28 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| group | NO_H | 266 | 0.1030 | 0.1006 | -0.0024 | -0.0169 | 0.0124 | -0.0179 | 0.0132 | 18 | False | False |
| mirror_covered | covered_no_H | 248 | 0.1104 | 0.1079 | -0.0025 | -0.0182 | 0.0135 | -0.0191 | 0.0140 | 18 | False | False |

<details><summary>stratum x group cells (SEEN)</summary>

| axis | level | n | mrr_a | mrr_b | diff | lo_mol | hi_mol | lo_clu | hi_clu | changed | harm | benefit |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| stratum_x_group | LIB|HAS_H | 40 | 0.7561 | 0.7561 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum_x_group | LIB|NEG_ONLY | 8 | 0.8125 | 0.8750 | 0.0625 | -0.1250 | 0.2500 | -0.1429 | 0.2500 | 3 | False | False |
| stratum_x_group | POOL|HAS_H | 64 | 0.7904 | 0.7904 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum_x_group | POOL|NEG_ONLY | 22 | 0.8172 | 0.6996 | -0.1175 | -0.2093 | -0.0365 | -0.1930 | -0.0381 | 8 | True | False |
| stratum_x_group | PUBCHEM|HAS_H | 216 | 0.5236 | 0.5236 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum_x_group | PUBCHEM|NH4_WL | 151 | 0.0013 | 0.0066 | 0.0053 | 0.0000 | 0.0159 | 0.0000 | 0.0159 | 1 | False | False |
| stratum_x_group | PUBCHEM|NEG_ONLY | 43 | 0.0630 | 0.0782 | 0.0152 | -0.0352 | 0.0730 | -0.0356 | 0.0727 | 6 | False | False |
| stratum_x_group | PUBCHEM|OTHER | 26 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |
| stratum_x_group | ABSENT|NH4_WL | 14 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | False | False |

</details>

