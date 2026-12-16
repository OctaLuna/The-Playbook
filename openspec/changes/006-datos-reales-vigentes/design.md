# Design: datos-reales-vigentes

**Referencia completa:** `specs/006-datos-reales-vigentes/plan.md`, `data-model.md` y `contracts/ingesta.md` (spec-kit); aquí solo el resumen.

## Resumen técnico
Se reutiliza el cargador y los alias existentes. Se añade un lector de calendario para la fuente de calendario, la lectura de la hora de los resultados, un servicio de ingesta con unión por `(liga, local, visitante)` dentro de la temporada, una tarea periódica de Celery cada 6 horas y un comando manual. No hay tablas nuevas.

## Gates de simplicidad y arquitectura
- ≤3 módulos: parser, servicio de ingesta y tarea.
- Sin future-proofing: dos fuentes fijas, sin plugins de proveedores.
- Framework directo: `httpx`/`urllib`, SQLAlchemy y Celery tal cual.
- Integration-first: pruebas de integración con Postgres real; muestras de fuentes guardadas en el repositorio.

## Cumplimiento de convenciones no negociables
- **Integridad temporal:** la predicción de un partido solo usa partidos jugados antes de su inicio.
- **Independencia del mercado:** la ingesta no lee cuotas.
- **Aislamiento de procesos:** la descarga y la escritura corren en el worker, no en la API.

## Decisiones técnicas clave
| Decisión | Por qué |
|---|---|
| Clave `(liga, local, visitante)` en la temporada | Las fuentes no comparten identificador; una pareja se juega una vez por temporada en cada sede |
| Partido jugado inmutable | Evita que una corrección posterior altere el track record ya medido |
| Una transacción por liga | Una fuente caída o un alias faltante no afectan a las demás |
| Hora convencional 15:00 local si falta | Más honesta que inventar una hora; se marca el origen |
| Ligue 1 sin calendario | No hay fuente libre identificada; se cargan solo sus resultados |
