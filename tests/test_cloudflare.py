"""The Cloudflare deployment files (wrangler.jsonc, src/worker/index.js): the key only
from a Worker secret, no model call in the Worker, the container can reach the API."""

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WORKER = (ROOT / "src" / "worker" / "index.js").read_text(encoding="utf-8")
CONFIG = json.loads(re.sub(r"^\s*//.*$", "", (ROOT / "wrangler.jsonc").read_text(encoding="utf-8"), flags=re.M))


def test_config_points_at_the_worker_and_dockerfile():
    assert CONFIG["main"] == "src/worker/index.js"
    assert CONFIG["containers"][0]["images"]["base"]["dockerfile"] == "./Dockerfile"
    assert CONFIG["durable_objects"]["bindings"][0]["class_name"] == CONFIG["containers"][0]["class_name"]
    assert "export class " + CONFIG["containers"][0]["class_name"] in WORKER


def test_key_only_from_secret_never_in_files():
    assert "TRUERATE_API_KEY" not in CONFIG.get("vars", {})
    assert "this.env.TRUERATE_API_KEY" in WORKER
    for text in (WORKER, json.dumps(CONFIG)):
        assert not re.search(r"(sk|key)[-_][A-Za-z0-9]{16,}", text)


def test_worker_calls_no_model():
    for bad in ("/v1/embeddings", "/v1/chat", "/completions", "/rerank", "/score", "openai", "env.AI"):
        assert bad not in WORKER, bad
    assert "enableInternet: true" in WORKER


def test_render_blueprint_keeps_the_key_out():
    text = (ROOT / "render.yaml").read_text(encoding="utf-8")
    assert "runtime: docker" in text and "plan: free" in text and "healthCheckPath: /api/health" in text
    key_block = text.split("key: TRUERATE_API_KEY", 1)[1].split("- key:", 1)[0]
    assert "sync: false" in key_block and "value:" not in key_block


def test_vercel_entry_and_config():
    cfg = json.loads((ROOT / "vercel.json").read_text(encoding="utf-8"))
    assert cfg["functions"]["api/index.py"]["maxDuration"] <= 60
    assert cfg["rewrites"][0]["destination"] == "/api/index"
    entry = (ROOT / "api" / "index.py").read_text(encoding="utf-8")
    wsgi = (ROOT / "src" / "wsgi.py").read_text(encoding="utf-8")
    assert "from wsgi import app" in entry and "build_from_env" in wsgi
    for text in (entry, wsgi):
        assert not re.search(r"TRUERATE_API_KEY[\"']?\s*[,=]", text)   # never given a value here
    ignore = (ROOT / ".vercelignore").read_text(encoding="utf-8").split()
    assert ".env" in ignore and "cache/" in ignore


def test_vector_seed_is_used_before_the_api(tmp_path):
    import numpy as np
    from truerate.embedder import Embedder, EmbedderConfig, cache_key

    seed = tmp_path / "seed.npz"
    np.savez_compressed(seed, **{cache_key("m", "hello"): np.ones(4, dtype=np.float32)})
    cfg = EmbedderConfig.from_env(env={"TRUERATE_API_KEY": "x", "TRUERATE_MODEL": "m",
                                       "TRUERATE_CACHE_DIR": str(tmp_path / "c"),
                                       "TRUERATE_VECTOR_SEED": str(seed)}, read_dotenv=False)
    e = Embedder(cfg)
    assert e.embed(["hello"]).tolist() == [[1.0, 1.0, 1.0, 1.0]]
    assert e.calls == 0


def test_shipped_seed_matches_the_model():
    import numpy as np
    with np.load(ROOT / "src" / "data" / "phrase_vectors.npz") as npz:
        assert len(npz.files) >= 500
        assert npz[npz.files[0]].shape == (2048,)


def test_wsgi_loads_by_path_like_vercel(tmp_path):
    """Vercel imports src/wsgi.py by file path, without src/ on sys.path (the first
    deploy failed with "No module named 'app'")."""
    import os
    import subprocess
    import sys
    code = ("import importlib.util; s = importlib.util.spec_from_file_location('w', r'%s'); "
            "m = importlib.util.module_from_spec(s); s.loader.exec_module(m); "
            "print('OK', callable(m.app))") % (ROOT / "src" / "wsgi.py")
    env = dict(os.environ, VERCEL="1", TRUERATE_CACHE_DIR=str(tmp_path / "c"), PYTHONIOENCODING="utf-8")
    out = subprocess.run([sys.executable, "-c", code], cwd=tmp_path, env=env, capture_output=True,
                         text=True, timeout=120)
    assert "OK True" in out.stdout, out.stderr[-500:]
    assert "ModuleNotFoundError" not in out.stderr
