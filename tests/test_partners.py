"""Partner offers: eligibility, ranking by real yearly cost, disclosure, safe links.
The partner file used here is fictional (tests/fixtures/partner_offers.json)."""

import json
from pathlib import Path

import pytest

from truerate import messages
from truerate import partners as P
from truerate.calc import Fee, compute_cost

FIX = Path(__file__).resolve().parent / "fixtures" / "partner_offers.json"
OFFERS = P.load_offers(FIX)


def report(principal=50000, tenure=12, apr=45.04, total_cost=12190, loan_type="personal_app"):
    return {"cost": {"principal": principal, "tenure_months": tenure, "apr_pct": apr, "total_cost": total_cost},
            "loan_type": {"used": loan_type}}


def test_only_lower_apr_same_type_and_limits_sorted_by_apr():
    r = P.find_lower_cost(OFFERS, report())
    assert r["status"] == "found"
    ids = [o["id"] for o in r["offers"]]
    assert ids == sorted(ids, key=lambda i: next(o["apr_pct"] for o in r["offers"] if o["id"] == i))
    assert "test-gold" not in ids                      # other loan type
    assert all(o["apr_pct"] < 45.04 for o in r["offers"])
    assert r["offers"][0]["apr_pct"] <= r["offers"][-1]["apr_pct"]


def test_partner_apr_uses_same_maths_as_user_offer():
    r = P.find_lower_cost(OFFERS, report())
    a = next(o for o in r["offers"] if o["id"] == "test-a")
    expected = compute_cost(50000, 12, quoted_rate_pct=13.0, rate_type="reducing",
                            fees=[Fee("processing_fee", 500)])   # 1% = 500, min 500
    assert a["apr_pct"] == round(expected.apr_pct, 2)
    assert a["saving"] == pytest.approx(12190 - expected.total_cost, abs=0.01)


def test_amount_and_tenure_limits():
    r = P.find_lower_cost(OFFERS, report(principal=15000, tenure=12))
    assert "test-b" not in [o["id"] for o in r["offers"]]  # below B's minimum amount
    r = P.find_lower_cost(OFFERS, report(principal=50000, tenure=48))
    assert "test-b" not in [o["id"] for o in r["offers"]]  # above B's maximum tenure


def test_nothing_when_user_offer_is_already_cheapest_or_unknown():
    assert P.find_lower_cost(OFFERS, report(apr=8.0))["status"] == "none_lower"
    assert P.find_lower_cost(OFFERS, {"cost": None, "loan_type": {"used": "personal_app"}})["status"] == "no_cost"
    assert P.find_lower_cost([], report())["status"] == "no_partners"


def test_missing_file_means_no_offers(tmp_path):
    assert P.load_offers(tmp_path / "none.json") == []


def test_shipped_file_has_no_made_up_offers():
    assert P.load_offers() == []


@pytest.mark.parametrize("url", ["http://example.com/x", "javascript:alert(1)", "example.com/x", "ftp://x"])
def test_only_https_links(tmp_path, url):
    raw = json.loads(FIX.read_text(encoding="utf-8"))[:1]
    raw[0]["referral_url"] = url
    p = tmp_path / "p.json"
    p.write_text(json.dumps(raw), encoding="utf-8")
    with pytest.raises(ValueError, match="https"):
        P.load_offers(p)


def test_link_is_passed_unchanged():
    r = P.find_lower_cost(OFFERS, report())
    for o in r["offers"]:
        assert o["referral_url"] == next(x.referral_url for x in OFFERS if x.id == o["id"])


@pytest.mark.parametrize("lang", messages.LANGS)
def test_render_has_disclosure_and_no_banned_words(lang):
    out = messages.render_partners(P.find_lower_cost(OFFERS, report()), lang)
    assert out["disclosure"] and "2026-11-20" in out["disclosure"]   # oldest terms date
    assert out["offers"][0]["button"] and out["offers"][0]["url"].startswith("https://")
    blob = json.dumps(out, ensure_ascii=False).lower()
    for bad in ("best", "fair rate", "guaranteed", "scam", "recommended"):
        assert bad not in blob
    assert messages.render_partners({"status": "none_lower", "offers": []}, lang) is None


def test_ranking_never_uses_fee_field():
    src = Path(P.__file__).read_text(encoding="utf-8")
    assert "commission" not in src and "payout" not in src
