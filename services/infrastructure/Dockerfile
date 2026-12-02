# syntax=docker/dockerfile:1.7

### --- build stage ---
FROM python:3.12-slim AS builder

ENV PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    POETRY_VERSION=1.8.3 \
    POETRY_VIRTUALENVS_CREATE=false

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential libpq-dev curl \
    && rm -rf /var/lib/apt/lists/*

RUN pip install "poetry==${POETRY_VERSION}"

WORKDIR /build

# 1) ставим shared
COPY shared/pyproject.toml shared/pyproject.toml
COPY shared/shared shared/shared
RUN cd shared && poetry install --no-root --no-interaction --no-ansi

# 2) ставим зависимости сервиса
COPY services/infrastructure/pyproject.toml services/infrastructure/pyproject.toml
RUN cd services/infrastructure && poetry install --no-root --no-interaction --no-ansi


### --- runtime stage ---
FROM python:3.12-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app \
    PIP_NO_CACHE_DIR=1

RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq5 curl \
    && rm -rf /var/lib/apt/lists/* \
    && useradd -m -u 1000 app

WORKDIR /app

COPY --from=builder /usr/local/lib/python3.12/site-packages /usr/local/lib/python3.12/site-packages
COPY --from=builder /usr/local/bin /usr/local/bin

COPY --chown=app:app shared/shared /app/shared
COPY --chown=app:app services/infrastructure/app /app/app
COPY --chown=app:app services/infrastructure/alembic /app/alembic
COPY --chown=app:app services/infrastructure/alembic.ini /app/alembic.ini

USER app

EXPOSE 8000

HEALTHCHECK --interval=15s --timeout=3s --start-period=15s --retries=5 \
    CMD curl -fsS http://localhost:8000/health || exit 1

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
