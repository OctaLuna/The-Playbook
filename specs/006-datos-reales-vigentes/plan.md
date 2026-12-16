# Plan de implementación: Datos reales vigentes

**Basado en:** `specs/006-datos-reales-vigentes/spec.md`
**Stack propuesto:** el de `docs/project_spec.md` (secciones 4 y 5) sin piezas nuevas: Python con `httpx` o `urllib` del estándar para descargar, el loader y el alias de `backend/ml/data/`, un servicio en `backend/app/services/`, y una tarea de Celery con su entrada en el planificador existente (`backend/workers/celery_app.py`).

## Resumen técnico

El sistema ya carga CSV de Football-Data con alias, es idempotente y nunca duplica (`backend/ml/data/cargar.py`). Esta feature le agrega tres cosas: leer la **hora real** de los partidos, leer el **calendario futuro** desde una segunda fuente pública, y **repetirlo solo** cada pocas horas.

- **Resultados:** `football-data.co.uk/mmz4281/2627/{E0,SP1,I1,D1,F1}.csv`, con marcador y hora (hora del Reino Unido). Verificado: ~705 partidos jugados de la temporada 2026/27 hasta el 14/12/2026.
- **Calendario:** `openfootball` (`raw.githubusercontent.com/openfootball/...`), un archivo de texto por liga con toda la temporada, hora local de la liga y marcador cuando ya se jugó. Disponible para Premier, LaLiga, Serie A y Bundesliga; **no** para Ligue 1 (RF-010).
- **Por qué dos fuentes:** el `fixtures.csv` de Football-Data solo cubre los próximos 2-3 días y hoy no trae ningún partido de las cinco grandes ligas (verificado el 16/12/2026); no alcanza para una lista de próximos partidos.
- **Clave de unión:** `(liga, equipo_local, equipo_visitante)` dentro de la temporada. Cada pareja se juega una sola vez por liga y temporada, así que sirve para convertir un partido programado en jugado aunque las horas de las dos fuentes difieran (RF-003, RF-004).
- **Zonas horarias:** Football-Data usa hora del Reino Unido; openfootball usa la hora local del país de la liga. Ambas se convierten a UTC antes de guardar. Verificado con un mismo partido de LaLiga: 18:30 (UK) = 19:30 (España).

## Fase -1: Gates previos a la implementación

### Gate de simplicidad (Artículo VII)
- [x] ¿Se usan ≤3 proyectos/módulos? Sí — `backend/ml/data/` (parseo), `backend/app/services/` (orquestación) y `backend/workers/` (planificación). Sin módulos nuevos de nivel superior.
- [x] ¿No hay "future-proofing"? Sí — dos fuentes concretas, no un framework de "conectores". Las cuotas quedan fuera (`007`); Ligue 1 sin calendario se acepta tal cual.

### Gate anti-abstracción (Artículo VIII)
- [x] ¿Se usa el framework directo? Sí — se reutilizan `loader`, `alias`, `persist` y `cargar` existentes; no hay una segunda forma de escribir partidos.
- [x] ¿Una sola representación de los datos? Sí — todo termina en `Partido` y `Equipo`; no hay tabla paralela de "partidos de calendario".

### Gate integration-first (Artículo IX)
- [x] Contratos definidos — ver `contracts/ingesta.md`.
- [x] Las pruebas de la carga corren contra Postgres real (idempotencia, programado→jugado). Los archivos de las fuentes se sustituyen por muestras guardadas en el repositorio, porque una prueba no debe depender de Internet; la descarga real se verifica en la máquina desplegada.

### Cumplimiento constitucional (Artículos IV-VI del proyecto)
- [x] **Artículo IV:** las predicciones nuevas usan solo partidos jugados antes del kickoff (el generador ya lo garantiza); esta feature no cambia ese criterio, solo agrega partidos al conjunto. El calendario no aporta ningún dato posterior al partido.
- [x] **Artículo V:** el loader sigue sin leer columnas de cuotas (`B365*` y afines). Las cuotas no entran al alcance.
- [x] **Artículo VI:** la descarga y la carga corren en una tarea de Celery, nunca en el proceso HTTP (RNF-003). El contenido descargado es dato no confiable: solo se parsea con formatos fijos y nunca se interpola en prompts.

## Decisiones técnicas y su porqué

| Decisión | Alternativas consideradas | Por qué esta opción | Requisito que satisface |
|---|---|---|---|
| Resultados desde Football-Data (`mmz4281/2627`) | Resultados que ya trae openfootball | Football-Data es la fuente del histórico existente: mismo formato, mismo loader y mismos nombres de equipo. Un solo origen por tipo de dato | RF-001 |
| Calendario desde openfootball | `fixtures.csv` de Football-Data; API de pago (API-Football, football-data.org con clave) | `fixtures.csv` no trae las grandes ligas fuera de la semana de juego; las APIs piden clave o pago (RNF-004). openfootball es libre y trae toda la temporada | RF-002, RNF-004 |
| Clave de unión `(liga, local, visitante)` en la temporada | Clave por fecha y hora exactas | Las dos fuentes difieren en hora y en reprogramaciones; la pareja es única por temporada y liga | RF-003, RF-004, RF-012 |
| El partido jugado nunca se reescribe | Actualizar siempre con la última carga | Un marcador corregido por error en una fuente no debe alterar silenciosamente el track record ya evaluado | RF-007 |
| Aliases nuevos en `equipo_alias.csv` (nombres de openfootball y 6 equipos recién ascendidos) | Normalizar nombres por heurística (quitar "FC", comparar por similitud) | El proyecto ya decidió no adivinar equipos (`ml-design.md` sección 1). Una prueba comprueba que todo nombre de las muestras resuelve | RF-005 |
| Carga por liga en una transacción | Una transacción global | Una liga con un alias faltante no bloquea a las demás; cada liga es todo o nada | RF-005, RF-009 |
| Tarea de Celery cada 6 horas con reintento natural en el siguiente ciclo | Ejecutar a mano; planificador del sistema operativo | Ya existe el planificador (beat) y el aislamiento del proceso HTTP exigido por el Artículo VI | RF-008, RF-009, RNF-003 |
| Hora convencional 15:00 local si falta la hora | Descartar el partido | La fecha ya es útil para la lista; la hora se corrige sola cuando la fuente la publique (RF-012) | RF-006 |
| Ventana de predicción de 24 h a 7 días (`VENTANA_PREDICCION`) | Mantener 24 h | Con 24 h, la lista solo mostraría predicciones el día anterior al partido | RF-011 |
| Descarga con tiempo máximo y validación de forma antes de escribir | Escribir fila a fila | Un archivo truncado o una página de error no deben dejar la base a medias | RF-009 |

## Modelo de datos (resumen — detalle en data-model.md)
Sin tablas ni migraciones nuevas. Se usan `Partido` y `Equipo` existentes. El partido programado ya está soportado (`estado = programado`, marcador nulo).

## Contratos (resumen — detalle en contracts/)
Un contrato operativo: la tarea periódica, su comando manual, las fuentes y la política de alias. Ningún endpoint nuevo.

## Orden de creación de archivos (test-first, obligatorio)
1. `contracts/ingesta.md` — ya definido en este plan.
2. Tests, en este orden:
   - Parser del calendario sobre una muestra guardada (`backend/ml/data/test_calendario.py`)
   - Lectura de hora y zona horaria de los resultados (`backend/ml/data/test_loader.py`, ampliada)
   - Cobertura de alias: todo nombre de las muestras resuelve (`backend/tests/unit/test_alias_calendario.py`)
   - Integración con Postgres real: programado→jugado, sin duplicados, partido jugado inmutable, cambio de fecha (`backend/tests/integration/test_ingesta_vigente.py`)
   - La tarea conserva los datos si la fuente falla (`backend/tests/unit/test_ingesta_fuente_caida.py`)
3. **Confirmar la fase Red.**
4. Código, en este orden: parser del calendario → lectura de hora → aliases → servicio de ingesta → tarea y entrada en el planificador → ventana de 7 días.
5. Verificación sobre la máquina desplegada (`quickstart.md`).

## Registro de complejidad
Ningún gate de la Fase -1 falló — no aplica registro de complejidad.

## Validación / Quickstart (resumen — detalle en quickstart.md)
Los escenarios clave: (1) la lista del sistema en línea muestra partidos reales próximos con predicción, (2) el track record cuenta partidos de 2026/27, (3) repetir la carga no duplica, (4) un partido programado pasa a jugado, (5) con la fuente caída no se pierde nada.
