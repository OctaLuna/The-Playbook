#!/usr/bin/env bash
# Restaura un volcado de `respaldo.sh` o de `exportar_datos.ps1` (RF-009 y RF-013).
#   ./infra/scripts/restaurar.sh /ruta/al/archivo.dump
# Reemplaza el contenido de la base. Detiene API, worker y beat mientras restaura y,
# al terminar, aplica las migraciones pendientes para que el esquema coincida con el código.
set -euo pipefail

cd "$(dirname "$0")/../.."

ARCHIVO="${1:?Uso: restaurar.sh /ruta/al/archivo.dump}"
[ -s "$ARCHIVO" ] || { echo "No existe o está vacío: $ARCHIVO" >&2; exit 1; }

COMPOSE="docker compose --env-file .env -f infra/docker-compose.prod.yml"

$COMPOSE up -d postgres redis
$COMPOSE stop api worker beat 2>/dev/null || true

# --clean --if-exists: reemplaza los objetos existentes; --no-owner: el dueño es el usuario actual.
$COMPOSE exec -T postgres sh -c \
  'pg_restore -U "$POSTGRES_USER" -d "$POSTGRES_DB" --clean --if-exists --no-owner' < "$ARCHIVO"

# Si el volcado es de un esquema más viejo que el código, lo sube a la cabecera.
$COMPOSE run --rm migrate

echo "Conteos tras restaurar:"
$COMPOSE exec -T postgres sh -c \
  'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c "SELECT (SELECT count(*) FROM partidos) AS partidos, (SELECT count(*) FROM predicciones) AS predicciones;"'

$COMPOSE up -d
