# Quickstart: Validación de los datos reales vigentes

**Basado en:** `specs/006-datos-reales-vigentes/spec.md`, `plan.md` y `contracts/ingesta.md`.

Se ejecuta sobre el sistema desplegado. Cada escenario termina con una línea de evidencia que completa quien lo ejecuta. Los comandos se corren en la máquina, desde `~/The-Playbook`, con:

```bash
D="docker compose --env-file .env -f infra/docker-compose.prod.yml"
```

## Escenario 1 — Primera ingesta (Historias 1 y 2, RF-001, RF-002)
```bash
$D exec worker python -m ml.data.ingesta --temporada 2026-27 --solo-verificar   # sin alias faltantes
$D exec worker python -m ml.data.ingesta --temporada 2026-27
```
Esperado: por liga, `creados` mayor que 0; Ligue 1 con resultados y sin calendario; salida `0`.

**Evidencia:** _fecha · quién · conteos por liga_

## Escenario 2 — Idempotencia (RF-004)
Repetir el comando del escenario 1 y comparar:
```bash
$D exec postgres sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -tc "select count(*) from partidos"'
```
Esperado: el mismo número antes y después de la segunda ejecución.

**Evidencia:** _fecha · quién · conteos antes/después_

## Escenario 3 — Partido programado que pasa a jugado (RF-003)
Elegir un partido programado cuya fecha ya pasó según la fuente de resultados, ejecutar la ingesta y comprobar que el mismo partido aparece como jugado con marcador, sin duplicado.

**Evidencia:** _fecha · quién · partido y marcador_

## Escenario 4 — Lista pública con partidos reales (Historia 1, RF-011)
1. Generar predicciones: `$D exec worker celery -A workers.celery_app call workers.tasks.generate_predictions.generate_predictions`.
2. Abrir la URL pública: la lista muestra partidos que existen en el calendario real de los próximos 7 días, con "Predicción lista".

**Evidencia:** _fecha · quién · captura_

## Escenario 5 — Track record con 2026/27 (Historia 2)
Tras la actualización diaria del track record, abrir el historial de una liga: el número de partidos incluye partidos de la temporada 2026/27.

**Evidencia:** _fecha · quién · partidos incluidos_

## Escenario 6 — Fuente caída (RF-009)
Bloquear temporalmente la salida a la fuente (por ejemplo, con `--fuente-resultados http://127.0.0.1:9/`), ejecutar la ingesta y comprobar que el conteo de partidos no cambia y que el reporte indica el motivo.

**Evidencia:** _fecha · quién · reporte_

## Escenario 7 — Alias faltante (RF-005)
Quitar temporalmente un alias en una copia del archivo, ejecutar `--solo-verificar` y comprobar que lista el nombre faltante y sale con código `1`.

**Evidencia:** _fecha · quién · reporte_
