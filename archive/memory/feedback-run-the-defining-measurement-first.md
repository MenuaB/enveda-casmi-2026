---
name: feedback-run-the-defining-measurement-first
description: "Before building on a passed gate, check that the local instrument and the hidden probe credit the same thing by reading definitions and source flags; EXP028's novelty filter was circular on G-ABS, so 'run the filter' was the wrong lesson"
metadata:
  type: feedback
---

On 2026-11-12 the user, angry after EXP028's P-GEN probe read .000 after nine days, asked why it was a disaster. The executing session's audit (DECISIONS 48) had said the three G-ABS hits were "universe members" and that running `gen/novelty_report.py` on 2026-11-10 would have stopped Part C. That audit reasoning is wrong: the EXP020 universe index (94.47M keys) includes every structure that has a spectrum in the EXP015 spectra store (train.parquet + public records + Enveda-180 Zenodo; `has_spectra` = flag bit 1; 15,482 rows are in no catalogue at all), and all 59 ABS identities are in the index only through that flag, with no PubChem CID, COCONUT or NP flag. So the novelty filter removes every G-ABS truth by construction; "0 of 59 after the filter" measures the instrument, not the generator. The honest novel reach on G-ABS was 3 of 59 identities.

**Why:** the plan said "G-ABS truths are absent by construction, so the filter keeps them" and nobody compared the filter's definition of novelty (index membership) with the set's definition of absent (catalogue flags). The gate also could not imply the probe: at the G1 bar of 5 % reach, with T4 coverage of about 59 % and at most ~45 absent public molecules, the expected H_gen was about .010, under the .015 Arm G bar.

**How to apply:**
- Before a gate is set, write the probe's credit definition and the local set's membership definition side by side and check them against the data's source flags, not by re-running a filter on the local set.
- Derive the expected probe reading at the gate bar from the plan's own coverage and class-size numbers; if it sits below the next bar, the gate is inconsistent and must be raised or the probe redesigned.
- A gate that passes by margins of 0 and 1 is a reason to look harder, not a pass.
- Do not state an expected effect size or a probability without computing it from data; say "not computed" instead.
- Any "novel structure" filter must exclude catalogue members by flag, never by membership in an index that also holds the evaluation structures.

See [[exp028-plan-state]] and [[feedback-preflight-watchers-submit-gate]].
