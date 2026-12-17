"""Shopping-page reading, found on a live Flipkart product page (17 Dec 2026):
"₹20,535 x 3m", "₹20,535/m", the product price under the title, totals and empty
phrases that the matcher filed as fees."""

import pytest

from tests.run_dev_server import build
from tests.test_checks import FileAs, Match
from truerate import extract, page
from truerate.checks import OfferInput, analyse

FLIPKART_BLOCK = "₹56,905\nLowest price for you\nOR\n₹20,535 x 3m\nPay ₹61,605"
BANK_OFFERS = "Bank offers\nBest value for you\n₹2,995 off\nApply\nFlipkart Axis\nCredit Card • Cashback\nView EMI offers"


@pytest.fixture(scope="module")
def client():
    return build().test_client()


@pytest.mark.parametrize("raw, norm, months", [
    ("₹20,535 x 3m", "₹20,535 x 3 months", 3),
    ("₹20,535/m (3 months)", "₹20,535 per month (3 months)", 3),
    ("₹4,917/mo for 12 months", "₹4,917/mo for 12 months", 12),
])
def test_shopping_shorthand(raw, norm, months):
    assert extract.normalise(raw) == norm
    assert extract.parse_tenure_months(extract.normalise(raw)) == months


def test_words_with_m_are_untouched():
    assert extract.normalise("5 x 3mm screws, 2/max") == "5 x 3mm screws, 2/max"


def test_offer_facts():
    assert page.offer_facts(FLIPKART_BLOCK) == ["emi", "tenure"]
    assert page.offer_facts(BANK_OFFERS) == []
    assert page.offer_facts("Interest rate 14% p.a. Processing fee ₹999. EMI ₹2,350 for 24 months.") == \
        ["emi", "tenure", "rate", "fee"]


def test_price_line():
    assert page.price_line("₹59,900", FLIPKART_BLOCK) == "Product price: ₹59,900"
    assert page.price_line("₹59,900", "Price ₹24,999. EMI ₹4,167 x 6 months.") is None  # block has its own price
    for bad in (None, "", "₹59,900 or ₹56,905", "₹50", "x" * 200, 59900):
        assert page.price_line(bad, FLIPKART_BLOCK) is None


class FileByCount:
    """Gives a block as many loan topics as it has lines, at 0.75."""
    threshold = 0.5
    CATS = ["emi_amount", "tenure", "reducing_rate_quote", "processing_fee"]

    def classify(self, clauses):
        return [Match(text=c, category=self.CATS[i % 4], score=0.75, best_category=self.CATS[i % 4],
                      nearest="-", nearest_lang="en", runner_up=None, runner_up_score=None)
                for i, c in enumerate(clauses)]


def test_rule_facts_outrank_a_noisy_block():
    # the real model gave the cashback card three loan topics; the EMI block has the facts
    ranked = page.rank_sections(FileByCount(), [BANK_OFFERS, FLIPKART_BLOCK], min_score=0.7)
    assert ranked[0]["index"] == 1


def test_looks_like_offer_from_facts():
    assert page.looks_like_offer({"categories": [], "facts": ["emi", "tenure"]})
    assert not page.looks_like_offer({"categories": ["emi_amount"], "facts": ["emi"]})


def test_total_and_empty_phrases_are_not_fees():
    text = "Product price: ₹59,900\n" + FLIPKART_BLOCK
    rep = analyse(OfferInput(text=text, loan_type="shopping_emi"), FileAs("documentation_charge"))
    assert rep["fees"] == [] or all(f["amount"] is None or f["amount"] < 59900 * 0.5 for f in rep["fees"])
    codes = [f["code"] for f in rep["flags"]]
    assert "fee_no_amount" not in codes and "insurance_addon" not in codes


def test_page_uses_the_product_price(client):
    d = client.post("/api/page", json={"sections": [BANK_OFFERS, FLIPKART_BLOCK], "price": "₹59,900"}).get_json()
    assert d["page"]["price_line"] == "Product price: ₹59,900"
    assert d["embedder"]["is_stub"] is True


def test_health(client):
    d = client.get("/api/health").get_json()
    assert d["ok"] is True and d["embedder"]["is_stub"] is True


def test_rate_limit():
    import app as app_module
    a = build()
    app_module.add_rate_limit(a, 2)
    c = a.test_client()
    codes = [c.post("/api/check", json={"text": "EMI ₹500 for 6 months"}).status_code for _ in range(3)]
    assert codes[:2] == [200, 200] and codes[2] == 429
    assert c.get("/api/health").status_code == 200       # GET routes are not limited


def test_wsgi_refuses_without_key(monkeypatch):
    import app as app_module
    from truerate.embedder import MissingKeyError
    from truerate.embedder import EmbedderConfig
    real = EmbedderConfig.from_env.__func__
    monkeypatch.setattr(app_module, "load_dotenv_file", lambda *a, **k: None)
    monkeypatch.setattr(EmbedderConfig, "from_env",
                        classmethod(lambda cls, *a, **k: real(cls, env={}, read_dotenv=False)))
    with pytest.raises(MissingKeyError):
        app_module.build_from_env()


def test_emi_times_wins_even_when_filed_as_tenure():
    # real model (17 Dec 2026): "₹30,880 x 3 months" -> tenure, "Pay ₹92,640" -> EMI amount
    class Real:
        threshold = 0.5
        CATS = {"₹30,880 x 3 months": "tenure", "Pay ₹92,640": "emi_amount"}

        def classify(self, clauses):
            return [Match(text=c, category=self.CATS.get(c, "other"), score=0.8, best_category="other",
                          nearest="-", nearest_lang="en", runner_up=None, runner_up_score=None) for c in clauses]
    text = "Product price: ₹89,100\n₹85,100\nLowest price for you\nOR\n₹30,880 x 3m\nPay ₹92,640"
    rep = analyse(OfferInput(text=text, loan_type="shopping_emi"), Real())
    assert rep["inputs"]["emi"] == 30880 and rep["inputs"]["principal"] == 89100
    assert rep["cost"] is not None


def test_penalty_flag_needs_a_penalty_word():
    rep = analyse(OfferInput(text="Exchange offer\nNot available at this Pincode", principal=50000, tenure_months=6,
                             emi=9000), FileAs("late_payment_penal"))
    assert "penal_no_amount" not in [f["code"] for f in rep["flags"]]
    rep = analyse(OfferInput(text="Late payment charges apply.", principal=50000, tenure_months=6, emi=9000),
                  FileAs("late_payment_penal"))
    assert "penal_no_amount" in [f["code"] for f in rep["flags"]]


def test_health_probe(client):
    d = client.get("/api/health?probe=1").get_json()
    assert d["probe"] == "ok"                       # the stub embedder always answers
    assert "probe" not in client.get("/api/health").get_json()
