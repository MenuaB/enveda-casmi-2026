# EXP012 decisions — 2026-10-03

- Reproduce a complete stronger public system before further component tuning.
  EXP008 supplied the successful precedent; EXP010/011 do not justify another
  isolated rank-fusion experiment.
- Select the pinned v29 public source first. A coherent .409 source is a
  source-specific engineering fallback before accuracy selection, not a second
  score-driven trial. Both share the same dependencies.
- Preserve all source scientific settings. Public popularity replaces the
  original author's private arrays already in the downloaded copy, so report
  public-copy reproduction rather than exact .415 reconstruction.
- Require full-input rehearsal and component receipts. Remove test-fingerprint
  smoke branching and expose exit-zero/all-null simulator failures.
- Keep separate main/simulator RDKit environments. Blind consolidation would
  change molecular representations and break reproduction.
- Dataset metadata and complete file lists are accessible: 14.31 GiB total.
  Use Kaggle mounts and existing caches; 30 GiB acquisition cap is sufficient
  for one copy plus bounded repairs, not wholesale PubChem rebuilding.
- Existing MSG and competition-model organizer guidance applies where supported
  by asset lineage. Do not invent blanket new permission requirements from an
  `Other` license label; do not ignore an actual conflicting term either.
- No mandatory fresh validation cohort for a fixed public reproduction. Preserve
  a meaningful catastrophic-regression rule for valid existing diagnostics.
- One scientific submission plus at most one implementation repair; decide from
  our measured score. No fitting, weight sweeps, ablations or automatic follow-up.
- Reserve the account's six remaining Kaggle GPU-hours for the exact scoring
  version. The visible interface contains 400 molecules, so run its full private
  rehearsal on one local H100 after identical-path smoke/stress checks. This
  satisfies the full-interface rehearsal without spending a second 4--5 hour T4
  allocation and leaves headroom for the one authorized scientific submission.
- Primary P remains selected before any accuracy result. The source-specific
  fallback trigger has not fired; asset acquisition and health hardening are
  common deployment work and do not justify switching to F.

- Execute P after binary verification; the fallback remains unused. All 216
  declared files match their frozen hashes, public popularity arrays are row
  aligned, and packaged GLACIER tensors equal the pinned EXP009 MSG checkpoint.
- Treat exit-zero/all-null simulator output as a fatal component failure. Job
  310179 reproduced that failure when the isolated forward environment could
  not invoke pip; the hardened health gate rejected it before any output could
  be promoted.
- Canonicalize test spectra by `(molecule_id, spectrum_id)` once before any
  component reads them, while preserving sample-submission output order. Two
  otherwise healthy runs changed 24/32 molecule lists when the source rows were
  reversed; after this deployment-only repair the molecule-to-list mappings
  matched exactly. The official 400-molecule interface was already canonical,
  so the repair is a no-op on its row order.
- Kaggle version 1 is an implementation failure, not a scientific arm: it
  stopped before model execution because the competition mount directory did
  not match either guessed alias, and created no submission. Correct discovery
  requires exactly one direct input directory containing the competition's
  train/test/sample file triple. The corrected notebook must complete a new
  exact full rehearsal before version 2 is pushed.
- Kaggle version 2 also stopped before scientific execution and created no
  competition submission. The platform mounted the competition file triple
  below an extra `/kaggle/input` directory level, so direct-child discovery
  found no candidate. Restore the pinned source's recursive reach while keeping
  the hardened rule that exactly one directory must contain all three expected
  files. This is a deployment-only repair; complete another exact full local
  rehearsal before pushing version 3. The one scientific submission and its
  one allowed corrected submission remain unspent because neither failed
  kernel produced a competition submission.
- Kaggle version 3 found the nested competition mount and completed Engine2,
  PubChem, the main ranker, popularity and GLACIER, but the source-pinned Docker
  digest exposed CPU-only PyTorch despite the T4 request. ICEBERG reached its
  unchanged 5,400-second budget at 90/371 covered molecules; the strict health
  gate correctly prevented a partial submission. Remove only `docker_image`
  from kernel metadata, matching earlier successful GPU notebooks, while
  retaining `enable_gpu` and `NvidiaTeslaT4`. The validated notebook bytes do
  not change. No competition submission exists, so the score-based submission
  cap remains unspent.

- Final result: P scored .393 on submission 56813229, +.036 over EXP009 G
  .357. Promote P as the working public champion under the preregistered strict
  improvement rule. The .400 substantial-upgrade target was not met. Preserve G
  as the previous independent champion; do not tune P, switch to fallback F, or
  consume the unused corrected-submission allowance.
- Treat .393 as reproduction of the current pinned public v29 copy, not the
  historical private .415 artifact: the latter used private popularity arrays.
  Local H100 and Kaggle T4 outputs also differed under Torch 2.11 versus 2.10
  despite identical notebook/assets, so retain both hashes and the runtime
  caveat. Close EXP012 with no running work or next experiment.
