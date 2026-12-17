import numpy as np
import pytest

from truerate import phrases
from truerate.classify import UNCLEAR, ClauseClassifier, NearestPhraseIndex, threshold_from_env
from tests.stub_embedder import StubEmbedder


def test_every_category_has_6_phrases_per_language():
    assert set(phrases.PHRASES) == set(phrases.CATEGORIES)
    for cat in phrases.CATEGORIES:
        for lang in phrases.LANGS:
            items = phrases.PHRASES[cat][lang]
            assert len(items) >= 6, (cat, lang)
            assert all(p.strip() for p in items)


def test_phrases_unique():
    texts = [t for _, _, t in phrases.all_phrases()]
    assert len(texts) == len(set(texts))


def test_hindi_marathi_phrases_use_devanagari():
    for cat in phrases.CATEGORIES:
        for lang in ("hi", "mr"):
            for p in phrases.PHRASES[cat][lang]:
                assert any("ऀ" <= ch <= "ॿ" for ch in p), (cat, lang, p)


def test_native_speaker_todo_present():
    import inspect
    assert "TODO(native-speaker review)" in inspect.getsource(phrases)


def test_exact_phrase_matches_its_category():
    clf = ClauseClassifier(StubEmbedder(), threshold=0.3)
    samples = [(cat, phrases.PHRASES[cat][lang][0]) for cat in phrases.CATEGORIES for lang in phrases.LANGS]
    results = clf.classify([t for _, t in samples])
    for (cat, text), m in zip(samples, results):
        assert m.category == cat, (text, m)
        assert m.score == pytest.approx(1.0, abs=1e-4)
        assert m.nearest == text


def test_below_threshold_is_unclear():
    clf = ClauseClassifier(StubEmbedder(), threshold=0.99)
    m = clf.classify(["zzzz qqqq xxxx wholly unrelated words"])[0]
    assert m.category == UNCLEAR
    assert m.best_category in phrases.CATEGORIES
    assert m.score < 0.99


def test_result_fields():
    clf = ClauseClassifier(StubEmbedder(), threshold=0.3)
    m = clf.classify(["Processing fee of 2% of the loan amount"])[0]
    d = m.to_dict()
    assert set(d) >= {"text", "category", "score", "nearest", "nearest_lang", "runner_up", "runner_up_score"}
    assert d["runner_up"] != d["best_category"]


def test_phrases_embedded_once():
    emb = StubEmbedder()
    clf = ClauseClassifier(emb, threshold=0.3)
    clf.classify(["a b c"])
    calls = emb.calls
    clf.classify(["d e f"])
    assert emb.calls == calls + 1  # only the new clause batch


def test_max_per_category():
    class Fixed:
        is_stub = True
        model = "fixed"
        def embed(self, texts):
            table = {"A1": [1, 0], "A2": [0.6, 0.8], "B1": [0, 1], "q": [0.8, 0.6]}
            return np.array([table[t] for t in texts], dtype=np.float32)
    idx = NearestPhraseIndex(Fixed(), [("A", "en", "A1"), ("A", "en", "A2"), ("B", "en", "B1")])
    m = idx.match(["q"], threshold=0.5)[0]
    assert m.category == "A" and m.nearest in ("A1", "A2")
    assert m.score == pytest.approx(0.96, abs=1e-3)  # max over A's phrases, not the mean


def test_threshold_from_env(monkeypatch):
    monkeypatch.setenv("TRUERATE_CLASSIFY_THRESHOLD", "0.62")
    assert threshold_from_env() == 0.62
    monkeypatch.delenv("TRUERATE_CLASSIFY_THRESHOLD")
    assert threshold_from_env() == 0.50
