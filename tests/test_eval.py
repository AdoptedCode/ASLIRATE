"""Phase 5: evaluation/run_eval.py refuses the stub and missing keys, and its arithmetic is
right. Stub numbers here are only checked for shape; they are never written."""

import csv
import sys
from collections import Counter
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "evaluation"))

import run_eval  # noqa: E402
import keyword_baseline  # noqa: E402
from truerate import loan_types, phrases, traps  # noqa: E402
from tests.stub_embedder import StubEmbedder  # noqa: E402


def rows(name):
    with open(ROOT / "evaluation" / name, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


# ------------------------------------------------------------------ data
def test_labelled_set_size_and_labels():
    r = rows("labelled.csv")
    langs = Counter(x["lang"] for x in r)
    assert len(r) >= 100 and all(langs[l] >= 30 for l in ("en", "hi", "mr"))
    assert {x["category"] for x in r} == set(phrases.CATEGORIES)
    assert len({x["id"] for x in r}) == len(r) and len({x["text"] for x in r}) == len(r)


def test_type_and_trap_sets_labels():
    t = rows("loan_types.csv")
    assert {x["loan_type"] for x in t} == set(loan_types.TYPES)
    p = rows("traps.csv")
    assert {x["pattern"] for x in p} == set(traps.TRAPS) | {"none"}
    assert sum(x["pattern"] == "none" for x in p) >= 20


def test_no_exact_copies_of_example_phrases():
    bank = {t for _, _, t in phrases.all_phrases()} | {t for _, _, t in traps.all_items()} \
        | {t for _, _, t in loan_types.all_descriptions()}
    for name in ("labelled.csv", "loan_types.csv", "traps.csv"):
        assert not [x["text"] for x in rows(name) if x["text"] in bank]


# ------------------------------------------------------------------ refusals
def test_refuses_stub_embedder():
    with pytest.raises(run_eval.RefuseError):
        run_eval.evaluate(StubEmbedder())


def test_never_writes_test_results(tmp_path):
    res = run_eval.evaluate(StubEmbedder(), allow_test_embedder=True)
    assert res["test_embedder"] is True
    with pytest.raises(run_eval.RefuseError):
        run_eval.write_outputs(res, tmp_path / "E.md", tmp_path / "r.json")
    assert not (tmp_path / "E.md").exists()
    assert "NOT REAL RESULTS" in run_eval.render_markdown(res)


def test_main_without_key_writes_nothing(tmp_path, monkeypatch):
    # never read the real .env in tests
    orig = run_eval.EmbedderConfig.from_env.__func__
    monkeypatch.setattr(run_eval.EmbedderConfig, "from_env",
                        classmethod(lambda cls, *a, **k: orig(cls, env={}, read_dotenv=False)))
    monkeypatch.setattr(run_eval, "load_dotenv_file", lambda *a, **k: None)
    out = tmp_path / "E.md"
    assert run_eval.main(["--out", str(out), "--json", str(tmp_path / "r.json")]) == 2
    assert not out.exists()


def test_main_refuses_if_embedder_is_stub(tmp_path, monkeypatch):
    monkeypatch.setattr(run_eval, "load_dotenv_file", lambda *a, **k: None)
    monkeypatch.setattr(run_eval.EmbedderConfig, "from_env", classmethod(lambda cls, *a, **k: None))
    monkeypatch.setattr(run_eval, "Embedder", lambda cfg: StubEmbedder())
    out = tmp_path / "E.md"
    assert run_eval.main(["--out", str(out), "--json", str(tmp_path / "r.json")]) == 2
    assert not out.exists()


def test_run_eval_does_not_import_stub():
    src = (ROOT / "evaluation" / "run_eval.py").read_text(encoding="utf-8")
    assert "stub_embedder" not in src and "StubEmbedder" not in src
    for bad in ("/rerank", "/score", "openai", "/v1/chat", "/v1/messages", "/completions", "sentence_transformers"):
        assert bad not in src


# ------------------------------------------------------------------ arithmetic
def test_results_shape_and_counts():
    res = run_eval.evaluate(StubEmbedder(), allow_test_embedder=True)
    c = res["clauses"]["per_language"]
    assert c["all"]["n"] == len(rows("labelled.csv"))
    assert sum(c[l]["n"] for l in run_eval.LANGS) == c["all"]["n"]
    for s in res["clauses"]["sweep"]:
        assert 0 <= s["accuracy"] <= 100 and 0 <= s["unclear_rate"] <= 100
    unclear = [s["unclear_rate"] for s in res["clauses"]["sweep"]]
    assert unclear == sorted(unclear)  # higher threshold -> never fewer unclear
    assert res["rbi_example"]["matches"] is True
    assert res["traps"]["overall"]["n_negative"] >= 20
    md = run_eval.render_markdown(res)
    for head in ("## 1. Clause categories", "## 2. Loan-type detection", "## 3. Known patterns",
                 "## 4. RBI APR illustration", "written by the team", "small"):
        assert head in md


def test_precision_recall_arithmetic():
    items = [{"pattern": "a", "pred": "a"}, {"pattern": "a", "pred": "none"}, {"pattern": "none", "pred": "b"},
             {"pattern": "none", "pred": "none"}, {"pattern": "b", "pred": "a"}]
    s = run_eval._pr(items)
    assert (s["tp"], s["fp"], s["fn"]) == (1, 2, 2)
    assert s["precision"] == pytest.approx(33.3) and s["recall"] == pytest.approx(33.3)


@pytest.mark.parametrize("text,cat", [
    ("Processing fee 2% of loan amount", "processing_fee"),
    ("सभी शुल्कों पर जीएसटी लागू", "gst"),
    ("कर्जाची मुदत 12 महिने", "tenure"),
    ("Get the best deals today", "unclear"),
])
def test_keyword_baseline(text, cat):
    assert keyword_baseline.classify(text) == cat
