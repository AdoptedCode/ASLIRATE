"""Vercel entry point (vercel.json sends every path here). It reuses src/wsgi.py, which
builds the same Flask app with BharatGen Param 2 Embedding as the only model and applies
the serverless settings on Vercel. Vercel may also pick src/wsgi.py directly; both give
the same app.
"""
import os
import sys
from pathlib import Path

SRC = Path(__file__).resolve().parent.parent / "src"
sys.path.insert(0, str(SRC))
os.environ.setdefault("VERCEL", "1")

from wsgi import app  # noqa: E402,F401
