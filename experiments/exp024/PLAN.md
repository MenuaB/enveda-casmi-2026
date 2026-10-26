# EXP024 — refresh the base to the public frontier, then add our Mirror adduct coverage

Designed 2026-10-26. Seven weeks left (team merge Dec 7, deadline Dec 14).

## Why

- Our base **R** (`exp019-r` v1) has been at **.439** since Oct 12. The
  public notebook cluster is at **.464** (225 teams); the leader is at .504.
  That's about 3 public molecules behind the public notebooks.
- EXP021–023 closed three directions with hidden measurements:
  - re-ranking inside current lists: ≤ .04;
  - catalogue / PubChem deep lists: about 3 molecules;
  - small-edit class-3 generation: about 1–2 molecules.
- The public chain from .440 to .464 (`docs/COMMUNITY_INSIGHTS.md`; the
  version-by-version analysis in `dariushafshar/casmi26-the-public-chain-version-by-version`)
  was built from four kinds of change:
  - the engine-2 rank-2 hedge (E2R2);
  - new catalogue structures in engine 2 (CC BY ChEBI / LIPID MAPS 98k,
    PubChemLite CC0);
  - small prior and threshold changes;
  - **N1A / N1**: forward-model scores for molecules without an [M+H]+
    spectrum, from [M+NH4]+ / water-loss spectra converted to [M+H]+
    proxies, re-ranked jointly with ICEBERG. That step gave +.006 to +.008,
    the largest.
- **Our edge on N1/N1A:** Mirror (EXP016) is trained natively on [M+NH4]+,
  [M+Na]+, [M+K]+, water-loss, [M]+, [M−H]− and [M+Cl]−. GLACIER is
  [M+H]+-only and needs proxies. EXP018 measured Mirror's benefit exactly
  where GLACIER is blind: negative mode +.025, water-loss +.006, both with
  CIs above zero.

## Part A — choose and reproduce one frontier source (arm B0)

**Candidates** (public scores as shown on their version pages, around
Oct 21–22):

| Source | Public |
|---|---|
| `dmitriigluzdov/casmi-26-the-data-behind-spectra-to-structures` v16 (or its exact copy `amrkhalid124/casmi26-upstream-data-v16`) | .464 |
| `ahmedberatozer/casmi26-v22-n1-challenger` v1 | .463 |
| `flexonafft/casmi26-closing-the-evidence-gap` v47 | .462 |

**Selection, recorded before any score of ours exists.** Pull and hash all
three and their dataset lists. Pick the one that best meets these criteria,
in order:

1. **No leak.** No hard-coded molecule IDs, no visible-fixture structures
   used as predictions, no test-ID → structure tables (CI-026). Grep and
   read the code; reject any source that does this.
2. **Every asset accessible and pinnable.** Record licences, and flag
   anything non-commercial for the final eligibility review. Don't reject
   on that alone: R already uses those engine assets.
3. **Runs on our packaging:** fast path, receipts, health gates, and the
   image our previous submissions used (Python 3.12 or 3.13 with the cp313
   forward-model wheel). Hidden runtime ≤ 9 h with ≥ 1 h margin.
4. The higher public score if 1–3 tie. Differences of .001–.002 are noise.

**B0 is a faithful reproduction.** Allowed changes are packaging only:

- fast path;
- pinned or private snapshots of mutable datasets (EXP013 lesson);
- health receipts: per-stage coverage counts, non-null forward scores,
  fail closed on missing assets;
- canonical input ordering, if the source lacks it, recorded as a
  deviation.

No scientific change.

- Run a local full rehearsal on the visible fixture on one H100 and check
  the receipts.
- Measure the hidden-run time on the first submission.

## Part B — our Mirror adduct coverage (arms B1, B2)

- **B1 — Mirror instead of the proxy.** Wherever B0's N1A/N1 step builds
  GLACIER [M+H]+ proxies from [M+NH4]+ / water-loss spectra, score those
  molecules' **native** spectra with the EXP016 Mirror instead, on every
  adduct it supports, including [M+Na]+, [M+K]+ and negative mode. Feed the
  result into the same joint re-rank with ICEBERG, using the same rule and
  weight as the proxy GLACIER. Molecules with an [M+H]+ spectrum are
  untouched.
- **B2 — Mirror alongside the proxy.** Keep B0's proxy GLACIER and add
  `z(Mirror)` with weight 1.0 in the same re-rank.
- Use the EXP020 Mirror v2 runner (parallel featurisation, batch 32,
  bit-identical) and the existing private datasets `exp020-mirror-v2` /
  `exp017-mirror-v1`.
- Memory: keep the Mirror stage under the EXP023 limits (runner groups of
  8, 2 workers, free large structures first), and measure peak RAM locally
  under a 29 GB cap.

## Part C — local evidence (BENCH v1, per stratum and per adduct group)

Run B0, B1 and B2 on BENCH v1 with stage dumps (EXP019 machinery, ~5–6
H100-hours each). Report paired differences with CIs **per stratum** (LIB,
POOL, PUBCHEM) and **per adduct group**:

- has [M+H]+;
- no [M+H]+ but [M+NH4]+ / water-loss;
- negative-only;
- other.

This is the mechanism check. B1/B2 should change only the no-[M+H]+
groups, and must not significantly worsen any stratum or group.

## Decision rules (fixed now)

1. **New base B0** if public ≥ .455, i.e. within about one molecule of its
   source's score. If it's lower, check the health receipts and dataset
   versions before concluding anything. One implementation repair.
2. **Adopt B1 (or B2) over B0** if:
   - public ≥ B0 − .003 (non-inferior: paired runs, mostly identical
     lists);
   - BENCH shows no stratum or adduct group significantly worse;
   - the no-[M+H]+ groups don't get worse in point estimate.
   Between B1 and B2, prefer the one with the stronger no-[M+H]+ BENCH gain.
   On a tie, prefer B1 (simpler, native).
3. **Don't retune the public chain's thresholds** (promotion `rel`,
   popularity weights, `REL_TH`, slots). Those were tuned by others on the
   same ~130 molecules; they stay as in the source.
4. Update `docs/FINAL_CANDIDATES.md`:
   - the new base becomes the "robust" candidate;
   - R stays as a fallback;
   - whichever of B0/B1/B2 isn't adopted, but is ≥ the base − .003, is
     listed as an alternative.

## Submissions

Use up to 5 per day, as soon as each arm is ready:

- **Day 1:** B0, then B1 once rehearsed.
- **Day 2:** B2, plus at most two informative variants: Mirror weight 0.5
  and 2.0 in B1, labelled "variant". Variants never become the base on
  their public score alone.

Fast path for every version; read the quota before each push; at most two
batch GPU sessions on Kaggle at once.

## Budget

| Resource | Amount |
|---|---|
| Local H100 | ~25 GPU-hours (rehearsals, BENCH runs of B0/B1/B2); at most 4 GPUs at once; release when idle |
| Disk | ≤ 60 GB under `CASMI_Experiment_024/` |
| Duration | 3–4 days |

## Out of scope

Class-3 generation (closed by EXP023), PubChem expansion, retraining
Mirror, retuning public thresholds, anything keyed to the visible test IDs
or structures.
