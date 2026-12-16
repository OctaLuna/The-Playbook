## ADDED Requirements

### Requirement: Resultados y calendario reales
<!-- rf: RF-001, RF-002, RF-006, RF-010 -->
El sistema SHALL incorporar los resultados reales de las cinco ligas y el calendario de partidos futuros con hora de inicio para cada liga con fuente de calendario. Donde la fuente no informe la hora, el sistema SHALL usar las 15:00 locales de la liga. Si una liga no tiene fuente de calendario, el sistema SHALL incorporar sus resultados y omitir el calendario sin reportar fallo.

#### Scenario: Primera carga de la temporada
- **GIVEN** una base sin partidos de la temporada en curso
- **WHEN** se ejecuta la ingesta
- **THEN** existen los partidos jugados con marcador y los programados con fecha y hora

#### Scenario: Liga sin calendario
- **GIVEN** una liga sin fuente de calendario
- **WHEN** se ejecuta la ingesta
- **THEN** se cargan sus resultados y no se reporta error

### Requirement: Actualización idempotente y coherente
<!-- rf: RF-003, RF-004, RF-007, RF-012 -->
Cuando la fuente trae el marcador de un partido programado, el sistema SHALL pasar ese mismo partido a jugado sin crear otro. Si un partido ya existe, el sistema SHALL actualizarlo en vez de duplicarlo, de modo que repetir una carga no cambie el resultado. Si un partido ya jugado aparece con fecha o marcador distintos, el sistema SHALL conservar el registro original. Cuando un partido programado cambia de fecha, el sistema SHALL reflejar la nueva fecha en el partido existente.

#### Scenario: Partido programado que se juega
- **GIVEN** un partido programado
- **WHEN** llega su marcador
- **THEN** el mismo partido queda como jugado, sin duplicado

#### Scenario: Repetir la carga
- **GIVEN** una carga ya aplicada
- **WHEN** se aplica de nuevo
- **THEN** los conteos de partidos no cambian

### Requirement: Operación periódica y tolerante a fallos
<!-- rf: RF-005, RF-008, RF-009 -->
Cuando llega el momento del ciclo periódico, el sistema SHALL incorporar resultados y calendario sin intervención manual. Si una fuente no responde o devuelve contenido inválido, el sistema SHALL conservar todos los datos existentes y reintentar en el siguiente ciclo. Si una fuente trae un nombre de equipo sin alias, el sistema SHALL abstenerse de escribir los datos de esa fuente y reportar todos los nombres faltantes.

#### Scenario: Fuente caída
- **GIVEN** una fuente que no responde
- **WHEN** corre el ciclo
- **THEN** los datos existentes permanecen intactos y el siguiente ciclo reintenta

#### Scenario: Alias faltante
- **GIVEN** un nombre de equipo sin alias
- **WHEN** se ejecuta la ingesta de esa liga
- **THEN** no se escribe nada de esa liga y el reporte lista los nombres faltantes

### Requirement: Predicciones sobre partidos reales próximos
<!-- rf: RF-011 -->
Mientras existan partidos reales programados para los próximos 7 días, el sistema SHALL tenerlos con predicción generada solo a partir de partidos jugados antes de su inicio.

#### Scenario: Lista pública con partidos reales
- **GIVEN** partidos reales programados en los próximos 7 días
- **WHEN** corre la generación de predicciones
- **THEN** la lista pública los muestra con predicción
