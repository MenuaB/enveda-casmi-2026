# CASMI experiment 001: establish the evidence for the next research decision

Current result: [EXP012's pinned public v29 reproduction](experiments/exp012/reports/SHORT_REPORT.md)
remains the working champion at **.393** (submission **56813229**, notebook
version 4), improving EXP009 G .357 by .036. [EXP013](experiments/exp013/reports/SHORT_REPORT.md)
scored P-control **.393** and exhaustive retrieval E **.393**; the tie does not
meet the strict promotion rule. [EXP014](experiments/exp014/PLAN.md) closes
chapter 1 by attributing that .393 with five masked probes; current operating
rules and the chapter-2 direction are in [AGENTS.md](AGENTS.md). EXP008 .341,
EXP009 G .357/T .353, EXP010 .294 and EXP011 .297 remain preserved comparisons.
New experiments follow the [contained directory layout](EXPERIMENTS.md).
The reusable [community insights register](docs/COMMUNITY_INSIGHTS.md) preserves
ideas and negative results across experiments, including deferred work.
The original EXP001 handoff below is historical context.

Prepared for Menua Bedrosian • 16 September 2026

This is a server-agent handoff, not a report of experiments already run. It contains a detailed protocol, autonomous working instructions, configuration, documentation templates, two small inspection utilities, and snapshots of the two preceding research documents. The agent must implement and execute the actual analysis and baselines on your server.

## Start here

1. Extract this directory into a new project directory on the server. If you already have a repository, have the agent integrate it without overwriting its existing instructions or work.
2. Make your Kaggle credentials available through the server's existing credential mechanism. Join the competition and accept its rules in your account if you have not already done so. Do not put tokens in prompts, Git, or this folder.
3. Give the coding agent the contents of `START_AGENT.md` and the directory path. It can use the included context documents; there is no need to attach them again.

Use your agent's normal persistent terminal/session launcher. The pack does not assume Claude Code, Codex, Cursor, or a particular scheduler. On a shared server, the agent must respect scheduler allocations and existing jobs.

## What the agent should return

- A versioned, rerunnable data audit, actual file/source inventory, and molecular overlap report.
- Measured reference-present and reference-removed baseline results, with candidate coverage separated from ranking accuracy.
- A controlled check of whether multiple spectra add information beyond simple fusion.
- A compatibility audit of FRIGID and MSFlow, plus small inference runs only if feasible.
- A decision memo: the strongest supported initial premise, what could falsify it, and one proposed next experiment with a compute budget.
- Local Git commits, a clean handoff, a run ledger, and a precise resume command for any blocked stage.

The default envelope is 3–5 working days of agent-led work, 8 CPU workers, up to 48 GiB RAM, 100 GiB incremental disk, and at most 12 GPU-hours on one allocated GPU. These are ceilings and planning assumptions, not expected runtimes or a direction to occupy a shared machine. The core audit and retrieval diagnostics are CPU-first. The larger 120 H100-hour pilot is **not** authorized by this experiment's configuration.

## Files

| File | Purpose |
| --- | --- |
| `START_AGENT.md` | Copy/paste kickoff prompt |
| `AGENTS.md` | Autonomy, Git, provenance, recovery, and reporting instructions |
| `EXPERIMENT_001.md` | Scientific protocol, acquisition instructions, analyses, decision gates |
| `configs/exp001.yaml` | Explicit resource limits and starting settings |
| `docs/STATUS.md` | Always-current execution state and next command |
| `docs/DECISIONS.md` | Append-only record of methodological choices |
| `docs/SOURCE_LOG.md` | Source claims versus locally verified evidence |
| `docs/REPORT_TEMPLATE.md` | Required final report structure |
| `docs/RUN_RECORD_SCHEMA.md` | Run ledger and artifact provenance contracts |
| `scripts/preflight.py` | Read-only resource and credential-presence inventory |
| `scripts/inspect_parquet.py` | Parquet schema/row-group inventory; optional bounded column scan |
| `context/*.docx` | Snapshots of the revised literature review and pilot |
| `context/source_index.json` | Source links from those documents |

Scripts only inspect local state. They do not download competition files, normalize chemistry, implement baselines, or run models. `requirements-bootstrap.txt` is a starting dependency list; the agent must record exact resolved versions. Scientific results are intentionally absent from this pack.

## First commands

```bash
python3 scripts/preflight.py --output manifests/preflight.json
```

Then let the agent follow the protocol. It should create an isolated environment, discover the current competition file listing, and use the actual schema. Do not manually run a guessed `train.parquet` download before listing the files.

For you to inspect progress later, read `docs/STATUS.md`, `docs/DECISIONS.md`, and `reports/EXP001_DECISION.md`. The last of these is produced by the server agent, not prefilled with a preferred result.
