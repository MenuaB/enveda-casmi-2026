# EXP003 deployment lessons and required Kaggle gate

This is a reusable pre-submission checklist for code competitions. It is based
on the append-only EXP003 execution and submission ledgers, including failed
attempts. It applies before a future experiment spends a scientific submission.

## What failed and why

1. A visible fixture is not the scoring interface. H2 v6 and A v3 were exact
   on the 400 visible rows but embedded encoder logits keyed to those IDs. The
   hidden scoring rows had different IDs, so both notebooks threw an exception
   and produced no score.
2. Requesting a T4 does not prove usable CUDA. An early run got a CPU-only
   Torch build. The notebook must print the selected device and fail before
   prediction if GPU inference is required but unavailable.
3. A completed CSV is not an accepted notebook result. An inherited diagnostics
   cell can still make the notebook fail after writing `submission.csv`; only a
   clean notebook completion plus output validation is eligible for submission.
4. Exactness depends on the complete inference contract. Differences in stable
   tie handling, shared provider/reference code, sklearn serialization runtime,
   model payload selection, encoder batching, or tensor conversion changed
   ranks despite plausible outputs.
5. Kaggle's code-competition submission API needs the notebook output filename
   together with the server-issued kernel slug and exact version. A direct local
   path can be rejected before a server submission exists.
6. CLI `COMPLETE` alone is insufficient evidence of success. Record the public
   score; a blank score must be investigated in the Kaggle UI and recorded as
   unscored/failed if the notebook threw.

## Mandatory gate for future code submissions

Before each scientific submission, the notebook must:

- Parse its input rows dynamically; it must not depend on a fixed ID set,
  precomputed fixture-only logits, or an assumed row count.
- Use the exact pinned shared implementation, frozen model and assets, with
  hashes verified before scoring.
- Reproduce the local fixture CSV exactly: ID order, row count, ranked list,
  and final SHA-256.
- Match local execution semantics that affect floating point output, including
  global encoder batching, stable sorting/tie handling, `eval()`/no-gradient
  inference, and tensor `.detach().cpu().numpy()` conversion.
- Exercise a synthetic, non-fixture input-ID smoke test before the parity run
  to prove the dynamic path is actually used.
- Fail closed on unavailable required CUDA, missing model/assets, empty or
  malformed output, duplicate IDs, or lists longer than 25.
- Remove or execute all inherited diagnostic cells in the same non-submitting
  run; successful CSV creation by itself is not a pass.
- Use a non-submitting kernel execution first, inspect logs and output, then
  verify exact parity. Only then submit using `-f submission.csv -k OWNER/SLUG
  -v VERSION`.
- After submission, verify both `COMPLETE` and a nonblank score, then append
  the final status to the ledger. Do not infer outcome from status alone.

## EXP003 outcome

The final dynamic notebooks passed exact parity and scored: H2 0.271 and A
0.278. The dynamic repair changed deployment correctness only; no model,
cohort, threshold, or selection decision was changed after the local lock.
The public result therefore shows an unresolved local-to-public transfer
reversal, not a new model-tuning opportunity within EXP003.
