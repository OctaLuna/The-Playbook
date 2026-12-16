# Tareas: Datos reales vigentes

**Fuente:** `plan.md` (+ `data-model.md`, `contracts/ingesta.md`, `quickstart.md`)
**Convención:** `[P]` = se puede ejecutar en paralelo con otras tareas `[P]`
del mismo grupo (no comparten archivos ni dependen entre sí). Las **(manual)** las ejecuta una
persona sobre la máquina desplegada y dejan evidencia en `quickstart.md`.

## Grupo 1 — Muestras y pruebas (test-first)
- [x] T001 [P] Guardar muestras recortadas de las fuentes en `backend/tests/fixtures/ingesta/` (un CSV de resultados de LaLiga y un TXT de calendario por liga, con partidos jugados, programados, con hora y sin hora) — [RF-001, RF-002]
- [x] T002 [P] Prueba del parser del calendario en `backend/ml/data/test_calendario.py`: lee jornada, fecha con y sin año, hora, equipos y marcador opcional; la hora local de cada liga se convierte a UTC — [RF-002, RF-006]
- [x] T003 [P] Ampliar `backend/ml/data/test_loader.py`: la columna `Time` de Football-Data se interpreta como hora del Reino Unido y pasa a UTC; sin `Time` se mantiene la hora convencional — [RF-001]
- [x] T004 [P] Prueba `backend/tests/unit/test_alias_calendario.py`: todo nombre de equipo de las muestras de calendario y de resultados resuelve a un alias (`--solo-verificar` sin alias faltantes) — [RF-005]
- [x] T005 Prueba de integración con Postgres real en `backend/tests/integration/test_ingesta_vigente.py`: un partido programado pasa a jugado sin duplicarse; repetir la carga no cambia los conteos; un partido jugado no se modifica con una carga posterior; un cambio de fecha actualiza el partido programado; un partido de demostración con la misma pareja se reconoce — [RF-003, RF-004, RF-007, RF-012]
- [x] T006 [P] Prueba `backend/tests/unit/test_ingesta_fuente_caida.py`: con una fuente que falla, devuelve error de estado o llega vacía, no se escribe nada de esa liga y las demás se procesan; sin fuente de calendario (Ligue 1) se cargan solo los resultados sin error — [RF-009, RF-010]
- [x] T007 [P] Prueba `backend/tests/unit/test_ingesta_alias_faltante.py`: con un alias faltante no se escribe nada de esa liga y el reporte lista todos los nombres faltantes — [RF-005]
- [x] T008 [P] Prueba `backend/tests/unit/test_ventana_prediccion.py`: la generación incluye partidos hasta 7 días adelante y excluye los posteriores — [RF-011]
- [x] T009 Confirmar que T002-T008 fallan (fase Red) por la razón correcta antes de continuar — [Art. III]

## Grupo 2 — Implementación (hace pasar el Grupo 1)
- [x] T010 [P] Crear el parser del calendario en `backend/ml/data/calendario.py` — [RF-002, RF-006]
- [x] T011 [P] Leer la hora de `Time` en `backend/ml/data/loader.py` con conversión a UTC desde la hora del Reino Unido, sin leer columnas de cuotas — [RF-001]
- [x] T012 Agregar a `backend/ml/data/equipo_alias.csv` los nombres de openfootball de las cuatro ligas y los equipos recién ascendidos de 2026/27, generados con revisión manual (no por heurística) — [RF-005]
- [x] T013 Crear el servicio de ingesta en `backend/app/services/ingesta_service.py`: descarga con tiempo máximo, validación de forma, transacción por liga, unión por `(liga, local, visitante)` dentro de la temporada y reglas de transición de `data-model.md` — [RF-003, RF-004, RF-007, RF-009, RF-010, RF-012]
- [x] T014 Crear el comando manual `backend/ml/data/ingesta.py` (`--temporada`, `--liga`, `--solo-verificar`) con código de salida según `contracts/ingesta.md` — [RF-005, RF-008]
- [x] T015 Crear la tarea `backend/workers/tasks/ingest_football_data.py` y registrarla en `backend/workers/celery_app.py` cada 6 horas — [RF-008]
- [x] T016 Cambiar `VENTANA_PREDICCION` de 24 horas a 7 días en `backend/workers/tasks/generate_predictions.py` y ajustar las pruebas existentes que la citan — [RF-011]
- [x] T017 Ejecutar la suite completa del backend y `ruff`; todo en verde — [Art. IX]

## Grupo 3 — Verificación sobre la máquina desplegada
- [x] T018 **(manual)** Desplegar con `infra/scripts/deploy.sh` y ejecutar la ingesta una vez con el comando manual; registrar los conteos por liga — [RF-001, RF-002, RF-008]
- [x] T019 **(manual)** Repetir la ingesta y comprobar que los conteos de partidos no cambian — [RF-004]
- [x] T020 **(manual)** Generar predicciones y comprobar que la lista del sistema en línea muestra partidos reales de los próximos 7 días, con predicción — [RF-011]
- [x] T021 **(manual)** Comprobar que el track record incorpora partidos jugados de 2026/27 tras la siguiente actualización diaria — [RF-001]
- [x] T022 **(manual)** Recorrido e2e con Playwright sobre la URL pública y registro del resultado en `quickstart.md` — [RF-002, RF-011]
- [x] T023 **(manual)** Simular una fuente caída (bloqueando la salida a una fuente) y comprobar que los datos se conservan — [RF-009]

## Grupo 4 — Pulido
- [x] T024 Actualizar `STATE.md` y `CLAUDE.md` sección 8 con el estado real, las fuentes y la limitación de la Ligue 1 — [Art. VII]
- [x] T025 Ejecutar `npm run audit:sdd` y `cd backend && pytest -q`; ambos limpios — [Art. IX]
