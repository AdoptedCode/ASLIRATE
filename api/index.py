"""Vercel entry point. Vercel runs this file as a Python serverless function and every
path is sent here (vercel.json). It builds the same Flask app as src/app.py, with
BharatGen Param 2 Embedding as the only model; the key comes from the Vercel
environment variable TRUERATE_API_KEY and the app refuses to start without it.

Serverless differences, set here:
- the vector cache lives in /tmp (the only writable folder; kept while the instance is warm);
- no warm-up at start, and the example phrases' vectors come from a file shipped with
  the app (src/data/phrase_vectors.npz), so a cold start stays well inside the time limit;
- behind Vercel's proxy, the visitor address comes from X-Forwarded-For.

If the app cannot start (for example the key is not set), every request gets a short
page that says why, instead of Vercel's generic "function failed" page. The full error
goes to the Vercel function logs. No secret is ever shown.
"""
import os
import sys
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

os.environ.setdefault("TRUERATE_CACHE_DIR", "/tmp/aslirate-cache")
# Param 2 vectors of the fixed example phrases, made earlier (src/build_vector_seed.py),
# so a cold start makes no API calls for them. Offer text is embedded live.
os.environ.setdefault("TRUERATE_VECTOR_SEED", str(ROOT / "src" / "data" / "phrase_vectors.npz"))
os.environ.setdefault("TRUERATE_WARMUP", "0")
os.environ.setdefault("TRUERATE_INPUT_MODE", "list")
os.environ.setdefault("TRUERATE_RATE_LIMIT", "30")
os.environ.setdefault("TRUERATE_BEHIND_PROXY", "1")


def _startup_error_app(reason: str):
    body = ("AsliRate could not start on this server.\n\n" + reason +
            "\n\nThe full error is in the Vercel function logs.\n").encode("utf-8")

    def app(environ, start_response):
        start_response("503 Service Unavailable", [("Content-Type", "text/plain; charset=utf-8"),
                                                   ("Content-Length", str(len(body)))])
        return [body]
    return app


try:
    from app import build_from_env  # noqa: E402
    app = build_from_env()
except Exception as exc:  # noqa: BLE001 - show why, never crash with a blank 500
    traceback.print_exc()
    if type(exc).__name__ == "MissingKeyError":
        reason = ("The TRUERATE_API_KEY environment variable is not set. In Vercel, open the "
                  "project -> Settings -> Environment Variables, add TRUERATE_API_KEY with the "
                  "Param 2 key (for Production), then redeploy.")
    else:
        reason = f"Start-up error: {type(exc).__name__}: {str(exc)[:300]}"
    app = _startup_error_app(reason)
