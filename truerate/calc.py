"""Loan cost maths. No AI.

Follows RBI circular RBI/2024-25/18 (Key Facts Statement), Annex B (APR
illustration) and Annex C (repayment schedule), carried into the NBFC
Responsible Business Conduct Directions, 2025:

- APR is the IRR of the borrower's cash flows on the NET disbursed amount
  (sanctioned amount minus ALL upfront fees, including third-party fees routed
  through the lender), reducing balance, annualised as monthly IRR x 12
  (simple multiplication, not compounding). Solved here by bisection.
- GST on fees is added because the borrower pays it (default 18%). The APR
  without GST is also returned because RBI's Annex A footnote lets lenders
  show fees net of GST.
- Contingent charges (penal, foreclosure, bounce...) are NOT in the APR; they
  are listed separately by checks.py.

All rates in this module's public API are percentages (15.0 means 15%).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field, asdict
from typing import Iterable, Optional, Sequence

GST_DEFAULT_PCT = 18.0


class CalcError(ValueError):
    """Inputs cannot produce a cost. `code` is a stable key for messages.py."""

    def __init__(self, code: str, detail: str = ""):
        self.code = code
        super().__init__(detail or code)


def round_half_up(x: float, ndigits: int = 0) -> float:
    q = 10 ** ndigits
    return math.floor(x * q + 0.5) / q if x >= 0 else -math.floor(-x * q + 0.5) / q


# ------------------------------------------------------------------ EMI maths
def emi_reducing(principal: float, annual_rate_pct: float, n_months: int) -> float:
    r = annual_rate_pct / 1200.0
    if r == 0:
        return principal / n_months
    g = (1 + r) ** n_months
    return principal * r * g / (g - 1)


def emi_flat(principal: float, annual_rate_pct: float, n_months: int) -> float:
    """(P + P * rate * n/12) / n -- interest on the original principal throughout."""
    return (principal + principal * annual_rate_pct / 100.0 * n_months / 12.0) / n_months


def _npv(rate: float, flows: Sequence[tuple[float, float]]) -> float:
    return sum(amount / (1 + rate) ** t for t, amount in flows)


def monthly_irr(net_received: float, payments: Sequence[tuple[float, float]],
                tol: float = 1e-12, max_iter: int = 500) -> float:
    """Monthly rate r such that sum(amount / (1+r)^month) == net_received.

    `payments` is a list of (month_number, amount) the borrower pays.
    Solved by bisection (the NPV is strictly decreasing in r for positive payments).
    """
    if net_received <= 0:
        raise CalcError("net_not_positive", "net amount received must be positive")
    if not payments or any(a < 0 for _, a in payments):
        raise CalcError("bad_payments")
    f = lambda r: _npv(r, payments) - net_received
    lo, hi = -0.5, 1.0
    if f(lo) < 0:
        raise CalcError("payments_too_small", "the payments do not even repay half the amount")
    while f(hi) > 0:
        hi *= 2
        if hi > 1e6:
            raise CalcError("irr_not_found")
    for _ in range(max_iter):
        mid = (lo + hi) / 2
        if f(mid) > 0:
            lo = mid
        else:
            hi = mid
        if hi - lo < tol:
            break
    return (lo + hi) / 2


def apr_pct_from_flows(net_received: float, payments: Sequence[tuple[float, float]]) -> float:
    """APR = monthly IRR x 12, as a percentage (RBI Annex B)."""
    return monthly_irr(net_received, payments) * 12 * 100


def emi_flows(emi: float, n_months: int) -> list[tuple[float, float]]:
    return [(m, emi) for m in range(1, n_months + 1)]


def bullet_flows(principal: float, annual_rate_pct: float, n_months: int) -> list[tuple[float, float]]:
    """Single payment at the end (gold-loan style): principal + simple interest."""
    return [(n_months, principal * (1 + annual_rate_pct / 100.0 * n_months / 12.0))]


def implied_reducing_rate_pct(principal: float, emi: float, n_months: int) -> float:
    """Reducing-balance yearly rate that the EMI implies on the full principal."""
    return apr_pct_from_flows(principal, emi_flows(emi, n_months))


# ------------------------------------------------------------------ schedule
def schedule(principal: float, annual_rate_pct: float, n_months: int,
             emi: Optional[float] = None) -> list[dict]:
    """Repayment schedule in RBI Annex C layout.

    Uses the UNROUNDED EMI and unrounded balances internally; the returned rows
    hold values rounded to whole rupees for display. The final row clears the
    remaining balance.
    """
    r = annual_rate_pct / 1200.0
    if emi is None:
        emi = emi_reducing(principal, annual_rate_pct, n_months)
    rows = []
    outstanding = float(principal)
    for k in range(1, n_months + 1):
        interest = outstanding * r
        principal_part = emi - interest
        if k == n_months:
            principal_part = outstanding
        instalment = principal_part + interest
        rows.append({
            "no": k,
            "outstanding": round_half_up(outstanding),
            "principal": round_half_up(principal_part),
            "interest": round_half_up(interest),
            "instalment": round_half_up(instalment),
        })
        outstanding -= principal_part
    return rows


# ------------------------------------------------------------------ fees
@dataclass
class Fee:
    key: str                     # e.g. processing_fee, insurance_addon
    amount: float                # as stated
    gst_included: bool = False   # the stated amount already contains GST
    gst_applicable: bool = True
    third_party: bool = False    # paid to a third party via the lender (still in APR)

    def base(self, gst_pct: float) -> float:
        if self.gst_included and self.gst_applicable:
            return self.amount / (1 + gst_pct / 100.0)
        return self.amount

    def gst(self, gst_pct: float) -> float:
        return self.base(gst_pct) * gst_pct / 100.0 if self.gst_applicable else 0.0

    def total(self, gst_pct: float) -> float:
        return self.base(gst_pct) + self.gst(gst_pct)


# ------------------------------------------------------------------ cost
@dataclass
class CostResult:
    principal: float
    tenure_months: int
    emi: float                       # unrounded
    emi_source: str                  # "input" | "computed_reducing" | "computed_flat" | "bullet"
    payment_model: str               # "emi" | "bullet"
    quoted_rate_pct: Optional[float]
    rate_type: Optional[str]         # "flat" | "reducing" | None
    gst_pct: float
    upfront_fees_base: float
    upfront_fees_gst: float
    upfront_fees_total: float
    net_disbursed: float             # principal - upfront fees incl. GST
    total_repayable: float
    total_interest: float            # total_repayable - principal
    total_cost: float                # total_repayable - net_disbursed
    apr_pct: float                   # with GST on fees
    apr_without_gst_pct: float
    apr_no_fees_pct: float           # IRR on the full principal (effective reducing rate)
    payments: list = field(default_factory=list)

    def to_dict(self) -> dict:
        d = asdict(self)
        d.pop("payments")
        return d


def compute_cost(principal: float, tenure_months: int, *,
                 quoted_rate_pct: Optional[float] = None,
                 rate_type: Optional[str] = "reducing",
                 emi: Optional[float] = None,
                 fees: Iterable[Fee] = (),
                 gst_pct: float = GST_DEFAULT_PCT,
                 payment_model: str = "emi") -> CostResult:
    """Real yearly cost of a loan.

    - If `emi` is given it is used as what the borrower actually pays.
    - Otherwise the EMI comes from the quoted rate and its type (flat/reducing).
    - payment_model "bullet": one payment at the end (principal + simple interest
      at the quoted rate), used for gold loans.
    """
    try:
        principal = float(principal)
        tenure_months = int(tenure_months)
    except (TypeError, ValueError):
        raise CalcError("missing_inputs") from None
    if principal <= 0:
        raise CalcError("bad_principal")
    if not 1 <= tenure_months <= 600:
        raise CalcError("bad_tenure")
    if rate_type not in (None, "flat", "reducing"):
        raise CalcError("bad_rate_type")
    if quoted_rate_pct is not None and not 0 <= quoted_rate_pct <= 1000:
        raise CalcError("bad_rate")
    if not 0 <= gst_pct <= 100:
        raise CalcError("bad_gst")
    fees = list(fees)

    if payment_model == "bullet":
        if quoted_rate_pct is None:
            raise CalcError("missing_rate")
        payments = bullet_flows(principal, quoted_rate_pct, tenure_months)
        emi_value, source = payments[0][1], "bullet"
    elif payment_model == "emi":
        if emi is not None:
            if emi <= 0:
                raise CalcError("bad_emi")
            emi_value, source = float(emi), "input"
        elif quoted_rate_pct is not None:
            if rate_type == "flat":
                emi_value, source = emi_flat(principal, quoted_rate_pct, tenure_months), "computed_flat"
            else:
                emi_value, source = emi_reducing(principal, quoted_rate_pct, tenure_months), "computed_reducing"
        else:
            raise CalcError("missing_emi_or_rate")
        payments = emi_flows(emi_value, tenure_months)
    else:
        raise CalcError("bad_payment_model")

    base = sum(f.base(gst_pct) for f in fees)
    gst = sum(f.gst(gst_pct) for f in fees)
    total_fees = base + gst
    net = principal - total_fees
    if net <= 0:
        raise CalcError("fees_exceed_principal")

    total_repayable = sum(a for _, a in payments)
    return CostResult(
        principal=principal,
        tenure_months=tenure_months,
        emi=emi_value,
        emi_source=source,
        payment_model=payment_model,
        quoted_rate_pct=quoted_rate_pct,
        rate_type=rate_type if quoted_rate_pct is not None else None,
        gst_pct=gst_pct,
        upfront_fees_base=base,
        upfront_fees_gst=gst,
        upfront_fees_total=total_fees,
        net_disbursed=net,
        total_repayable=total_repayable,
        total_interest=total_repayable - principal,
        total_cost=total_repayable - net,
        apr_pct=apr_pct_from_flows(net, payments),
        apr_without_gst_pct=apr_pct_from_flows(principal - base, payments),
        apr_no_fees_pct=apr_pct_from_flows(principal, payments),
        payments=payments,
    )


def cost_schedule(cost: CostResult) -> list[dict]:
    """Annex C schedule for a computed cost: the actual instalment split at the
    reducing rate it implies on the full principal."""
    if cost.payment_model == "bullet":
        interest = cost.total_repayable - cost.principal
        return [{"no": cost.tenure_months, "outstanding": round_half_up(cost.principal),
                 "principal": round_half_up(cost.principal), "interest": round_half_up(interest),
                 "instalment": round_half_up(cost.total_repayable)}]
    return schedule(cost.principal, cost.apr_no_fees_pct, cost.tenure_months, cost.emi)
