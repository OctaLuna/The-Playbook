# Plan de implementación: Despliegue en línea del sistema

**Basado en:** `specs/005-despliegue/spec.md`
**Stack propuesto:** una máquina virtual Linux (Ubuntu 24.04 LTS) en Azure, con Docker Compose y Caddy como entrada web con HTTPS automático. Reutiliza los servicios ya definidos en `docs/project_spec.md` (secciones 4 y 5): FastAPI, Celery + Redis, PostgreSQL 16 con pgvector, Next.js 15. La decisión se aparta de la sección 5 de `docs/project_spec.md` (Vercel + Railway/Render) y se registra en el [ADR 0003](../../docs/adr/0003-despliegue-vm-azure-compose.md).

## Resumen técnico

Hoy el sistema corre suelto en la máquina del equipo: `infra/docker-compose.yml` solo define Postgres y Redis, y la API, el worker, el beat y Next.js se lanzan a mano. Esta feature **no agrega funcionalidad de producto**: empaqueta lo que ya existe para que corra en una máquina remota, accesible por HTTPS.

Se construye una imagen del backend (la misma para API, worker y beat; cambia solo el comando) y una del frontend, y un `infra/docker-compose.prod.yml` que las orquesta junto con Postgres, Redis y Caddy. Solo Caddy publica puertos (80 y 443). Los datos reales (8 908 partidos, 248 predicciones de backfill, evidencia ingestada) viajan como un volcado de PostgreSQL restaurado en la máquina nueva: reentrenar y reingestar tomaría mucho más y dependería de fuentes externas.

## Fase -1: Gates previos a la implementación

### Gate de simplicidad (Artículo VII)
- [x] ¿Se usan ≤3 proyectos/módulos? Sí — no se crea código de aplicación nuevo; se agregan archivos de empaquetado en `backend/`, `frontend/` e `infra/`, más un cambio acotado en `backend/app/main.py` (RF-012).
- [x] ¿No hay "future-proofing"? Sí — una sola máquina, sin orquestador, sin autoescalado, sin CI/CD automático (ver *Fuera de alcance*). Se descartó explícitamente Kubernetes y los servicios administrados (ADR 0003).

### Gate anti-abstracción (Artículo VIII)
- [x] ¿Se usa el framework directo? Sí — Docker Compose y Caddy tal cual, sin capa de plantillas ni herramienta de infraestructura como código (Terraform, Bicep). La máquina se crea una vez a mano; la reproducibilidad vive en la guía y en el compose.
- [x] ¿Una sola representación de los datos? Sí — no se crean entidades nuevas; la restauración usa el esquema vigente de Alembic.

### Gate integration-first (Artículo IX)
- [x] Contratos definidos — ver `contracts/operacion.md` (comprobación de salud, variables de entorno, puertos y comandos operativos).
- [x] Las pruebas de este feature son estáticas sobre los archivos de infraestructura (puertos, procesos, secretos) y de contrato sobre `/health` contra Postgres y Redis reales. La verificación de punta a punta se hace sobre la máquina real y queda registrada en `quickstart.md`.

### Cumplimiento constitucional (Artículos IV-VI del proyecto)
- [x] **Artículo IV:** el despliegue no cambia ningún pipeline; restaura datos ya generados respetando el filtro temporal. Ninguna query de recuperación se modifica.
- [x] **Artículo V:** no se toca el feature set ni se expone ningún comparador de cuotas.
- [x] **Artículo VI:** API, worker y beat corren en contenedores distintos (RF-010) — ni siquiera en producción hay trabajo pesado en el proceso HTTP. El contenido scrapeado sigue delimitado en los prompts (sin cambios).

## Decisiones técnicas y su porqué

| Decisión | Alternativas consideradas | Por qué esta opción | Requisito que satisface |
|---|---|---|---|
| Una VM Linux con Docker Compose | Azure Container Apps + PostgreSQL Flexible + Redis administrado; Vercel + Railway/Render (sección 5 original); Kubernetes | El stack ya se ejecuta con Compose; producción y desarrollo quedan idénticos. Una VM cabe en el crédito educativo y evita 3-4 servicios administrados que configurar (Art. VII). Detalle en ADR 0003 | RF-001, RF-007, RF-010, RNF-003 |
| Caddy como proxy inverso | Nginx + certbot; Traefik; el balanceador del proveedor | Emite y renueva el certificado solo, con un archivo de 10 líneas. Nginx + certbot exige dos procesos y renovación por cron | RF-001, RF-003 |
| Dirección del proveedor (`<nombre>.<región>.cloudapp.azure.com`) con IP pública estática | Dominio propio de pago | Gratis, estable y suficiente para HTTPS. El dominio propio queda como opcional | RF-001 |
| Una sola imagen de backend para API, worker y beat, con comando distinto | Tres imágenes | Una sola base de dependencias que mantener; separación real por proceso, no por imagen | RF-010 |
| Frontend en contenedor con salida `standalone` de Next.js | Frontend en Vercel; `next start` con todo el `node_modules` | Mantiene un solo origen y un solo lugar donde operar; `standalone` reduce la imagen. `NEXT_PUBLIC_API_URL` se fija al compilar (la lee el navegador), así que es un argumento de build | RF-001, RF-002 |
| `NEXT_PUBLIC_DEMO_MODE=false` forzado en la imagen de producción | Dejar la variable libre | Evita que la instalación en línea muestre datos de ejemplo en vez de los reales | RF-002 |
| Postgres y Redis sin `ports:` y en la red interna de Compose; firewall de la VM solo abre 22, 80 y 443 | Publicar los puertos y confiar en el firewall | Doble barrera: aunque se abra un puerto por error en el firewall, el servicio no está enlazado al exterior | RF-004 |
| El acceso SSH se restringe a la IP de quien opera | SSH abierto a todo Internet | Reduce la superficie sin costo | RF-004 |
| Secretos en `.env` de la VM (permisos 600), fuera del repo; el repo solo trae `.env.production.example` con nombres | Azure Key Vault | Key Vault agrega un servicio y una identidad por un solo operador y ~6 secretos (Art. VII). Se revisa si el equipo crece | RF-006 |
| Credenciales de Bedrock: una clave IAM con política mínima (solo invocar los modelos usados) y límite de gasto | Reutilizar la clave de desarrollo; roles federados entre nubes | La clave de producción es distinta de la de desarrollo, revocable por separado. La federación es desproporcionada para este alcance | RF-006 |
| `restart: unless-stopped` en todos los servicios y Docker habilitado en el arranque | Unidad systemd por servicio | Es lo mínimo que cumple "se recupera solo tras reiniciar" | RF-007 |
| Un script de despliegue (`infra/scripts/deploy.sh`): `git pull` → build → migraciones → `up -d` | Ejecutar los pasos a mano | Un único procedimiento; las migraciones corren antes de atender tráfico | RF-008 |
| Migraciones como un servicio efímero de Compose (`alembic upgrade head`) del que depende la API | Migrar al arrancar la API | La API no debe decidir migrar (varias réplicas, reinicios). Un paso explícito es auditable | RF-008 |
| Datos viajan como `pg_dump` en formato custom; restauración con `pg_restore` | Reconstruir con los workers (reentrenar + reingestar) | El backfill tardó horas y depende de fuentes externas; el volcado es determinista y rápido | RF-009, RF-013 |
| Respaldo diario con `pg_dump` a un directorio de la VM, retención de 7 días, más copia fuera de la VM al final de cada sesión de trabajo | Copias de seguridad administradas del proveedor | Basta para una demo; la copia fuera de la VM cubre la pérdida del disco | RF-013 |
| `/health` consulta la base y la caché (`SELECT 1`, `PING`) y devuelve 503 si alguna falla | Dejar `/health` estático | Hoy devuelve siempre `ok`: un despliegue roto parecería sano | RF-012 |
| Comando de renovación de demo reutiliza `python -m ml.data.demo_fixture --apply --partido ...` ya existente | Un endpoint administrativo | Sin nuevo código ni nueva superficie de ataque pública | RF-011 |
| Tamaño de VM `Standard_B2s` (2 vCPU, 4 GB) con 4 GB de swap; escalable a `B2ms` | `D2s_v5` (8 GB) | No está habilitada en la suscripción educativa y cuesta ~70 USD/mes; la serie B cabe en el crédito | RNF-003 |
| Alerta de presupuesto en el portal del proveedor | Revisión manual | Evita que el recurso se suspenda sin aviso | RNF-003 |

## Modelo de datos (resumen — detalle en data-model.md)
Sin entidades de base de datos nuevas. Las entidades de esta feature (instalación, configuración de entorno, respaldo, partidos de demostración) son operativas y viven en archivos, no en tablas.

## Contratos (resumen — detalle en contracts/)
Un solo contrato operativo: `GET /health` ampliado, el catálogo de variables de entorno, los puertos expuestos y los comandos del operador. Ningún endpoint de producto cambia.

## Orden de creación de archivos (test-first, obligatorio)
1. `contracts/operacion.md` — ya definido en este plan.
2. Tests, en este orden:
   - Prueba de contrato de `/health` con base y caché (`backend/tests/contract/test_health.py`)
   - Prueba estática: Postgres y Redis sin puertos publicados (`backend/tests/unit/test_infra_produccion.py`)
   - Prueba estática: API, worker y beat son servicios distintos
   - Prueba estática: ningún archivo versionado contiene credenciales; `.env.production.example` sin valores
   - Prueba de regresión: arrancar sin una variable obligatoria falla nombrándola
3. **Confirmar la fase Red** de las pruebas nuevas (la de variable faltante ya pasa: caracteriza un comportamiento existente).
4. Código y archivos de infraestructura, en este orden: `/health` → `backend/Dockerfile` → `frontend/Dockerfile` y `next.config.ts` → `infra/docker-compose.prod.yml` → `infra/Caddyfile` → `.env.production.example` → scripts de `infra/scripts/` → guía `docs/operaciones/despliegue.md`.
5. Provisionar la máquina, desplegar y verificar sobre la máquina real (`quickstart.md`).

## Registro de complejidad
Ningún gate de la Fase -1 falló — no aplica registro de complejidad.

## Validación / Quickstart (resumen — detalle en quickstart.md)
Los escenarios clave: (1) recorrido de las tres vistas desde una red ajena, (2) escaneo de puertos desde fuera, (3) redirección HTTP→HTTPS, (4) reinicio de la máquina, (5) restauración de un respaldo en una instalación limpia, (6) renovación de los partidos de demostración.
