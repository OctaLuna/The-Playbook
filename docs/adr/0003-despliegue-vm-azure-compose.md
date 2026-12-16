# ADR 0003 — Despliegue en una VM de Azure con Docker Compose

**Estado:** Aceptado
**Fecha:** 2026-12-15
**Origen:** observación del tribunal en la defensa del 14/12/2026 ("todo debe estar desplegado") · `specs/005-despliegue/` · brecha P1 #9 de `STATE.md`
**Afecta a:** `docs/project_spec.md` sección 5 (filas *Deploy frontend* y *Deploy backend*) · `infra/` · `backend/Dockerfile` · `frontend/Dockerfile`

## Contexto

`docs/project_spec.md` sección 5 preveía desplegar el frontend en Vercel y el backend en Railway o Render, con AWS (App Runner / ECS Fargate) como alternativa por Bedrock. Ningún requisito, tarea ni sprint cubría el despliegue, y el 14/12 el tribunal observó que el sistema no estaba en línea.

Condiciones reales al decidir:

- El sistema tiene **seis procesos**: API, worker Celery, beat, frontend, PostgreSQL con pgvector y Redis. La regla del Artículo VI exige que lo pesado no corra en el proceso HTTP.
- El equipo no tenía cuenta en ningún proveedor. Rodrigo creó una suscripción **Azure for Students** (crédito educativo, sin tarjeta, con límite de gasto), que además restringe regiones y tamaños de máquina.
- Los datos reales (8 908 partidos, 248 predicciones, evidencia) están en la base local; regenerarlos exige reentrenar y reingestar fuentes externas.
- El modelo de lenguaje (Bedrock) vive en AWS y se consume con claves IAM desde cualquier red.
- La carga es una revisión académica, no tráfico de producción.

## Decisión

**Una sola máquina virtual Linux (Ubuntu 24.04) en Azure, con Docker Compose y Caddy como entrada web con HTTPS automático.**

- Una imagen de backend para API, worker y beat (comando distinto) y una imagen de frontend.
- Postgres y Redis dentro de Compose, sin puertos publicados. Solo se abren 80 y 443; SSH, solo desde la IP del operador.
- Datos: volcado de PostgreSQL restaurado en la máquina nueva.
- Secretos en un `.env` de la máquina, fuera del repositorio.
- Bedrock se sigue consumiendo desde AWS con una clave IAM de producción, distinta de la de desarrollo y con política mínima.
- Tamaño inicial `Standard_B2s` (2 vCPU, 4 GB) con swap; escalable a `B2ms`.

## Justificación

1. **Simplicidad (Artículo VII).** El stack ya se ejecuta con Compose en desarrollo; producción reutiliza el mismo modelo. Es el menor número de piezas nuevas que cumple el requisito.
2. **Fidelidad con desarrollo.** La misma topología de contenedores en ambos entornos reduce los "en mi máquina funciona".
3. **Costo.** Una VM de la serie B cabe en el crédito educativo durante meses; los servicios administrados (base de datos, caché, contenedores) suman varios cobros mensuales.
4. **Cumple la regla de aislamiento (Artículo VI).** API, worker y beat son contenedores separados.
5. **Reproducible y defendible.** La guía de despliegue y el compose permiten reconstruir el sistema; no es un montaje manual.

## Consecuencias

* Se actualiza `docs/project_spec.md` sección 5 y se añade una fila en la sección 12.1 (registro de cambios).
* El operador mantiene el sistema operativo y los parches de la máquina; los respaldos son responsabilidad del equipo (RF-013).
* Una sola máquina es un único punto de falla: **no hay alta disponibilidad**. Aceptado para una revisión académica; queda fuera de alcance en la spec.
* El frontend ya no usa Vercel: `NEXT_PUBLIC_API_URL` se fija al compilar la imagen.
* Si el crédito se agota, el proveedor suspende la máquina. Se mitiga con alerta de presupuesto y un procedimiento de reactivación.
* La dirección pública es la que da el proveedor; un dominio propio es opcional.

## Alternativas descartadas

| Alternativa | Por qué no |
|---|---|
| Vercel + Railway/Render (sección 5 original) | Ninguna cuenta existente; el worker, el beat y pgvector exigen planes de pago o límites que complican la demostración; reparte el sistema en tres proveedores |
| Azure Container Apps + PostgreSQL Flexible Server + Redis administrado | Es el diseño "cloud nativo", pero suma 3-4 servicios que configurar y cobrar, y worker y beat complican el despliegue. Sobreingeniería para la carga real (Artículo VII) |
| AWS (EC2 o App Runner/ECS) | Reduciría proveedores por Bedrock, pero el equipo no tiene créditos ni cuenta de cómputo en AWS; Azure for Students sí |
| Kubernetes (AKS) | Costo operativo y de aprendizaje desproporcionado |
| Azure Key Vault para secretos | Un servicio más, con identidad administrada, para un operador y ~6 secretos. Se reevalúa si el equipo crece |
