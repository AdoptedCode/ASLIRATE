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

EXPOSE 5000
HEALTHCHECK --interval=30s --timeout=5s --start-period=60s \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:5000/api/health', timeout=4)"

CMD ["gunicorn", "--chdir", "src", "--bind", "0.0.0.0:5000", "--workers", "2", "--threads", "4", \
     "--timeout", "120", "--access-logfile", "-", "wsgi:app"]
