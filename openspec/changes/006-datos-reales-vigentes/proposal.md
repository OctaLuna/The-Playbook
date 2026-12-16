# Change: datos-reales-vigentes

## Why
El sistema desplegado solo muestra partidos de demostración que caducan y datos hasta mayo de 2026. El tribunal pidió un sistema funcional con datos y predicciones reales. Sin resultados y calendario vigentes, la lista pública queda vacía y el track record no crece con la temporada en curso.

## What Changes
- **Resultados reales** de las cinco ligas de la temporada 2026/27, con marcador y fecha.
- **Calendario real** de partidos futuros con hora de inicio, para las ligas que tienen fuente de calendario (Premier, LaLiga, Serie A y Bundesliga).
- **Actualización periódica sin intervención**: los partidos programados pasan a jugados, sin duplicados y sin alterar lo ya jugado.
- **Tolerancia a fallos**: una fuente caída o un alias faltante no corrompen ni borran datos.
- **Predicciones a 7 días** sobre partidos reales, solo con información previa al inicio.

## Impact
- **Specs afectadas:** `datos-reales-vigentes` (capability nueva)
- **Código afectado:** `backend/ml/data/` (parser de calendario, hora, alias), servicio de ingesta en `backend/app/services/`, tarea nueva en `backend/workers/` y la ventana de predicción.
- **Dependencias:** requiere 001 y 005 en línea.
- **Restricción ética:** las cuotas quedan fuera (Art. V); la ingesta no lee columnas de cuotas. Las fuentes son públicas y gratuitas.

---
*Historias, criterios de éxito y RF en `specs/006-datos-reales-vigentes/spec.md`; decisiones en `design.md`; tareas en `specs/006-datos-reales-vigentes/tasks.md`.*
