"""Phase 0: embedder unit tests with a mocked HTTP layer (no network, no key)."""

import logging
from pathlib import Path

import numpy as np
import pytest
import requests

from truerate.embedder import (AuthError, Embedder, EmbedderConfig, EmbeddingError,
                               MissingKeyError, cache_key, cosine)
from tests.stub_embedder import StubEmbedder

FAKE_KEY = "sk-test-NOT-A-REAL-KEY-1234567890"
ROOT = Path(__file__).resolve().parent.parent


# ---------------------------------------------------------------- fake HTTP
class FakeResponse:
    def __init__(self, status=200, payload=None, text=""):
        self.status_code = status
        self._payload = payload
        self.text = text

    def json(self):
        if self._payload is None:
            raise ValueError("no json")
        return self._payload


def vec_for(text, dim=8):
    """Deterministic fake vector per text."""
    rng = np.random.default_rng(abs(hash(text)) % (2 ** 32))
    return rng.standard_normal(dim).round(6).tolist()


class FakeSession:
    """Records requests. `script` is a list of callables/responses used in order;
    once it runs out, it answers correctly according to `accept_lists`."""

    def __init__(self, script=None, accept_lists=True, dim=8, reverse_index=False):
        self.script = list(script or [])
        self.accept_lists = accept_lists
        self.dim = dim
        self.reverse_index = reverse_index
        self.requests = []

    def post(self, url, headers=None, json=None, timeout=None):
        self.requests.append({"url": url, "headers": dict(headers), "json": json, "timeout": timeout})
        if self.script:
            step = self.script.pop(0)
            if isinstance(step, Exception):
                raise step
            if callable(step):
                return step(json)
            return step
        inp = json["input"]
        if isinstance(inp, list):
            if not self.accept_lists:
                return FakeResponse(422, text="input must be a string")
            items = [{"index": i, "embedding": vec_for(t, self.dim)} for i, t in enumerate(inp)]
            if self.reverse_index:
                items = items[::-1]
            return FakeResponse(200, {"data": items})
        return FakeResponse(200, {"data": [{"index": 0, "embedding": vec_for(inp, self.dim)}]})


def make(tmp_path, session, **overrides):
    cfg = EmbedderConfig(api_base="https://api.example.test", model="param2-embedding",
                         api_key=FAKE_KEY, cache_dir=str(tmp_path), batch_size=4,
                         workers=3, max_retries=3, backoff_base=1.0)
    for k, v in overrides.items():
        setattr(cfg, k, v)
    sleeps = []
    emb = Embedder(cfg, session=session, sleep=sleeps.append)
    return emb, sleeps


# ------------------------------------------------------------------- tests
def test_request_shape(tmp_path):
    s = FakeSession()
    emb, _ = make(tmp_path, s)
    out = emb.embed(["hello"])
    assert out.shape == (1, 8)
    req = s.requests[0]
    assert req["url"] == "https://api.example.test/v1/embeddings"
    assert req["headers"]["Authorization"] == f"Bearer {FAKE_KEY}"
    assert req["headers"]["Content-Type"] == "application/json"
    assert req["json"] == {"model": "param2-embedding", "input": ["hello"]}
    assert req["timeout"][1] > 0


def test_only_embeddings_endpoint_is_called(tmp_path):
    s = FakeSession()
    emb, _ = make(tmp_path, s)
    emb.embed([f"t{i}" for i in range(10)])
    assert {r["url"] for r in s.requests} == {"https://api.example.test/v1/embeddings"}


def test_custom_auth_header_and_empty_scheme(tmp_path):
    s = FakeSession()
    emb, _ = make(tmp_path, s, auth_header="x-api-key", auth_scheme="")
    emb.embed(["a"])
    assert s.requests[0]["headers"]["x-api-key"] == FAKE_KEY
    assert "Authorization" not in s.requests[0]["headers"]


def test_batching_and_order(tmp_path):
    s = FakeSession(reverse_index=True)
    emb, _ = make(tmp_path, s)
    texts = [f"text number {i}" for i in range(10)]
    out = emb.embed(texts)
    assert len(s.requests) == 3  # batch_size 4 -> 4 + 4 + 2
    assert [len(r["json"]["input"]) for r in s.requests] == [4, 4, 2]
    for i, t in enumerate(texts):  # response items were reversed; index restores order
        np.testing.assert_allclose(out[i], np.array(vec_for(t), dtype=np.float32))
    assert emb.input_mode == "list"


def test_duplicates_sent_once(tmp_path):
    s = FakeSession()
    emb, _ = make(tmp_path, s)
    out = emb.embed(["same", "same", "other"])
    assert s.requests[0]["json"]["input"] == ["same", "other"]
    np.testing.assert_array_equal(out[0], out[1])


def test_disk_cache(tmp_path):
    s = FakeSession()
    emb, _ = make(tmp_path, s)
    first = emb.embed(["प्रोसेसिंग शुल्क 2%", "processing fee"])
    n = len(s.requests)
    second = emb.embed(["processing fee", "प्रोसेसिंग शुल्क 2%"])
    assert len(s.requests) == n  # no new HTTP
    np.testing.assert_array_equal(first[0], second[1])
    key = cache_key("param2-embedding", "processing fee")
    assert (tmp_path / "embeddings" / key[:2] / f"{key}.npy").is_file()
    # A fresh instance (new process) reads the same cache.
    s2 = FakeSession()
    emb2, _ = make(tmp_path, s2)
    emb2.embed(["processing fee"])
    assert s2.requests == []


def test_cache_key_depends_on_model():
    assert cache_key("m1", "text") != cache_key("m2", "text")
    assert cache_key("ab", "c") != cache_key("a", "bc")


def test_retry_on_5xx_with_exponential_backoff(tmp_path):
    s = FakeSession(script=[FakeResponse(502, text="bad gateway"),
                            FakeResponse(503), FakeResponse(500)])
    emb, sleeps = make(tmp_path, s)
    out = emb.embed(["x"])
    assert out.shape == (1, 8)
    assert len(s.requests) == 4
    assert len(sleeps) == 3
    assert 1.0 <= sleeps[0] < 1.2 and 2.0 <= sleeps[1] < 2.3 and 4.0 <= sleeps[2] < 4.5


def test_retry_on_network_error_and_429(tmp_path):
    s = FakeSession(script=[requests.ConnectionError("boom"), requests.Timeout("slow"),
                            FakeResponse(429)])
    emb, sleeps = make(tmp_path, s)
    emb.embed(["x"])
    assert len(s.requests) == 4


def test_gives_up_after_max_retries(tmp_path):
    s = FakeSession(script=[FakeResponse(500)] * 10)
    emb, _ = make(tmp_path, s)
    with pytest.raises(EmbeddingError, match="unreachable"):
        emb.embed(["x"])
    assert len(s.requests) == 4  # 1 + max_retries(3)
    # nothing was cached
    assert not list((tmp_path).rglob("*.npy"))


def test_auth_error_not_retried_and_key_not_leaked(tmp_path, caplog):
    s = FakeSession(script=[FakeResponse(401, text=f"invalid key {FAKE_KEY}")])
    emb, sleeps = make(tmp_path, s)
    with caplog.at_level(logging.DEBUG):
        with pytest.raises(AuthError) as info:
            emb.embed(["x"])
    assert len(s.requests) == 1 and sleeps == []
    assert FAKE_KEY not in str(info.value)
    assert FAKE_KEY not in caplog.text
    assert FAKE_KEY not in repr(emb) and FAKE_KEY not in repr(emb.config)


def test_other_4xx_in_single_mode_is_error_without_key(tmp_path):
    s = FakeSession(script=[FakeResponse(400, text=f"bad request {FAKE_KEY}")])
    emb, _ = make(tmp_path, s, input_mode="single")
    with pytest.raises(EmbeddingError) as info:
        emb.embed(["x"])
    assert "400" in str(info.value) and FAKE_KEY not in str(info.value)


def test_auto_falls_back_to_single_when_lists_rejected(tmp_path):
    s = FakeSession(accept_lists=False)
    emb, _ = make(tmp_path, s)
    texts = [f"clause {i}" for i in range(6)]
    out = emb.embed(texts)
    assert emb.input_mode == "single"
    single = [r for r in s.requests if isinstance(r["json"]["input"], str)]
    assert len(single) == 6
    assert len(s.requests) == 7  # one rejected list + six singles; no more list attempts
    for i, t in enumerate(texts):
        np.testing.assert_allclose(out[i], np.array(vec_for(t), dtype=np.float32))
    # later calls go straight to single mode and still use the cache
    emb.embed(["clause 0", "new clause"])
    assert len(s.requests) == 8
    assert s.requests[-1]["json"]["input"] == "new clause"


def test_auto_falls_back_when_list_answer_has_wrong_count(tmp_path):
    wrong = lambda body: FakeResponse(200, {"data": [{"index": 0, "embedding": [1.0] * 8}]})
    s = FakeSession(script=[wrong])
    emb, _ = make(tmp_path, s)
    out = emb.embed(["a", "b", "c"])
    assert emb.input_mode == "single" and out.shape == (3, 8)


def test_list_mode_forced_raises_instead_of_falling_back(tmp_path):
    s = FakeSession(accept_lists=False)
    emb, _ = make(tmp_path, s, input_mode="list")
    with pytest.raises(EmbeddingError, match="list"):
        emb.embed(["a", "b"])


def test_single_mode_never_sends_lists(tmp_path):
    s = FakeSession()
    emb, _ = make(tmp_path, s, input_mode="single")
    emb.embed(["a", "b", "c", "d", "e"])
    assert all(isinstance(r["json"]["input"], str) for r in s.requests)


def test_bad_response_shape(tmp_path):
    s = FakeSession(script=[FakeResponse(200, {"result": []})])
    emb, _ = make(tmp_path, s, input_mode="single")
    with pytest.raises(EmbeddingError, match="shape"):
        emb.embed(["a"])


def test_inputs_validated(tmp_path):
    emb, _ = make(tmp_path, FakeSession())
    with pytest.raises(ValueError):
        emb.embed(["ok", "   "])
    with pytest.raises(TypeError):
        emb.embed("a string, not a list")


def test_unicode_normalised_before_cache(tmp_path):
    s = FakeSession()
    emb, _ = make(tmp_path, s)
    decomposed = "क़र्ज़"  # may contain nukta as a separate code point
    import unicodedata
    emb.embed([unicodedata.normalize("NFD", decomposed)])
    emb.embed([unicodedata.normalize("NFC", decomposed)])
    assert len(s.requests) == 1


def test_missing_key_refused(tmp_path):
    with pytest.raises(MissingKeyError):
        Embedder(EmbedderConfig(api_key="", cache_dir=str(tmp_path)))


def test_config_from_env_defaults_and_overrides():
    cfg = EmbedderConfig.from_env(env={"TRUERATE_API_KEY": FAKE_KEY})
    assert cfg.api_base == "https://api-3cf4b59f.bharatgen.com"
    assert cfg.model == "param2-embedding"
    assert cfg.auth_header == "Authorization" and cfg.auth_scheme == "Bearer"
    assert cfg.input_mode == "auto"
    cfg = EmbedderConfig.from_env(env={
        "TRUERATE_API_KEY": FAKE_KEY, "TRUERATE_API_BASE": "https://x.test/",
        "TRUERATE_MODEL": "m", "TRUERATE_AUTH_HEADER": "x-api-key",
        "TRUERATE_AUTH_SCHEME": "", "TRUERATE_INPUT_MODE": "single"})
    assert cfg.api_base == "https://x.test" and cfg.auth_scheme == "" and cfg.input_mode == "single"
    with pytest.raises(ValueError):
        EmbedderConfig.from_env(env={"TRUERATE_INPUT_MODE": "bogus"})


def test_cosine():
    assert cosine([1, 0], [1, 0]) == pytest.approx(1.0)
    assert cosine([1, 0], [0, 1]) == pytest.approx(0.0)
    assert cosine([0, 0], [1, 0]) == 0.0


# ------------------------------------------------------------ stub + rules
def test_stub_is_deterministic_and_marked():
    a, b = StubEmbedder(), StubEmbedder()
    v1 = a.embed(["processing fee 2%"])[0]
    v2 = b.embed(["processing fee 2%"])[0]
    np.testing.assert_array_equal(v1, v2)
    assert a.is_stub is True and "STUB" in a.model
    assert Embedder.is_stub is False
    near = cosine(a.embed_one("processing fee"), a.embed_one("processing fees"))
    far = cosine(a.embed_one("processing fee"), a.embed_one("monsoon cricket"))
    assert near > far


def test_product_code_never_imports_stub():
    product = list((ROOT / "src" / "truerate").glob("*.py"))
    product += [p for p in [ROOT / "src" / "app.py", ROOT / "src" / "check_api.py"] if p.exists()]
    for path in product:
        assert "stub_embedder" not in path.read_text(encoding="utf-8"), path


def test_no_key_like_strings_committed():
    example = (ROOT / ".env.example").read_text(encoding="utf-8")
    for line in example.splitlines():
        if line.startswith("TRUERATE_API_KEY"):
            assert line.strip() == "TRUERATE_API_KEY="
    gitignore = (ROOT / ".gitignore").read_text(encoding="utf-8").split()
    assert ".env" in gitignore and "cache/" in gitignore
