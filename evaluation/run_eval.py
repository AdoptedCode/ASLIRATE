"""ASLIRATE evaluation. Runs ONLY with the real BharatGen Param 2 Embedding API.

    python evaluation/run_eval.py              -> writes EVALUATION.md and evaluation/results.json

What it measures, on three small labelled sets written by the team (evaluation/*.csv):
- clause categories (labelled.csv), per language: embedding accuracy, keyword
  baseline accuracy, unclear rate, plus a threshold sweep;
- loan-type detection (loan_types.csv): accuracy and unclear rate, sweep;
- trap patterns (traps.csv, with ordinary clauses as negatives): precision and
  recall, overall, per pattern and per language, sweep;
- the RBI KFS APR illustration, computed by calc.py (no model).

It refuses to run with the test stub embedder, and writes nothing unless every
model call succeeded. Every number in EVALUATION.md comes from this script.
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from urllib.parse import urlparse

import numpy as np
from rapidfuzz import fuzz

ROOT = Path(__file__).resolve().parent.parent
EVAL_DIR = ROOT / "evaluation"
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(EVAL_DIR))

import keyword_baseline  # noqa: E402
from truerate import calc, extract, loan_types, phrases, traps  # noqa: E402
from truerate.classify import ClauseClassifier, threshold_from_env  # noqa: E402
from truerate.embedder import (Embedder, EmbedderConfig, EmbeddingError,  # noqa: E402
                               MissingKeyError, load_dotenv_file)

LANGS = ["en", "hi", "mr", "mix"]
SWEEP = [round(0.30 + 0.05 * i, 2) for i in range(11)]  # 0.30 ... 0.80
UNCLEAR = "unclear"
NONE = "none"

# RBI KFS circular RBI/2024-25/18 (15 Apr 2024), Annex B illustration, as given in the
# project specification: loan 20,000, 24 monthly instalments, 15% reducing, fees 400.
RBI_EXAMPLE = {"principal": 20000, "tenure_months": 24, "rate_pct": 15.0, "fees": 400,
               "expected_emi": 969.73, "expected_apr_pct": 17.07}


class RefuseError(RuntimeError):
    pass


def require_real(embedder) -> None:
    if getattr(embedder, "is_stub", False) or "stub" in str(getattr(embedder, "model", "")).lower():
        raise RefuseError("Refusing to evaluate with the test stub embedder: EVALUATION.md "
                          "must come from the real Param 2 Embedding API.")


def load_csv(name: str) -> list[dict]:
    with open(EVAL_DIR / name, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def pct(a: float, b: float):
    return round(100.0 * a / b, 1) if b else None


# ------------------------------------------------------------------ scoring helpers
def nearest(index, texts: list[str]) -> list[dict]:
    """For each text: best label, its score, runner-up, and the nearest phrase."""
    sims = index.similarities(texts)
    out = []
    for row in sims:
        per = sorted(index.best_per_label(row).items(), key=lambda kv: -kv[1][0])
        (lab, (score, j)) = per[0]
        out.append({"best": lab, "score": round(score, 4), "nearest": index.texts[j],
                    "nearest_lang": index.langs[j],
                    "runner_up": per[1][0] if len(per) > 1 else None})
    return out


def leakage(rows: list[dict], bank: list[str]) -> dict:
    best = [max(fuzz.ratio(r["text"], b) for b in bank) for r in rows]
    return {"max_similarity": round(max(best), 1), "items_at_or_above_80": sum(b >= 80 for b in best),
            "exact_duplicates": sum(b >= 100 for b in best)}


def best_threshold(sweep: list[dict], key: str) -> float:
    return max(sweep, key=lambda s: (s[key] or 0, -s["threshold"]))["threshold"]


# ------------------------------------------------------------------ 1. clause categories
def eval_clauses(embedder, rows: list[dict], threshold: float) -> dict:
    index = ClauseClassifier(embedder, threshold).index
    res = nearest(index, [r["text"] for r in rows])
    items = []
    for r, n in zip(rows, res):
        items.append({**r, **n, "pred": n["best"] if n["score"] >= threshold else UNCLEAR,
                      "kw": keyword_baseline.classify(r["text"])})

    def summary(sel):
        k = len(sel)
        answered = [i for i in sel if i["pred"] != UNCLEAR]
        return {
            "n": k,
            "embedding_accuracy": pct(sum(i["pred"] == i["category"] for i in sel), k),
            "unclear_rate": pct(k - len(answered), k),
            "accuracy_when_answered": pct(sum(i["pred"] == i["category"] for i in answered), len(answered)),
            "keyword_accuracy": pct(sum(i["kw"] == i["category"] for i in sel), k),
            "keyword_unclear_rate": pct(sum(i["kw"] == UNCLEAR for i in sel), k),
            "nearest_phrase_same_language": pct(sum(i["nearest_lang"] == i["lang"] for i in sel), k),
        }

    per_lang = {lang: summary([i for i in items if i["lang"] == lang]) for lang in LANGS}
    per_lang["all"] = summary(items)
    sweep = []
    for t in SWEEP:
        ans = [i for i in items if i["score"] >= t]
        sweep.append({"threshold": t,
                      "accuracy": pct(sum(i["best"] == i["category"] for i in ans), len(items)),
                      "unclear_rate": pct(len(items) - len(ans), len(items)),
                      "accuracy_when_answered": pct(sum(i["best"] == i["category"] for i in ans), len(ans))})
    confusions = Counter((i["category"], i["pred"]) for i in items
                         if i["pred"] != i["category"] and i["pred"] != UNCLEAR)
    return {"threshold": threshold, "per_language": per_lang, "sweep": sweep,
            "best_threshold_on_this_set": best_threshold(sweep, "accuracy"),
            "top_confusions": [{"label": a, "predicted": b, "count": c} for (a, b), c in confusions.most_common(10)],
            "items": [{k: i[k] for k in ("id", "lang", "category", "pred", "score", "kw", "nearest")} for i in items]}


# ------------------------------------------------------------------ 2. loan types
def eval_types(embedder, rows: list[dict], threshold: float) -> dict:
    det = loan_types.LoanTypeDetector(embedder, threshold)
    items = []
    for r in rows:
        d = det.detect(r["text"], extract.split_clauses(r["text"]))
        items.append({**r, "best": d["best"], "score": d["score"], "pred": d["type"]})

    def summary(sel):
        k = len(sel)
        return {"n": k, "accuracy": pct(sum(i["pred"] == i["loan_type"] for i in sel), k),
                "unclear_rate": pct(sum(i["pred"] == UNCLEAR for i in sel), k)}

    per_lang = {lang: summary([i for i in items if i["lang"] == lang]) for lang in LANGS}
    per_lang["all"] = summary(items)
    per_type = {t: summary([i for i in items if i["loan_type"] == t]) for t in loan_types.TYPES}
    sweep = []
    for t in SWEEP:
        ans = [i for i in items if i["score"] >= t]
        sweep.append({"threshold": t, "accuracy": pct(sum(i["best"] == i["loan_type"] for i in ans), len(items)),
                      "unclear_rate": pct(len(items) - len(ans), len(items))})
    return {"threshold": threshold, "per_language": per_lang, "per_type": per_type, "sweep": sweep,
            "best_threshold_on_this_set": best_threshold(sweep, "accuracy"),
            "items": [{k: i[k] for k in ("id", "lang", "loan_type", "pred", "score")} for i in items]}


# ------------------------------------------------------------------ 3. traps
def _pr(items, pred_key="pred") -> dict:
    tp = sum(i[pred_key] == i["pattern"] != NONE for i in items)
    fp = sum(i[pred_key] != NONE and i[pred_key] != i["pattern"] for i in items)
    fn = sum(i["pattern"] != NONE and i[pred_key] != i["pattern"] for i in items)
    p = tp / (tp + fp) if tp + fp else None
    r = tp / (tp + fn) if tp + fn else None
    f1 = 2 * p * r / (p + r) if p and r else (0.0 if p is not None and r is not None else None)
    return {"precision": round(100 * p, 1) if p is not None else None,
            "recall": round(100 * r, 1) if r is not None else None,
            "f1": round(100 * f1, 1) if f1 is not None else None, "tp": tp, "fp": fp, "fn": fn,
            "n_positive": sum(i["pattern"] != NONE for i in items),
            "n_negative": sum(i["pattern"] == NONE for i in items)}


def eval_traps(embedder, rows: list[dict], threshold: float) -> dict:
    index = traps.TrapDetector(embedder, threshold).index
    res = nearest(index, [r["text"] for r in rows])
    items = []
    for r, n in zip(rows, res):
        is_trap = n["best"] not in (traps.NONE,)
        items.append({**r, **n, "is_trap_label": is_trap,
                      "pred": n["best"] if is_trap and n["score"] >= threshold else NONE})
    overall = _pr(items)
    per_lang = {lang: _pr([i for i in items if i["lang"] == lang]) for lang in LANGS}
    per_pattern = {}
    for t in traps.TRAPS:
        tp = sum(i["pred"] == t == i["pattern"] for i in items)
        fp = sum(i["pred"] == t != i["pattern"] for i in items)
        fn = sum(i["pattern"] == t != i["pred"] for i in items)
        per_pattern[t] = {"precision": pct(tp, tp + fp), "recall": pct(tp, tp + fn), "tp": tp, "fp": fp, "fn": fn}
    sweep = []
    for t in SWEEP:
        for i in items:
            i["_p"] = i["best"] if i["is_trap_label"] and i["score"] >= t else NONE
        s = _pr(items, "_p")
        sweep.append({"threshold": t, "precision": s["precision"], "recall": s["recall"], "f1": s["f1"]})
    for i in items:
        i.pop("_p", None)
    return {"threshold": threshold, "overall": overall, "per_language": per_lang, "per_pattern": per_pattern,
            "sweep": sweep, "best_threshold_on_this_set": best_threshold(sweep, "f1"),
            "note": "Text matching only. In the app, flat_as_yearly and zero_interest are also "
                    "confirmed from the numbers (no model), which this set does not test.",
            "items": [{k: i[k] for k in ("id", "lang", "pattern", "pred", "score", "best")} for i in items]}


# ------------------------------------------------------------------ 4. RBI APR example
def eval_rbi() -> dict:
    e = RBI_EXAMPLE
    c = calc.compute_cost(e["principal"], e["tenure_months"], quoted_rate_pct=e["rate_pct"],
                          rate_type="reducing",
                          fees=[calc.Fee("processing_fee", e["fees"], gst_applicable=False)])
    emi, apr = round(c.emi, 2), round(c.apr_pct, 2)
    return {**e, "computed_emi": emi, "computed_apr_pct": apr,
            "net_disbursed": c.net_disbursed,
            "matches": emi == e["expected_emi"] and apr == e["expected_apr_pct"]}


# ------------------------------------------------------------------ run
def evaluate(embedder, *, allow_test_embedder: bool = False) -> dict:
    """Run every evaluation. allow_test_embedder exists ONLY for the unit tests of this
    script's arithmetic; results made that way are marked and can never be written."""
    is_test = bool(getattr(embedder, "is_stub", False))
    if not allow_test_embedder:
        require_real(embedder)
    clause_rows, type_rows, trap_rows = load_csv("labelled.csv"), load_csv("loan_types.csv"), load_csv("traps.csv")
    th = {"classify": threshold_from_env(), "type": loan_types.type_threshold_from_env(),
          "trap": traps.trap_threshold_from_env()}
    bank_clauses = [t for _, _, t in phrases.all_phrases()]
    bank_all = bank_clauses + [t for _, _, t in traps.all_items()] + [t for _, _, t in loan_types.all_descriptions()]
    dim = int(np.asarray(embedder.embed(["dimension check"])).shape[1])
    return {
        "test_embedder": is_test,
        "generated": dt.datetime.now().astimezone().isoformat(timespec="seconds"),
        "model": getattr(embedder, "model", "?"),
        "api_host": urlparse(getattr(getattr(embedder, "config", None), "api_base", "") or "").netloc,
        "vector_dim": dim,
        "thresholds": th,
        "counts": {"clauses": Counter(r["lang"] for r in clause_rows),
                   "loan_types": Counter(r["lang"] for r in type_rows),
                   "traps": Counter(r["lang"] for r in trap_rows),
                   "phrase_bank": len(bank_clauses)},
        "leakage": {"clauses": leakage(clause_rows, bank_clauses),
                    "loan_types": leakage(type_rows, bank_all), "traps": leakage(trap_rows, bank_all)},
        "clauses": eval_clauses(embedder, clause_rows, th["classify"]),
        "loan_types": eval_types(embedder, type_rows, th["type"]),
        "traps": eval_traps(embedder, trap_rows, th["trap"]),
        "rbi_example": eval_rbi(),
    }


def _f(x) -> str:
    return "–" if x is None else (f"{x:.1f}%" if isinstance(x, float) else str(x))


def render_markdown(r: dict) -> str:
    c, t, p, rbi = r["clauses"], r["loan_types"], r["traps"], r["rbi_example"]
    n = r["counts"]
    L = []
    a = L.append
    a("# ASLIRATE evaluation\n")
    if r["test_embedder"]:
        a("> **TEST EMBEDDER — NOT REAL RESULTS. This text must never be published.**\n")
    a(f"Generated by `python evaluation/run_eval.py` on {r['generated']} with model `{r['model']}` "
      f"(host `{r['api_host']}`, {r['vector_dim']}-dimensional vectors). Every figure below comes "
      "from that run; nothing was edited by hand.\n")
    a("**About the data.** The labelled sets were written by the team for this project and are "
      f"small: {sum(n['clauses'].values())} clauses, {sum(n['loan_types'].values())} loan-type texts and "
      f"{sum(n['traps'].values())} pattern/ordinary clauses. They are not a benchmark and the Hindi and "
      "Marathi items still need native-speaker review. Treat the percentages as indicative; one item "
      "is worth 2–3 percentage points in a 45-item language group.\n")
    a("**Overlap with the example phrases** (character similarity, 100 = identical; the product's "
      "example phrases are what the model compares against):\n")
    a("| Set | Highest similarity | Items ≥ 80 | Exact copies |\n|---|---|---|---|")
    for k, v in r["leakage"].items():
        a(f"| {k} | {v['max_similarity']} | {v['items_at_or_above_80']} | {v['exact_duplicates']} |")
    a("")

    a(f"## 1. Clause categories (threshold {c['threshold']})\n")
    a("Correct = the predicted category equals the label; \"unclear\" counts as wrong. "
      "The keyword baseline is `evaluation/keyword_baseline.py` (fixed word lists, no model). "
      "**Caution:** the keyword rules were written by the same author after the labelled set, and "
      "some of their words come from it, so this set favours the baseline. A fair comparison needs "
      "clauses written by someone who has seen neither the rules nor the example phrases.\n")
    a("| Language | n | Embedding accuracy | Keyword baseline | Unclear (embedding) | Unclear (keywords) | "
      "Accuracy when answered | Nearest example in same language |\n|---|---|---|---|---|---|---|---|")
    for lang, s in c["per_language"].items():
        a(f"| {lang} | {s['n']} | {_f(s['embedding_accuracy'])} | {_f(s['keyword_accuracy'])} | "
          f"{_f(s['unclear_rate'])} | {_f(s['keyword_unclear_rate'])} | {_f(s['accuracy_when_answered'])} | "
          f"{_f(s['nearest_phrase_same_language'])} |")
    a("\nThreshold sweep (all languages):\n")
    a("| Threshold | Accuracy | Unclear | Accuracy when answered |\n|---|---|---|---|")
    for s in c["sweep"]:
        a(f"| {s['threshold']:.2f} | {_f(s['accuracy'])} | {_f(s['unclear_rate'])} | {_f(s['accuracy_when_answered'])} |")
    a(f"\nHighest accuracy on this set at threshold {c['best_threshold_on_this_set']:.2f} "
      "(small set: prefer a value from the flat part of the curve).\n")
    if c["top_confusions"]:
        a("Most common confusions (label → predicted):\n")
        for x in c["top_confusions"]:
            a(f"- {x['label']} → {x['predicted']}: {x['count']}")
        a("")

    a(f"## 2. Loan-type detection (threshold {t['threshold']})\n")
    a("| Language | n | Accuracy | Unclear |\n|---|---|---|---|")
    for lang, s in t["per_language"].items():
        a(f"| {lang} | {s['n']} | {_f(s['accuracy'])} | {_f(s['unclear_rate'])} |")
    a("\n| Type | n | Accuracy | Unclear |\n|---|---|---|---|")
    for typ, s in t["per_type"].items():
        a(f"| {typ} | {s['n']} | {_f(s['accuracy'])} | {_f(s['unclear_rate'])} |")
    a("\n| Threshold | Accuracy | Unclear |\n|---|---|---|")
    for s in t["sweep"]:
        a(f"| {s['threshold']:.2f} | {_f(s['accuracy'])} | {_f(s['unclear_rate'])} |")
    a(f"\nHighest accuracy on this set at threshold {t['best_threshold_on_this_set']:.2f}.\n")

    o = p["overall"]
    a(f"## 3. Known patterns (threshold {p['threshold']})\n")
    a(f"{o['n_positive']} clauses resembling a pattern and {o['n_negative']} ordinary clauses. "
      "A clause counts as a hit only if the right pattern is named. " + p["note"] + "\n")
    a(f"Overall: precision {_f(o['precision'])}, recall {_f(o['recall'])}, F1 {_f(o['f1'])} "
      f"(TP {o['tp']}, FP {o['fp']}, FN {o['fn']}).\n")
    a("| Language | Precision | Recall | TP | FP | FN |\n|---|---|---|---|---|---|")
    for lang, s in p["per_language"].items():
        a(f"| {lang} | {_f(s['precision'])} | {_f(s['recall'])} | {s['tp']} | {s['fp']} | {s['fn']} |")
    a("\n| Pattern | Precision | Recall | TP | FP | FN |\n|---|---|---|---|---|---|")
    for k, s in p["per_pattern"].items():
        a(f"| {k} | {_f(s['precision'])} | {_f(s['recall'])} | {s['tp']} | {s['fp']} | {s['fn']} |")
    a("\n| Threshold | Precision | Recall | F1 |\n|---|---|---|---|")
    for s in p["sweep"]:
        a(f"| {s['threshold']:.2f} | {_f(s['precision'])} | {_f(s['recall'])} | {_f(s['f1'])} |")
    a(f"\nHighest F1 on this set at threshold {p['best_threshold_on_this_set']:.2f}.\n")

    a("## 4. RBI APR illustration (arithmetic only, no model)\n")
    a("RBI KFS circular RBI/2024-25/18, Annex B, as stated in the project specification: "
      f"₹{rbi['principal']:,} for {rbi['tenure_months']} months at {rbi['rate_pct']}% reducing, "
      f"fees ₹{rbi['fees']}.\n")
    a("| | Expected | Computed by calc.py |\n|---|---|---|")
    a(f"| EMI | ₹{rbi['expected_emi']} | ₹{rbi['computed_emi']} |")
    a(f"| APR | {rbi['expected_apr_pct']}% | {rbi['computed_apr_pct']}% |")
    a(f"\nMatch: {'yes' if rbi['matches'] else 'NO'}.\n")
    return "\n".join(L) + "\n"


def write_outputs(results: dict, md_path: Path, json_path: Path) -> None:
    if results.get("test_embedder"):
        raise RefuseError("Results from the test embedder are never written.")
    md_path.write_text(render_markdown(results), encoding="utf-8")
    json_path.write_text(json.dumps(results, ensure_ascii=False, indent=1, default=dict), encoding="utf-8")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", default=str(EVAL_DIR / "EVALUATION.md"))
    ap.add_argument("--json", default=str(EVAL_DIR / "results.json"))
    args = ap.parse_args(argv)
    load_dotenv_file()
    try:
        embedder = Embedder(EmbedderConfig.from_env())
        require_real(embedder)
    except MissingKeyError as exc:
        print(f"ERROR: {exc}\nSet TRUERATE_API_KEY in .env (see .env.example). Nothing written.", file=sys.stderr)
        return 2
    except RefuseError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    print(f"Evaluating with {embedder.model} ... (vectors are cached in cache/)")
    try:
        results = evaluate(embedder)
    except EmbeddingError as exc:
        print(f"ERROR: the embedding API failed: {exc}\nNothing written. Run python check_api.py.", file=sys.stderr)
        return 3
    write_outputs(results, Path(args.out), Path(args.json))
    c = results["clauses"]["per_language"]["all"]
    print(f"Clauses: embedding {c['embedding_accuracy']}% vs keywords {c['keyword_accuracy']}%, "
          f"unclear {c['unclear_rate']}%")
    print(f"Wrote {args.out} and {args.json}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
