# Modelo de datos: Despliegue en línea del sistema

**Basado en:** `specs/005-despliegue/spec.md` y `plan.md`.

Esta feature **no crea tablas, columnas ni migraciones**. Reutiliza el esquema vigente de Alembic (features 001-003) y lo restaura tal cual en la instalación nueva. Las entidades clave de la spec son operativas y viven en archivos del sistema, no en la base de datos.

## Entidades operativas

| Entidad | Dónde vive | Contenido | Versionada |
|---|---|---|---|
| Configuración de entorno | `.env` en la máquina (permisos 600) | Variables y secretos listados en `contracts/operacion.md` | **No**, nunca. Solo `.env.production.example` (nombres sin valores) |
| Respaldo | `/var/backups/playbook/` en la máquina, más una copia fuera de ella | Volcado de PostgreSQL en formato custom (`pg_dump -Fc`), con marca de tiempo en el nombre | No |
| Partidos de demostración | Tablas existentes (`partidos`, `predicciones`) | Partidos con `fecha_kickoff` futura creados por `ml.data.demo_fixture` | No (son datos) |
| Instalación | Volúmenes de Compose (`postgres_data`, `caddy_data`) | Datos de la base y certificados | No |

## Reglas de integridad

- **Un respaldo es válido solo si se restauró alguna vez.** El procedimiento de restauración se prueba en una instalación limpia antes de cerrar la feature (RF-013).
- **La restauración respeta el esquema.** Se aplica sobre una base creada por `alembic upgrade head`, o el volcado incluye el esquema completo y la tabla `alembic_version` queda consistente con las migraciones del código desplegado.
- **Los certificados persisten en un volumen.** Reiniciar Caddy no debe volver a pedir certificados (el emisor limita las emisiones por dominio).
- **Los secretos nunca viajan en un respaldo de la base.** Ninguna tabla guarda credenciales.
