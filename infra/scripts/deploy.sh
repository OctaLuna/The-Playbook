#!/usr/bin/env bash
# Despliega la versión actual (specs/005-despliegue, RF-008).
# Se ejecuta EN LA MÁQUINA, desde cualquier carpeta: ./infra/scripts/deploy.sh
# Orden: actualizar código -> construir -> migrar -> levantar. Si la migración falla,
# `set -e` aborta antes de que la API atienda tráfico con un esquema a medias.
set -euo pipefail

cd "$(dirname "$0")/../.."

if [ ! -f .env ]; then
  echo "Falta .env en $(pwd). Copia .env.production.example a .env y complétalo." >&2
  exit 1
fi

COMPOSE="docker compose --env-file .env -f infra/docker-compose.prod.yml"

git pull --ff-only
$COMPOSE build
$COMPOSE up -d postgres redis
$COMPOSE run --rm migrate
$COMPOSE up -d
$COMPOSE ps
