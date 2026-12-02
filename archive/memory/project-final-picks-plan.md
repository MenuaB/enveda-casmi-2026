---
name: project-final-picks-plan
description: User's plan for the two final Kaggle picks (stated 2026-11-30) and the order that reopened public finds
metadata:
  type: project
---

On 2026-11-30 (about 11:30-12:00 UTC) the user said, verbatim:
- "see if you can use any more public finds to improve our full stack. keep working on each part separatly also"
- "at the end we can select two subs. we'll do one of our own full stack and one frankstein of anything good we find"

So there are two tracks until the deadline (2026-12-14 23:59 UTC):
1. **OWN**: our own full stack, each part worked on separately (base chain, Mirror, library step = own library + own prior + own scorers).
2. **FRANK**: the best-scoring combination of anything good, public finds included.

**Why:** the user wants one pick that is ours and one that is simply the best reading. This supersedes the 2026-11-28 order that capped public-library builds at two (see [[exp031-fast-readings-state]]) and relaxes [[feedback-stop-following-public-board]] for the FRANK track: public finds may be ported again.

**How to apply:** split the five daily slots between the tracks; for every build say which track it serves; keep a named current best for each track (11-30: OWN = N2WQM2 .512 or the fully own step N2WQSM2 .508; FRANK = N2VM2 .513). The user selects the picks; I only name candidates. The binding rules stay: no test-leak use, no NIST, record licences, never run unsafe public notebooks (ozertuu), public code is read as text and ported, not executed.
