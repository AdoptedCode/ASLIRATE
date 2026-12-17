""""Check a link" (/api/url, truerate/webpage.py) and hidden EMI plans. No network:
the test app serves tests/extension/*.html in place of fetching."""

import pytest

from tests.run_dev_server import build
from truerate import webpage

HIDDEN = (__import__("pathlib").Path(__file__).parent / "extension" / "emi_hidden.html").read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def client():
    return build().test_client()


def test_blocks_include_collapsed_emi_table_and_skip_fields():
    blocks, price = webpage.page_blocks(HIDDEN)
    assert price == "₹150,900"                          # from the JSON-LD offer
    joined = "\n".join(blocks)
    assert "₹25,150 x 6 months" in joined                # display:none panel is read
    assert "SECRET-INPUT" not in joined                  # form fields never
    assert "harness" not in joined                       # scripts never


def test_price_from_title_when_no_structured_data():
    html = "<h1>Phone</h1><div>4.5 stars</div><div><span>₹59,900</span></div><p>EMI ₹20,535 x 3m</p>"
    assert webpage.page_blocks(html)[1] == "₹59,900"


@pytest.mark.parametrize("url, code", [
    ("http://127.0.0.1/", "blocked_address"), ("http://localhost/", "blocked_address"),
    ("http://169.254.169.254/latest", "blocked_address"), ("http://10.0.0.5/", "blocked_address"),
    ("ftp://example.com/", "bad_url"), ("https://example.com:8443/", "bad_url"),
    ("https://user:pw@example.com/", "bad_url"), ("javascript:alert(1)", "bad_url"),
])
def test_private_and_odd_addresses_refused(url, code):
    with pytest.raises(webpage.FetchError) as e:
        webpage.check_url(url)
    assert e.value.code == code


def test_check_link(client):
    d = client.post("/api/url", json={"url": "https://shop.test/emi_hidden.html"}).get_json()
    assert d["page"]["source"] == "link" and d["page"]["host"] == "shop.test"
    assert d["page"]["checked_text"]
    assert d["embedder"]["is_stub"] is True


def test_check_link_errors(client):
    assert client.post("/api/url", json={"url": ""}).status_code == 400
    assert client.post("/api/url", json={"url": "http://127.0.0.1/x"}).status_code == 400
    r = client.post("/api/url", json={"url": "https://shop.test/missing.html"})
    assert r.status_code == 502 and r.get_json()["error"] == "fetch_failed"
    assert "Amazon" in r.get_json()["message"]["en"]


def test_page_reports_checked_text(client):
    d = client.post("/api/page", json={"sections": ["EMI ₹20,535 x 3m. Pay ₹61,605"], "price": "₹59,900"}).get_json()
    assert d["page"]["checked_text"].startswith("Product price: ₹59,900")
