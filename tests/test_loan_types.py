import pytest

from truerate import loan_types as L
from truerate.checks import OfferInput, analyse
from tests.stub_embedder import StubEmbedder
from tests.test_checks import KeywordClassifier

CLF = KeywordClassifier()


# ---------------------------------------------------------------- descriptions + detection
def test_descriptions_every_type_every_language():
    assert set(L.DESCRIPTIONS) == set(L.TYPES)
    for t in L.TYPES:
        assert set(L.DESCRIPTIONS[t]) == {"en", "hi", "mr", "mix"}
        for lang, ds in L.DESCRIPTIONS[t].items():
            assert len(ds) >= 1 and all(d.strip() for d in ds)


@pytest.mark.parametrize("loan_type", L.TYPES)
@pytest.mark.parametrize("lang", ["en", "hi", "mr", "mix"])
def test_description_detects_its_own_type(loan_type, lang):
    det = L.LoanTypeDetector(StubEmbedder(), threshold=0.3)
    text = L.DESCRIPTIONS[loan_type][lang][0]
    out = det.detect(text, [text])
    assert out["type"] == loan_type
    assert out["score"] == pytest.approx(1.0, abs=1e-4)
    assert set(out["scores"]) == set(L.TYPES)


def test_below_threshold_is_unclear():
    det = L.LoanTypeDetector(StubEmbedder(), threshold=0.99)
    out = det.detect("qqq zzz xxx", ["qqq zzz xxx"])
    assert out["type"] == L.UNCLEAR and out["best"] in L.TYPES


def test_threshold_env(monkeypatch):
    monkeypatch.setenv("TRUERATE_TYPE_THRESHOLD", "0.7")
    assert L.LoanTypeDetector(StubEmbedder()).threshold == 0.7


class FixedType:
    def __init__(self, t):
        self.t = t

    def detect(self, text, clauses):
        return {"type": self.t, "best": self.t if self.t != "unclear" else "home_loan",
                "score": 0.9, "scores": {}}


def run(text, loan_type=None, detected=None, **kw):
    return analyse(OfferInput(text=text, loan_type=loan_type, **kw), CLF,
                   FixedType(detected) if detected else None)


def codes(rep):
    return [f["code"] for f in rep["flags"]]


# ---------------------------------------------------------------- type selection
def test_user_choice_overrides_detection():
    rep = run("Loan amount ₹10,000. Tenure 6 months.", loan_type="gold_loan", detected="home_loan",
              quoted_rate_pct=12)
    assert rep["loan_type"]["used"] == "gold_loan" and rep["loan_type"]["source"] == "user"


def test_unclear_falls_back_to_personal_checklist():
    rep = run("Loan amount ₹10,000. Tenure 6 months.", detected="unclear", quoted_rate_pct=12)
    assert rep["loan_type"]["source"] == "unclear" and rep["loan_type"]["used"] == "personal_app"
    assert "cooling_off" in [r["key"] for r in rep["required"]]


def test_checklists_differ_by_type():
    keys = {}
    for t in L.TYPES:
        rep = run("Loan amount ₹10,000. Tenure 6 months.", loan_type=t, quoted_rate_pct=12)
        keys[t] = [r["key"] for r in rep["required"]]
    assert "cooling_off" in keys["personal_app"] and "cooling_off" not in keys["home_loan"]
    assert "cash_price" in keys["shopping_emi"]
    assert {"part_payment", "default_auction"} <= set(keys["gold_loan"])
    assert "reset_terms" in keys["home_loan"]
    assert len({tuple(v) for v in keys.values()}) == 4


# ---------------------------------------------------------------- shopping EMI
SHOP = ("Phone price ₹24,999. No Cost EMI of ₹4,375 for 6 months on your credit card. "
        "Processing fee ₹199 + GST. Instant discount of ₹2,000 only on full payment.")


def test_no_cost_emi_costs_more_than_cash_price():
    rep = run(SHOP, loan_type="shopping_emi", tenure_months=6, emi=4375)
    assert rep["inputs"]["cash_price"] == 24999 and rep["inputs"]["sources"]["cash_price"] == "text"
    assert rep["cost"]["principal"] == 24999
    f = next(f for f in rep["flags"] if f["code"] == "no_cost_emi_costs_more")
    assert f["params"]["total"] == pytest.approx(4375 * 6 + 199 * 1.18)
    assert f["params"]["extra"] == pytest.approx(4375 * 6 + 199 * 1.18 - 24999)
    assert "discount_withdrawn" in codes(rep) and "card_emi_outside_kfs" in codes(rep)
    assert rep["verdict"] == "red"


def test_true_no_cost_emi_not_flagged():
    rep = run("Phone price ₹24,000. No Cost EMI ₹4,000 for 6 months.", loan_type="shopping_emi",
              tenure_months=6, emi=4000)
    assert "no_cost_emi_costs_more" not in codes(rep) and "pays_more_than_cash" not in codes(rep)


def test_cash_price_input_wins():
    rep = run("No cost EMI", loan_type="shopping_emi", tenure_months=3, emi=1000, cash_price=2900)
    assert rep["inputs"]["sources"]["cash_price"] == "input"
    assert "no_cost_emi_costs_more" in codes(rep)


# ---------------------------------------------------------------- gold loan
def test_gold_bullet_apr_and_missing_details():
    rep = run("Gold loan ₹1,00,000 against jewellery. Tenure 12 months.", loan_type="gold_loan",
              quoted_rate_pct=12)
    assert rep["inputs"]["payment_model"] == "bullet"
    assert rep["cost"]["total_repayable"] == pytest.approx(112000)
    assert rep["cost"]["apr_pct"] == pytest.approx(((1.12 ** (1 / 12)) - 1) * 1200, rel=1e-9)
    assert {"gold_bullet", "gold_part_payment_missing", "gold_default_missing"} <= set(codes(rep))
    assert "flat_rate" not in codes(rep)


def test_gold_details_found():
    rep = run("Gold loan ₹50,000. Tenure 6 months. Part-payment allowed any time. "
              "In case of default, gold will be auctioned after 14 days notice.",
              loan_type="gold_loan", quoted_rate_pct=12)
    assert "gold_part_payment_missing" not in codes(rep) and "gold_default_missing" not in codes(rep)
    found = {r["key"]: r["found"] for r in rep["required"]}
    assert found["part_payment"] and found["default_auction"]


def test_gold_with_emi_uses_emi_model():
    rep = run("Gold loan ₹50,000. Tenure 6 months.", loan_type="gold_loan", emi=8800)
    assert rep["inputs"]["payment_model"] == "emi" and len(rep["schedule"]) == 6


def test_gold_hindi_words():
    rep = run("गोल्ड लोन। आंशिक भुगतान की अनुमति है। न चुकाने पर सोने की नीलामी होगी।",
              loan_type="gold_loan", principal=10000, tenure_months=6, quoted_rate_pct=12)
    assert "gold_part_payment_missing" not in codes(rep) and "gold_default_missing" not in codes(rep)


# ---------------------------------------------------------------- home loan
def test_home_floating_without_reset():
    rep = run("Home loan ₹30,00,000. Floating rate 8.75% p.a. Tenure 240 months.",
              loan_type="home_loan", emi=26511)
    assert "home_floating_no_reset" in codes(rep)


def test_home_floating_with_reset():
    rep = run("Home loan ₹30,00,000. Floating rate linked to repo, reset every 3 months. Tenure 240 months.",
              loan_type="home_loan", emi=26511)
    assert "home_floating_no_reset" not in codes(rep)


def test_home_prepayment_check_only_when_charged():
    charged = run("Home loan ₹30,00,000. Foreclosure charge 2% of outstanding. Tenure 240 months.",
                  loan_type="home_loan", emi=26511)
    assert "home_prepayment_check" in codes(charged)
    free = run("Home loan ₹30,00,000. No prepayment charges. Tenure 240 months.",
               loan_type="home_loan", emi=26511)
    assert "home_prepayment_check" not in codes(free)


def test_home_prepayment_rule_is_only_check_this():
    import inspect
    from truerate import messages
    src = inspect.getsource(L.home_flags)
    assert "TODO(confirm" in src
    title = messages.FLAGS["en"]["home_prepayment_check"][0]
    assert title.lower().startswith("check this")


# ------------------------------------------------------------------ anchor gate
@pytest.mark.parametrize("text,expected", [
    ("Loan amount ₹1,00,000. Interest 2% per month. Tenure 12 months.", ["personal_app"]),
    ("ऋण राशि ₹1,00,000। ब्याज दर 14% वार्षिक।", ["personal_app"]),
    ("Interest rate: only 1.5% per month flat.", ["personal_app"]),
    ("सोने के गहने गिरवी रखकर लोन", ["personal_app", "gold_loan"]),
    ("तुमच्या नवीन घरासाठी गृहकर्ज", ["personal_app", "home_loan"]),
    ("Phone price ₹24,999 on No Cost EMI", ["personal_app", "shopping_emi"]),
])
def test_eligible_types(text, expected):
    assert L.eligible_types(text) == expected


def test_detect_never_picks_gated_type_without_anchor():
    from tests.stub_embedder import StubEmbedder
    det = L.LoanTypeDetector(StubEmbedder(), threshold=0.0)
    # wording close to a gold description, but no gold words
    d = det.detect("Pay 1% per month interest and the full amount at the end of 12 months.")
    assert d["type"] == "personal_app" and d["eligible"] == ["personal_app"]
