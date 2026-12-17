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

from app import create_app  # noqa: E402
from tests.stub_embedder import StubEmbedder  # noqa: E402

# The stub's n-gram scores are on a different scale from Param 2; this threshold
# applies to the stub only and says nothing about the real threshold.
STUB_THRESHOLD = 0.30
STUB_TYPE_THRESHOLD = 0.30
STUB_TRAP_THRESHOLD = 0.55


def build():
    # fictional partner offers, so the partner cards can be previewed (TEST ONLY)
    app = create_app(StubEmbedder(), threshold=STUB_THRESHOLD,
                     type_threshold=STUB_TYPE_THRESHOLD, trap_threshold=STUB_TRAP_THRESHOLD,
                     partners_file=ROOT / "tests" / "fixtures" / "partner_offers.json")
    _add_extension_test_routes(app)
    return app


def _add_extension_test_routes(app):
    """TEST ONLY: serve the extension scripts and the extension test pages from the
    same origin as /api/check, so content.js can run in an ordinary page with a
    stand-in for the chrome.* API (tests/extension/harness.js)."""
    from flask import send_from_directory

    @app.get("/_ext/<path:name>")
    def _ext(name):
        return send_from_directory(ROOT / "extension", name)

    @app.get("/_exttest/<path:name>")
    def _exttest(name):
        return send_from_directory(ROOT / "tests" / "extension", name)


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 5001
    print("*** STUB EMBEDDER - TEST MODE - RESULTS ARE NOT REAL ***")
    build().run(host="127.0.0.1", port=port, debug=False)
