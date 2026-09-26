# EXP007 — use additional spectra while preserving candidate construction

Status: **planned; no execution started**.

- [Analysis of EXP006](reports/EXP006_REVIEW.md)
- [Scientific plan](PROTOCOL.md) and [configuration](configs/exp007.yaml)
- [Agent prompt](START_AGENT.md) and [execution handoff](EXECUTION_HANDOFF.md)
- [Status](STATUS.md) and [decisions](DECISIONS.md)

The next question is whether additional, mass-consistent spectra improve NP
ranking when each spectrum keeps its own metadata and all arms use exactly the
same candidates. Keep the frozen shared A ranker and s2 encoder. Test encoder
evidence and direct/analogue/fragment evidence separately and together. Do not
resume attempts to reconstruct the unarchived historical .296 model.
