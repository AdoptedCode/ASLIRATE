"""TEST-ONLY stand-in for Param 2 Embedding. NOT A MODEL. NOT FOR RESULTS.

Hashes character n-grams (2-4) of each text into a fixed-size vector, so similar
spellings get similar vectors. It knows nothing about meaning or translation
(a Hindi sentence and its English translation will NOT be close).

Used only by unit tests and by tests/run_dev_server.py so the UI can be seen
before the API key exists. app.py and everything under truerate/ must never
import it, and evaluation/run_eval.py refuses to run with it (is_stub = True).
"""

from __future__ import annotations

import hashlib
import unicodedata

import numpy as np

STUB_MODEL_NAME = "STUB-ngram-hash-TEST-ONLY"


class StubEmbedder:
    is_stub = True
    model = STUB_MODEL_NAME

    def __init__(self, dim: int = 256, ngrams=(2, 3, 4)):
        self.dim = dim
        self.ngrams = ngrams
        self.calls = 0

    def _vector(self, text: str) -> np.ndarray:
        text = " " + unicodedata.normalize("NFC", text).strip().lower() + " "
        vec = np.zeros(self.dim, dtype=np.float32)
        for n in self.ngrams:
            for i in range(len(text) - n + 1):
                h = hashlib.md5(text[i:i + n].encode("utf-8")).digest()
                idx = int.from_bytes(h[:4], "little") % self.dim
                vec[idx] += 1.0 if h[4] & 1 else -1.0
        norm = np.linalg.norm(vec)
        return vec / norm if norm else vec

    def embed(self, texts):
        if isinstance(texts, str):
            raise TypeError("embed() takes a list of strings")
        if any(not str(t).strip() for t in texts):
            raise ValueError("cannot embed an empty string")
        self.calls += 1
        if not texts:
            return np.zeros((0, self.dim), dtype=np.float32)
        return np.stack([self._vector(t) for t in texts])

    def embed_one(self, text: str) -> np.ndarray:
        return self.embed([text])[0]
