"""Compare two loan offers, possibly written in different languages.

Each offer is analysed on its own (clauses classified with Param 2 Embedding,
maths in calc.py). Clauses are then aligned by category, which works across
languages because categories, not words, are compared. The cheaper offer is the
one with the lower APR once every upfront fee (and GST on it) is counted; total
cost in rupees is shown alongside because amounts and terms may differ.
"""

from __future__ import annotations

from typing import Optional

from .checks import CONTINGENT_CATEGORIES, FEE_CATEGORIES, OfferInput, analyse
from .phrases import CATEGORIES

ALIGN_CATEGORIES = [c for c in CATEGORIES if c != "other"]
CHARGE_CATEGORIES = tuple(FEE_CATEGORIES) + tuple(CONTINGENT_CATEGORIES)
SAME_APR_POINTS = 0.05  # APRs closer than this are reported as "about the same"


def _cats(report: dict) -> dict[str, list[str]]:
    out: dict[str, list[str]] = {}
    for c in report["clauses"]:
        out.setdefault(c["category"], []).append(c["text"])
    for f in report["fees"]:  # fees re-filed by the GST rule in checks.py
        if f["clause"] and f["clause"] not in out.get(f["key"], []):
            out.setdefault(f["key"], []).append(f["clause"])
    return out


def compare(a: OfferInput, b: OfferInput, classifier, type_detector=None, trap_detector=None) -> dict:
    ra = analyse(a, classifier, type_detector, trap_detector)
    rb = analyse(b, classifier, type_detector, trap_detector)
    ca, cb = _cats(ra), _cats(rb)

    aligned = [{"category": cat, "a": ca.get(cat, []), "b": cb.get(cat, [])}
               for cat in ALIGN_CATEGORIES if ca.get(cat) or cb.get(cat)]
    only_a = [cat for cat in CHARGE_CATEGORIES if ca.get(cat) and not cb.get(cat)]
    only_b = [cat for cat in CHARGE_CATEGORIES if cb.get(cat) and not ca.get(cat)]

    cheaper: Optional[str] = None
    apr_diff = cost_diff = None
    if ra["cost"] and rb["cost"]:
        apr_a, apr_b = ra["cost"]["apr_pct"], rb["cost"]["apr_pct"]
        apr_diff = apr_b - apr_a
        cost_diff = rb["cost"]["total_cost"] - ra["cost"]["total_cost"]
        if abs(apr_diff) < SAME_APR_POINTS:
            cheaper = "same"
        else:
            cheaper = "a" if apr_a < apr_b else "b"

    missing_a = {r["key"] for r in ra["required"] if not r["found"]}
    missing_b = {r["key"] for r in rb["required"] if not r["found"]}
    return {
        "a": ra, "b": rb,
        "aligned": aligned,
        "only_in_a": only_a, "only_in_b": only_b,
        "cheaper": cheaper,
        "apr_diff": apr_diff,           # b minus a, points
        "total_cost_diff": cost_diff,   # b minus a, rupees
        "same_terms": bool(ra["cost"] and rb["cost"]
                           and ra["cost"]["principal"] == rb["cost"]["principal"]
                           and ra["cost"]["tenure_months"] == rb["cost"]["tenure_months"]),
        "missing_only_a": sorted(missing_a - missing_b),
        "missing_only_b": sorted(missing_b - missing_a),
    }
