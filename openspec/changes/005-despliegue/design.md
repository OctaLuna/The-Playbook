# Design: despliegue

**Referencia completa:** `specs/005-despliegue/plan.md`, `data-model.md`, `contracts/operacion.md` (spec-kit) y `docs/adr/0003-despliegue-vm-azure-compose.md` — resumen orientado a OpenSpec; el detalle completo no se duplica aquí.

## Resumen técnico
Empaqueta lo que ya existe para que corra en una máquina remota con HTTPS. No agrega funcionalidad de producto: una imagen de backend (API, worker y beat con comando distinto), una imagen de frontend, y una composición de producción con base de datos, caché y una entrada web que es lo único expuesto. Los datos reales viajan como un volcado restaurado en la máquina nueva.

## Gates de simplicidad y arquitectura (ver `../../project.md`)
- ≤3 módulos: sin código de aplicación nuevo; archivos de empaquetado más un cambio acotado en `/health`.
- Sin future-proofing: una máquina, sin orquestador, sin autoescalado, sin despliegue continuo.
- Framework directo: Docker Compose y el servidor de entrada tal cual, sin infraestructura como código.
- Integration-first: pruebas estáticas sobre los archivos de infraestructura y de contrato sobre `/health` con servicios reales; verificación final sobre la máquina real.

## Cumplimiento de convenciones no negociables
- **Integridad temporal:** el despliegue restaura datos ya generados; no modifica ningún pipeline ni consulta de recuperación.
- **Independencia del mercado:** sin cambios.
- **Aislamiento de procesos:** API, worker y beat son contenedores separados también en producción.

## Decisiones técnicas clave
| Decisión | Por qué |
|---|---|
| Una VM con Docker Compose | Mismo modelo que desarrollo, cabe en el crédito educativo, menos piezas que servicios administrados |
| Entrada web con certificado automático | Un archivo de pocas líneas; renovación sin intervención |
| Postgres y Redis sin puertos publicados | Doble barrera además del firewall |
| Secretos en el entorno de la máquina, no en el repo | El repositorio es público |
| Datos por volcado y restauración | El backfill es lento y depende de fuentes externas |
| `/health` consulta base y caché | Hoy devuelve siempre `ok`; un despliegue roto parecería sano |

Detalle completo de alternativas consideradas: `specs/005-despliegue/plan.md`.

## Modelo de datos y contratos
Sin entidades de base de datos nuevas. Ver `specs/005-despliegue/data-model.md` y `contracts/operacion.md`. No se duplican aquí.

## Registro de complejidad
Ningún gate falló — no aplica.
