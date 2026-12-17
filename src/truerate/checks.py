"""Audit one loan offer: required KFS items, fees, real cost and warning flags.

Returns language-neutral codes and numbers. messages.render() turns them into
pre-written text in English, Hindi or Marathi. Nothing here generates text.

Required items follow RBI KFS circular RBI/2024-25/18, Annex A. An item with no
matching clause is reported as "not found in the text provided" -- that is not
proof it is missing from the real loan documents.
"""

from __future__ import annotations

import re

from dataclasses import dataclass, field
from typing import Optional

from . import extract, loan_types, traps
from .calc import CalcError, Fee, GST_DEFAULT_PCT, compute_cost, cost_schedule, emi_flat, emi_reducing

FEE_CATEGORIES = ("processing_fee", "documentation_charge", "insurance_addon")
THIRD_PARTY_FEES = ("insurance_addon",)
CONTINGENT_CATEGORIES = ("late_payment_penal", "prepayment_foreclosure")
RATE_CATEGORIES = ("flat_rate_quote", "reducing_rate_quote")
# Deterministic fallback for the quoted rate, used when no clause was filed as a rate:
# an interest word plus a percent, in a clause that is not about fees or penalties.
INTEREST_WORDS = re.compile(r"interest|\broi\b|rate\s+of\s+interest|byaa?j|vyaj|ब्याज|व्याज", re.I)
# EMI from the text (no model): the clause must not be about the price, and lines that
# say "EMI", "per month" or "x 6 months" come first. A model match alone is not enough.
EMI_HINT = re.compile(r"\bemi\b|instal|per\s*month|/\s*mo|a\s+month|monthly|[x×]\s*\d+\s*(?:months?|mo)\b|"
                      r"ईएमआई|ईएमआय|किस्त|हप्त|प्रति\s*माह|दरमहा|हर\s*महीने|mahina|mahine", re.I)
EMI_TIMES = re.compile(r"(?:₹|rs\.?|inr)\s*([\d,]+(?:\.\d+)?)\s*[x×]\s*\d+\s*(?:months?|mo|महीन|महिन)", re.I)
# A fee read from the text that is at least this share of the loan is a total or a
# price that the matcher filed as a fee, not a fee (no fee in the test set is above 10%).
FEE_MAX_SHARE = 0.5
PENAL_WORDS = re.compile(r"late|overdue|penal|delay|default|bounce|दंड|विलंब|देरी|उशीर|चूक|थकीत|बाउंस|बाउन्स", re.I)

# (item key, categories that satisfy it). None = deterministic check.
REQUIRED_ITEMS: list[tuple[str, Optional[tuple[str, ...]]]] = [
    ("sanctioned_amount", None),
    ("loan_term", ("tenure",)),
    ("instalment_details", ("emi_amount",)),
    ("interest_rate_type", RATE_CATEGORIES),
    ("fees_lender", ("processing_fee", "documentation_charge")),
    ("fees_third_party", ("insurance_addon",)),
    ("apr", ("apr_stated",)),
    ("penal_charges", ("late_payment_penal",)),
    ("foreclosure_charges", ("prepayment_foreclosure",)),
    ("recovery_agent", ("recovery_agent",)),
    ("grievance", ("grievance_officer",)),
    ("cooling_off", ("cooling_off",)),
]

APR_MISMATCH_POINTS = 2.0
FEES_GAP_HIGH_POINTS = 5.0
EMI_MISMATCH_REL = 0.02
MAX_TEXT_CHARS = 20000
MAX_CLAUSES = 200


@dataclass
class OfferInput:
    text: str = ""
    principal: Optional[float] = None
    tenure_months: Optional[int] = None
    emi: Optional[float] = None
    quoted_rate_pct: Optional[float] = None
    rate_type: Optional[str] = None      # "flat" | "reducing" | None (unknown)
    gst_pct: float = GST_DEFAULT_PCT
    payment_model: str = "emi"           # "emi" | "bullet"
    extra_fees: list = field(default_factory=list)  # list[Fee]
    loan_type: Optional[str] = None      # one of loan_types.TYPES, or None to detect
    cash_price: Optional[float] = None   # shopping EMI: price if paid in full


def _flag(code, severity, **params):
    return {"code": code, "severity": severity, "params": params}


def analyse(offer: OfferInput, classifier, type_detector=None, trap_detector=None) -> dict:
    text = (offer.text or "")[:MAX_TEXT_CHARS]
    clauses = extract.split_clauses(text)[:MAX_CLAUSES]
    matches = classifier.classify(clauses) if clauses else []
    facts = [extract.facts(c) for c in clauses]
    rows = list(zip(clauses, matches, facts))

    def of(*cats):
        return [(c, m, f) for c, m, f in rows if m.category in cats]

    sources = {}

    # ---------------------------------------------------------------- loan type
    detection = None
    if offer.loan_type in loan_types.TYPES:
        used_type, type_source = offer.loan_type, "user"
    elif type_detector is not None and text.strip():
        detection = type_detector.detect(text, clauses)
        if detection["type"] == loan_types.UNCLEAR:
            used_type, type_source = "personal_app", "unclear"
        else:
            used_type, type_source = detection["type"], "detected"
    else:
        used_type, type_source = "personal_app", "default"

    # ---------------------------------------------------------------- inputs
    principal = offer.principal
    # Sanctioned amount: deterministic (loan-amount words + an amount, no fee words).
    sanctioned = [(c, m, f) for c, m, f in rows
                  if f.loan_amount_words and f.amounts and not f.fee_words and m.category != "emi_amount"]
    sanctioned_texts = {r[0] for r in sanctioned}
    if principal:
        sources["principal"] = "input"
    elif sanctioned:
        principal = max(sanctioned[0][2].amounts)
        sources["principal"] = "text"

    tenure = offer.tenure_months
    tenure_clauses = [(c, m, f) for c, m, f in rows if f.tenure_months]
    tenure_clauses.sort(key=lambda r: r[1].category != "tenure")
    if tenure:
        sources["tenure_months"] = "input"
    elif tenure_clauses:
        tenure = int(round(tenure_clauses[0][2].tenure_months))
        sources["tenure_months"] = "text"

    emi = offer.emi
    # EMI candidates, best first: "₹4,167 x 6 months" (fixed rule, whatever topic the
    # matcher gave the sentence), then sentences Param 2 filed as an EMI amount, those
    # that say "EMI" / "per month" first. A price line is never the EMI.
    emi_clauses = [r for r in of("emi_amount") if r[2].amounts and not loan_types.PRICE_WORDS.search(r[0])]
    emi_clauses.sort(key=lambda r: 0 if EMI_HINT.search(r[0]) else 1)
    emi_candidates = []
    for c in clauses:
        m = EMI_TIMES.search(extract.normalise(c))
        if m:
            emi_candidates.append(float(m.group(1).replace(",", "")))
    emi_candidates += [r[2].amounts[0] for r in emi_clauses]
    if emi:
        sources["emi"] = "input"
    elif emi_candidates:
        emi = emi_candidates[0]
        sources["emi"] = "text"
    payment_model = offer.payment_model
    if used_type == "gold_loan" and not emi:
        payment_model = "bullet"  # gold loans: one payment at the end unless an EMI is given

    cash_price = offer.cash_price
    if used_type == "shopping_emi":
        if cash_price:
            sources["cash_price"] = "input"
        else:
            cash_price = loan_types.find_cash_price(clauses)
            if cash_price:
                sources["cash_price"] = "text"
        if not principal and cash_price:
            principal = cash_price
            sources["principal"] = sources["cash_price"]
    # An instalment read from the text can never be as large as the whole loan.
    if sources.get("emi") == "text" and principal and tenure and tenure > 1 and emi >= principal:
        smaller = [a for a in emi_candidates if a < principal]
        emi = smaller[0] if smaller else None
        if emi is None:
            sources.pop("emi", None)

    quoted = offer.quoted_rate_pct
    rate_type = offer.rate_type if offer.rate_type in ("flat", "reducing") else None
    rate_clause = None
    rate_rows = [r for r in rows if r[1].category in RATE_CATEGORIES and r[2].percents]
    if not rate_rows:  # rate words + a percent in a clause the matcher did not file as a fee/APR/penal
        rate_rows = [r for r in rows if r[2].rate_type and r[2].percents
                     and r[1].category not in FEE_CATEGORIES + CONTINGENT_CATEGORIES + ("apr_stated",)]
    if not rate_rows:  # last resort: interest word + percent, no fee or penalty words
        rate_rows = [r for r in rows if r[2].percents and INTEREST_WORDS.search(r[0])
                     and not r[2].fee_words and not PENAL_WORDS.search(r[0])
                     and r[1].category != "apr_stated"]
    monthly = None
    if rate_rows:
        rate_clause = rate_rows[0]
    if quoted is not None:
        sources["quoted_rate_pct"] = "input"
    elif rate_clause:
        p = rate_clause[2].percents[0]
        quoted = p.value * 12 if p.period == "month" else p.value
        if p.period == "month":
            monthly = p.value
        sources["quoted_rate_pct"] = "text"
    if rate_type:
        sources["rate_type"] = "input"
    elif rate_clause and rate_clause[2].rate_type:
        # Only explicit words ("flat", "reducing", "घटते शेष"...) set the type; a sentence
        # merely resembling a flat-rate example is not evidence (the real model files
        # "16% वार्षिक" under flat_rate_quote).
        rate_type = rate_clause[2].rate_type
        sources["rate_type"] = "text"
    floating = any(f.floating for _, m, f in rows)

    stated_apr = None
    for c, m, f in of("apr_stated"):
        if f.percents:
            stated_apr = f.percents[0].value
            break

    # ---------------------------------------------------------------- fees
    gst_default_included = any(f.gst_included is True for c, m, f in of("gst"))
    threshold = getattr(classifier, "threshold", 0.0)
    fee_rows = []
    for c, m, f in rows:
        cat = m.category
        # "Processing fee 1% + GST" may land nearest to the GST examples. If the
        # runner-up is a fee category above threshold and the sentence carries
        # its own amount (or a percent that is not the GST rate), treat it as that fee.
        if (cat == "gst" and m.runner_up in FEE_CATEGORIES and (m.runner_up_score or 0) >= threshold
                and f.fee_words and (f.amounts or any(p.value != offer.gst_pct for p in f.percents))):
            cat = m.runner_up
        if cat in FEE_CATEGORIES and not (f.fee_words or f.amounts or f.percents):
            continue  # "Lowest price for you": no fee word, no amount, no percent -> not a fee
        if cat in FEE_CATEGORIES:
            fee_rows.append((c, cat, f))
    effective = {c: cat for c, cat, _ in fee_rows}  # clause -> category after the GST rule
    fee_items, fees = [], []
    seen = set()
    for c, cat, f in fee_rows:
        if c in sanctioned_texts:
            continue  # the loan-amount sentence is never a fee, whatever the matcher said
        if f.amounts and any(a in (principal, cash_price) for a in f.amounts[:1]):
            continue  # an amount equal to the loan or the product price is not a fee
        if f.amounts and principal and f.amounts[0] >= principal * FEE_MAX_SHARE:
            continue  # "Pay ₹61,605" on a ₹59,900 loan is a total, not a fee
        amount, basis, pct = None, None, None
        if f.amounts:
            amount, basis = f.amounts[0], "amount"
        elif f.percents and principal:
            pct = f.percents[0].value
            amount, basis = principal * pct / 100.0, "percent"
        elif f.percents:
            pct, basis = f.percents[0].value, "percent"
        key = (cat, round(amount or -1, 2))
        if key in seen:
            continue
        seen.add(key)
        if f.gst_included is not None:
            gst_included, gst_assumed = f.gst_included, False
        else:
            gst_included, gst_assumed = gst_default_included, not gst_default_included
        item = {"key": cat, "clause": c, "amount": amount, "basis": basis, "percent": pct,
                "gst_included": gst_included, "gst_assumed": gst_assumed,
                "third_party": cat in THIRD_PARTY_FEES, "counted": amount is not None,
                "in_quoted_rate": False, "in_apr": amount is not None}
        if amount is not None:
            fee = Fee(cat, amount, gst_included=gst_included,
                      third_party=cat in THIRD_PARTY_FEES)
            item["gst"] = fee.gst(offer.gst_pct)
            item["total"] = fee.total(offer.gst_pct)
            fees.append(fee)
        fee_items.append(item)
    for fee in offer.extra_fees:
        fees.append(fee)
        fee_items.append({"key": fee.key, "clause": None, "amount": fee.amount, "basis": "amount",
                          "percent": None, "gst_included": fee.gst_included, "gst_assumed": False,
                          "third_party": fee.third_party, "counted": True, "in_quoted_rate": False,
                          "in_apr": True, "gst": fee.gst(offer.gst_pct), "total": fee.total(offer.gst_pct)})

    contingent = [{"key": m.category, "clause": c, "amounts": f.amounts,
                   "percents": [p.value for p in f.percents]}
                  for c, m, f in of(*CONTINGENT_CATEGORIES)]

    # Rate type not stated: let the arithmetic decide when the EMI matches one of them.
    if (rate_type is None and emi and quoted and principal and tenure and tenure > 1
            and payment_model == "emi"):
        red, flt = emi_reducing(principal, quoted, tenure), emi_flat(principal, quoted, tenure)
        guess, exp = ("reducing", red) if abs(emi - red) <= abs(emi - flt) else ("flat", flt)
        if abs(emi - exp) / exp <= EMI_MISMATCH_REL:
            rate_type = guess
            sources["rate_type"] = "emi"

    # ---------------------------------------------------------------- cost
    cost, cost_error, sched = None, None, []
    if not principal or not tenure:
        cost_error = "missing_inputs"
    else:
        try:
            cost_obj = compute_cost(principal, tenure, quoted_rate_pct=quoted,
                                    rate_type=rate_type or "reducing", emi=emi, fees=fees,
                                    gst_pct=offer.gst_pct, payment_model=payment_model)
            cost = cost_obj.to_dict()
            cost["rate_type"] = rate_type
            sched = cost_schedule(cost_obj)
        except CalcError as exc:
            cost_error = exc.code

    # ---------------------------------------------------------------- required items
    required = []
    for key, cats in REQUIRED_ITEMS:
        if key == "cooling_off" and used_type not in loan_types.TYPES_WITH_COOLING_OFF:
            continue
        hit = None
        if key == "sanctioned_amount":
            hit = sanctioned[0][0] if sanctioned else None
        else:
            found = [r for r in rows if effective.get(r[0], r[1].category) in cats]
            if found:
                hit = found[0][0]
            elif key == "loan_term" and tenure_clauses:
                hit = tenure_clauses[0][0]
        required.append({"key": key, "found": hit is not None, "clause": hit})
    for key, rx in loan_types.TYPE_EXTRA_ITEMS[used_type]:
        hit = next((c for c in clauses if rx.search(c)), None)
        required.append({"key": key, "found": hit is not None, "clause": hit})

    # ---------------------------------------------------------------- flags
    flags = []
    if cost:
        apr = cost["apr_pct"]
        if rate_type == "flat" and quoted is not None and payment_model == "emi":
            flags.append(_flag("flat_rate", "high", quoted=quoted, apr=apr))
        if monthly is not None:
            flags.append(_flag("monthly_rate", "medium", monthly=monthly, annual=quoted))
        if quoted is not None and cost["upfront_fees_total"] > 0 and payment_model == "emi":
            gap = apr - (cost["apr_no_fees_pct"] if rate_type == "flat" else quoted)
            flags.append(_flag("fees_outside_rate", "high" if gap > FEES_GAP_HIGH_POINTS else "medium",
                               fees=cost["upfront_fees_total"], net=cost["net_disbursed"],
                               principal=cost["principal"], apr=apr, quoted=quoted))
        if stated_apr is not None and abs(stated_apr - apr) > APR_MISMATCH_POINTS:
            flags.append(_flag("apr_mismatch", "high", stated=stated_apr, computed=apr,
                               diff=abs(stated_apr - apr)))
        if emi and quoted is not None and payment_model == "emi":
            expected = (emi_flat if rate_type == "flat" else emi_reducing)(principal, quoted, tenure)
            if abs(emi - expected) / expected > EMI_MISMATCH_REL:
                flags.append(_flag("emi_mismatch", "medium", emi=emi, expected=expected,
                                   quoted=quoted, rate_type=rate_type or "reducing"))
        if any(i["gst_assumed"] and i["counted"] for i in fee_items):
            flags.append(_flag("gst_assumed", "info", gst=offer.gst_pct, apr_wo=cost["apr_without_gst_pct"]))
        if quoted is not None and rate_type is None and payment_model == "emi" and not emi:
            flags.append(_flag("rate_type_assumed", "info"))
    for item in fee_items:
        if item["key"] == "insurance_addon":
            flags.append(_flag("insurance_addon", "medium", amount=item["total"] if item["counted"] else None))
    for item in fee_items:
        if not item["counted"]:
            flags.append(_flag("fee_no_amount", "medium", fee=item["key"], percent=item["percent"]))
    for c in contingent:
        if (c["key"] == "late_payment_penal" and not c["amounts"] and not c["percents"]
                and PENAL_WORDS.search(c["clause"])):  # "Not available at this Pincode" is no penalty
            flags.append(_flag("penal_no_amount", "medium"))
            break

    # ---------------------------------------------------------------- type-specific rules
    norm_text = extract.normalise(text)
    if used_type == "shopping_emi":
        flags += loan_types.shopping_flags(norm_text, cost, cash_price)
    elif used_type == "gold_loan":
        flags += loan_types.gold_flags(norm_text, payment_model)
    elif used_type == "home_loan":
        flags += loan_types.home_flags(norm_text, floating,
                                       [c for c in contingent if c["key"] == "prepayment_foreclosure"])

    # ---------------------------------------------------------------- trap patterns
    trap_hits = trap_detector.match(clauses) if trap_detector is not None else []
    trap_hits = traps.confirm_from_numbers(trap_hits, flags, cost)

    missing = sum(1 for r in required if not r["found"])
    severities = {f["severity"] for f in flags}
    serious_traps = {"advance_fee", "personal_account_payment"}
    if "high" in severities or any(h["code"] in serious_traps for h in trap_hits):
        verdict = "red"
    elif "medium" in severities or trap_hits or missing >= 4:
        verdict = "amber"
    else:
        verdict = "green"

    return {
        "inputs": {"principal": principal, "tenure_months": tenure, "emi": emi,
                   "quoted_rate_pct": quoted, "rate_type": rate_type, "gst_pct": offer.gst_pct,
                   "payment_model": payment_model, "floating": floating, "cash_price": cash_price,
                   "stated_apr_pct": stated_apr, "sources": sources},
        "loan_type": {"used": used_type, "source": type_source, "detection": detection},
        "traps": trap_hits,
        "cost": cost,
        "cost_error": cost_error,
        "fees": fee_items,
        "contingent": contingent,
        "required": required,
        "missing_count": missing,
        "flags": flags,
        "verdict": verdict,
        "clauses": [m.to_dict() for m in matches],
        "schedule": sched,
        "threshold": getattr(classifier, "threshold", None),
    }
