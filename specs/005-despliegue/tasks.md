# Tareas: Despliegue en línea del sistema

**Fuente:** `plan.md` (+ `data-model.md`, `contracts/operacion.md`, `quickstart.md`)
**Convención:** `[P]` = se puede ejecutar en paralelo con otras tareas `[P]`
del mismo grupo (no comparten archivos ni dependen entre sí). Las tareas marcadas **(manual)**
las ejecuta una persona en el portal del proveedor o en la máquina; dejan evidencia en `quickstart.md`.

## Grupo 1 — Pruebas (test-first)
- [x] T001 [P] Ampliar la prueba de contrato de `/health` en `backend/tests/contract/test_health.py`: 200 con `database` y `cache` en `ok`; 503 con la dependencia en `error` cuando falla, sin filtrar la cadena de conexión — [RF-012]
- [x] T002 [P] Prueba estática en `backend/tests/unit/test_infra_produccion.py`: en `infra/docker-compose.prod.yml`, `postgres` y `redis` no declaran `ports`, y solo el proxy publica 80 y 443 — [RF-004]
- [x] T003 [P] Prueba estática en `backend/tests/unit/test_infra_produccion.py`: `api`, `worker` y `beat` son servicios distintos con comandos distintos, y ninguno ejecuta entrenamiento ni reindexado dentro de `api` — [RF-010]
- [x] T004 [P] Prueba estática en `backend/tests/unit/test_infra_produccion.py`: todos los servicios con estado declaran `restart: unless-stopped` y la API depende de que `migrate` termine bien — [RF-007, RF-008]
- [x] T005 [P] Prueba en `backend/tests/unit/test_secretos_versionados.py`: ningún archivo versionado contiene claves de acceso o llaves privadas, y `.env.production.example` no trae valores para los secretos — [RF-006]
- [x] T006 [P] Prueba de regresión en `backend/tests/unit/test_config_obligatoria.py`: arrancar `Settings` sin `DATABASE_URL`, `REDIS_URL` o `BEDROCK_MODEL_ID` falla y el mensaje nombra la variable (caracteriza un comportamiento existente: nace en verde) — [RF-005]
- [x] T007 [P] Prueba estática en `backend/tests/unit/test_infra_produccion.py`: la imagen del frontend fija `NEXT_PUBLIC_DEMO_MODE=false` y recibe `NEXT_PUBLIC_API_URL` como argumento de build — [RF-002]
- [x] T008 Confirmar que T001-T005 y T007 fallan (fase Red) y que T006 pasa por la razón correcta antes de continuar — [Art. III]

## Grupo 2 — Imágenes y composición (hace pasar el Grupo 1)
- [x] T009 Ampliar `/health` en `backend/app/main.py` para consultar base de datos y caché con tiempo máximo de 2 s y devolver 503 si alguna falla; debe hacer pasar T001 — [RF-012]
- [x] T010 [P] Crear `backend/Dockerfile` y `backend/.dockerignore`: una imagen con dependencias fijadas, sin `.env` ni datos crudos dentro, usuario sin privilegios — [RF-010, RF-006]
- [x] T011 [P] Crear `frontend/Dockerfile` y `frontend/.dockerignore`, y activar `output: "standalone"` en `frontend/next.config.ts`; `NEXT_PUBLIC_API_URL` como `ARG` de build y `NEXT_PUBLIC_DEMO_MODE=false` — [RF-002]
- [x] T012 Crear `infra/docker-compose.prod.yml`: `postgres` (pgvector), `redis`, `migrate`, `api`, `worker`, `beat`, `frontend` y `caddy`; red interna, volúmenes persistentes, `restart: unless-stopped`, sin `ports` salvo el proxy — [RF-004, RF-007, RF-008, RF-010]
- [x] T013 [P] Crear `infra/Caddyfile`: certificado automático para `PUBLIC_HOSTNAME`, redirección de 80 a 443, `/api/*` hacia la API y el resto hacia el frontend — [RF-001, RF-003]
- [x] T014 [P] Crear `.env.production.example` en la raíz con los nombres del contrato y ningún valor secreto; confirmar que `.env` sigue ignorado por git — [RF-006]

## Grupo 3 — Operación
- [x] T015 Crear `infra/scripts/deploy.sh`: actualizar el código, reconstruir, ejecutar `migrate` y levantar los servicios; falla si las migraciones fallan antes de atender tráfico — [RF-008]
- [x] T016 [P] Crear `infra/scripts/respaldo.sh`: `pg_dump -Fc` con marca de tiempo en `/var/backups/playbook/`, con retención de 7 días — [RF-013]
- [x] T017 [P] Crear `infra/scripts/restaurar.sh`: restaura un volcado en una base limpia y verifica que `alembic_version` coincide con las migraciones del código — [RF-009, RF-013]
- [x] T018 [P] Crear `infra/scripts/exportar_datos.ps1`: genera el volcado desde la base local (Docker) para subirlo a la máquina; no incluye secretos — [RF-009]
- [ ] T019 Escribir la guía `docs/operaciones/despliegue.md`: crear la máquina, firewall, swap, Docker, `.env`, primer despliegue, restauración de datos, actualización, respaldo, renovación de los partidos de demostración y reactivación si se agota el crédito — [RF-008, RF-011, RNF-001]

## Grupo 4 — Integración y verificación sobre la máquina real
- [x] T020 **(manual)** Crear la suscripción de estudiante y la máquina virtual: grupo de recursos `playbook-rg`, Ubuntu 24.04, tamaño de la serie B, IP pública estática con nombre DNS, firewall con 22 (solo IP del operador), 80 y 443 — [RF-001, RF-004]
- [x] T021 **(manual)** Crear la clave IAM de producción para Bedrock con política mínima y límite de gasto; cargarla solo en el `.env` de la máquina — [RF-006]
- [ ] T022 **(manual)** Configurar una alerta de presupuesto en el portal del proveedor — [RF-001, RNF-003]
- [x] T023 **(manual)** Primer despliegue siguiendo solo la guía de T019, y carga de los datos reales con T017 — [RF-001, RF-009]
- [ ] T024 **(manual)** Recorrido de punta a punta desde una red ajena al equipo (lista → ficha con explicación → pregunta de seguimiento → panel de track record) con `NEXT_PUBLIC_DEMO_MODE=false`; registrar el resultado en `quickstart.md` — [RF-001, RF-002]
- [x] T025 **(manual)** Escaneo de puertos desde fuera: solo 80 y 443 abiertos; 5432, 6379, 8000 y 3000 cerrados — [RF-004]
- [x] T026 **(manual)** Comprobar que una petición por HTTP se redirige a HTTPS y que el certificado es válido — [RF-003]
- [x] T027 **(manual)** Reiniciar la máquina y comprobar que las tres vistas vuelven solas y los datos siguen — [RF-007]
- [ ] T028 **(manual)** Dejar caducar un partido de demostración, ejecutar el procedimiento de renovación de la guía y ver la lista de nuevo — [RF-011]
- [x] T029 **(manual)** Probar el ciclo de respaldo: respaldar, restaurar en una instalación limpia y comparar conteos de partidos y predicciones — [RF-013]
- [ ] T030 Confirmar con una medición que lista, ficha y panel responden en menos de 1 s en el p95 con carga ligera — [RF-002, RNF-002]

## Grupo 5 — Pulido
- [x] T031 Actualizar `docs/project_spec.md` sección 5 y la tabla de la sección 12.1, y el índice de `docs/adr/README.md` con el ADR 0003 — [Art. VII]
- [ ] T032 Añadir la dirección pública al README, y actualizar `CLAUDE.md` sección 8 y `STATE.md` (estado, decisiones, cómo operar) — [Art. VII]
- [ ] T033 Ejecutar `npm run audit:sdd` y `cd backend && pytest -q`; ambos deben salir limpios — [Art. IX]
