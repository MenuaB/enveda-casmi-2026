---
name: feedback-survey-frontier-regularly
description: "Lesson 2026-11-12: survey the leaderboard and top public notebooks every few days (2-minute API call); EXP026-028 ran two weeks without one while the public frontier moved +.010 and ~1,400 teams passed us"
metadata:
  type: feedback
---

Between 2026-10-29 and 2026-11-12 no one looked at the leaderboard or the public notebooks; three experiments (EXP026-028, 76+49 H100-h) found nothing while a public notebook reached .487 and 675 teams adopted it.
**Why:** frontier reproductions were the project's largest gains (EXP024 +.024, EXP025 +.014); a survey costs two minutes with the Kaggle API (`competition_leaderboard_download`, `kernels_list(competition=..., sort_by="scoreDescending")`, `kernels_pull` with metadata) from `/mnt/weka/mbedrosian/code/enveda-casmi-2026/.venv/bin/python3`.
**How to apply:** every experiment plan and every planning session starts with a frontier survey (leaderboard distribution, top kernels by score with votes and run dates, what the best one changed), recorded as a CI entry; a public claim counts only after a verbatim run on our account; run the survey again before any final pick. See [[project-public-frontier-2026-11-12]].
