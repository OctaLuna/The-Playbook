# Especificación: Datos reales vigentes (resultados y calendario de la temporada en curso)

**Rama/ID:** `006-datos-reales-vigentes`
**Estado:** Borrador
**Entrada:** "Debe predecir partidos reales, con datos y predicciones reales" — requisito del equipo tras desplegar el sistema (feature `005`). Hoy el sistema llega hasta mayo de 2026 y sus partidos próximos son de demostración inventados que caducan en horas (pilares 1 y 3 de `docs/project_spec.md` sección 1).

## Historias de usuario

### Historia 1 — Ver predicciones de los partidos reales que vienen (Prioridad: P1)
Como aficionado, quiero abrir la lista y encontrar los próximos partidos reales de las grandes ligas con su predicción, para usar el sistema sobre lo que realmente se va a jugar y no sobre ejemplos.

**Por qué esta prioridad:** Es el pilar 1 del product goal. Sin partidos reales próximos, el sistema desplegado parece una maqueta.
**Prueba independiente:** Se prueba cargando el calendario real y comprobando que la lista muestra partidos con fecha futura que existen en el calendario oficial, con predicción asociada.

**Escenarios de aceptación:**
1. **Dado** que el calendario real de una liga está cargado, **Cuando** el usuario abre la lista de partidos, **Entonces** ve los próximos partidos reales de esa liga con su fecha y hora, y los ya predichos muestran su predicción.
2. **Dado** un partido real próximo cuya fecha se acerca, **Cuando** se generan las predicciones del día, **Entonces** el partido tiene una predicción calculada solo con partidos jugados antes de su inicio.

### Historia 2 — Que los resultados reales alimenten el modelo y el track record (Prioridad: P1)
Como analista que audita el sistema, quiero que los partidos ya jugados de la temporada en curso estén registrados con su marcador real, para que el modelo se alimente de lo último y el track record evalúe predicciones sobre partidos recientes.

**Por qué esta prioridad:** Sin los resultados recientes el modelo ignora meses de la temporada y el track record no incorpora partidos nuevos (pilar 3).
**Prueba independiente:** Se prueba cargando los resultados de una liga y comprobando que cada partido jugado aparece con su marcador exacto y sin duplicados.

**Escenarios de aceptación:**
1. **Dado** que un partido estaba programado, **Cuando** la fuente de resultados ya trae su marcador, **Entonces** ese mismo partido pasa a jugado con su marcador, sin crearse un partido nuevo.
2. **Dado** que se ejecuta dos veces la misma carga, **Cuando** termina la segunda, **Entonces** no hay partidos duplicados.

### Historia 3 — Mantener los datos al día sin intervención (Prioridad: P2)
Como integrante del equipo que opera el sistema, quiero que los resultados y el calendario se actualicen solos con regularidad, para no tener que cargarlos a mano antes de cada revisión.

**Por qué esta prioridad:** Sin esto el sistema vuelve a quedarse desactualizado en días y reaparece el problema que motiva esta feature.
**Prueba independiente:** Se prueba dejando correr la actualización automática un ciclo y comprobando que los partidos nuevos aparecen sin ninguna acción manual.

**Escenarios de aceptación:**
1. **Dado** el sistema en funcionamiento, **Cuando** llega el siguiente ciclo de actualización, **Entonces** se incorporan los resultados nuevos y los cambios de calendario.
2. **Dado** que una fuente externa no responde, **Cuando** corre el ciclo, **Entonces** los datos existentes se conservan intactos y el ciclo siguiente lo reintenta.

## Casos límite
- ¿Qué pasa si un equipo de la fuente no tiene alias registrado (por ejemplo, uno recién ascendido)? → La carga de esa fuente se detiene sin escribir nada y reporta todos los nombres faltantes, igual que en la carga histórica. No se crea un equipo adivinando.
- ¿Qué pasa si una fuente de calendario no informa la hora de un partido lejano? → Se usa una hora convencional de las 15:00 locales de la liga hasta que la fuente publique la hora real. **[SUPUESTO]**
- ¿Qué pasa si un partido se pospone o cambia de fecha? → La fecha del partido programado se actualiza con la fuente; un partido ya jugado nunca cambia de fecha ni de marcador por una carga posterior.
- ¿Qué pasa si una liga no tiene fuente de calendario? → Se incorporan sus resultados y se omite su calendario, sin tratarlo como error ni afectar a las demás ligas. **[SUPUESTO]** hoy aplica a la Ligue 1.
- ¿Qué pasa con los partidos de demostración que ya existen? → Si coinciden con un partido real del calendario, pasan a ser ese partido real (se corrige su fecha); los que no coinciden caducan como hasta ahora.
- ¿Qué pasa si la fuente de resultados y la de calendario difieren unos minutos en la hora de inicio? → Se identifica el partido por liga, local y visitante dentro de la temporada, nunca por la hora exacta.

## Requisitos funcionales

> Escritos en sintaxis **EARS**. El patrón de cada requisito está anotado entre paréntesis
> al final. Ver `CLAUDE.md` § Convenciones de documentación.

- **RF-001:** El sistema DEBE incorporar los resultados reales de las cinco ligas del alcance para la temporada en curso, con el marcador y la fecha de cada partido ya jugado. *(ubiquitous)*
- **RF-002:** El sistema DEBE incorporar el calendario real de partidos futuros de la temporada en curso, con fecha y hora de inicio, para cada liga que tenga una fuente de calendario disponible. *(ubiquitous)*
- **RF-003:** CUANDO la fuente de resultados trae el marcador de un partido que estaba programado, el sistema DEBE pasar ese mismo partido a jugado con su marcador, sin crear uno nuevo. *(event-driven)*
- **RF-004:** SI un partido (misma liga, mismo local y mismo visitante dentro de la temporada) ya existe, ENTONCES el sistema DEBE actualizarlo en vez de duplicarlo, de modo que repetir una carga no cambie el resultado. *(unwanted behaviour)*
- **RF-005:** SI una fuente trae un nombre de equipo sin alias registrado, ENTONCES el sistema DEBE abstenerse de escribir los datos de esa fuente y reportar todos los nombres faltantes. *(unwanted behaviour)*
- **RF-006:** DONDE la fuente de calendario no informe la hora de un partido, el sistema DEBE usar las 15:00 locales de la liga como hora de inicio convencional. *(optional feature)*
- **RF-007:** SI un partido ya jugado aparece en una carga posterior con fecha o marcador distintos, ENTONCES el sistema DEBE conservar el registro original sin modificarlo. *(unwanted behaviour)*
- **RF-008:** CUANDO llega el momento del ciclo periódico de actualización, el sistema DEBE incorporar resultados y calendario sin intervención manual. *(event-driven)*
- **RF-009:** SI una fuente externa no responde o devuelve un contenido inválido, ENTONCES el sistema DEBE conservar todos los datos existentes y reintentar en el siguiente ciclo. *(unwanted behaviour)*
- **RF-010:** SI una liga no tiene fuente de calendario, ENTONCES el sistema DEBE incorporar sus resultados y omitir su calendario sin reportarlo como fallo. *(unwanted behaviour)*
- **RF-011:** MIENTRAS existan partidos reales programados para los próximos 7 días, el sistema DEBE tenerlos con predicción generada solo a partir de partidos jugados antes de su inicio. *(state-driven)*
- **RF-012:** CUANDO un partido programado cambia de fecha en la fuente, el sistema DEBE reflejar la nueva fecha en el partido existente. *(event-driven)*

### Requisitos no funcionales

- **RNF-001:** Los datos DEBEN tener una antigüedad máxima de 6 horas respecto de la fuente cuando esta responde.
- **RNF-002:** Un ciclo completo de actualización DEBE terminar en menos de 5 minutos.
- **RNF-003:** El proceso de actualización NO DEBE ejecutarse dentro del proceso que atiende las peticiones web (Artículo VI).
- **RNF-004:** Las fuentes DEBEN ser públicas y de acceso libre; el sistema NO DEBE requerir una clave de pago.

## Fuera de alcance

| Fuera de alcance | Dónde vive |
|---|---|
| Cuotas de mercado reales para el baseline del track record | Iteración posterior (`007`); hoy el baseline queda sin dato y el panel lo declara |
| Calendario real de la Ligue 1 | Sin fuente de calendario libre identificada; se incorporan solo sus resultados (RF-010) |
| Persistir la calibración del modelo (badge de confianza) | Brecha P1 de `STATE.md`, requiere ADR propio |
| Reentrenamiento automático periódico del modelo | Fuera de alcance del MVP (`docs/project_spec.md` sección 12) |
| Resultados en vivo, alineaciones, lesiones | Fuera del MVP |
| Ligas distintas de las cinco del alcance | Descartado |

## Definition of Done

Aplica la [DoD del equipo](../../docs/team-charter.md#6-definition-of-done-dod-inicial), **más**:

- [ ] Todas las tareas de `tasks.md` cerradas y cada RF cubierto por al menos una.
- [ ] La lista pública del sistema en línea muestra partidos reales próximos con predicción.
- [ ] El track record incorpora partidos de la temporada 2026/27 ya jugados.
- [ ] Repetir la carga completa no cambia el número de partidos (idempotencia verificada en Postgres real).
- [ ] Ninguna columna de cuotas entra al conjunto de entrenamiento (Artículo V).
- [ ] Toda predicción nueva usa solo partidos jugados antes de su inicio (Artículo IV).

## Entidades clave
- **Partido real programado:** partido futuro del calendario oficial, con fecha y hora de inicio.
- **Resultado real:** marcador final de un partido ya jugado.
- **Alias de equipo:** equivalencia entre el nombre con que una fuente llama a un equipo y su identidad estable en el sistema.
- **Ciclo de actualización:** ejecución periódica que incorpora los resultados y el calendario más recientes.

## Criterios de éxito
- **CE-001:** Un integrante del tribunal abre la lista y ve partidos que realmente se juegan en los días siguientes, con predicción.
- **CE-002:** **[SUPUESTO]** Tras un fin de semana de jornada, el sistema incorpora los resultados antes de 6 horas, sin intervención.
- **CE-003:** Los marcadores del sistema coinciden con los de la fuente para el 100 % de los partidos jugados cargados.

## Checklist de completitud del requisito
- [x] No quedan marcadores `[NECESITA CLARIFICACIÓN]` — los marcados `[SUPUESTO]` son asunciones razonables abiertas a ajuste
- [x] Los requisitos son verificables y sin ambigüedad
- [x] Los criterios de éxito son medibles
- [x] Los requisitos funcionales usan sintaxis EARS, con el patrón anotado en cada uno
- [x] Existe una sección **Fuera de alcance** explícita, no solo menciones dispersas
- [x] Existe una **Definition of Done** que enlaza la del equipo y añade los criterios del feature
- [x] Hay requisitos no funcionales (frescura, duración, aislamiento)
- [x] No hay detalles de implementación en historias, escenarios ni casos límite — las fuentes concretas, el formato de archivos y el planificador viven en `plan.md`, `data-model.md` y `contracts/`
- [x] Cada requisito está cubierto por al menos una tarea, verificado por `npm run audit:sdd`
- [x] Cada historia de usuario es probable de forma independiente
- [x] No hay features especulativas o "por si acaso"
- [x] Alcance delimitado con claridad — depende de 001-005; no cambia el modelo ni las vistas
