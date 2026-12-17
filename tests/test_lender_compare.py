"""Phase 3: lender check (no AI) and two-offer comparison.

The directory fixture is fictional; the real check runs on data/rbi_dla_directory.csv.
"""

import inspect
from pathlib import Path

import pytest

from truerate import lender as L
from truerate import messages
from truerate.checks import OfferInput
from truerate.compare import compare
from tests.test_checks import KeywordClassifier

FIX = Path(__file__).resolve().parent / "fixtures" / "dla_fixture.csv"


@pytest.fixture
def checker():
    return L.LenderChecker(FIX)


# ------------------------------------------------------------------- lender
def test_loader_finds_columns_below_title_rows():
    d = L.load_directory(FIX)
    assert d.columns == {"app": "Name of the DLA", "entity": "Name of the Regulated Entity",
                         "url": "Link / URL of the DLA"}
    assert len(d.entries) == 4
    assert d.as_of == "2026-11-30" and d.date_source == "meta"


def test_blank_entity_cells_inherit_previous():
    d = L.load_directory(FIX)
    assert d.entries[1].app == "AlphaPay Later"
    assert d.entries[1].entity == "Alpha Example Finance Private Limited"


@pytest.mark.parametrize("query", ["AlphaCash", "alphacash instant loan app", "Alpha Cash", "ALPHACASH loan"])
def test_known_app_found(checker, query):
    r = checker.check(query)
    assert r["status"] == "found"
    assert r["matches"][0]["app"] == "AlphaCash Instant Loan App"
    assert r["matches"][0]["entity"] == "Alpha Example Finance Private Limited"


def test_found_by_entity_name(checker):
    r = checker.check("Beta Sample Bank")
    assert r["status"] == "found" and r["matches"][0]["entity"] == "Beta Sample Bank Ltd"


def test_small_misspelling_found(checker):
    assert checker.check("Kredit Karo")["status"] == "found"
    assert checker.check("KreditKaaro")["status"] == "found"


def test_unknown_app_not_found_with_date(checker):
    r = checker.check("Totally Unrelated Lender")
    assert r["status"] == "not_found" and r["as_of"] == "2026-11-30"


def test_short_word_is_not_a_match(checker):
    # "Loan" alone must not match every "... Loan App"
    assert checker.check("Loan App")["status"] == "not_found"
    assert checker.check("Cash")["status"] == "not_found"


def test_no_directory_file(tmp_path):
    r = L.LenderChecker(tmp_path / "missing.csv").check("AlphaCash")
    assert r["status"] == "no_directory"


def test_file_date_used_without_meta(tmp_path):
    p = tmp_path / "rbi_dla_directory.csv"
    p.write_text("Name of the RE,App Name\nSome Bank,Some App\n", encoding="cp1252")
    d = L.load_directory(p)
    assert d.date_source == "file_date" and len(d.entries) == 1


def test_bad_file_gives_clear_error(tmp_path):
    p = tmp_path / "x.csv"
    p.write_text("foo,bar\n1,2\n", encoding="utf-8")
    with pytest.raises(ValueError, match="columns"):
        L.load_directory(p)


def test_lender_module_uses_no_model():
    src = inspect.getsource(L)
    assert "embed" not in src.lower().replace("embedding model is not", "")


@pytest.mark.parametrize("lang", messages.LANGS)
def test_lender_wording(checker, lang):
    found = messages.render_lender(checker.check("AlphaCash"), lang)
    assert "Alpha Example Finance Private Limited" in found["line"]
    assert messages.UI[lang]["lender_note"] in found["note"]
    nf = messages.render_lender(checker.check("Nope Nothing"), lang)
    assert "2026-11-30" in nf["line"] and messages.UI[lang]["lender_note"] in nf["note"]
    assert messages.render_lender(None, lang) is None
    assert "endorse" in messages.UI["en"]["lender_note"]


# ------------------------------------------------------------------- compare
A_EN = ("Loan amount ₹50,000. Interest only 14% p.a. flat. Tenure 12 months. EMI ₹4,750. "
        "Processing fee ₹1,500 plus GST. Late payment charges will apply.")
B_HI = ("ऋण राशि ₹50,000। ब्याज दर 16% वार्षिक, घटते शेष आधार पर। ऋण अवधि: 12 महीने। "
        "आपकी मासिक ईएमआई ₹4,537 होगी। प्रोसेसिंग शुल्क ₹999 जीएसटी सहित। "
        "बकाया मूलधन पर 3% फोरक्लोज़र शुल्क लगेगा।")


def test_compare_english_vs_hindi():
    r = compare(OfferInput(text=A_EN, quoted_rate_pct=14, rate_type="flat"),
                OfferInput(text=B_HI), KeywordClassifier())
    a, b = r["a"]["cost"], r["b"]["cost"]
    assert a["principal"] == b["principal"] == 50000
    assert a["emi"] == 4750 and b["emi"] == 4537
    # B quotes the higher rate (16% vs 14%) but is cheaper: A's 14% is flat and has bigger fees.
    assert b["apr_pct"] < a["apr_pct"]
    assert r["cheaper"] == "b"
    assert r["apr_diff"] == pytest.approx(b["apr_pct"] - a["apr_pct"])
    assert r["same_terms"] is True
    assert "late_payment_penal" in r["only_in_a"]
    assert "prepayment_foreclosure" in r["only_in_b"]
    topics = {row["category"] for row in r["aligned"]}
    assert {"processing_fee", "emi_amount", "tenure"} <= topics
    fee_row = next(row for row in r["aligned"] if row["category"] == "processing_fee")
    assert fee_row["a"] and fee_row["b"]  # aligned across languages


def test_compare_same_and_unknown():
    same = compare(OfferInput(text="Loan amount ₹10,000. Tenure 12 months.", quoted_rate_pct=12, rate_type="reducing"),
                   OfferInput(text="ऋण राशि ₹10,000। अवधि 12 महीने।", quoted_rate_pct=12, rate_type="reducing"),
                   KeywordClassifier())
    assert same["cheaper"] == "same"
    unknown = compare(OfferInput(text="Processing fee ₹500"), OfferInput(text="Loan amount ₹1,000. 6 months.",
                      quoted_rate_pct=10), KeywordClassifier())
    assert unknown["cheaper"] is None


@pytest.mark.parametrize("lang", messages.LANGS)
def test_render_compare(lang):
    r = compare(OfferInput(text=A_EN, quoted_rate_pct=14, rate_type="flat"),
                OfferInput(text=B_HI), KeywordClassifier())
    out = messages.render_compare(r, lang)
    assert messages.UI[lang]["offer_b"] in out["summary"]
    assert len(out["rows"]) == 12 and all(row["a"] and row["b"] for row in out["rows"])
    assert out["aligned"] and out["only_a"] and out["only_b"]
    assert out["terms_note"] == ""
