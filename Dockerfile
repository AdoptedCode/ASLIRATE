# AsliRate server: Flask app behind gunicorn. The only model it calls is
# BharatGen Param 2 Embedding (POST /v1/embeddings), using the key from the environment.
FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt gunicorn==23.0.0

COPY src/ src/

# Vectors are cached here (mount a volume so restarts cost no API calls).
RUN mkdir -p /app/cache && useradd --create-home aslirate && chown -R aslirate /app
USER aslirate

# Some hosts set PORT; otherwise it is 5000.
# Public by default: at most 30 checks a minute per visitor, visitor IP from the proxy
# (Cloudflare). docker-compose.yml turns both off for a local-only run.
ENV PORT=5000 TRUERATE_RATE_LIMIT=30 TRUERATE_BEHIND_PROXY=1
EXPOSE 5000
HEALTHCHECK --interval=30s --timeout=5s --start-period=90s \
  CMD python -c "import os, urllib.request; urllib.request.urlopen('http://127.0.0.1:%s/api/health' % os.environ.get('PORT', '5000'), timeout=4)"

CMD ["sh", "-c", "exec gunicorn --chdir src --bind 0.0.0.0:${PORT} --workers ${GUNICORN_WORKERS:-2} --threads 4 --timeout 120 --access-logfile - wsgi:app"]
