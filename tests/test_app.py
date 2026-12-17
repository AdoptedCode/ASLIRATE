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
EXAMPLES = json.loads((ROOT / "data" / "examples.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def client():
    return build().test_client()


def test_index_and_ui(client):
    r = client.get("/")
    assert r.status_code == 200 and b"ASLIRATE" in r.data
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


BANNED = re.compile(r"\bscam|\bfraud|fair rate|\bcompliant\b|\bcompliance\b|is legal\b|illegal|धोखाधड़ी|घोटाला|फसवणूक", re.I)


def test_no_banned_wording():
    blob = json.dumps([messages.UI, messages.FLAGS, messages.REQUIRED, messages.VERDICT,
                       messages.HEADLINE, messages.COST_ERRORS], ensure_ascii=False)
    assert not BANNED.search(blob)


@pytest.mark.parametrize("example", EXAMPLES, ids=[e["id"] for e in EXAMPLES])
def test_example_renders_complete_in_all_languages(client, example):
    body = {k: example.get(k) for k in ("text", "principal", "tenure_months", "emi", "quoted_rate_pct", "rate_type")}
    r = client.post("/api/check", json=body)
    assert r.status_code == 200
    d = r.get_json()
    assert d["embedder"]["is_stub"] is True  # stub results are always marked
    rep = d["report"]
    assert rep["cost"] is not None and rep["cost_error"] is None
    assert rep["schedule"] and len(rep["schedule"]) == rep["cost"]["tenure_months"]
    assert rep["clauses"] and len(rep["required"]) == 12
    for lang in ("en", "hi", "mr"):
        t = d["text"][lang]
        assert t["headline"] and "→" in t["headline"]
        assert t["verdict_label"] and t["based_on_text"]
        assert t["cost_rows"] and all(row["value"] for row in t["cost_rows"])
        assert isinstance(t["fees"], list) and isinstance(t["flags"], list)
        assert len(t["missing"]) + len(t["found"]) == 12
        assert t["scope_note"] and t["disclaimer"] and t["share_text"]
        shown = [t["headline"]] + [f[k] for f in t["flags"] for k in ("title", "detail", "ask")]
        assert not any(re.search(r"\{[a-z_]+\}", s) for s in shown)  # no unfilled placeholders
        assert "None" not in t["headline"]


def test_headlines_differ_by_language(client):
    ex = EXAMPLES[0]
    body = {k: ex.get(k) for k in ("text", "principal", "tenure_months", "emi", "quoted_rate_pct", "rate_type")}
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
    src = (ROOT / "app.py").read_text(encoding="utf-8")
    assert "stub" not in src.lower().replace("is_stub", "")
    for path in list((ROOT / "truerate").glob("*.py")) + [ROOT / "app.py"]:
        code = path.read_text(encoding="utf-8")
        for forbidden in ("/rerank", "/score", "openai", "anthropic", "sentence_transformers", "transformers"):
            assert forbidden not in code, (path, forbidden)
