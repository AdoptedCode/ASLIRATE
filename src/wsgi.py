"""WSGI entry point: gunicorn in Docker (`gunicorn --chdir src wsgi:app`) and Vercel,
which finds this file by itself (and api/index.py reuses it).

Builds the real app with BharatGen Param 2 Embedding from the environment. Without
TRUERATE_API_KEY it does not start (there is no fallback model); on Vercel the page then
says why instead of a blank error.

On Vercel (the VERCEL variable is set) the serverless settings apply:
- the vector cache lives in /tmp (the only writable folder);
- no warm-up at start, and the example phrases' vectors come from a file shipped with
  the app (data/phrase_vectors.npz, made by build_vector_seed.py), so a cold start makes
  no API calls for them; offer text is still embedded live by Param 2;
- at most 30 checks a minute per visitor, visitor address from Vercel's proxy.
"""
import os
import sys
import traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))       # so `app` and `truerate` import however this file is loaded

SERVERLESS = bool(os.environ.get("VERCEL"))
if SERVERLESS:
    os.environ.setdefault("TRUERATE_CACHE_DIR", "/tmp/aslirate-cache")
    os.environ.setdefault("TRUERATE_VECTOR_SEED", str(HERE / "data" / "phrase_vectors.npz"))
    os.environ.setdefault("TRUERATE_WARMUP", "0")
    os.environ.setdefault("TRUERATE_INPUT_MODE", "list")
    os.environ.setdefault("TRUERATE_RATE_LIMIT", "30")
    os.environ.setdefault("TRUERATE_BEHIND_PROXY", "1")


def _startup_error_app(reason: str):
    body = ("AsliRate could not start on this server.\n\n" + reason +
            "\n\nThe full error is in the server logs.\n").encode("utf-8")

    def app(environ, start_response):
        start_response("503 Service Unavailable", [("Content-Type", "text/plain; charset=utf-8"),
                                                   ("Content-Length", str(len(body)))])
        return [body]
    return app


def _make_app():
    try:
        from app import build_from_env
        return build_from_env()
    except Exception as exc:  # noqa: BLE001
        if not SERVERLESS:
            raise                 # Docker / gunicorn: refuse to start, as before
        traceback.print_exc()
        if type(exc).__name__ == "MissingKeyError":
            reason = ("The TRUERATE_API_KEY environment variable is not set. In the hosting "
                      "dashboard, add TRUERATE_API_KEY with the Param 2 key, then redeploy.")
        else:
            reason = f"Start-up error: {type(exc).__name__}: {str(exc)[:300]}"
        return _startup_error_app(reason)


# Top-level WSGI application, as hosts and gunicorn expect (wsgi:app).
app = _make_app()
