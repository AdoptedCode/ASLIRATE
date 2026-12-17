"""Dev server with the TEST-ONLY stub embedder, so the UI can be seen before the
API key exists.

    python tests/run_dev_server.py      -> http://127.0.0.1:5001

Every response is marked is_stub = true and the page shows a red
"TEST MODE - results are NOT real" banner. Never use this for demos of results.
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

from app import create_app  # noqa: E402
from tests.stub_embedder import StubEmbedder  # noqa: E402

# The stub's n-gram scores are on a different scale from Param 2; this threshold
# applies to the stub only and says nothing about the real threshold.
STUB_THRESHOLD = 0.30
STUB_TYPE_THRESHOLD = 0.30
STUB_TRAP_THRESHOLD = 0.55
STUB_PAGE_THRESHOLD = 0.30


def build(fetch_html=None):
    app = create_app(StubEmbedder(), threshold=STUB_THRESHOLD,
                     type_threshold=STUB_TYPE_THRESHOLD, trap_threshold=STUB_TRAP_THRESHOLD,
                     page_threshold=STUB_PAGE_THRESHOLD, fetch_html=fetch_html or _test_pages,
                     url_guard=_test_guard)
    _add_extension_test_routes(app)
    return app


def _test_guard(url):
    """Real address check, except fictional *.test hosts (no DNS in tests)."""
    from urllib.parse import urlparse
    from truerate import webpage
    p = urlparse(url)
    if p.scheme in ("http", "https") and (p.hostname or "").endswith(".test") and p.port is None:
        return url
    return webpage.check_url(url)


def _test_pages(url):
    """Stand-in for webpage.fetch_html: the dev server and tests never go online.
    Serves tests/extension/*.html for links like https://shop.test/<name>."""
    from truerate import webpage
    name = url.rstrip("/").rsplit("/", 1)[-1]
    path = ROOT / "tests" / "extension" / name
    if not name.endswith(".html") or not path.is_file():
        raise webpage.FetchError("fetch_failed")
    return path.read_text(encoding="utf-8")


def _add_extension_test_routes(app):
    """TEST ONLY: serve the extension scripts and the extension test pages from the
    same origin as /api/check, so content.js can run in an ordinary page with a
    stand-in for the chrome.* API (tests/extension/harness.js)."""
    from flask import send_from_directory

    @app.get("/_ext/<path:name>")
    def _ext(name):
        return send_from_directory(ROOT / "src" / "extension", name)

    @app.get("/_exttest/<path:name>")
    def _exttest(name):
        return send_from_directory(ROOT / "tests" / "extension", name)


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 5001
    print("*** STUB EMBEDDER - TEST MODE - RESULTS ARE NOT REAL ***")
    build().run(host="127.0.0.1", port=port, debug=False)
