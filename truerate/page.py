"""Pick the loan-offer part of a web page with Param 2 Embedding.

The browser extension sends a few candidate blocks of visible text (only after the
user clicks). Each block is split into clauses and every clause is matched against
the loan phrase bank (ClauseClassifier, i.e. Param 2 Embedding). A block's score is
the number of different loan topics among clauses scoring at least PAGE_MIN_SCORE,
then their count and mean similarity. A block also needs a rupee amount or a percent
(deterministic), because ordinary page text such as reviews or delivery notes can
score 0.6-0.8 against loan phrases with the real model. The best block is analysed
like any offer.
"""

from __future__ import annotations

import os
from typing import Optional, Sequence

from . import extract

MAX_SECTIONS = 8
MAX_SECTION_CHARS = 6000
MAX_CLAUSES_PER_SECTION = 60
NOT_LOAN = ("other", "unclear")
# From the first real-API check (17 Dec 2026): loan clauses scored 0.80-0.92, page
# noise up to 0.76. Tune with TRUERATE_PAGE_THRESHOLD.
PAGE_MIN_SCORE = float(os.environ.get("TRUERATE_PAGE_THRESHOLD", "") or 0.70)


def rank_sections(classifier, sections: Sequence[str], min_score: Optional[float] = None) -> list[dict]:
    """[{index, loan_clauses, mean_score, categories}] sorted best first. One embedding
    request batch covers all clauses of all sections (vectors are cached)."""
    min_score = PAGE_MIN_SCORE if min_score is None else min_score
    spans, clauses = [], []
    for i, s in enumerate(sections[:MAX_SECTIONS]):
        cl = extract.split_clauses(extract.normalise(s[:MAX_SECTION_CHARS]))[:MAX_CLAUSES_PER_SECTION]
        spans.append((i, len(clauses), len(clauses) + len(cl)))
        clauses.extend(cl)
    matches = classifier.classify(clauses) if clauses else []
    ranked = []
    for i, a, b in spans:
        text = sections[i]
        has_money = bool(extract.parse_amounts(text) or extract.parse_percents(text))
        hits = [m for m in matches[a:b] if m.category not in NOT_LOAN and m.score >= min_score] if has_money else []
        ranked.append({
            "index": i,
            "loan_clauses": len(hits),
            "mean_score": round(sum(m.score for m in hits) / len(hits), 4) if hits else 0.0,
            "categories": sorted({m.category for m in hits}),
        })
    ranked.sort(key=lambda r: (-len(r["categories"]), -r["loan_clauses"], -r["mean_score"], r["index"]))
    return ranked


def looks_like_offer(rank: dict) -> bool:
    """At least two different loan topics (e.g. EMI and tenure), not a lone mention."""
    return len(rank["categories"]) >= 2
