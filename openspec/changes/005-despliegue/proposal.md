# Change: despliegue

## Why
El sistema solo corre en la máquina del equipo. En la defensa del 14/12/2026 el tribunal observó que "todo debe estar desplegado" y que puede revisarlo en cualquier momento. Sin una instalación en línea, el pilar 3 (que cualquiera pueda auditar el desempeño) no se cumple en la práctica: auditar exige poder entrar.

## What Changes
- **Instalación pública en línea** con las tres vistas (lista, ficha con explicación, panel de track record) sobre datos reales, con conexión cifrada.
- **Exposición mínima**: solo la entrada web es accesible desde Internet; base de datos y caché quedan internas.
- **Secretos fuera del repositorio**: solo el entorno de ejecución los provee.
- **Procedimientos operativos documentados y probados**: despliegue de versiones, migraciones, respaldo/restauración, renovación de los partidos de demostración y reconstrucción desde cero.
- **Comprobación de salud real**: informa si la base de datos y la caché responden.

## Impact
- **Specs afectadas:** `despliegue-en-linea` (capability nueva)
- **Código afectado:** `backend/app/main.py` (solo `/health`), archivos nuevos de empaquetado en `backend/`, `frontend/` e `infra/`, y la guía `docs/operaciones/despliegue.md`
- **Dependencias:** requiere 001-004 implementadas; no agrega funcionalidad de producto.
- **Decisión arquitectónica:** se aparta de `docs/project_spec.md` sección 5 (Vercel + Railway/Render). Registrada en el ADR 0003.
- **Restricción legal/ética:** el repositorio es público; ninguna credencial puede versionarse. El sistema consume un servicio facturable (modelo de lenguaje), por lo que la clave de producción se limita en permisos y gasto.

---
*Detalle completo de historias de usuario y criterios de éxito en `specs/005-despliegue/spec.md`; decisiones técnicas en `design.md`; tareas ejecutables en `specs/005-despliegue/tasks.md`.*
