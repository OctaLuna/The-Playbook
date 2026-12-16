# Modelo de datos: Datos reales vigentes

**Basado en:** `specs/006-datos-reales-vigentes/spec.md` y `plan.md`.

Esta feature **no crea tablas, columnas ni migraciones**. Escribe en `Partido` y `Equipo`, definidos por la feature `001`.

## Uso de las entidades existentes

| Entidad | Cómo se usa |
|---|---|
| `Equipo` | Se resuelve por `(nombre, liga)` desde el alias. Los equipos recién ascendidos se crean la primera vez que se carga un partido suyo, **solo** si su alias está registrado |
| `Partido` programado | `estado = programado`, `goles_local` y `goles_visitante` nulos, `fecha_kickoff` en UTC |
| `Partido` jugado | `estado = jugado` con ambos marcadores |

## Clave de identidad de un partido en la carga

`(liga, equipo_local_id, equipo_visitante_id)` dentro de la temporada. La temporada es el intervalo del 1 de julio al 30 de junio que contiene `fecha_kickoff`. No hay restricción única en la base de datos: la unicidad la garantiza la lógica de la carga, que consulta antes de escribir.

## Reglas de transición

| Partido existente | Llega de la fuente | Resultado |
|---|---|---|
| No existe | Programado (calendario) | Se crea programado |
| No existe | Jugado (resultados) | Se crea jugado |
| Programado | Programado con otra fecha | Se actualiza la fecha (RF-012) |
| Programado | Jugado | Pasa a jugado con su marcador (RF-003) |
| Jugado | Jugado con cualquier valor | **No se modifica** (RF-007) |
| Jugado | Programado | **No se modifica**: nunca se degrada un partido jugado |

## Reglas de integridad

- **Zonas horarias:** `fecha_kickoff` siempre se guarda en UTC. La hora de Football-Data se interpreta como hora del Reino Unido; la de openfootball, como hora local del país de la liga.
- **Todo o nada por liga:** si un alias falta, no se escribe nada de esa liga en esa ejecución (RF-005).
- **Los partidos de demostración** son partidos programados comunes. Si su pareja aparece en el calendario real, se reconocen como el mismo partido y su fecha se corrige.
- **Sin cuotas:** esta feature no lee ni guarda ninguna columna de cuotas (Artículo V).
