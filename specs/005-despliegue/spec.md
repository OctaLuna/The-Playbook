# Especificación: Despliegue en línea del sistema

**Rama/ID:** `005-despliegue`
**Estado:** Borrador
**Entrada:** "Todo debe estar desplegado" — observación del tribunal en la defensa del 14/12/2026: el sistema solo corre en la máquina del equipo y el tribunal debe poder revisarlo en línea, en cualquier momento (secciones 1 y 4 de project_spec.md: "despliegue operativo en una plataforma web accesible").

## Historias de usuario

### Historia 1 — Revisar el sistema en línea sin instalar nada (Prioridad: P1)
Como integrante del tribunal o evaluador externo, quiero abrir una dirección web y recorrer el sistema completo (lista de partidos, ficha con explicación y evidencia, panel de track record), para juzgar el producto real sin depender de que el equipo lo encienda en su computadora.

**Por qué esta prioridad:** Es la observación explícita del tribunal. Sin esto, el pilar 3 (que "cualquiera pueda auditar") no se cumple en la práctica: auditar exige poder entrar.
**Prueba independiente:** Se prueba desde un dispositivo ajeno a la red del equipo, abriendo solo la dirección pública y recorriendo las tres vistas.

**Escenarios de aceptación:**
1. **Dado** que el sistema está en línea, **Cuando** un visitante abre la dirección pública desde cualquier red, **Entonces** ve la lista de partidos próximos con sus predicciones y el navegador marca la conexión como segura.
2. **Dado** que el visitante abre la ficha de un partido con evidencia, **Cuando** la página carga, **Entonces** ve las señales, la explicación en lenguaje natural y las evidencias enlazadas, igual que en el entorno local de demostración.
3. **Dado** que el visitante abre el panel de track record, **Cuando** la página carga, **Entonces** ve el desempeño de los tres mercados sobre partidos ya jugados, con el tamaño real de la muestra.

### Historia 2 — Reconstruir el sistema desde cero con una guía (Prioridad: P1)
Como integrante del equipo que opera el sistema, quiero poder levantar el sistema completo en una máquina nueva siguiendo una guía escrita, para recuperarlo si se pierde, y para defender en clase que el despliegue es reproducible y no un montaje artesanal.

**Por qué esta prioridad:** Un despliegue que solo funciona porque alguien recuerda pasos sueltos no es defendible académicamente ni sobrevive a una falla.
**Prueba independiente:** Se prueba siguiendo solo la guía en una máquina limpia y comprobando que las tres vistas responden.

**Escenarios de aceptación:**
1. **Dado** una máquina limpia con acceso a Internet, **Cuando** el operador sigue la guía de despliegue, **Entonces** el sistema queda en línea con los datos reales cargados, sin pasos no documentados.
2. **Dado** que existe una versión nueva del código, **Cuando** el operador ejecuta el procedimiento de actualización, **Entonces** la versión nueva queda en línea con el esquema de datos al día.
3. **Dado** que la máquina se reinicia, **Cuando** vuelve a encenderse, **Entonces** el sistema vuelve a servir las tres vistas sin intervención manual y sin perder datos.

### Historia 3 — Mantener la demostración vigente (Prioridad: P2)
Como integrante del equipo, quiero poder renovar los partidos de demostración y recuperar los datos desde un respaldo, para que el sistema siga mostrando partidos próximos cuando el tribunal lo revise días después.

**Por qué esta prioridad:** Los partidos de demostración tienen fecha y caducan; sin renovarlos la lista queda vacía y el sistema parece roto.
**Prueba independiente:** Se prueba dejando caducar los partidos de demostración, ejecutando el procedimiento de renovación y viendo la lista de nuevo con partidos próximos.

**Escenarios de aceptación:**
1. **Dado** que los partidos de demostración ya pasaron, **Cuando** el operador ejecuta el procedimiento documentado de renovación, **Entonces** la lista vuelve a mostrar partidos próximos con predicción.
2. **Dado** que existe un respaldo reciente, **Cuando** el operador lo restaura en una instalación nueva, **Entonces** los datos quedan idénticos a los del respaldo.

### Historia 4 — Exponer lo mínimo y proteger los secretos (Prioridad: P1)
Como responsable del proyecto, quiero que desde Internet solo sea accesible la entrada web y que ninguna credencial viva en el repositorio público, para que mostrar el sistema no regale acceso a la base de datos ni a la cuenta del proveedor del modelo de lenguaje.

**Por qué esta prioridad:** El repositorio es público y el sistema consume un servicio facturable. Una credencial filtrada o un servicio de datos abierto es un incidente real, no una molestia.
**Prueba independiente:** Se prueba intentando conectarse desde fuera a los servicios internos y buscando credenciales en los archivos versionados.

**Escenarios de aceptación:**
1. **Dado** el sistema en línea, **Cuando** alguien intenta conectarse desde Internet a la base de datos o a la caché, **Entonces** la conexión es rechazada.
2. **Dado** el repositorio completo, **Cuando** se buscan credenciales en los archivos versionados, **Entonces** no hay ninguna.

## Casos límite
- ¿Qué pasa si el proveedor del modelo de lenguaje no responde o sus credenciales son inválidas? → La lista, las señales y el track record siguen funcionando; solo la explicación se degrada, según el comportamiento ya definido en 002. El despliegue no agrega un modo de falla total.
- ¿Qué pasa si el recurso en línea se queda sin crédito o presupuesto? → **[SUPUESTO]** el proveedor suspende el recurso. Se mitiga con una alerta de presupuesto y un procedimiento documentado de reactivación; el equipo no depende de que no ocurra.
- ¿Qué pasa si la dirección pública cambia al reiniciar? → No debe cambiar: la dirección es fija, porque el tribunal la recibió.
- ¿Qué pasa si el certificado de seguridad no puede emitirse (por ejemplo, el nombre de dominio aún no resuelve)? → El sistema no se publica sin conexión segura; la guía indica cómo verificar el dominio antes de abrir el acceso.
- ¿Qué pasa si el disco se llena? → **[SUPUESTO]** la guía incluye el comando para revisar el uso y limpiar imágenes antiguas; no se automatiza en el MVP.
- ¿Qué pasa si el modo de demostración del frontend (datos de ejemplo) quedara activo en línea? → El despliegue lo fuerza apagado: la instalación en línea siempre muestra datos reales del backend.

## Requisitos funcionales

> Escritos en sintaxis **EARS**. El patrón de cada requisito está anotado entre paréntesis
> al final. Ver `CLAUDE.md` § Convenciones de documentación.

- **RF-001:** El sistema DEBE ser accesible públicamente desde Internet mediante una dirección web estable y una conexión cifrada válida, sin que el visitante instale ni configure nada. *(ubiquitous)*
- **RF-002:** El sistema en línea DEBE ofrecer las tres vistas (lista de partidos, ficha de partido y panel de track record) alimentadas por datos reales del backend, nunca por datos de ejemplo del cliente. *(ubiquitous)*
- **RF-003:** SI llega una petición por un canal sin cifrar, ENTONCES el sistema DEBE redirigirla al canal cifrado. *(unwanted behaviour)*
- **RF-004:** SI llega desde Internet una conexión directa a la base de datos o a la caché, ENTONCES el sistema DEBE rechazarla: solo la entrada web es accesible desde fuera. *(unwanted behaviour)*
- **RF-005:** SI falta una variable de configuración obligatoria al arrancar, ENTONCES el sistema DEBE negarse a arrancar e indicar el nombre de la variable faltante. *(unwanted behaviour)*
- **RF-006:** Las credenciales y secretos DEBEN proveerse únicamente en el entorno de ejecución; el repositorio versionado NO DEBE contener ninguno, y el archivo de ejemplo de configuración DEBE listar los nombres sin valores. *(ubiquitous)*
- **RF-007:** CUANDO la máquina o un servicio se reinicia, el sistema DEBE volver a servir las tres vistas sin intervención manual y conservando sus datos. *(event-driven)*
- **RF-008:** CUANDO el operador despliega una versión nueva, el sistema DEBE aplicar las migraciones de esquema pendientes antes de atender tráfico, mediante un único procedimiento documentado. *(event-driven)*
- **RF-009:** El sistema DEBE permitir cargar en una instalación nueva los datos reales ya preparados (partidos, predicciones, evidencia, resultados) mediante una restauración documentada, sin reentrenar modelos ni volver a ingerir fuentes. *(ubiquitous)*
- **RF-010:** El sistema DEBE ejecutar el servicio web, el procesador de tareas y el planificador de tareas como procesos independientes entre sí, de modo que ninguna tarea pesada corra en el proceso que atiende las peticiones. *(ubiquitous)*
- **RF-011:** DONDE se usen partidos de demostración, el sistema DEBE ofrecer un procedimiento documentado para renovar sus fechas y volver a mostrar partidos próximos con predicción. *(optional feature)*
- **RF-012:** CUANDO se consulta la comprobación de salud, el sistema DEBE informar si la base de datos y la caché responden, e indicar fallo si alguna no responde. *(event-driven)*
- **RF-013:** CUANDO el operador ejecuta el procedimiento documentado de respaldo, el sistema DEBE producir una copia restaurable de la base de datos; el procedimiento de restauración DEBE haberse probado al menos una vez antes de dar el despliegue por terminado. *(event-driven)*

### Requisitos no funcionales

- **RNF-001:** La guía de despliegue DEBE permitir reconstruir el sistema completo en una máquina nueva en menos de 60 minutos, sin conocimientos previos del repositorio más allá de la guía.
- **RNF-002:** Las vistas de lectura (lista, ficha, panel) DEBEN responder en menos de 1 s en el percentil 95 con la carga de una revisión académica (decenas de visitantes, no miles).
- **RNF-003:** El costo mensual de la infraestructura DEBE caber en el crédito educativo disponible durante, al menos, tres meses de operación, y el equipo DEBE recibir una alerta antes de agotarlo.
- **RNF-004:** El sistema DEBE permanecer disponible durante todo el periodo en que el tribunal pueda revisarlo; una indisponibilidad planificada (mantenimiento) no DEBE exceder 15 minutos.

## Fuera de alcance

| Fuera de alcance | Dónde vive |
|---|---|
| Alta disponibilidad, balanceo de carga o varias réplicas | Descartado — la carga es una revisión académica (Artículo VII) |
| Autoescalado | Descartado — mismo motivo |
| Integración y despliegue continuos automáticos al hacer merge | Iteración posterior; el MVP despliega con un procedimiento manual documentado |
| Monitoreo y alertas de métricas (APM, dashboards operativos) | Iteración posterior; solo la comprobación de salud (RF-012) y la alerta de presupuesto (RNF-003) |
| Persistir la calibración del modelo, cargar cuotas y calendario real | Brechas P1 de `STATE.md`, trabajo aparte con su propio ADR/spec |
| Autenticación de usuarios o cuentas | Fuera del MVP — `docs/project_spec.md` sección 2.4 |
| Dominio propio de pago | Opcional; la dirección que da el proveedor cumple RF-001 |

## Definition of Done

Aplica la [DoD del equipo](../../docs/team-charter.md#6-definition-of-done-dod-inicial), **más**:

- [ ] Todas las tareas de `tasks.md` cerradas y cada RF cubierto por al menos una.
- [ ] El recorrido completo (lista → ficha → pregunta de seguimiento → panel) se hizo desde una red ajena al equipo y está registrado en `quickstart.md`.
- [ ] Hay una prueba automatizada de que la base de datos y la caché no publican puertos hacia el exterior.
- [ ] Hay una prueba automatizada de que ningún archivo versionado contiene credenciales.
- [ ] La restauración de un respaldo se probó en una instalación limpia.
- [ ] La decisión de infraestructura está registrada como ADR y reflejada en `docs/project_spec.md`.
- [ ] La dirección pública está en el README y en `STATE.md`.

## Entidades clave
- **Instalación:** una copia en ejecución de todo el sistema (servicio web, procesador de tareas, planificador, base de datos, caché, entrada web) con su configuración.
- **Configuración de entorno:** conjunto de variables y secretos que el entorno de ejecución provee; nunca se versiona.
- **Respaldo:** copia restaurable de la base de datos en un instante dado.
- **Partidos de demostración:** partidos con fecha futura creados para mostrar el flujo completo; caducan al pasar su fecha.

## Criterios de éxito
- **CE-001:** Una persona ajena al equipo completa el recorrido de las tres vistas desde su propio dispositivo, solo con la dirección pública.
- **CE-002:** **[SUPUESTO]** El sistema se recupera solo de un reinicio completo de la máquina en menos de 10 minutos.
- **CE-003:** Un escaneo de puertos desde fuera solo encuentra abiertas la entrada web cifrada y su redirección.

## Checklist de completitud del requisito
- [x] No quedan marcadores `[NECESITA CLARIFICACIÓN]` — los marcados `[SUPUESTO]` son asunciones razonables abiertas a ajuste
- [x] Los requisitos son verificables y sin ambigüedad
- [x] Los criterios de éxito son medibles
- [x] Los requisitos funcionales usan sintaxis EARS, con el patrón anotado en cada uno
- [x] Existe una sección **Fuera de alcance** explícita, no solo menciones dispersas
- [x] Existe una **Definition of Done** que enlaza la del equipo y añade los criterios del feature
- [x] Hay requisitos no funcionales (rendimiento, coste, disponibilidad)
- [x] No hay detalles de implementación en historias, escenarios ni casos límite — el proveedor, los contenedores y el servidor de entrada viven en `plan.md`, `data-model.md` y `contracts/`
- [x] Cada requisito está cubierto por al menos una tarea, verificado por `npm run audit:sdd`
- [x] Cada historia de usuario es probable de forma independiente
- [x] No hay features especulativas o "por si acaso"
- [x] Alcance delimitado con claridad — depende de 001-004 ya implementadas; no agrega funcionalidad de producto
