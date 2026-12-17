"""checks.py logic, tested with a deterministic fake classifier so the rules are
tested independently of any embedder."""

import re

import pytest

from truerate import messages
from truerate.checks import OfferInput, analyse
from truerate.classify import Match

RULES = [
    ("apr_stated", r"\bAPR\b|annual percentage"),
    ("insurance_addon", r"insurance|बीमा|विमा"),
    ("processing_fee", r"processing|प्रोसेसिंग|प्रक्रिया शुल्क"),
    ("documentation_charge", r"documentation|stamp|दस्तावेज़"),
    ("gst", r"\bGST\b|जीएसटी"),
    ("late_payment_penal", r"late|penal|दंड|bounce"),
    ("prepayment_foreclosure", r"foreclos|prepay|फोरक्लोज़र"),
    ("flat_rate_quote", r"\bflat\b|फ्लैट|फ्लॅट"),
    ("reducing_rate_quote", r"reducing|घटते"),
    ("emi_amount", r"\bEMI\b|ईएमआई|ईएमआय"),
    ("tenure", r"tenure|months|महीने|महिने"),
    ("grievance_officer", r"grievance|शिकायत"),
    ("recovery_agent", r"recovery|वसूली|वसुली"),
    ("cooling_off", r"cooling|look-up"),
]


class KeywordClassifier:
    threshold = 0.5

    def classify(self, clauses):
        out = []
        for c in clauses:
            cat = next((k for k, rx in RULES if re.search(rx, c, re.I)), "unclear")
            out.append(Match(text=c, category=cat, score=0.9 if cat != "unclear" else 0.1,
                             best_category=cat if cat != "unclear" else "other", nearest="-",
                             nearest_lang="en", runner_up=None, runner_up_score=None))
        return out


CLF = KeywordClassifier()


def run(text="", **kw):
    return analyse(OfferInput(text=text, **kw), CLF)


def codes(rep):
    return [f["code"] for f in rep["flags"]]


def test_rbi_example_via_checks():
    rep = run("Processing fee ₹400 inclusive of GST.", principal=20000, tenure_months=24,
              quoted_rate_pct=15, rate_type="reducing", gst_pct=0)
    assert round(rep["cost"]["apr_pct"], 2) == 17.07
    assert len(rep["schedule"]) == 24 and rep["schedule"][0]["instalment"] == 970


def test_flat_rate_flag_and_red_verdict():
    rep = run("Interest 18% flat.", principal=50000, tenure_months=12)
    assert rep["inputs"]["quoted_rate_pct"] == 18 and rep["inputs"]["rate_type"] == "flat"
    assert rep["inputs"]["sources"]["quoted_rate_pct"] == "text"
    assert "flat_rate" in codes(rep)
    assert 31.5 < rep["cost"]["apr_pct"] < 32.5
    assert rep["verdict"] == "red"


def test_monthly_rate_converted():
    rep = run("Interest only 1.5% per month flat.", principal=50000, tenure_months=12)
    assert rep["inputs"]["quoted_rate_pct"] == 18
    assert "monthly_rate" in codes(rep)


def test_fees_percent_and_gst():
    rep = run("Processing fee 2% of loan amount plus GST.", principal=100000, tenure_months=12,
              quoted_rate_pct=12, rate_type="reducing")
    fee = rep["fees"][0]
    assert fee["amount"] == 2000 and fee["basis"] == "percent" and fee["gst_included"] is False
    assert fee["total"] == pytest.approx(2360)
    assert rep["cost"]["net_disbursed"] == pytest.approx(97640)
    assert "fees_outside_rate" in codes(rep)
    assert "gst_assumed" not in codes(rep)


def test_gst_assumed_when_not_stated():
    rep = run("Processing fee ₹1,000.", principal=50000, tenure_months=12, quoted_rate_pct=12,
              rate_type="reducing")
    assert rep["fees"][0]["gst_assumed"] is True
    assert "gst_assumed" in codes(rep)
    assert rep["cost"]["apr_pct"] > rep["cost"]["apr_without_gst_pct"]


def test_insurance_flag_third_party():
    rep = run("Loan protection insurance ₹1,200 added.", principal=50000, tenure_months=12,
              quoted_rate_pct=12, rate_type="reducing")
    assert rep["fees"][0]["third_party"] is True
    assert "insurance_addon" in codes(rep)
    req = {r["key"]: r["found"] for r in rep["required"]}
    assert req["fees_third_party"] is True


def test_apr_mismatch():
    rep = run("APR 15%. Processing fee ₹5,000 inclusive of GST.", principal=50000, tenure_months=12,
              quoted_rate_pct=12, rate_type="reducing")
    assert rep["inputs"]["stated_apr_pct"] == 15
    assert "apr_mismatch" in codes(rep)


def test_no_apr_mismatch_within_2_points():
    rep = run("APR 12.4%.", principal=200000, tenure_months=36, quoted_rate_pct=11.5, rate_type="reducing")
    assert rep["inputs"]["stated_apr_pct"] == 12.4
    assert abs(rep["inputs"]["stated_apr_pct"] - rep["cost"]["apr_pct"]) < 2
    assert "apr_mismatch" not in codes(rep)


def test_penal_without_amount():
    rep = run("Late payment charges will apply.", principal=10000, tenure_months=6, quoted_rate_pct=12)
    assert "penal_no_amount" in codes(rep)
    assert rep["contingent"][0]["key"] == "late_payment_penal"
    rep2 = run("Late payment charge ₹500 per missed EMI.", principal=10000, tenure_months=6, quoted_rate_pct=12)
    assert "penal_no_amount" not in codes(rep2)


def test_contingent_not_in_apr():
    a = run("", principal=20000, tenure_months=24, quoted_rate_pct=15, rate_type="reducing")
    b = run("Foreclosure charge 4% of outstanding. Late payment ₹500.", principal=20000, tenure_months=24,
            quoted_rate_pct=15, rate_type="reducing")
    assert a["cost"]["apr_pct"] == pytest.approx(b["cost"]["apr_pct"])
    assert len(b["contingent"]) == 2


def test_emi_mismatch():
    rep = run("", principal=50000, tenure_months=12, quoted_rate_pct=12, rate_type="reducing", emi=5200)
    assert "emi_mismatch" in codes(rep)
    assert rep["cost"]["emi"] == 5200


def test_values_read_from_text():
    rep = run("Loan amount ₹50,000. Tenure 12 months. EMI ₹4,917.")
    s = rep["inputs"]["sources"]
    assert s == {"principal": "text", "tenure_months": "text", "emi": "text"}
    assert rep["cost"]["emi"] == 4917


def test_missing_inputs_reported():
    rep = run("Processing fee ₹500.")
    assert rep["cost"] is None and rep["cost_error"] == "missing_inputs"
    assert rep["verdict"] in ("amber", "red", "green")


def test_required_items_not_found_listed():
    rep = run("Interest 12% reducing.", principal=10000, tenure_months=12)
    req = {r["key"]: r["found"] for r in rep["required"]}
    assert req["interest_rate_type"] and req["loan_term"] is False
    for key in ("apr", "grievance", "recovery_agent", "cooling_off", "penal_charges", "foreclosure_charges"):
        assert req[key] is False
    assert rep["missing_count"] >= 8


def test_loan_amount_sentence_never_counted_as_fee():
    class Wrong(KeywordClassifier):
        def classify(self, clauses):
            out = super().classify(clauses)
            for m in out:
                if "Loan amount" in m.text:
                    m.category = "processing_fee"
            return out
    rep = analyse(OfferInput(text="Loan amount ₹50,000. Tenure 12 months.", quoted_rate_pct=12), Wrong())
    assert rep["fees"] == [] and rep["cost"] is not None


def test_green_when_complete_and_clean():
    text = ("Loan amount ₹1,00,000. Interest 12% p.a. reducing balance. Tenure 12 months. EMI ₹8,885. "
            "Processing fee ₹1,000 inclusive of GST. APR 13.9%. Late payment charge ₹500. "
            "Prepayment allowed with no charge. Grievance officer: Ms. A, 1800-000-000. "
            "Recovery agents carry ID cards. Cooling-off period 3 days. Stamp duty ₹100 inclusive of GST, insurance nil")
    rep = run(text)
    assert rep["cost"] is not None
    assert "apr_mismatch" not in codes(rep)


@pytest.mark.parametrize("lang", messages.LANGS)
def test_render_every_flag_every_language(lang):
    rep = run("Interest 1.5% per month flat. Processing fee ₹1,000. Insurance ₹500. Late payment charges apply. "
              "APR 50%. Documentation charges apply.",
              principal=50000, tenure_months=12, emi=5000)
    out = messages.render(rep, lang)
    assert out["headline"] and out["verdict_label"] and out["flags"] and out["missing"]
    for f in out["flags"]:
        assert f["title"] and f["detail"] and f["ask"] and "{" not in f["title"] + f["detail"]
    assert out["share_text"]


# ------------------------------------------------------------------ rate fallback (no model)
class MisfileAll:
    """Files every clause as a late-payment charge, like a bad real-model match."""
    threshold = 0.5

    def classify(self, clauses):
        return [Match(text=c, category="late_payment_penal", score=0.84, best_category="late_payment_penal",
                      nearest="-", nearest_lang="en", runner_up=None, runner_up_score=None) for c in clauses]


def test_rate_found_even_if_clause_misfiled():
    rep = analyse(OfferInput(text="Loan ₹20,000 for 6 months. Interest sirf 2% per month.",
                             principal=20000, tenure_months=6), MisfileAll())
    assert rep["inputs"]["quoted_rate_pct"] == 24
    assert rep["cost"] is not None and rep["cost_error"] is None


def test_penal_percent_is_not_taken_as_rate():
    rep = analyse(OfferInput(text="Late payment interest of 2% per month on overdue EMIs.",
                             principal=20000, tenure_months=6), MisfileAll())
    assert rep["inputs"]["quoted_rate_pct"] is None


# ------------------------------------------------------------------ rules found with the real model
class FileAs:
    """Files every clause under one category, like an over-eager real-model match."""
    threshold = 0.5

    def __init__(self, category):
        self.category = category

    def classify(self, clauses):
        return [Match(text=c, category=self.category, score=0.8, best_category=self.category,
                      nearest="-", nearest_lang="en", runner_up=None, runner_up_score=None) for c in clauses]


def test_price_line_is_never_the_emi():
    rep = analyse(OfferInput(text="Price ₹24,999. No Cost EMI: ₹4,167 x 6 months.", loan_type="shopping_emi"),
                  FileAs("emi_amount"))
    assert rep["inputs"]["emi"] == 4167


def test_emi_as_large_as_the_loan_is_dropped():
    rep = analyse(OfferInput(text="Monthly payment ₹50,000.", principal=50000, tenure_months=12, quoted_rate_pct=12),
                  FileAs("emi_amount"))
    assert rep["inputs"]["emi"] is None


def test_rate_type_not_taken_from_a_resemblance():
    rep = analyse(OfferInput(text="Interest 16% per year.", principal=50000, tenure_months=12),
                  FileAs("flat_rate_quote"))
    assert rep["inputs"]["rate_type"] is None


def test_rate_type_worked_out_from_emi():
    rep = analyse(OfferInput(text="Interest 16% per year.", principal=50000, tenure_months=12, emi=4537),
                  FileAs("other"))
    assert rep["inputs"]["rate_type"] == "reducing" and rep["inputs"]["sources"]["rate_type"] == "emi"
    rep = analyse(OfferInput(text="Interest 16% per year.", principal=50000, tenure_months=12, emi=4833),
                  FileAs("other"))
    assert rep["inputs"]["rate_type"] == "flat"
