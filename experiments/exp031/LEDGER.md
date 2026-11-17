# EXP031 — fast hidden readings

**Order (user, 2026-11-17):** lower the bar for our own ideas, use the five daily submissions on fast and simple ideas, and let the hidden set judge them.
No plan document and no local proxy gate. Two rules of the user's stay: no visible-test leak, no NIST data.

**Base:** N1b, public **.492** (`exp030-n1b` v1, submission 58422208). One public molecule at rank 1 is .0077; one rank-2-to-1 move is .0038.

**How a reading is used.**

| Reading | Meaning | What happens |
|---|---|---|
| ≥ .500 | at least one molecule gained | goes into the stack; the stack gets its own reading |
| .493 – .499 | less than one molecule | kept; two or more of these are combined for one reading |
| ≤ .492 | no gain | dropped, unless it was one arm of a dose series |

**Picks (the user selects):** pick 1 stays the plain chain (N1b). Pick 2 is the best stack once one exists. Many readings on 130 molecules select partly on
noise, so the climbed build is never the only pick.

**What still runs before every push** (it protects the slot and the GPU quota, it does not judge the idea): a 48-molecule CPU replay of the notebook
(about 1 minute), the fast-path proof (about 4 minutes), `scripts/gate.py`.

## Readings

| Day (UTC) | Name | One change on N1b | Submission | Public | Δ vs .492 |
|---|---|---|---|---:|---:|
