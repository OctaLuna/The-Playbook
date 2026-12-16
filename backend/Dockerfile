# Imagen única del backend: API, worker y beat usan la misma imagen y cambian solo el comando
# (specs/005-despliegue, RF-010). El contexto de build es `backend/`.
FROM python:3.12-slim-bookworm

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    PATH="/app/.venv/bin:$PATH"

# libgomp1: lo exige XGBoost en tiempo de ejecución.
RUN apt-get update \
    && apt-get install -y --no-install-recommends libgomp1 \
    && rm -rf /var/lib/apt/lists/*

COPY --from=ghcr.io/astral-sh/uv:0.5 /uv /usr/local/bin/uv

WORKDIR /app

# Dependencias primero: se cachean mientras no cambie el lockfile.
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

COPY . .

# Sin privilegios de root. MLflow y Celery beat escriben en /tmp y en /app/mlruns.
RUN useradd --create-home --uid 1000 playbook \
    && mkdir -p /app/mlruns \
    && chown -R playbook:playbook /app/mlruns
USER playbook

EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers"]
