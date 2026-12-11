# syntax=docker/dockerfile:1.7

### --- build stage ---
FROM python:3.12-slim AS builder

# Копируем uv из официального образа
RUN pip install --no-cache-dir uv

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PROJECT_ENVIRONMENT=/usr/local

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential libpq-dev curl \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /build

# Копируем структуру workspace и единый uv.lock
COPY pyproject.toml uv.lock ./
COPY shared/pyproject.toml shared/pyproject.toml
COPY services/auth/pyproject.toml services/auth/pyproject.toml
COPY services/documents/pyproject.toml services/documents/pyproject.toml
COPY services/infrastructure/pyproject.toml services/infrastructure/pyproject.toml
COPY services/roads/pyproject.toml services/roads/pyproject.toml

# Копируем исходники shared (нужны для сборки локального пакета)
COPY shared/shared shared/shared

# Ставим зависимости только для documents-service без dev-пакетов
RUN uv sync --frozen --no-dev --package documents-service


### --- runtime stage ---
FROM python:3.12-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app

RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq5 curl \
    && rm -rf /var/lib/apt/lists/* \
    && useradd -m -u 1000 app

WORKDIR /app

COPY --from=builder /usr/local/lib/python3.12/site-packages /usr/local/lib/python3.12/site-packages
COPY --from=builder /usr/local/bin /usr/local/bin

COPY --chown=app:app shared/shared /app/shared
COPY --chown=app:app services/documents/app /app/app
COPY --chown=app:app services/documents/alembic /app/alembic
COPY --chown=app:app services/documents/alembic.ini /app/alembic.ini

USER app

EXPOSE 8000

HEALTHCHECK --interval=15s --timeout=3s --start-period=15s --retries=5 \
    CMD curl -fsS http://localhost:8000/health || exit 1

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
