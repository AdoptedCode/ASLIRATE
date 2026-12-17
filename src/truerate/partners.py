"""Other lenders' published rates (no AI).

data/market_offers.json lists lenders' published terms, researched by the team from
each lender's own page or, where noted, a comparison site (field "source"). Each
entry uses the LOWEST published rate together with the HIGHEST published fee, so
nobody is shown a rate they could not get with a fee that looks smaller than it is.

For the same amount, tenure and loan type as the offer being checked, each
lender's real yearly cost (APR) is worked out with calc.compute_cost, exactly like
the user's offer. Only offers with a lower APR are shown, lowest first, at most
MAX_SHOWN. Links point to the lender's page (https only); nothing about the user is
added to them. There are no referral or commission fields.

Entry format (required: id, lender, regulated_entity, loan_types, rate_pct,
rate_type, url, source_url, source, as_of; the rest optional):
{
  "id": "...", "lender": "...", "regulated_entity": "...", "product": "Personal loan",
  "loan_types": ["personal_app"], "rate_pct": 9.99, "rate_type": "reducing",
  "processing_fee_pct": 1.5, "processing_fee_min": 1000, "processing_fee_max": 15000,
  "other_fees": 0, "fees_include_gst": false,
  "min_amount": null, "max_amount": null, "min_tenure_months": null, "max_tenure_months": null,
  "url": "https://lender page", "source_url": "https://where the numbers came from",
  "source": "lender" | "comparison_site", "as_of": "YYYY-MM-DD"
}
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Optional
from urllib.parse import urlparse

from . import loan_types
from .calc import CalcError, Fee, compute_cost

DEFAULT_FILE = Path(__file__).resolve().parent.parent / "data" / "market_offers.json"
MAX_SHOWN = 3
MIN_APR_GAIN = 0.05  # percentage points; smaller differences are not "lower"
SOURCES = ("lender", "comparison_site")


@dataclass
class MarketOffer:
    id: str
    lender: str
    regulated_entity: str
    loan_types: list
    rate_pct: float
    rate_type: str
    url: str
    source_url: str
    source: str
    as_of: str
    product: str = ""
    processing_fee_pct: float = 0.0
    processing_fee_min: float = 0.0
    processing_fee_max: Optional[float] = None
    other_fees: float = 0.0
    fees_include_gst: bool = False
    min_amount: Optional[float] = None
    max_amount: Optional[float] = None
    min_tenure_months: Optional[int] = None
    max_tenure_months: Optional[int] = None

    def upfront_fee(self, principal: float) -> float:
        fee = principal * (self.processing_fee_pct or 0.0) / 100.0
        fee = max(fee, self.processing_fee_min or 0.0)
        if self.processing_fee_max is not None:
            fee = min(fee, self.processing_fee_max)
        return round(fee + (self.other_fees or 0.0), 2)

    def fits(self, principal: float, tenure: int) -> bool:
        return ((self.min_amount is None or principal >= self.min_amount)
                and (self.max_amount is None or principal <= self.max_amount)
                and (self.min_tenure_months is None or tenure >= self.min_tenure_months)
                and (self.max_tenure_months is None or tenure <= self.max_tenure_months))


REQUIRED = ("id", "lender", "regulated_entity", "loan_types", "rate_pct", "rate_type",
            "url", "source_url", "source", "as_of")


def _https(u: str) -> bool:
    p = urlparse(str(u))
    return p.scheme == "https" and bool(p.netloc)


def _validate(raw: dict) -> MarketOffer:
    missing = [k for k in REQUIRED if k not in raw]
    if missing:
        raise ValueError(f"market offer {raw.get('id', '?')}: missing {', '.join(missing)}")
    if not _https(raw["url"]) or not _https(raw["source_url"]):
        raise ValueError(f"market offer {raw['id']}: url and source_url must be https links")
    if raw["rate_type"] not in ("flat", "reducing"):
        raise ValueError(f"market offer {raw['id']}: rate_type must be flat or reducing")
    if raw["source"] not in SOURCES:
        raise ValueError(f"market offer {raw['id']}: source must be one of {SOURCES}")
    bad = [t for t in raw["loan_types"] if t not in loan_types.TYPES]
    if bad:
        raise ValueError(f"market offer {raw['id']}: unknown loan type {bad}")
    fields = {k: raw[k] for k in MarketOffer.__dataclass_fields__ if k in raw}
    return MarketOffer(**fields)


def load_offers(path: Path = DEFAULT_FILE) -> list[MarketOffer]:
    """Missing file -> no offers. A malformed file raises ValueError (fail loudly at start-up)."""
    path = Path(path)
    if not path.exists():
        return []
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, list):
        raise ValueError(f"{path.name} must be a JSON list")
    return [_validate(x) for x in data]


def find_lower_cost(offers: list[MarketOffer], report: dict, gst_pct: float = 18.0) -> dict:
    """Published offers with a lower APR than the checked offer, for the same amount,
    tenure and loan type. Returns {status, offers, user_apr_pct, ...}."""
    cost = report.get("cost")
    loan_type = (report.get("loan_type") or {}).get("used")
    if not offers:
        return {"status": "no_offers", "offers": []}
    if not cost or cost.get("apr_pct") is None or not cost.get("principal") or not cost.get("tenure_months"):
        return {"status": "no_cost", "offers": []}
    principal, tenure, user_apr = cost["principal"], int(cost["tenure_months"]), cost["apr_pct"]
    found = []
    for o in offers:
        if loan_type not in o.loan_types or not o.fits(principal, tenure):
            continue
        fee = o.upfront_fee(principal)
        fees = [Fee("processing_fee", fee, gst_included=o.fees_include_gst)] if fee > 0 else []
        try:
            c = compute_cost(principal, tenure, quoted_rate_pct=o.rate_pct, rate_type=o.rate_type,
                             fees=fees, gst_pct=gst_pct)
        except CalcError:
            continue
        if c.apr_pct < user_apr - MIN_APR_GAIN:
            found.append({
                "id": o.id, "lender": o.lender, "product": o.product, "regulated_entity": o.regulated_entity,
                "rate_pct": o.rate_pct, "rate_type": o.rate_type, "apr_pct": round(c.apr_pct, 2),
                "emi": c.emi, "upfront_fees": c.upfront_fees_total, "total_cost": c.total_cost,
                "saving": round(cost["total_cost"] - c.total_cost, 2) if cost.get("total_cost") is not None else None,
                "url": o.url, "source_url": o.source_url, "source": o.source, "as_of": o.as_of,
            })
    found.sort(key=lambda x: (x["apr_pct"], x["lender"]))
    return {"status": "found" if found else "none_lower", "offers": found[:MAX_SHOWN],
            "user_apr_pct": user_apr, "principal": principal, "tenure_months": tenure}
