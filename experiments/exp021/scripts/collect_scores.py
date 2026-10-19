"""EXP021: read the public scores of the control and the eight probes from the competition's submission list into manifests/probe_scores.json.

A submission is recognised by its message prefix: `EXP021 CTRL` or `EXP021 P<n>`. Scores are the rounded public values (+-.0005); a missing or null score is kept as null.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

from kaggle.api.kaggle_api_extended import KaggleApi

COMPETITION = "enveda-CASMI26-molecule-id-mass-spectra"
OUT = Path(__file__).resolve().parents[1] / "manifests/probe_scores.json"


def main() -> None:
    api = KaggleApi()
    api.authenticate()
    found: dict[str, dict] = {}
    for item in api.competition_submissions(COMPETITION, page_size=100):
        row = json.loads(str(item))
        match = re.match(r"EXP021 (CTRL|P\d)\b", row.get("description") or "")
        if match:
            found.setdefault(match.group(1), []).append({k: row.get(k) for k in ("ref", "status", "publicScore", "date", "description")})
    scores = {"R": {"ref": 57114944, "publicScore": "0.439", "note": "EXP019 R, 2026-10-12"}}
    for name, rows in sorted(found.items()):
        rows.sort(key=lambda r: r["date"])
        scores[name] = {"submissions": rows, "publicScore": next((r["publicScore"] for r in reversed(rows) if r["publicScore"] not in (None, "")), None)}
    OUT.write_text(json.dumps(scores, indent=2, sort_keys=True) + "\n")
    print(json.dumps({k: v.get("publicScore") for k, v in scores.items()}))


if __name__ == "__main__":
    sys.exit(main())
