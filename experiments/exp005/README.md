# EXP005 — preserve direct-library evidence when combining frozen rankers

Status: **completed negative result at the retrospective gate**. Neither router
passed; no fresh inference or submissions followed. See the
[short report](reports/SHORT_REPORT.md) and [full report](reports/REPORT.md).

- [What EXP004 established](reports/EXP004_REVIEW.md)
- [Scientific protocol](PROTOCOL.md) and [configuration](configs/exp005.yaml)
- [Agent kickoff prompt](START_AGENT.md) and [execution instructions](EXECUTION_HANDOFF.md)
- [Current state](STATUS.md) and [decisions](DECISIONS.md)

Test two fixed, label-free routes between the existing A and H2 rankers. No
training, new encoder, catalog expansion, or threshold search. Source-policy
accounting and view-count robustness are separate diagnostics, not extra model
factors. EXP004 and its unopened confirmation cohort remain unchanged.
