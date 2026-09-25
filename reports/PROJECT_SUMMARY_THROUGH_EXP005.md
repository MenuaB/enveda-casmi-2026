**CASMI 2026 project summary — through EXP005, 2026-09-25**

The competition asks us to identify molecules from tandem mass spectra (MS/MS)
and acquisition metadata. We return up to **25 ranked structures as SMILES** per
molecule. **MRR@25** gives 1 for a correct first answer, 1/2 for second, and zero
if absent from the first 25, averaged over molecules. Matching uses normalized
tautomer/InChIKey14 identity. Kaggle reruns the notebook on hidden inputs; visible
test rows are an interface fixture. Sources: [official overview](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/overview),
[recorded specification checks](../docs/SOURCE_LOG.md). The indexed metric was
rechecked September 25; detailed semantics rely on our pinned scorer because
the full evaluation page was inaccessible during this review.

Our pipeline retrieves mass-compatible COCONUT/training-library structures and
reranks them using direct spectral matches, analogue, learned fingerprint and
fragment evidence. **A** is the author-derived ranker; **H2** is our trained
25-feature ranker. No demonstrated generator yet recovers out-of-pool structures.

Local **R1** excludes query-source/copied spectra but permits other-source spectra
of the same molecule. **R2** additionally removes held-out identities from
references. Neither reveals hidden-test class proportions. **NP** denotes 250
natural-product examples, already exposed and therefore diagnostic.

| Experiment | What we tested | What we learned |
| --- | --- | --- |
| [EXP001](EXP001_DECISION.md) | Data/identity audit, retrieval, catalog inclusion, simple multiview fusion and an initial reranker. | Historical full-system public score **.296**; without COCONUT **.153**, without analogue search **.280**. Catalog inclusion mattered greatly in that system, though the ablation was not a pure coverage intervention. Simple fusion and the small bridge reranker showed no reliable gain. |
| [EXP002](EXP002_REPORT.md) | Train a 25-feature ranker on fixed candidates; compare uniform and hard negatives. | Held-out R2 improved from A **.35165** to trained **.39011**, but public score was **.265**. Hard-negative selection itself had no reliable confirmation advantage. Local gains did not transfer. |
| [EXP003](EXP003_SHORT_REPORT.md) | Unify local/deployed inference, repair semantic differences, accelerate exact retrieval and fix hidden-input execution. | Local R2 A/H2 **.35175/.38484**; matched public A/H2 **.278/.271**. Fixed 31 measured semantic differences. Eligibility indexing was **43.61×** faster in its narrow control; that is not whole-pipeline speedup. A remained the shared-pipeline deployment baseline. |
| [EXP004](../experiments/exp004/reports/SHORT_REPORT.md) | Matched 2×2 test of same-formula negative mining and three agreement features; count/domain diagnostics. | Neither factor beat the matched refit. Corrected 142 alleged mass failures to source exclusions. NP all-view R1 exposed a large A/H2 reversal: **.84263/.56108**. No challenger, confirmation or submission. |
| [EXP005](../experiments/exp005/reports/REPORT.md) | Two fixed rules routing between A and H2 using positive direct-library evidence. | Neither passed the cached retrospective screen. No fresh cohorts, training, GPU jobs or submissions were needed. EXP004's confirmation stayed sealed. |

In EXP005, choosing A when **any** candidate had direct support gave **zero**
broad all-view R2 gain. Requiring support for **A's top candidate** gained
**+.01143** broadly but lost **−.01315/−.04672** on NP R1/R2; all four NP safety
checks failed. Positive spectral evidence often supports a wrong candidate.

The main lessons across experiments are:

- **Candidate availability and ranking are different bottlenecks.** In EXP005's
  reused all-view data, answers were admitted for only **93/256** broad queries,
  versus **249/250** NP queries. Broad losses were dominated by source-policy
  exclusions; NP losses were predominantly ranking errors. Removing the local
  source filter could expose held-out-source-only structures and is not a proven
  deployment improvement.
- **Validation must cover domain and reference availability.** Broad R2 gains
  failed publicly and missed NP R1 losses. H2's small NP R2 advantage with three
  views reverses with all views. Local aggregate gains are not a public-score proxy.
- **The experts are complementary, but our routes cannot exploit that reliably.**
  On NP all-view R2, an answer-aware oracle choosing the better A/H2 reaches
  **.75974**, versus A **.66728**. That is a diagnostic ceiling requiring labels,
  not a deployable result. On broad R2 the same oracle offers only **+.00358**
  over H2. Better selection could help NP, but EXP005 does not establish a method.
- **Engineering improved; model promotion remains unearned.** Shared inference,
  exclusion checks and dynamic deployment are reusable. Historical best public
  **.296** and shared-pipeline A **.278** are different system versions, not a
  controlled model delta. The tested mining, agreement and routing changes failed.

The actual Git project root is
`/mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001`.
Its historical name contains the whole project, including later experiments.

| Location, relative to Git root | Purpose |
| --- | --- |
| [EXPERIMENTS.md](../EXPERIMENTS.md), `AGENTS.md` | Project navigation, operating and reproducibility rules. |
| `casmi_exp001/`, `casmi_exp002/`, `casmi_exp003/` | Earlier pipelines and reusable candidate, feature, reference and deployment code. |
| `configs/`, `scripts/`, `tests/`, `reports/`, `manifests/`, `tables/` | Historical experiment controls, launchers, validation, results and provenance; this cross-project summary lives in `reports/`. |
| `experiments/exp004/`, `experiments/exp005/` | Contained experiments: protocol, config, agent handoff, Python package, scripts/tests, status, decisions, manifests, tables and reports. Future experiments follow this convention. |
| [docs/COMMUNITY_INSIGHTS.md](../docs/COMMUNITY_INSIGHTS.md), `docs/SOURCE_LOG.md` | Shared community findings, deferred ideas, negative results and source history. |
| `kaggle_submission*/` | Historical deployment bundles; preserved version-specific assets. |
| `/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_00N/` | Private raw data, models, caches and predictions, referenced by hashes rather than committed. |

At reviewed revision `b7c943f`, EXP005 is complete with a negative result. The
open problem is improving NP ranking without sacrificing reference-supported
cases; fresh NP confirmation is still lacking. No new experiment was launched.
History is committed locally; no Git remote backup is configured.
