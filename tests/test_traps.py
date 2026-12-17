import inspect

import pytest

from truerate import messages, traps as T
from truerate.checks import OfferInput, analyse
from tests.stub_embedder import StubEmbedder
from tests.test_checks import KeywordClassifier


def test_every_trap_has_phrases_in_every_language():
    assert set(T.TRAP_PHRASES) == set(T.TRAPS)
    for t in T.TRAPS:
        assert set(T.TRAP_PHRASES[t]) == {"en", "hi", "mr", "mix"}
        for lang, ps in T.TRAP_PHRASES[t].items():
            assert len(ps) >= 5, (t, lang)


def test_every_trap_has_its_advisory_source_commented():
    doc = inspect.getsource(T).split("TRAPS = [")[0]
    for t in T.TRAPS:
        assert f"- {t}:" in doc, t


def test_negatives_include_ordinary_loan_phrases():
    labels = {lab for lab, _, _ in T.all_items()}
    assert T.NONE in labels and set(T.TRAPS) <= labels


@pytest.mark.parametrize("trap", T.TRAPS)
@pytest.mark.parametrize("lang", ["en", "hi", "mr", "mix"])
def test_example_phrase_matches_its_trap(trap, lang):
    det = T.TrapDetector(StubEmbedder(), threshold=0.5)
    phrase = T.TRAP_PHRASES[trap][lang][0]
    hits = det.match([phrase])
    assert [h["code"] for h in hits] == [trap]
    assert hits[0]["source"] == "text" and hits[0]["clause"] == phrase


def test_ordinary_loan_clauses_do_not_match():
    from truerate.phrases import PHRASES
    det = T.TrapDetector(StubEmbedder(), threshold=0.5)
    ordinary = [PHRASES["tenure"]["en"][0], PHRASES["grievance_officer"]["hi"][0],
                PHRASES["recovery_agent"]["mr"][0]]
    assert det.match(ordinary) == []


def test_one_hit_per_pattern_best_clause():
    det = T.TrapDetector(StubEmbedder(), threshold=0.5)
    a = T.TRAP_PHRASES["urgency_pressure"]["en"][0]
    b = T.TRAP_PHRASES["urgency_pressure"]["en"][0] + " Hurry"
    hits = det.match([b, a])
    assert len(hits) == 1 and hits[0]["clause"] == a


def test_confirm_from_numbers():
    flags = [{"code": "flat_rate", "severity": "high", "params": {}}]
    out = T.confirm_from_numbers([], flags, {"quoted_rate_pct": 0, "upfront_fees_total": 500})
    assert {h["code"] for h in out} == {"flat_as_yearly", "zero_interest"}
    assert all(h["source"] == "calc" for h in out)
    assert T.confirm_from_numbers([], [], {"quoted_rate_pct": 0, "upfront_fees_total": 0}) == []


def test_traps_in_report_and_verdict():
    det = T.TrapDetector(StubEmbedder(), threshold=0.5)
    text = T.TRAP_PHRASES["advance_fee"]["en"][0] + "\n" + T.TRAP_PHRASES["broad_data_access"]["hi"][0]
    rep = analyse(OfferInput(text=text, principal=20000, tenure_months=6, quoted_rate_pct=12,
                             rate_type="reducing"), KeywordClassifier(), None, det)
    assert {h["code"] for h in rep["traps"]} >= {"advance_fee", "broad_data_access"}
    assert rep["verdict"] == "red"  # advance fee is serious


@pytest.mark.parametrize("lang", messages.LANGS)
def test_trap_wording(lang):
    for code, (name, detail, ask) in messages.TRAPS[lang].items():
        title = messages.TRAP_TITLE[lang].format(name=name)
        assert name and detail and ask
    assert "Resembles a known pattern" in messages.TRAP_TITLE["en"]
