"""Nearest-phrase clause classifier on Param 2 Embedding vectors.

All example phrases are embedded once (cached on disk by the embedder). For each
user clause: cosine similarity with every phrase, take the MAX per category,
choose the best category if its score >= threshold, else "unclear".

The threshold is configurable (TRUERATE_CLASSIFY_THRESHOLD) and must be tuned
from evaluation/run_eval.py output with the real API. The default below is a starting
guess, not a measured value.
"""

from __future__ import annotations

import os
import threading
from dataclasses import dataclass, asdict
from typing import Optional, Sequence

import numpy as np

from . import phrases as phrase_bank

DEFAULT_THRESHOLD = 0.50  # starting guess; tune with evaluation/run_eval.py
UNCLEAR = "unclear"


def threshold_from_env(name: str = "TRUERATE_CLASSIFY_THRESHOLD",
                       default: float = DEFAULT_THRESHOLD) -> float:
    raw = os.environ.get(name, "").strip()
    return float(raw) if raw else default


def _unit_rows(mat: np.ndarray) -> np.ndarray:
    mat = np.asarray(mat, dtype=np.float32)
    norms = np.linalg.norm(mat, axis=1, keepdims=True)
    norms[norms == 0] = 1.0
    return mat / norms


@dataclass
class Match:
    text: str
    category: str          # a category or "unclear"
    score: float           # best cosine similarity
    best_category: str     # best category even when below threshold
    nearest: str           # nearest example phrase
    nearest_lang: str
    runner_up: Optional[str] = None
    runner_up_score: Optional[float] = None

    def to_dict(self) -> dict:
        return asdict(self)


class NearestPhraseIndex:
    """Generic labelled-phrase index: used for clauses, loan types and traps."""

    def __init__(self, embedder, items: Sequence[tuple[str, str, str]]):
        """items: (label, lang, text)."""
        if not items:
            raise ValueError("no phrases")
        self.embedder = embedder
        self.labels = [i[0] for i in items]
        self.langs = [i[1] for i in items]
        self.texts = [i[2] for i in items]
        self.label_set = list(dict.fromkeys(self.labels))
        self._label_idx = {lab: np.array([k for k, l in enumerate(self.labels) if l == lab])
                           for lab in self.label_set}
        self.matrix = _unit_rows(embedder.embed(self.texts))

    def similarities(self, texts: Sequence[str]) -> np.ndarray:
        q = _unit_rows(self.embedder.embed(list(texts)))
        return q @ self.matrix.T  # (n_texts, n_phrases)

    def best_per_label(self, sims_row: np.ndarray) -> dict[str, tuple[float, int]]:
        out = {}
        for lab, idx in self._label_idx.items():
            j = idx[int(np.argmax(sims_row[idx]))]
            out[lab] = (float(sims_row[j]), int(j))
        return out

    def match(self, texts: Sequence[str], threshold: float) -> list[Match]:
        if not texts:
            return []
        sims = self.similarities(texts)
        results = []
        for text, row in zip(texts, sims):
            per = sorted(self.best_per_label(row).items(), key=lambda kv: -kv[1][0])
            (best, (score, j)) = per[0]
            runner = per[1] if len(per) > 1 else None
            results.append(Match(
                text=text,
                category=best if score >= threshold else UNCLEAR,
                score=round(score, 4),
                best_category=best,
                nearest=self.texts[j],
                nearest_lang=self.langs[j],
                runner_up=runner[0] if runner else None,
                runner_up_score=round(runner[1][0], 4) if runner else None,
            ))
        return results


class ClauseClassifier:
    def __init__(self, embedder, threshold: Optional[float] = None):
        self.embedder = embedder
        self.threshold = threshold_from_env() if threshold is None else threshold
        self._index: Optional[NearestPhraseIndex] = None
        self._lock = threading.Lock()

    @property
    def index(self) -> NearestPhraseIndex:
        """Built lazily (embeds every phrase once; the embedder caches to disk)."""
        if self._index is None:
            with self._lock:
                if self._index is None:
                    self._index = NearestPhraseIndex(self.embedder, phrase_bank.all_phrases())
        return self._index

    def classify(self, clauses: Sequence[str]) -> list[Match]:
        return self.index.match(list(clauses), self.threshold)
