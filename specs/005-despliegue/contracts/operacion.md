# Contrato operativo: Despliegue en línea del sistema

**Basado en:** `specs/005-despliegue/spec.md` y `plan.md`.

Este contrato fija lo que el operador y los verificadores pueden esperar del sistema en línea. No cambia ningún endpoint de producto.

## 1. `GET /health`

Sin autenticación. Verifica que la base de datos y la caché responden.

**200 OK** — ambas responden:

```json
{ "status": "ok", "database": "ok", "cache": "ok" }
```

**503 Service Unavailable** — alguna falla (el cuerpo indica cuál; no incluye cadenas de conexión ni mensajes internos):

```json
{ "status": "degraded", "database": "error", "cache": "ok" }
```

Regla: la comprobación tiene un tiempo máximo de 2 s por dependencia; no debe colgar la respuesta. *(RF-012)*

## 2. Variables de entorno

Todas se proveen en `.env` de la máquina. El archivo versionado `.env.production.example` lista **solo los nombres** (RF-006).

| Variable | Obligatoria | Quién la lee | Notas |
|---|---|---|---|
| `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB` | Sí | Postgres, y se componen en `DATABASE_URL` | La contraseña es generada, no la de desarrollo |
| `DATABASE_URL` | Sí | backend | Apunta al servicio interno de Postgres |
| `REDIS_URL` | Sí | backend | Apunta al servicio interno de Redis |
| `BEDROCK_MODEL_ID` | Sí | backend | |
| `AWS_REGION` | No (por defecto `us-east-1`) | backend | |
| `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY` | Sí en producción | backend | Clave IAM **de producción**, con política mínima |
| `CORS_ORIGINS` | Sí en producción | backend | Exactamente el origen público HTTPS; nunca `*` (ya lo valida `Settings`) |
| `NEWS_RSS_FEEDS`, `NEWS_API_KEY` | No | worker | Fuentes de evidencia |
| `NEXT_PUBLIC_API_URL` | Sí, **en tiempo de compilación** | frontend | Se hornea en la imagen; cambiarlo exige reconstruirla |
| `NEXT_PUBLIC_DEMO_MODE` | Fijada a `false` en la imagen | frontend | No es configurable en producción (RF-002) |
| `PUBLIC_HOSTNAME` | Sí | Caddy | Nombre público para el certificado |

Si falta una variable obligatoria, el backend no arranca y el error nombra la variable (RF-005).

## 3. Puertos

| Puerto | Servicio | Desde Internet |
|---|---|---|
| 80 | Caddy (redirige a 443) | Abierto |
| 443 | Caddy (frontend y `/api`) | Abierto |
| 22 | SSH | Solo desde la IP del operador |
| 5432 | PostgreSQL | **Cerrado**, sin `ports:` en Compose |
| 6379 | Redis | **Cerrado**, sin `ports:` en Compose |
| 8000 | API | **Cerrado**, solo la alcanza Caddy por la red interna |
| 3000 | Frontend | **Cerrado**, solo lo alcanza Caddy por la red interna |

## 4. Procesos (RF-010)

| Servicio | Comando | Pesado |
|---|---|---|
| `api` | `uvicorn app.main:app` | No |
| `worker` | `celery -A workers.celery_app worker` | Sí |
| `beat` | `celery -A workers.celery_app beat` | No (solo planifica) |
| `migrate` | `alembic upgrade head` (efímero, termina) | — |

## 5. Comandos del operador

Todos documentados en `docs/operaciones/despliegue.md`.

| Acción | Comando |
|---|---|
| Desplegar versión nueva (RF-008) | `infra/scripts/deploy.sh` |
| Respaldar (RF-013) | `infra/scripts/respaldo.sh` |
| Restaurar (RF-009, RF-013) | `infra/scripts/restaurar.sh <archivo>` |
| Renovar partidos de demostración (RF-011) | `docker compose -f infra/docker-compose.prod.yml exec worker python -m ml.data.demo_fixture --apply --partido LOCAL:VISITANTE[:HORAS]` |
