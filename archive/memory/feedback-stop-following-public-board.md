---
name: feedback-stop-following-public-board
description: "2026-11-17 user order: stop full experiments that only reproduce public finds; lower the bar for own ideas; use all 5 daily Kaggle submissions on fast, simple ideas judged by the hidden set, no local proxy gates"
metadata:
  node_type: memory
  type: feedback
  originSessionId: 13106f2d-b3eb-4361-ba36-833aec5dad94
  modified: 2026-11-17T08:13:54.480Z
---

On 2026-11-17, the day after EXP030 finished (N1b .492 from the public network cell; own reranker R1 blocked by a local gate), the user wrote that they are tired of "all this work just to follow the public leaderboard" and asked how to break out of the loop. After my proposal they ordered: "yes lower the bar for our ideas. we can have 5 kaggle submissions every day and we are not using it fully just because you keep rejecting our ideas with stupid local gates and shit. lets see if we scoop out anything from the previous experiments. we should try to use the 5 subs a day with fast and dumb ideas until we break the code, we dont need to be so cautios".

**Why:** since .439 (EXP019) every gain (+.053) came from four public reproductions (EXP024 / 025 / 029 / 030); own ideas added +.001 at best, and several never got a hidden reading because local proxy gates vetoed them (EXP030 R1: +.045 out of fold, never submitted, 3 of 6 submissions unused).

**How to apply:**
- Standing authorization: up to 5 competition submissions per UTC day on own ideas (EXP031 and after). No plan document, no handoff prompt, no proxy gate before a submission; one hidden reading per idea.
- Do not propose a full experiment whose main content is a public refresh; a refresh is a chore (adopt only at >= +.008 over base on our own run).
- What stays (my interpretation, stated to the user and not objected to): the user's own rules (no visible-test leak, no NIST), and the packaging checks that protect a slot and the GPU quota (1-minute replay, 4-minute fast-path proof, push / submit gate). On 2026-11-17 the replay caught a stage that would have silently scored as the base.
- Many readings on 130 public molecules select partly on noise: recommend pick 1 = the plain chain, pick 2 = the best climbed build (my recommendation; the user selects).
- When this user signals fatigue, answer short and plain, with one recommendation.

See [[exp031-fast-readings-state]], [[exp030-plan-state]], [[feedback-preflight-watchers-submit-gate]].
