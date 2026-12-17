"""Vercel entry point. Vercel runs this file as a Python serverless function and every
path is sent here (vercel.json). It builds the same Flask app as src/app.py, with
BharatGen Param 2 Embedding as the only model; the key comes from the Vercel
environment variable TRUERATE_API_KEY and the app refuses to start without it.

Serverless differences, set here:
- the vector cache lives in /tmp (the only writable folder; kept while the instance is warm);
- no warm-up at start, and the example phrases' vectors come from a file shipped with
  the app (src/data/phrase_vectors.npz), so a cold start stays well inside the time limit;
- behind Vercel's proxy, the visitor address comes from X-Forwarded-For.
"""
import os
import sys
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

from app import build_from_env  # noqa: E402

app = build_from_env()
