"""Client for BharatGen Param 2 Embedding -- the ONLY model call in ASLIRATE.

Every model call in the product goes through Embedder._post(), which sends
POST {TRUERATE_API_BASE}/v1/embeddings. Nothing else in the codebase calls a model.

Features
- configuration from environment variables only (an optional .env file is read
  into the environment; the key is never printed, logged or stored on disk)
- batching ("input" as a list) with automatic fallback to one text per request
  (run in a small thread pool) when the server does not accept lists
- timeouts, and retries with exponential backoff on 5xx / 429 / network errors
- disk cache of vectors keyed by sha256(model + "\\x00" + text)
"""

from __future__ import annotations

import hashlib
import logging
import os
import random
import threading
import time
import unicodedata
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Optional, Sequence

import numpy as np
import requests

log = logging.getLogger(__name__)

DEFAULT_API_BASE = "https://api-3cf4b59f.bharatgen.com"
DEFAULT_MODEL = "param2-embedding"
EMBEDDINGS_PATH = "/v1/embeddings"
REPO_ROOT = Path(__file__).resolve().parent.parent.parent  # src/truerate/ -> repo root

INPUT_MODES = ("auto", "list", "single")


class EmbeddingError(RuntimeError):
    """The embedding API could not produce vectors. Never fall back to another model."""


class MissingKeyError(EmbeddingError):
    """TRUERATE_API_KEY is not set."""


class AuthError(EmbeddingError):
    """The API rejected the key (401/403). Not retried."""


class _ListNotSupported(Exception):
    """Internal: the server rejected or mis-answered a list input."""


def load_dotenv_file(path: Optional[Path] = None) -> None:
    """Read KEY=VALUE lines from .env into os.environ without overriding values
    that are already set. Values are never printed."""
    path = Path(path) if path else REPO_ROOT / ".env"
    if not path.is_file():
        return
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.strip()
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        if key and key not in os.environ:
            os.environ[key] = value


@dataclass
class EmbedderConfig:
    api_base: str = DEFAULT_API_BASE
    model: str = DEFAULT_MODEL
    api_key: str = ""
    auth_header: str = "Authorization"
    auth_scheme: str = "Bearer"
    input_mode: str = "auto"
    batch_size: int = 32
    workers: int = 4
    timeout: float = 60.0
    connect_timeout: float = 10.0
    max_retries: int = 5
    backoff_base: float = 1.0
    backoff_max: float = 30.0
    cache_dir: Optional[str] = "cache"
    # Optional read-only file of Param 2 vectors made earlier (src/build_vector_seed.py),
    # for serverless hosts that start with an empty cache.
    seed_file: Optional[str] = None

    def __repr__(self) -> str:  # never show the key
        return (f"EmbedderConfig(api_base={self.api_base!r}, model={self.model!r}, "
                f"api_key={'<set>' if self.api_key else '<missing>'}, "
                f"auth_header={self.auth_header!r}, input_mode={self.input_mode!r})")

    __str__ = __repr__

    @classmethod
    def from_env(cls, env: Optional[dict] = None, read_dotenv: bool = True) -> "EmbedderConfig":
        if env is None:
            if read_dotenv:
                load_dotenv_file()
            env = os.environ

        def get(name, default):
            value = env.get(name)
            return default if value is None else value

        mode = get("TRUERATE_INPUT_MODE", "auto").strip().lower() or "auto"
        if mode not in INPUT_MODES:
            raise ValueError(f"TRUERATE_INPUT_MODE must be one of {INPUT_MODES}")
        seed_file = get("TRUERATE_VECTOR_SEED", "").strip() or None
        if seed_file and not os.path.isabs(seed_file):
            seed_file = str(REPO_ROOT / seed_file)
        cache_dir = get("TRUERATE_CACHE_DIR", "cache")
        if cache_dir and not os.path.isabs(cache_dir):
            cache_dir = str(REPO_ROOT / cache_dir)
        return cls(
            api_base=get("TRUERATE_API_BASE", DEFAULT_API_BASE).strip().rstrip("/") or DEFAULT_API_BASE,
            model=get("TRUERATE_MODEL", DEFAULT_MODEL).strip() or DEFAULT_MODEL,
            api_key=get("TRUERATE_API_KEY", "").strip(),
            auth_header=get("TRUERATE_AUTH_HEADER", "Authorization").strip() or "Authorization",
            # An explicitly empty scheme means "send the bare key".
            auth_scheme=get("TRUERATE_AUTH_SCHEME", "Bearer").strip(),
            input_mode=mode,
            batch_size=max(1, int(get("TRUERATE_BATCH_SIZE", 32))),
            workers=max(1, int(get("TRUERATE_WORKERS", 4))),
            timeout=float(get("TRUERATE_TIMEOUT", 60)),
            max_retries=max(0, int(get("TRUERATE_MAX_RETRIES", 5))),
            cache_dir=cache_dir or None,
            seed_file=seed_file,
        )


def cache_key(model: str, text: str) -> str:
    """sha256 of model + NUL + text (the NUL stops 'ab'+'c' colliding with 'a'+'bc')."""
    return hashlib.sha256((model + "\x00" + text).encode("utf-8")).hexdigest()


def normalise_text(text: str) -> str:
    return unicodedata.normalize("NFC", text).strip()


def cosine(a, b) -> float:
    a = np.asarray(a, dtype=np.float64)
    b = np.asarray(b, dtype=np.float64)
    denom = np.linalg.norm(a) * np.linalg.norm(b)
    return float(a @ b / denom) if denom else 0.0


class Embedder:
    """Param 2 Embedding client. `embed(texts)` returns an (n, d) float32 array."""

    is_stub = False  # the test-only stand-in sets this to True

    def __init__(self, config: EmbedderConfig, session=None,
                 sleep: Callable[[float], None] = time.sleep):
        if not config.api_key:
            raise MissingKeyError(
                "TRUERATE_API_KEY is not set. Put it in .env (see .env.example) or the environment.")
        self.config = config
        self.model = config.model
        self.session = session or requests.Session()
        self._sleep = sleep
        self._mode = config.input_mode  # 'auto' becomes 'list' or 'single' after the first batch
        self._mode_lock = threading.Lock()
        self.calls = 0  # number of HTTP requests sent (for tests and diagnostics)
        self._cache_dir = Path(config.cache_dir) / "embeddings" if config.cache_dir else None
        self._seed = None        # loaded on first use

    @classmethod
    def from_env(cls, **kwargs) -> "Embedder":
        return cls(EmbedderConfig.from_env(), **kwargs)

    def __repr__(self) -> str:
        return f"Embedder({self.config!r})"

    @property
    def input_mode(self) -> str:
        return self._mode

    # ------------------------------------------------------------------ public
    def embed(self, texts: Sequence[str]) -> np.ndarray:
        if isinstance(texts, str):
            raise TypeError("embed() takes a list of strings; use embed_one() for one text")
        clean = [normalise_text(t) for t in texts]
        if any(not t for t in clean):
            raise ValueError("cannot embed an empty string")
        if not clean:
            return np.zeros((0, 0), dtype=np.float32)

        vectors: dict[str, np.ndarray] = {}
        missing: list[str] = []
        for text in dict.fromkeys(clean):  # de-duplicate, keep order
            cached = self._cache_get(text)
            if cached is not None:
                vectors[text] = cached
            else:
                missing.append(text)

        if missing:
            for text, vec in zip(missing, self._fetch(missing)):
                vectors[text] = vec
                self._cache_put(text, vec)

        dims = {v.shape[0] for v in vectors.values()}
        if len(dims) != 1:
            raise EmbeddingError(f"inconsistent vector sizes from the API: {sorted(dims)}")
        return np.stack([vectors[t] for t in clean]).astype(np.float32)

    def embed_one(self, text: str) -> np.ndarray:
        return self.embed([text])[0]

    # --------------------------------------------------------------- fetching
    def _fetch(self, texts: list[str]) -> list[np.ndarray]:
        if self._mode == "single":
            return self._fetch_single(texts)
        out: list[np.ndarray] = []
        size = self.config.batch_size
        for start in range(0, len(texts), size):
            chunk = texts[start:start + size]
            if self._mode == "single":  # switched during this loop
                out.extend(self._fetch_single(chunk))
                continue
            try:
                out.extend(self._fetch_list(chunk))
                with self._mode_lock:
                    if self._mode == "auto":
                        self._mode = "list"
            except _ListNotSupported as exc:
                if self._mode == "list" and self.config.input_mode == "list":
                    raise EmbeddingError(f"the API did not accept a list input: {exc}") from None
                log.warning("Embedding API did not accept a list input (%s); "
                            "sending one text per request from now on.", exc)
                with self._mode_lock:
                    self._mode = "single"
                out.extend(self._fetch_single(chunk))
        return out

    def _fetch_list(self, texts: list[str]) -> list[np.ndarray]:
        try:
            data = self._post(texts)
        except _HTTPStatus as exc:
            if exc.status in (400, 404, 413, 415, 422):
                raise _ListNotSupported(f"HTTP {exc.status}") from None
            raise EmbeddingError(str(exc)) from None
        vecs = _parse_vectors(data)
        if len(vecs) != len(texts):
            raise _ListNotSupported(f"sent {len(texts)} texts, got {len(vecs)} vectors")
        return vecs

    def _fetch_single(self, texts: list[str]) -> list[np.ndarray]:
        def one(text: str) -> np.ndarray:
            try:
                vecs = _parse_vectors(self._post(text))
            except _HTTPStatus as exc:
                raise EmbeddingError(str(exc)) from None
            if len(vecs) != 1:
                raise EmbeddingError(f"expected 1 vector, got {len(vecs)}")
            return vecs[0]

        if len(texts) == 1 or self.config.workers == 1:
            return [one(t) for t in texts]
        with ThreadPoolExecutor(max_workers=min(self.config.workers, len(texts))) as pool:
            return list(pool.map(one, texts))

    def _headers(self) -> dict:
        scheme = self.config.auth_scheme
        value = f"{scheme} {self.config.api_key}" if scheme else self.config.api_key
        return {self.config.auth_header: value, "Content-Type": "application/json"}

    def _scrub(self, text: str) -> str:
        key = self.config.api_key
        return text.replace(key, "<redacted>") if key else text

    def _post(self, payload_input):
        """THE model call: POST {base}/v1/embeddings with {"model", "input"}.

        Retries 5xx, 429 and network errors with exponential backoff and jitter.
        Raises AuthError on 401/403, _HTTPStatus on other 4xx, EmbeddingError when
        retries run out. Never includes the key in any message.
        """
        url = self.config.api_base + EMBEDDINGS_PATH
        body = {"model": self.config.model, "input": payload_input}
        timeout = (self.config.connect_timeout, self.config.timeout)
        last = "no attempt made"
        for attempt in range(self.config.max_retries + 1):
            if attempt:
                delay = min(self.config.backoff_max, self.config.backoff_base * 2 ** (attempt - 1))
                delay += random.uniform(0, delay * 0.1)
                self._sleep(delay)
            try:
                self.calls += 1
                resp = self.session.post(url, headers=self._headers(), json=body, timeout=timeout)
            except (requests.ConnectionError, requests.Timeout) as exc:
                last = f"network error: {type(exc).__name__}"
                log.warning("Embedding request failed (%s), attempt %d", last, attempt + 1)
                continue
            status = resp.status_code
            if status == 200:
                try:
                    return resp.json()
                except ValueError:
                    last = "response was not JSON"
                    continue
            snippet = self._scrub((getattr(resp, "text", "") or "")[:200])
            if status in (401, 403):
                raise AuthError(f"the embedding API rejected the key (HTTP {status}). "
                                "Check TRUERATE_API_KEY, TRUERATE_AUTH_HEADER and TRUERATE_AUTH_SCHEME.")
            if status == 429 or status >= 500:
                last = f"HTTP {status}"
                log.warning("Embedding API returned HTTP %d, attempt %d", status, attempt + 1)
                continue
            raise _HTTPStatus(status, snippet)
        raise EmbeddingError(
            f"the embedding API is unreachable after {self.config.max_retries + 1} attempts ({last})")

    # ------------------------------------------------------------------ cache
    def _cache_path(self, text: str) -> Optional[Path]:
        if self._cache_dir is None:
            return None
        key = cache_key(self.model, text)
        return self._cache_dir / key[:2] / f"{key}.npy"

    def _cache_get(self, text: str) -> Optional[np.ndarray]:
        path = self._cache_path(text)
        if path is not None and path.is_file():
            try:
                return np.load(path, allow_pickle=False)
            except (OSError, ValueError):
                pass
        return self._seed_get(text)

    def _seed_get(self, text: str) -> Optional[np.ndarray]:
        """Vectors shipped with the app (made by Param 2 earlier), keyed like the cache."""
        seed_file = getattr(self.config, "seed_file", None)
        if not seed_file:
            return None
        if self._seed is None:
            try:
                with np.load(seed_file, allow_pickle=False) as npz:
                    self._seed = {k: npz[k] for k in npz.files}
            except (OSError, ValueError):
                self._seed = {}
        return self._seed.get(cache_key(self.model, text))

    def _cache_put(self, text: str, vec: np.ndarray) -> None:
        path = self._cache_path(text)
        if path is None:
            return
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_name(f"{path.name}.{os.getpid()}.{threading.get_ident()}.tmp")
        with open(tmp, "wb") as fh:
            np.save(fh, vec.astype(np.float32), allow_pickle=False)
        os.replace(tmp, path)


class _HTTPStatus(Exception):
    def __init__(self, status: int, snippet: str = ""):
        self.status = status
        super().__init__(f"embedding API returned HTTP {status}: {snippet}".rstrip(": "))


def _parse_vectors(data) -> list[np.ndarray]:
    """Read data[i].embedding, ordered by data[i].index when present."""
    try:
        items = data["data"]
        if items and all(isinstance(it, dict) and "index" in it for it in items):
            items = sorted(items, key=lambda it: it["index"])
        vecs = [np.asarray(it["embedding"], dtype=np.float32) for it in items]
    except (KeyError, TypeError, ValueError) as exc:
        raise EmbeddingError(f"unexpected response shape from the embedding API: {exc!r}") from None
    for v in vecs:
        if v.ndim != 1 or v.size == 0 or not np.all(np.isfinite(v)):
            raise EmbeddingError("the embedding API returned an invalid vector")
    return vecs
