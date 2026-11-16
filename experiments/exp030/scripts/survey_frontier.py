"""EXP029 Part A1 / E: survey the public frontier (leaderboard distribution + public notebooks), reusable.

    survey_frontier.py --tag start|end [--pages N] [--out manifests/frontier_survey.json]

Leaderboard: the full public leaderboard CSV (`competition_leaderboard_download`), its sha256, the score at ranks 1 / 5 / 20 / 50 / 100 / 200, counts at or above .500 / .487 and above .477,
our team's rank and score. Notebooks: `kernels_list(competition, sort_by=...)` for scoreDescending, voteCount and dateRun; the API gives no score field, so every score here is the one the
title states (regex) and is marked as such. Metadata (data sources, GPU / internet, version, last run) is kept for the top 10 of the score order and for every notebook whose title states
>= .487 and that has >= 20 votes. Nothing here downloads or runs notebook code. The survey is appended under `--tag` (start and end readings sit side by side).
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import re
import zipfile
from datetime import datetime, timezone
from pathlib import Path

from kaggle.api.kaggle_api_extended import KaggleApi

COMPETITION = "enveda-CASMI26-molecule-id-mass-spectra"
OUR_USER = "menoobedrosian"
D29 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_030")
REPO = Path(__file__).resolve().parents[3]
SCORE_RE = re.compile(r"(?<![0-9])0[.\-_ ]?(4[0-9]{2}|5[0-9]{2})(?![0-9])")


def stated_score(text: str) -> float | None:
    hits = [float("0." + m.group(1)) for m in SCORE_RE.finditer(text or "")]
    return max(hits) if hits else None


def leaderboard(api: KaggleApi, tag: str) -> dict:
    dest = D29 / "survey" / f"lb_{tag}"
    dest.mkdir(parents=True, exist_ok=True)
    for old in dest.glob("*.zip"):
        old.unlink()
    api.competition_leaderboard_download(COMPETITION, str(dest))
    zpath = next(dest.glob("*.zip"))
    raw = zpath.read_bytes()
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        name = z.namelist()[0]
        text = z.read(name).decode("utf-8-sig")
    rows = list(csv.DictReader(io.StringIO(text)))
    scores = [float(r["Score"]) for r in rows]
    by_rank = {int(r["Rank"]): float(r["Score"]) for r in rows}
    ours = [r for r in rows if OUR_USER in (r.get("TeamMemberUserNames") or "").split(",")]
    return {
        "file": name, "zip_sha256": hashlib.sha256(raw).hexdigest(), "local_zip": str(zpath), "teams": len(rows),
        "score_at_rank": {str(k): by_rank.get(k) for k in (1, 2, 3, 5, 10, 20, 50, 100, 200, 500, 1000)},
        "count_ge_500": sum(s >= .500 for s in scores), "count_ge_490": sum(s >= .490 for s in scores), "count_ge_487": sum(s >= .487 for s in scores),
        "count_gt_477": sum(s > .477 for s in scores), "count_ge_477": sum(s >= .477 for s in scores),
        "ours": [{"rank": int(r["Rank"]), "team": r["TeamName"], "score": float(r["Score"]), "submissions": int(r["SubmissionCount"]), "last": r["LastSubmissionDate"]} for r in ours],
        "top10": [{"rank": int(r["Rank"]), "team": r["TeamName"], "score": float(r["Score"]), "submissions": int(r["SubmissionCount"]), "last": r["LastSubmissionDate"]} for r in rows[:10]],
    }


def kmeta(k) -> dict:
    return {
        "ref": k.ref, "title": k.title, "author": k.author, "votes": k.total_votes, "last_run": str(k.last_run_time), "version": k.current_version_number,
        "title_score": stated_score(k.title) if stated_score(k.title) is not None else stated_score(k.ref),
    }


def kfull(k) -> dict:
    d = kmeta(k)
    d.update({"datasets": list(k.dataset_data_sources or []), "kernels": list(k.kernel_data_sources or []), "models": list(k.model_data_sources or []),
              "competitions": list(k.competition_data_sources or []), "gpu": k.enable_gpu, "internet": k.enable_internet, "private": k.is_private, "kernel_type": k.kernel_type})
    return d


def listing(api: KaggleApi, sort_by: str, pages: int) -> list:
    out = []
    for p in range(1, pages + 1):
        ks = api.kernels_list(competition=COMPETITION, sort_by=sort_by, page=p, page_size=100) or []
        out += [k for k in ks if k is not None]
        if len(ks) < 100:
            break
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", required=True)
    ap.add_argument("--pages", type=int, default=3)
    ap.add_argument("--out", type=Path, default=REPO / "experiments/exp030/manifests/frontier_survey.json")
    a = ap.parse_args()
    api = KaggleApi()
    api.authenticate()
    lb = leaderboard(api, a.tag)
    by_score = listing(api, "scoreDescending", a.pages)
    by_votes = listing(api, "voteCount", a.pages)
    by_date = listing(api, "dateRun", 1)
    seen: dict[str, object] = {}
    for k in by_score + by_votes + by_date:
        seen.setdefault(k.ref, k)
    detail_refs = [k.ref for k in by_score[:10]]
    detail_refs += [r for r, k in seen.items() if (kmeta(k)["title_score"] or 0) >= .487 and (k.total_votes or 0) >= 20 and r not in detail_refs]
    claims_500 = sorted((kmeta(k) for k in seen.values() if (kmeta(k)["title_score"] or 0) >= .500), key=lambda d: (-(d["title_score"] or 0), d["last_run"]))
    reading = {
        "utc": datetime.now(timezone.utc).isoformat(timespec="seconds"), "competition": COMPETITION, "leaderboard": lb,
        "kernels": {
            "note": "kernels_list exposes no score; 'title_score' is the largest 0.4xx / 0.5xx number in the title or slug (a stated claim, not a measurement); the scoreDescending order is Kaggle's",
            "listed": len(seen),
            "score_order_top30": [kmeta(k) for k in by_score[:30]],
            "vote_order_top30": [kmeta(k) for k in by_votes[:30]],
            "recent_top20": [kmeta(k) for k in by_date[:20]],
            "detail": [kfull(seen[r]) for r in detail_refs],
            "title_claims_ge_500": claims_500,
            "title_claims_ge_487_votes_ge_20": sorted((kmeta(k) for k in seen.values() if (kmeta(k)["title_score"] or 0) >= .487 and (k.total_votes or 0) >= 20), key=lambda d: (-(d["title_score"] or 0), -(d["votes"] or 0))),
        },
    }
    doc = json.loads(a.out.read_text()) if a.out.exists() else {}
    doc[a.tag] = reading
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(doc, indent=1, default=str) + "\n")
    print(json.dumps({"tag": a.tag, "teams": lb["teams"], "score_at_rank": lb["score_at_rank"], "ge_500": lb["count_ge_500"], "ge_487": lb["count_ge_487"], "gt_477": lb["count_gt_477"],
                      "ours": lb["ours"], "listed": len(seen), "detail": len(detail_refs), "claims_ge_500": len(claims_500)}, indent=1))


if __name__ == "__main__":
    main()
