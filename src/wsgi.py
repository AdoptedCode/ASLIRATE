"""WSGI entry point for production servers (gunicorn in Docker):

    gunicorn --chdir src wsgi:app

Builds the real app with BharatGen Param 2 Embedding from the environment. Without
TRUERATE_API_KEY it raises and the server does not start; there is no fallback model.
"""
from app import build_from_env

app = build_from_env()
