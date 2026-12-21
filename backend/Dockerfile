# =============================================================================
# Backend image — FastAPI + Alembic + ML services
# Runs as a non-root user; no secrets baked into layers.
# =============================================================================
FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

# System deps kept minimal (psycopg2-binary ships its own libpq).
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Application source
COPY alembic.ini .
COPY alembic ./alembic
COPY app ./app
COPY scripts ./scripts
COPY tests ./tests
COPY pytest.ini ruff.toml ./

# Non-root user; /app/models is a shared volume for model artifacts.
RUN useradd --create-home --uid 1000 appuser \
    && mkdir -p /app/models \
    && chown -R appuser:appuser /app
USER appuser

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/v1/health', timeout=4)"

CMD ["sh", "scripts/start.sh"]
