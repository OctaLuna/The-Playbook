#!/usr/bin/env bash
# Respaldo de la base de datos (specs/005-despliegue, RF-013).
# Genera un volcado en formato custom y conserva los de los últimos 7 días.
#   ./infra/scripts/respaldo.sh            # en /var/backups/playbook
#   BACKUP_DIR=/ruta ./infra/scripts/respaldo.sh
set -euo pipefail

cd "$(dirname "$0")/../.."

DESTINO="${BACKUP_DIR:-/var/backups/playbook}"
COMPOSE="docker compose --env-file .env -f infra/docker-compose.prod.yml"
SELLO="$(date -u +%Y%m%dT%H%M%SZ)"
ARCHIVO="$DESTINO/playbook-$SELLO.dump"

mkdir -p "$DESTINO"
# El usuario y la base se leen dentro del contenedor: no pasa ningún secreto por este script.
$COMPOSE exec -T postgres sh -c 'pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB" -Fc' > "$ARCHIVO"

if [ ! -s "$ARCHIVO" ]; then
  rm -f "$ARCHIVO"
  echo "El respaldo salió vacío; se descartó." >&2
  exit 1
fi

find "$DESTINO" -name 'playbook-*.dump' -mtime +7 -delete
echo "Respaldo listo: $ARCHIVO ($(du -h "$ARCHIVO" | cut -f1))"
