# Insumo para el informe final: The Playbook

> Documento de entrada para que Claude Cowork redacte el informe final. Describe el sistema
> terminado y en línea, y sus puntos importantes. Todo lo que aparece aquí es público.
> No incluir en el informe la historia del desarrollo, de la defensa ni de las correcciones.

## Enlaces

| Qué | Dónde |
|---|---|
| **Sistema en línea** | https://theplaybook.northcentralus.cloudapp.azure.com |
| Repositorio | https://github.com/OctaLuna/The-Playbook |
| Estado de salud | https://theplaybook.northcentralus.cloudapp.azure.com/health |

El enlace principal es el del sistema. El repositorio es un respaldo para quien quiera auditar
el código y las especificaciones.

## Qué es

The Playbook **predice** partidos de las cinco grandes ligas europeas (Premier League, LaLiga,
Serie A, Bundesliga y Ligue 1), **explica** cada predicción en lenguaje natural con evidencia
verificable y **publica su propio historial de aciertos** para que cualquiera lo audite.

Para aficionados y analistas amateur que quieren entender, no solo adivinar, qué puede pasar
en un partido. Equipo: Octavio Luna, Rodrigo Rivera, Einar Guillen, Leandro Colque y Carol
Zevallos. Taller de Sistemas Inteligentes, UCB.

## Los tres pilares

1. **Predicción.** Probabilidades de resultado (1X2), más o menos de 2,5 goles, ambos marcan y
   goles esperados por equipo, con un nivel de confianza.
2. **Explicación honesta.** Un modelo de lenguaje explica qué señales pesan y enlaza las noticias
   que usa como evidencia. Solo usa información publicada **antes** del partido.
3. **Transparencia.** Un panel público muestra el desempeño real por liga y mercado, partido a
   partido, contra el marcador real.

## Qué ofrece el sistema hoy

- **Lista de partidos próximos** de la semana, con calendario real de la temporada 2026/27 y
  predicción en cada uno. Se actualiza sola cada 6 horas.
- **Ficha de partido** con probabilidades, señales que pesan, explicación con noticias citadas y
  una pregunta de seguimiento que el sistema responde.
- **Panel de track record** por liga, con acierto, log-loss y detalle de cada predicción.
- **Datos reales:** más de 10 000 partidos de las cinco ligas, de 2021/22 a la temporada en curso.
- **En línea y seguro:** conexión cifrada, solo los puertos 80 y 443 abiertos, base de datos y
  caché internas, secretos fuera del repositorio.
- **Estable:** recupera sola tras un reinicio en menos de 100 segundos y hace respaldo diario,
  con restauración probada.
- **Comprobación de salud real** de la base de datos y la caché en `/health`.
- **Verificado de punta a punta** con un navegador automatizado sobre la dirección pública
  (10 de 10 pasos, sin errores de consola) y con más de 300 pruebas automáticas.

## Garantías de diseño (lo que lo distingue)

| Garantía | Qué significa |
|---|---|
| Integridad temporal | Ninguna predicción ni explicación usa información posterior al inicio del partido. El sistema descarta toda predicción generada después de que el resultado ya se conocía |
| Independencia del mercado | Las cuotas nunca son variable de entrada ni se muestran como producto |
| El modelo de lenguaje solo explica | La probabilidad la calcula un ensamble de Dixon-Coles y XGBoost; una noticia manipulada no puede cambiarla |
| Procesos aislados | Lo pesado (predicciones, ingesta, reindexado) corre en procesos separados del que atiende la web |

## Arquitectura

Una máquina virtual en Azure con Docker Compose: Caddy como entrada web con certificado
automático, Next.js 15 (interfaz), FastAPI (API), PostgreSQL 16 con pgvector, Redis y Celery
(worker y planificador). Decisión registrada en el ADR 0003: mismo modelo que en desarrollo,
cabe en el crédito educativo y tiene menos piezas que los servicios administrados.

## Cómo auditarlo

No hace falta cuenta ni instalación.

1. Abrir la lista de partidos y filtrar por liga.
2. Entrar a un partido, revisar las señales, abrir las noticias citadas y hacer una pregunta.
3. Abrir el panel de track record, elegir una liga y contrastar cada predicción con el marcador.
4. Consultar `/health` para confirmar que la base y la caché responden.
5. Opcional: leer las especificaciones y los ADR del repositorio.

## Alcance y límites (declararlos con honestidad, en tono de producto)

- Las muestras de evaluación por liga son pequeñas y las cifras cambian con cada jornada; el
  panel es la fuente de verdad. No afirmar una precisión distinta de la que muestra.
- En la temporada en curso, muchas predicciones del historial son **reconstrucciones**: el modelo
  se entrenó solo con partidos anteriores y el panel las identifica como `backtest`.
- **Ligue 1** muestra resultados pero no partidos próximos: no hay un calendario libre.
- Cuando el calendario no informa la hora, se asume las 15:00 locales del país.
- El nivel de confianza aún no está calibrado de forma persistente.
- Las cuotas reales como referencia de mercado son una mejora prevista.

## Próximos pasos

Calibración persistente del nivel de confianza, cuotas reales como referencia interna, calendario
de la Ligue 1, y rotación de credenciales tras la revisión.

## Estructura sugerida del informe

1. Resumen ejecutivo con el enlace del sistema.
2. Problema y pilares.
3. Qué ofrece el sistema.
4. Garantías de diseño y arquitectura.
5. Cómo auditarlo.
6. Alcance, límites y próximos pasos.

Tono: seguro y verificable, centrado en el sistema terminado y en uso.
