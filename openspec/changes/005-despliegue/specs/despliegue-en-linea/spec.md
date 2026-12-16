## ADDED Requirements

### Requirement: Acceso público y cifrado
<!-- rf: RF-001, RF-002, RF-003 -->
El sistema SHALL ser accesible públicamente desde Internet mediante una dirección web estable y una conexión cifrada válida, y SHALL ofrecer las tres vistas (lista de partidos, ficha de partido y panel de track record) alimentadas por datos reales del backend, nunca por datos de ejemplo del cliente. Una petición por un canal sin cifrar SHALL redirigirse al canal cifrado.

#### Scenario: Revisar el sistema desde una red ajena
- **GIVEN** que el sistema está en línea
- **WHEN** un visitante abre la dirección pública desde cualquier red
- **THEN** ve la lista de partidos próximos con predicción y el navegador marca la conexión como segura

#### Scenario: Petición sin cifrar
- **GIVEN** que el sistema está en línea
- **WHEN** llega una petición por un canal sin cifrar
- **THEN** el sistema la redirige al canal cifrado

### Requirement: Exposición mínima y secretos fuera del repositorio
<!-- rf: RF-004, RF-005, RF-006 -->
El sistema SHALL rechazar toda conexión directa desde Internet a la base de datos o a la caché; solo la entrada web SHALL ser accesible desde fuera. Si falta una variable de configuración obligatoria al arrancar, el sistema SHALL negarse a arrancar e indicar su nombre. Las credenciales SHALL proveerse solo en el entorno de ejecución; el repositorio versionado SHALL NOT contener ninguna.

#### Scenario: Conexión directa a la base de datos
- **GIVEN** el sistema en línea
- **WHEN** alguien intenta conectarse desde Internet a la base de datos o a la caché
- **THEN** la conexión es rechazada

#### Scenario: Configuración obligatoria ausente
- **GIVEN** un arranque sin una variable obligatoria
- **WHEN** el backend intenta iniciar
- **THEN** no arranca y el error nombra la variable faltante

### Requirement: Recuperación y despliegue repetible
<!-- rf: RF-007, RF-008, RF-010 -->
Cuando la máquina o un servicio se reinicia, el sistema SHALL volver a servir las tres vistas sin intervención manual y conservando sus datos. Cuando el operador despliega una versión nueva, el sistema SHALL aplicar las migraciones pendientes antes de atender tráfico mediante un único procedimiento documentado. El servicio web, el procesador de tareas y el planificador SHALL ejecutarse como procesos independientes.

#### Scenario: Reinicio de la máquina
- **GIVEN** el sistema en línea con datos
- **WHEN** la máquina se reinicia
- **THEN** las tres vistas vuelven a responder solas y los datos siguen presentes

#### Scenario: Versión nueva
- **GIVEN** una versión nueva con una migración pendiente
- **WHEN** el operador ejecuta el procedimiento de despliegue
- **THEN** la migración se aplica antes de que la API atienda tráfico

### Requirement: Datos, respaldo y demostración vigente
<!-- rf: RF-009, RF-011, RF-013 -->
El sistema SHALL permitir cargar en una instalación nueva los datos reales ya preparados mediante una restauración documentada, sin reentrenar ni reingestar. El sistema SHALL ofrecer un procedimiento documentado de respaldo y restauración de la base de datos, probado al menos una vez. Donde se usen partidos de demostración, el sistema SHALL ofrecer un procedimiento documentado para renovar sus fechas.

#### Scenario: Restaurar un respaldo
- **GIVEN** un respaldo reciente y una instalación limpia
- **WHEN** el operador ejecuta la restauración documentada
- **THEN** los conteos de partidos y predicciones coinciden con los del respaldo

#### Scenario: Partidos de demostración caducados
- **GIVEN** que los partidos de demostración ya pasaron
- **WHEN** el operador ejecuta el procedimiento de renovación
- **THEN** la lista vuelve a mostrar partidos próximos con predicción

### Requirement: Comprobación de salud
<!-- rf: RF-012 -->
El sistema SHALL exponer una comprobación de salud que informe si la base de datos y la caché responden, e indique fallo cuando alguna no responda.

#### Scenario: Caché caída
- **GIVEN** el sistema en línea con la caché detenida
- **WHEN** se consulta la comprobación de salud
- **THEN** responde con fallo e identifica que la caché no responde
