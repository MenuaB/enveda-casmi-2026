# Independent review handoff — EXP011

Review the actual EXP011 implementation/artifacts in
`/mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001` against
`experiments/exp011/PLAN.md` and `config.json`. Read the full-history summary,
EXP010 correction report and EXP011 sources. Do not redesign the experiment,
launch jobs, train, submit, or spawn agents. This prompt is for a separately
invoked reviewer, after implementation exists; it is not a parallel prerequisite.

Trace one query from input through B, G, formula grouping, native MIST features,
fingerprint similarity, group fusion and the packaged output. Inspect the actual
notebook code and mounted asset hashes, not just a favorable report.

Prioritize executable checks of:
1. No query answer formula/SMILES/target fingerprint leaks into inference;
   formula hypotheses come from candidates, and different hypotheses get
   distinct feature/cache entries. No CSI/NIST weight substitution.
2. Exact G parity when disabled; obtaining its first 256 candidates does not
   silently change parent retrieval, mass filtering, deduplication or G ranking.
3. Same-formula groups fill sorted original positions; .40/.60 group ranks
   and G tie-breaking are correct; rank-40 rescue is possible; formula-slot
   sequence and unsupported slots remain unchanged.
4. Native 4096-bit fingerprint semantics, continuous predictions, genuine H+
   views, shared view denominators, finite outputs and explicit group fallback.
5. Correct R1/R2 per-cohort reference exclusions, candidate catalog policy,
   all-query MRR and honest frozen-model/diagnostic exposure disclosure.
6. Dynamic hidden-input notebook, offline dependencies, resource bounds,
   output uniqueness, local/package parity, exact submission version/receipt
   if already submitted. Visible rows are not evidence about hidden composition.

Run only focused CPU tests/replays needed to reproduce findings. Report each
actionable defect with file/line, concrete failure case, severity and smallest
fix. Separate verified blockers from hypotheses and optional ideas. If no
blocker is found, state what was tested and what remains unverified; do not
claim a competition gain from local validation. Return findings to the user.
