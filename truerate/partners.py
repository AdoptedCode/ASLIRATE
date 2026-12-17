"""Lower-cost partner offers (no AI).

Partner offers come from data/partner_offers.json, written and kept up to date by
the team from each lender's published terms. For the same amount, tenure and loan
type as the offer being checked, each partner's real yearly cost (APR) is worked
out with calc.compute_cost, exactly like the user's offer. Only offers with a
lower APR are shown, sorted by APR (never by referral fee), at most MAX_SHOWN.

Referral links are shown as given in the file (https only). Nothing about the
user or their offer is added to the link.

File format (a JSON list; every field except the optional ones is required):
{
  "id": "lender-x-personal",
  "lender": "Lender X",                       # name shown to users
  "regulated_entity": "Lender X Finance Ltd",  # the RBI-regulated lender behind the offer
  "loan_types": ["personal_app"],              # any of loan_types.TYPES
  "rate_pct": 13.5, "rate_type": "reducing",   # published rate per year
  "processing_fee_pct": 1.0,                   # optional, % of the loan amount
  "processing_fee_min": 999,                   # optional, rupees
  "processing_fee_max": 5000,                  # optional, rupees
  "other_fees": 0,                             # optional, fixed upfront rupees
  "fees_include_gst": false,                   # optional, default false (GST is added)
  "min_amount": 10000, "max_amount": 500000,
  "min_tenure_months": 6, "max_tenure_months": 60,
  "referral_url": "https://...",
  "as_of": "2026-12-01"                        # date the terms were checked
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

DEFAULT_FILE = Path(__file__).resolve().parent.parent / "data" / "partner_offers.json"
MAX_SHOWN = 3
MIN_APR_GAIN = 0.05  # percentage points; smaller differences are not "lower"


@dataclass
class PartnerOffer:
    id: str
    lender: str
    regulated_entity: str
    loan_types: list
    rate_pct: float
    rate_type: str
    min_amount: float
    max_amount: float
    min_tenure_months: int
    max_tenure_months: int
    referral_url: str
    as_of: str
    processing_fee_pct: float = 0.0
    processing_fee_min: float = 0.0
    processing_fee_max: Optional[float] = None
    other_fees: float = 0.0
    fees_include_gst: bool = False

    def upfront_fee(self, principal: float) -> float:
        fee = principal * self.processing_fee_pct / 100.0
        fee = max(fee, self.processing_fee_min or 0.0)
        if self.processing_fee_max is not None:
            fee = min(fee, self.processing_fee_max)
        return round(fee + (self.other_fees or 0.0), 2)


REQUIRED = ("id", "lender", "regulated_entity", "loan_types", "rate_pct", "rate_type", "min_amount",
            "max_amount", "min_tenure_months", "max_tenure_months", "referral_url", "as_of")


def _validate(raw: dict) -> PartnerOffer:
    missing = [k for k in REQUIRED if k not in raw]
    if missing:
        raise ValueError(f"partner offer {raw.get('id', '?')}: missing {', '.join(missing)}")
    url = urlparse(str(raw["referral_url"]))
    if url.scheme != "https" or not url.netloc:
        raise ValueError(f"partner offer {raw['id']}: referral_url must be an https link")
    if raw["rate_type"] not in ("flat", "reducing"):
        raise ValueError(f"partner offer {raw['id']}: rate_type must be flat or reducing")
    bad = [t for t in raw["loan_types"] if t not in loan_types.TYPES]
    if bad:
        raise ValueError(f"partner offer {raw['id']}: unknown loan type {bad}")
    fields = {k: raw[k] for k in PartnerOffer.__dataclass_fields__ if k in raw}
    return PartnerOffer(**fields)


def load_offers(path: Path = DEFAULT_FILE) -> list[PartnerOffer]:
    """Missing file -> no offers. A malformed file raises ValueError (fail loudly at start-up)."""
    path = Path(path)
    if not path.exists():
        return []
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, list):
        raise ValueError("partner_offers.json must be a JSON list")
    return [_validate(x) for x in data]


def find_lower_cost(offers: list[PartnerOffer], report: dict, gst_pct: float = 18.0) -> dict:
    """Partner offers with a lower APR than the checked offer, for the same amount,
    tenure and loan type. Returns {status, offers, user_apr_pct}."""
    cost = report.get("cost")
    loan_type = (report.get("loan_type") or {}).get("used")
    if not offers:
        return {"status": "no_partners", "offers": []}
    if not cost or cost.get("apr_pct") is None or not cost.get("principal") or not cost.get("tenure_months"):
        return {"status": "no_cost", "offers": []}
    principal, tenure, user_apr = cost["principal"], int(cost["tenure_months"]), cost["apr_pct"]
    found = []
    for o in offers:
        if loan_type not in o.loan_types:
            continue
        if not (o.min_amount <= principal <= o.max_amount and o.min_tenure_months <= tenure <= o.max_tenure_months):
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
                "id": o.id, "lender": o.lender, "regulated_entity": o.regulated_entity,
                "rate_pct": o.rate_pct, "rate_type": o.rate_type, "apr_pct": round(c.apr_pct, 2),
                "emi": c.emi, "upfront_fees": c.upfront_fees_total, "total_cost": c.total_cost,
                "saving": round(cost["total_cost"] - c.total_cost, 2) if cost.get("total_cost") is not None else None,
                "referral_url": o.referral_url, "as_of": o.as_of,
            })
    found.sort(key=lambda x: (x["apr_pct"], x["lender"]))
    return {"status": "found" if found else "none_lower", "offers": found[:MAX_SHOWN],
            "user_apr_pct": user_apr, "principal": principal, "tenure_months": tenure}
