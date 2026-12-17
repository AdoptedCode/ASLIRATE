"""Phase 1 done-test: every example offer renders a complete result in all three
languages through the app (stub embedder), plus error handling."""

import json
import re
from pathlib import Path

import pytest

import app as app_module
from truerate import messages
from truerate.embedder import EmbeddingError
from tests.run_dev_server import build
from tests.stub_embedder import StubEmbedder

ROOT = Path(__file__).resolve().parent.parent
EXAMPLES = json.loads((ROOT / "src" / "data" / "examples.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def client():
    return build().test_client()


def test_index_and_ui(client):
    r = client.get("/")
    assert r.status_code == 200 and b"home.js" in r.data          # home page
    r = client.get("/app")
    assert r.status_code == 200 and b"AsliRate" in r.data and b"offer-form" in r.data
    d = client.get("/api/ui").get_json()
    assert set(d["ui"]) == {"en", "hi", "mr"}
    assert len(d["examples"]) >= 4
    assert d["embedder"]["is_stub"] is True


def test_ui_strings_complete_in_all_languages():
    keys = set(messages.UI["en"])
    for lang in messages.LANGS:
        assert set(messages.UI[lang]) == keys, lang
        assert all(v.strip() for v in messages.UI[lang].values())
        assert set(messages.FLAGS[lang]) == set(messages.FLAGS["en"])
        assert set(messages.REQUIRED[lang]) == set(messages.REQUIRED["en"])
        assert set(messages.CATEGORY[lang]) == set(messages.CATEGORY["en"])
        assert set(messages.TRAPS[lang]) == set(messages.TRAPS["en"])
        assert set(messages.LOAN_TYPE[lang]) == set(messages.LOAN_TYPE["en"])


BANNED = re.compile(r"\bscam|\bfraud|fair rate|\bcompliant\b|\bcompliance\b|is legal\b|illegal|धोखाधड़ी|घोटाला|फसवणूक", re.I)


def test_no_banned_wording():
    blob = json.dumps([messages.UI, messages.FLAGS, messages.REQUIRED, messages.VERDICT,
                       messages.HEADLINE, messages.COST_ERRORS, messages.TRAPS, messages.TRAP_TITLE],
                      ensure_ascii=False)
    assert not BANNED.search(blob)


@pytest.mark.parametrize("example", EXAMPLES, ids=[e["id"] for e in EXAMPLES])
def test_example_renders_complete_in_all_languages(client, example):
    body = {k: example.get(k) for k in ("text", "principal", "tenure_months", "emi", "quoted_rate_pct", "rate_type", "cash_price", "loan_type")}
    r = client.post("/api/check", json=body)
    assert r.status_code == 200
    d = r.get_json()
    assert d["embedder"]["is_stub"] is True  # stub results are always marked
    rep = d["report"]
    assert rep["cost"] is not None and rep["cost_error"] is None
    if rep["cost"]["payment_model"] == "emi":
        assert len(rep["schedule"]) == rep["cost"]["tenure_months"]
    else:
        assert len(rep["schedule"]) == 1  # bullet: one payment at the end
    assert rep["clauses"] and len(rep["required"]) >= 11
    assert rep["loan_type"]["used"] in ("personal_app", "shopping_emi", "gold_loan", "home_loan")
    for lang in ("en", "hi", "mr"):
        t = d["text"][lang]
        assert t["headline"] and "None" not in t["headline"]
        assert t["loan_type"]["line"] and t["loan_type"]["checklist_title"]
        assert isinstance(t["traps"], list)
        assert t["verdict_label"] and t["based_on_text"]
        assert t["cost_rows"] and all(row["value"] for row in t["cost_rows"])
        assert isinstance(t["fees"], list) and isinstance(t["flags"], list)
        assert len(t["missing"]) + len(t["found"]) == len(rep["required"])
        assert t["scope_note"] and t["disclaimer"] and t["share_text"]
        shown = [t["headline"]] + [f[k] for f in t["flags"] for k in ("title", "detail", "ask")]
        assert not any(re.search(r"\{[a-z_]+\}", s) for s in shown)  # no unfilled placeholders
        assert "None" not in t["headline"]


def test_headlines_differ_by_language(client):
    ex = EXAMPLES[0]
    body = {k: ex.get(k) for k in ("text", "principal", "tenure_months", "emi", "quoted_rate_pct", "rate_type", "cash_price", "loan_type")}
    d = client.post("/api/check", json=body).get_json()
    heads = {d["text"][l]["headline"] for l in ("en", "hi", "mr")}
    assert len(heads) == 3


@pytest.mark.parametrize("body,code", [
    ({"text": "", "principal": "", "tenure_months": ""}, "empty"),
    ({"text": "x", "principal": "abc"}, "bad_input"),
    ({"text": "x", "rate_type": "weird"}, "bad_input"),
    ({"text": "x", "tenure_months": 9999}, "bad_input"),
])
def test_bad_input(client, body, code):
    r = client.post("/api/check", json=body)
    assert r.status_code == 400 and r.get_json()["error"] == code
    assert set(r.get_json()["message"]) == {"en", "hi", "mr"}


def test_numbers_with_commas_accepted(client):
    r = client.post("/api/check", json={"text": "", "principal": "1,00,000", "tenure_months": "12",
                                        "quoted_rate_pct": "12", "rate_type": "reducing"})
    assert r.status_code == 200
    assert r.get_json()["report"]["cost"]["principal"] == 100000


class DownEmbedder(StubEmbedder):
    is_stub = True

    def embed(self, texts):
        raise EmbeddingError("the embedding API is unreachable after 6 attempts (HTTP 503)")


def test_api_down_gives_clear_error_and_no_fallback():
    c = app_module.create_app(DownEmbedder(), threshold=0.3).test_client()
    r = c.post("/api/check", json={"text": "Processing fee ₹500", "principal": 1000, "tenure_months": 6})
    assert r.status_code == 503
    d = r.get_json()
    assert d["error"] == "embedding_unavailable"
    assert "Param 2" in d["message"]["en"]


def test_app_refuses_to_start_without_key(monkeypatch, capsys):
    monkeypatch.setenv("TRUERATE_API_KEY", "")
    monkeypatch.setattr(app_module, "load_dotenv_file", lambda *a, **k: None)
    monkeypatch.setattr(app_module.Flask, "run", lambda *a, **k: pytest.fail("must not start"))
    assert app_module.main() == 1
    assert "TRUERATE_API_KEY" in capsys.readouterr().err


def test_app_module_has_no_stub_and_one_model_endpoint():
    src = (ROOT / "src" / "app.py").read_text(encoding="utf-8")
    assert "stub" not in src.lower().replace("is_stub", "")
    for path in list((ROOT / "src" / "truerate").glob("*.py")) + [ROOT / "src" / "app.py"]:
        code = path.read_text(encoding="utf-8")
        for forbidden in ("/rerank", "/score", "openai", "/v1/chat", "/v1/messages", "/completions", "sentence_transformers", "transformers"):
            assert forbidden not in code, (path, forbidden)


def test_bad_loan_type(client):
    r = client.post("/api/check", json={"text": "x", "loan_type": "car_loan"})
    assert r.status_code == 400


@pytest.mark.parametrize("loan_type,extra_key", [
    ("personal_app", "cooling_off"), ("shopping_emi", "cash_price"),
    ("gold_loan", "part_payment"), ("home_loan", "reset_terms")])
def test_each_type_shows_its_own_checklist(client, loan_type, extra_key):
    r = client.post("/api/check", json={"text": "Loan amount ₹1,00,000. Tenure 12 months.",
                                        "quoted_rate_pct": 12, "loan_type": loan_type})
    d = r.get_json()
    keys = [x["key"] for x in d["report"]["required"]]
    assert extra_key in keys
    assert d["report"]["loan_type"] == {"used": loan_type, "source": "user", "detection": None}
    for lang in ("en", "hi", "mr"):
        assert messages.LOAN_TYPE[lang][loan_type] in d["text"][lang]["loan_type"]["checklist_title"]


# ------------------------------------------------------------------ Phase 3 via the app
FIXTURE_CSV = ROOT / "tests" / "fixtures" / "dla_fixture.csv"


@pytest.fixture(scope="module")
def client3():
    from tests.run_dev_server import STUB_THRESHOLD, STUB_TRAP_THRESHOLD, STUB_TYPE_THRESHOLD
    return app_module.create_app(StubEmbedder(), threshold=STUB_THRESHOLD, type_threshold=STUB_TYPE_THRESHOLD,
                                 trap_threshold=STUB_TRAP_THRESHOLD, lender_csv=FIXTURE_CSV).test_client()


def test_check_with_lender_name(client3):
    d = client3.post("/api/check", json={"text": "Loan amount ₹10,000. Tenure 6 months.", "quoted_rate_pct": 12,
                                         "lender_name": "AlphaCash"}).get_json()
    assert d["report"]["lender"]["status"] == "found"
    for lang in ("en", "hi", "mr"):
        assert "Alpha Example Finance" in d["text"][lang]["lender"]["line"]


def test_lender_endpoint(client3):
    d = client3.get("/api/lender?name=Unknown%20Lender%20XYZ").get_json()
    assert d["result"]["status"] == "not_found"
    assert set(d["text"]) == {"en", "hi", "mr"}


def test_lender_missing_directory_message(client):
    # the default app points at data/rbi_dla_directory.csv, which may not exist yet
    d = client.get("/api/lender?name=AlphaCash").get_json()
    assert d["result"]["status"] in ("no_directory", "found", "not_found")


COMPARE_EXAMPLES = json.loads((ROOT / "src" / "data" / "compare_examples.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize("ex", COMPARE_EXAMPLES, ids=[e["id"] for e in COMPARE_EXAMPLES])
def test_compare_example_through_app(client3, ex):
    r = client3.post("/api/compare", json={"a": ex["a"], "b": ex["b"]})
    assert r.status_code == 200
    d = r.get_json()
    assert d["embedder"]["is_stub"] is True
    res = d["result"]
    assert res["a"]["cost"]["apr_pct"] > res["b"]["cost"]["apr_pct"]
    assert res["cheaper"] == "b"
    for lang in ("en", "hi", "mr"):
        t = d["text"][lang]
        assert t["summary"] and len(t["rows"]) == 12


def test_compare_bad_input(client3):
    assert client3.post("/api/compare", json={"a": {"text": "x"}}).status_code == 400
    assert client3.post("/api/compare", json={"a": {"text": ""}, "b": {"text": "x"}}).status_code == 400


def test_check_returns_partner_offers_with_fixture():
    from tests.run_dev_server import STUB_THRESHOLD, STUB_TRAP_THRESHOLD, STUB_TYPE_THRESHOLD
    c = app_module.create_app(StubEmbedder(), threshold=STUB_THRESHOLD, type_threshold=STUB_TYPE_THRESHOLD,
                              trap_threshold=STUB_TRAP_THRESHOLD,
                              partners_file=ROOT / "tests" / "fixtures" / "market_offers.json").test_client()
    d = c.post("/api/check", json={"text": "Loan amount ₹50,000. Tenure 12 months. Interest 18% flat.",
                                   "loan_type": "personal_app", "principal": 50000, "tenure_months": 12,
                                   "quoted_rate_pct": 18, "rate_type": "flat"}).get_json()
    assert d["report"]["partners"]["status"] == "found"
    for lang in ("en", "hi", "mr"):
        assert d["text"][lang]["partners"]["disclosure"]


def test_no_market_offers_when_offer_is_already_cheaper():
    client = app_module.create_app(StubEmbedder(), threshold=0.3).test_client()  # shipped researched file
    d = client.post("/api/check", json={"text": "Loan amount ₹50,000. Tenure 12 months.", "loan_type": "personal_app",
                                        "quoted_rate_pct": 6, "rate_type": "reducing"}).get_json()
    assert d["text"]["en"]["partners"] is None


# ------------------------------------------------------------------ /api/page (extension "Check this page")
def test_page_picks_the_offer_block(client):
    noise = "Great camera, long battery life and a bright screen. Ships in two days. Free returns within 7 days."
    offer = EXAMPLES[0]["text"]
    d = client.post("/api/page", json={"sections": [noise, offer, noise]}).get_json()
    assert d["page"]["picked"] == 1
    assert d["report"]["cost"] is None or d["report"]["inputs"]["tenure_months"]
    assert d["embedder"]["is_stub"] is True


def test_page_without_offer_is_422(client):
    r = client.post("/api/page", json={"sections": ["Weekend recipes: mix the flour and bake for 20 minutes."]})
    assert r.status_code == 422 and r.get_json()["error"] == "no_offer"


def test_page_bad_input(client):
    assert client.post("/api/page", json={"sections": "x"}).status_code == 400
    assert client.post("/api/page", json={"sections": [" "]}).status_code == 400


def test_home_page_makes_no_unbacked_claims():
    html = (ROOT / "src" / "static" / "home.html").read_text(encoding="utf-8").lower()
    for bad in ("trusted by", "bank-grade", "visa", "mastercard", "rupay", "best rate", "guaranteed", "log in", "pricing"):
        assert bad not in html, bad
    text = " ".join(v for k, v in messages.UI["en"].items() if k.startswith("home_")).lower()
    for bad in ("best", "guaranteed", "scam", "fair rate", "trusted"):
        assert bad not in text, bad
