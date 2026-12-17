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
import re
from typing import Optional, Sequence

from . import extract
from .loan_types import PRICE_WORDS

MAX_SECTIONS = 20  # Param 2 calls are unlimited: let it see more of the page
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
            "facts": offer_facts(text) if has_money else [],
        })
    # Param 2 topics and rule-found facts count equally; Param 2's mean score breaks ties.
    ranked.sort(key=lambda r: (-(len(r["categories"]) + len(r["facts"])), -r["mean_score"],
                               -r["loan_clauses"], r["index"]))
    return ranked


_EMI_FACT = re.compile(r"(?:₹|rs\.?|inr)\s*[\d,]+(?:\.\d+)?\s*(?:per\s*month|/\s*mo(?:nth)?\b|[x×]\s*\d+\s*months?)"
                       r"|\bemi\b[^\n]{0,25}(?:₹|rs\.?)\s*\d", re.I)
_RATE_FACT = re.compile(r"(?:interest|\broi\b|rate|ब्याज|व्याज)[^\n%]{0,40}\d+(?:\.\d+)?\s*%"
                        r"|\d+(?:\.\d+)?\s*%[^\n]{0,25}(?:interest|p\.?\s*a\.?|per\s*(?:annum|year)|ब्याज|व्याज)", re.I)
_FEE_FACT = re.compile(r"(?:processing|फीस|शुल्क)[^\n]{0,30}(?:₹|rs\.?|\d+(?:\.\d+)?\s*%)", re.I)


def offer_facts(text: str) -> list[str]:
    """Deterministic: which offer facts the block states (EMI amount, tenure, rate, fee)."""
    t = extract.normalise(text)
    facts = []
    if _EMI_FACT.search(t):
        facts.append("emi")
    if extract.parse_tenure_months(t):
        facts.append("tenure")
    if _RATE_FACT.search(t):
        facts.append("rate")
    if _FEE_FACT.search(t):
        facts.append("fee")
    return facts


def looks_like_offer(rank: dict) -> bool:
    """At least two different loan topics from Param 2 (e.g. EMI and tenure), or an EMI
    amount and a tenure found by the rules, not a lone mention."""
    return len(rank["categories"]) >= 2 or {"emi", "tenure"} <= set(rank.get("facts", []))


def price_line(price, section_text: str) -> Optional[str]:
    """Shopping pages show the product price at the top and the EMI plans elsewhere.
    The extension sends that price (e.g. "₹59,900"); when the picked block states no
    price of its own, "Product price: ₹59,900" is put in front of it so the cost can be
    worked out. Deterministic; returns None when there is nothing usable."""
    if not isinstance(price, str) or not price.strip() or len(price) > 100:
        return None
    if any(PRICE_WORDS.search(c) and extract.parse_amounts(c)
           for c in extract.split_clauses(section_text)):
        return None
    amounts = extract.parse_amounts(extract.normalise(price))
    if len(amounts) != 1 or amounts[0] < 100:
        return None
    return f"Product price: ₹{amounts[0]:,.0f}"
