# Insumo para el informe: estado de The Playbook (15/12/2026)

> Documento de entrada para que Claude Cowork redacte el informe final del proyecto. Todo lo que
> aparece aquí es público. Las cifras son las verificadas el 15/12/2026; lo que falta se dice
> como falta.

## Enlaces que el informe debe incluir

| Qué | Dónde |
|---|---|
| Sistema en línea | https://theplaybook.northcentralus.cloudapp.azure.com |
| Repositorio | https://github.com/OctaLuna/The-Playbook |
| Rama de trabajo | `data/5-ligas-reales` (PR #43 hacia `develop`) |
| Estado de salud | https://theplaybook.northcentralus.cloudapp.azure.com/health |

## Qué es

Sistema que **predice** partidos de fútbol (1X2, más/menos de 2,5 goles, ambos marcan, goles
esperados), **explica** cada predicción en lenguaje natural con evidencia verificable, y
**publica su propio track record** para que cualquiera audite el desempeño real. Proyecto del
equipo The-Playbook, Taller de Sistemas Inteligentes (UCB, Bolivia).

Tres pilares de valor: (1) predicción de resultados y mercados, (2) explicación con evidencia
temporalmente honesta, (3) medición y transparencia del desempeño.

## Contexto de este cierre

En la defensa del 14/12/2026 el tribunal observó que **todo debe estar desplegado** y que puede
revisarlo en cualquier momento. Desde entonces se desplegó el sistema y se está cerrando la
brecha de datos vigentes.

## Qué está hecho y verificado

- **Sistema en línea con conexión cifrada** en una máquina virtual de Azure (Ubuntu 24.04,
  North Central US), con certificado automático. HTTP redirige a HTTPS.
- **Exposición mínima:** solo los puertos 80 y 443 son públicos. Base de datos y caché son
  internas; el acceso administrativo está limitado a una sola dirección.
- **Tres vistas funcionando con datos reales:** lista de partidos, ficha con señales y
  explicación, y panel público de track record.
- **Datos reales cargados:** 8 919 partidos de las cinco grandes ligas (Premier League, LaLiga,
  Serie A, Bundesliga, Ligue 1), temporadas 2021/22 a 2025/26; 130 equipos; 259 predicciones.
- **Explicación con modelo de lenguaje** (AWS Bedrock) y preguntas de seguimiento que responden.
- **Prueba de extremo a extremo con navegador automatizado sobre la URL pública: 10/10**
  (portada, lista, ficha, explicación, pregunta de seguimiento, historial de la Premier,
  sin errores de consola ni llamadas a servidores locales).
- **Recuperación probada:** la máquina reiniciada vuelve sola en menos de 100 segundos con la
  salud en verde. Respaldo diario programado; restauración verificada en una base temporal.
- **Seguridad:** ningún secreto en el repositorio (hay pruebas automáticas que lo vigilan); las
  claves viven solo en el entorno de la máquina.
- **Documentación SDD consistente:** 64 requisitos, 186 tareas, 100 % trazadas, 0 errores.

## Decisiones técnicas que el informe puede defender

| Decisión | Por qué |
|---|---|
| Una máquina virtual con Docker Compose (ADR 0003) | Mismo modelo que desarrollo, cabe en el crédito educativo, menos piezas que servicios administrados |
| Entrada web con certificado automático | Un archivo corto, renovación sin intervención |
| Base y caché sin puertos publicados | Doble barrera además del firewall |
| Secretos fuera del repositorio | El repositorio es público |
| Datos por volcado y restauración | El backfill es lento y depende de fuentes externas |
| `/health` consulta base y caché | Antes devolvía siempre "ok"; un despliegue roto parecería sano |
| Predicción solo con información previa al partido | Integridad temporal: ninguna parte usa datos no disponibles al momento real |
| Cuotas solo como baseline interno | Independencia del mercado: nunca son variable de entrada ni producto |

Stack: Next.js 15, FastAPI, PostgreSQL 16 con pgvector, Redis, Celery, Alembic, Docker Compose, Caddy.

## Lo que falta (decirlo con honestidad)

1. **Partidos reales próximos en la lista pública.** Hoy la lista muestra solo partidos de
   demostración que caducan; los datos llegan a mayo de 2026. La spec `006-datos-reales-vigentes`
   resuelve esto: resultados reales de 2026/27 (Football-Data) y calendario real (openfootball)
   para Premier, LaLiga, Serie A y Bundesliga, actualizados cada 6 horas, con predicciones a
   7 días. **Estado: spec y tareas escritas y en el repositorio; pruebas en fase Roja;
   implementación pendiente.**
2. **Ligue 1 sin calendario futuro:** no hay fuente libre identificada; solo se cargan sus
   resultados.
3. **Cuotas reales para el baseline** de log-loss (spec 007, fuera de alcance de esta entrega).
4. **Calibración persistida del modelo** (requiere un ADR).
5. **Despliegue, tareas abiertas (26 de 33 cerradas):** guía operativa, alertas de presupuesto,
   prueba desde celular con datos móviles, medición del p95, y actualización de README.
6. **Seguridad operativa:** se reutilizó la clave de desarrollo en producción; se recomienda
   rotarla tras la revisión del tribunal y fijar una alerta de presupuesto.

## Sugerencia de estructura para el informe

1. Resumen ejecutivo (qué es, dónde verlo, enlaces).
2. Problema y pilares.
3. Arquitectura y decisiones (usar la tabla de arriba).
4. Resultados verificados (lista de "hecho y verificado").
5. Transparencia: limitaciones y pendientes (lista de "lo que falta").
6. Cómo auditar: abrir la URL, ver el panel de track record, leer el repositorio.
7. Próximos pasos.

Tono: honesto y verificable; no afirmar precisión del modelo más allá de lo que muestra el panel
(en la Premier, el acierto 1X2 mostrado fue de 46 % sobre 50 partidos en la prueba del 14/12).
