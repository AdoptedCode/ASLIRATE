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
