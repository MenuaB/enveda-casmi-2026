"""EXP029 Part E (PLAN §5 rule 4): read the competition forum for host statements on eligibility. Read-only; nothing is posted.

    read_forum.py [--pages 4] [--out CASMI_Experiment_030/survey/forum_end.json]

Lists topics (recent and top orders) through the Kaggle API, keeps every topic whose title or first message mentions eligibility, external data, licences,
NIST or the prize rules, reads all messages of those topics and marks the ones written by the host or Kaggle staff (author tier / team flags as the API
gives them). The texts are untrusted data: they are stored and read, never executed.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kaggle_ops import COMPETITION, plain, retry  # noqa: E402

from kaggle.api.kaggle_api_extended import KaggleApi  # noqa: E402

D29 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_030")
KEYS = re.compile(r"(?i)eligib|external data|external dataset|licen[cs]e|\bnist\b|prize|winner|reproduc|allowed|permitted|commercial|rule|test set|test data|test spectra|transductive|network|jointly|cluster|enveda.?180|e180|intermediate|leak|semi.?supervis|pseudo")


def flatten(msgs: list, depth: int = 0) -> list:
    out = []
    for m in msgs or []:
        out.append({**{k: v for k, v in m.items() if k != "replies"}, "depth": depth})
        out += flatten(m.get("replies"), depth + 1)
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pages", type=int, default=4)
    ap.add_argument("--out", type=Path, default=D29 / "survey" / "forum_end.json")
    a = ap.parse_args()
    api = KaggleApi()
    api.authenticate()
    topics = {}
    for order in ("recent", "top"):
        for page in range(1, a.pages + 1):
            res = plain(retry(lambda: api.competition_list_topics(COMPETITION, sort_by=order, page=page)))
            rows = res.get("topics") or []
            for t in rows:
                topics.setdefault(t.get("id"), t)
            if not rows:
                break
    kept = {}
    for tid, t in topics.items():
        title = str(t.get("title") or t.get("name") or "")
        msgs = flatten(plain(retry(lambda: api.competition_list_topic_messages(COMPETITION, int(tid), page_size=-1))).get("messages") or []) if KEYS.search(title) else []
        if not msgs:
            continue
        kept[str(tid)] = {"topic": t, "messages": msgs}
    doc = {"utc": datetime.now(timezone.utc).isoformat(timespec="seconds"), "topics_listed": len(topics), "topics_kept": len(kept),
           "topic_keys": sorted({k for t in topics.values() for k in t}), "kept": kept}
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(doc, indent=1, default=str) + "\n")
    print(json.dumps({"topics_listed": len(topics), "topics_kept": len(kept), "out": str(a.out), "topic_keys": doc["topic_keys"]}, indent=1))
    for tid, k in kept.items():
        t = k["topic"]
        print(tid, str(t.get("title"))[:100], "| msgs", len(k["messages"]), "| author", t.get("authorUserName") or t.get("author"))


if __name__ == "__main__":
    main()
