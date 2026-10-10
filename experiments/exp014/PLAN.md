# EXP014 — score attribution probes on the .393 champion

Designed 2026-10-06. Last experiment of chapter 1. Five public submissions, all
made from the same champion run with different output masks. Nothing is being
tested for promotion; the purpose is to find where the .393 comes from so the
chapter-2 model work starts in the right place.

## Why

We have thirteen experiments of system-level public scores and no breakdown of
the champion's score. EXP013 changed only the weak-library path and tied, which
is consistent with either "the weak path contributes little" or "its ranking,
not its candidate supply, is the limit". EXP001's COCONUT ablation (−.143) says
catalog-only molecules mattered a lot in an earlier system. We can't tell any
of this apart locally because the champion's models were trained on all
training identities, so no held-out cohort is clean for them.

Masked submissions can. The official metric gives each molecule 1/rank of the
first correct guess, so if we keep some candidates at their exact positions
and replace everything else with structures that can never match, the
public score is exactly the share of .393 earned by the kept candidates.
Masks that partition the candidates add up to the full score.

## Mechanism

Base: the EXP013 P-control package (notebook `f15716d2...`, which pins
scientific notebook `ae501819...` and the immutable popularity snapshot). Its
`submission.csv` is the P-control output that scored .393 on 56856390 and is
the same recipe as EXP012 P. Do not use the EXP012 v4 notebook directly:
Kaggle's Python 3.13 image broke its cp312 forward-model wheel in EXP013.

Append one probe cell after P-control is final. It reads the final P-control
lists plus per-candidate provenance captured from the P arm, writes all five
probe outputs, and copies the one selected by the constant `EXP014_PROBE` to
`submission.csv`. The five Kaggle kernels differ from each other only in that
constant. Nothing upstream of the final lists changes.

Placeholders: 24 ordinary, distinct, valid molecules all under 143 Da, used
in this order: `C, CC, CCC, CCCC, CCCCC, CCCCCC, CCCCCCC, CCCCCCCC, CCCCCCCCC,
CCCCCCCCCC, O, N, CO, CN, CCO, CCN, OCCO, CC(C)C, CC(C)O, C=C, C#C, CC=O, OC=O,
NC=O`. The hidden test's neutral masses start at 157 Da, so none can be an
answer. All 24 have distinct official InChIKey14 keys (checked with RDKit
2026.03.3). Don't use exotic or invalid strings: a participant reported that
"junk SMILES" filler scored a whole submission 0.000 twice (CI-028), cause
unknown. Fill masked positions in order with the placeholders not already used
in that row, so kept candidates keep their rank. Trailing placeholders may be
trimmed. A fully masked row becomes `C`.

## Candidate classes (disjoint, exhaustive)

Classify every candidate in every final P-control list by its tautomer-canonical
InChIKey14 (the notebook's `chem.score_key`, which is the official
canonicalization), in this order:

1. **TRAIN** — key is a training-set identity (`train.parquet` SMILES
   canonicalized with RDKit 2026.03.3; precompute once and ship as a private
   asset, about 274k keys).
2. **GEN** — otherwise, key came only from generated structures (engine-1
   `pid == -1`; also check engine 2 for any generator) and is not in the
   engine-1 pool keys.
3. **PUBCHEM** — otherwise, key is in that molecule's PubChem-channel
   candidate keys and not in the pool.
4. **OTHER** — everything else (pool COCONUT/ChEBI/LIPID MAPS structures and
   engine-2 catalog structures that aren't training identities).

The answer's class is a property of the hidden molecule, so TRAIN credit is
credit on molecules whose structure has training spectra, and GEN credit is
credit on de novo answers.

## The five probes

| ID | Output | Public score equals | Derived |
| --- | --- | --- | --- |
| **A-TRAIN** | TRAIN candidates at their positions, placeholders elsewhere | credit from training-identity answers | |
| **B-PUBCHEM** | PUBCHEM candidates only | credit from the 105M PubChem tier | |
| **C-GEN** | GEN candidates only | credit from generated structures | OTHER = .393 − A − B − C (±.002 from rounding) |
| **D-TOP1** | first candidate only, every row | top-1 accuracy | ranks 2–25 credit = .393 − D |
| **E-LIBGATE** | full P-control list where `lib_max ≥ 0.9`, `C` row elsewhere | credit from library-protected queries | weak-branch credit = .393 − E |

Public scores are rounded to .001 and cover only the public split. Treat
differences under about .005 as zero.

## How to read the results (decide before seeing them)

- **A-TRAIN is most of .393 (say ≥ .30):** non-training molecules earn ≤ .09.
  The gap to the leader lives there. Chapter 2's first model is a
  spectrum→structure retrieval model trained identity-disjoint, judged on
  held-out training identities scored against PubChem/COCONUT candidates.
- **A-TRAIN is small (≤ .20):** catalog molecules already earn most of the
  score. Look at D-TOP1 to decide between ranking and supply.
- **B-PUBCHEM ≈ 0:** the 105M tier earns nothing measurable; that explains
  EXP013's tie. Candidate supply beyond the pool isn't where score is today.
- **C-GEN ≈ 0:** generation earns nothing; class-3 is either rare or unsolved.
  Don't invest in generators before the catalog-molecule model.
- **.393 − D-TOP1 large (≥ .07):** many answers are already in the list below
  rank 1, so better within-list ranking has direct headroom.
- **E-LIBGATE ≈ A-TRAIN:** the 0.9 gate separates training identities cleanly.
  E-LIBGATE much below A-TRAIN means training identities are often found
  through the weak branch; that's a gate/library-search problem worth fixing.

## Validation before any submission

1. Precompute the TRAIN key set locally with the official canonicalization and
   record its count and hash.
2. Arithmetic test with the official scorer: on synthetic solutions (answers
   drawn from random list positions plus absent answers) A+B+C+OTHER must
   equal the full score exactly, D must equal top-1 accuracy, and E plus its
   complement must equal the full score.
3. Full local rehearsal on one H100 of the exact probe notebook in hidden mode
   (full path forced) on the visible fixture: unmasked P-control output must
   match EXP013's validated control output for the same runtime, and all five
   probe files must pass the partition checks above.
4. Byte-diff the five packaged notebooks: only `EXP014_PROBE` differs.

## Kaggle cost

Hidden scoring does not count against the weekly GPU quota (EXP013's quota
increase equals its version-creation time exactly). Version creation does:
a full commit is about 2–2.4 T4-hours, so five full commits would take about 10–12
hours and wouldn't finish today. The live quota on Oct 5 was 64,835 s used of
21,600 s, refreshing Oct 10 00:00 UTC.

So the commit run takes a fast path: if the run is not a competition rerun
(`KAGGLE_IS_COMPETITION_RERUN` unset) **and** the canonical test hash and
molecule-ID hash equal the known visible fixture, it verifies all asset hashes
(this catches the mutable-dataset failure from EXP013 control v1), writes the
locally rehearsed fixture probe output as `submission.csv`, and skips
inference. Any other input runs the full path. The hidden test never matches
the fixture hash, so hidden scoring always runs the full champion path.

Tradeoff: the full path of these exact five versions first runs on Kaggle
during scoring. That path is the EXP013 control path that already scored, plus
one post-processing cell rehearsed locally. A failure costs a submission slot,
not a wrong score.

If Kaggle refuses to start a GPU version because of the quota, stop, record the
exact error, and resume after the Oct 10 refresh. Don't switch to a CPU commit.

## Out of scope

No model, threshold, weight or candidate change. No promotion: EXP012 P stays
champion. No retries of a probe that scores; one repair is allowed if a probe
errors during scoring for an implementation reason.
