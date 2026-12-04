---
name: feedback-tail-credit-is-not-headroom
description: 2026-12-02 lesson (my error, caught by an outside review the user supplied): credit earned at ranks 2-25 is a lower bound on re-order headroom, not a ceiling; headroom = Recall@25 - MRR; measure it with single-rank probes
metadata:
  type: feedback
---

On 2026-12-02 the user supplied an outside review that caught an error in our record (CI-044, written 2026-11-03, and repeated by me on 12-02): I had read the .037 of MRR credit at ranks 2-25 as "the most any re-order can add". It is the opposite bound. A perfect re-order of the same list scores Recall@25, so headroom = Recall@25 - MRR, and the tail credit is its minimum (reached only if every tail answer sits at rank 2).

**Why:** the wrong reading made me tell the user that all remaining points were in molecules absent from every catalogue, and steer the plan there.

**How to apply:** before saying where the headroom is, name the quantity (earned credit, recall, or net change after displacement) and the probe that measures it. For re-order headroom use single-rank probes (rank k alone gives the share of answers at rank k) or cut lists (rank 1 only, ranks 1-2). State per-molecule values as 1 / N and .5 / N unless N has been measured. Related: [[feedback-run-the-defining-measurement-first]], [[project-class3-moat-analysis-2026-12-02]].
