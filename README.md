# The Playbook

Sistema inteligente que **predice** resultados de fútbol de las cinco grandes ligas,
**explica en lenguaje natural** qué datos reales respaldan cada predicción, y **publica su
propio historial de aciertos** para que cualquiera pueda auditarlo.

> Para aficionados y analistas amateur que quieren entender —no solo adivinar— qué puede
> pasar en un partido.

**Equipo:** The-Playbook · **Materia:** Taller de Sistemas Inteligentes

## Los 3 pilares

1. **Predicción** — 1X2, Over/Under 2.5, BTTS y xG por equipo, con un nivel de confianza
   *calibrado contra la precisión histórica real* del modelo, no contra la forma de la
   distribución.
2. **Explicación honesta** — un LLM justifica cada predicción citando noticias, forma y
   head-to-head, con una garantía dura: **nunca usa evidencia publicada después del
   kickoff** del partido que predice.
3. **Transparencia** — panel público con el desempeño real del modelo, comparado contra el
   baseline implícito del mercado, auditable partido a partido.

## Estado

**En línea y funcionando:** https://theplaybook.northcentralus.cloudapp.azure.com

Lista de partidos reales de la semana con predicción, ficha con explicación y noticias citadas,
y panel público de track record de las cinco ligas. Despliegue y operación en
[`docs/operaciones/despliegue.md`](docs/operaciones/despliegue.md).

| Feature | Estado |
|---|---|
| [001 — Predicción de partido](specs/001-prediccion-partido/spec.md) | Implementado |
| [002 — Explicación en lenguaje natural](specs/002-explicacion-lenguaje-natural/spec.md) | Implementado |
| [003 — Track record público](specs/003-track-record-publico/spec.md) | Implementado |
| [004 — Interfaz web](specs/004-interfaz-web/spec.md) | Implementado |
| [005 — Despliegue](specs/005-despliegue/spec.md) | En línea |
| [006 — Datos reales vigentes](specs/006-datos-reales-vigentes/spec.md) | En línea |

## Cómo está organizado

Este repositorio sigue **Spec-Driven Development**: nada se implementa sin una
especificación, un plan y una lista de tareas trazable.

| Ruta | Qué contiene |
|---|---|
| [`memory/constitution.md`](memory/constitution.md) | Los 9 principios no negociables. **Empieza aquí** |
| [`specs/00X-*/`](specs/) | Fuente canónica: spec, plan, modelo de datos, contratos, quickstart y tareas |
| [`docs/project_spec.md`](docs/project_spec.md) | Decisiones de producto, stack y arquitectura |
| [`docs/adr/`](docs/adr/) | Architecture Decision Records |
| [`openspec/`](openspec/) | Capa de propuesta (`proposal.md` + `design.md`) |
| [`CLAUDE.md`](CLAUDE.md) | Guía para agentes de IA: precedencia de fuentes, rutas canónicas, prohibiciones |
| [`docs/mapa-archivos-the-playbook.md`](docs/mapa-archivos-the-playbook.md) | Qué hace cada archivo del repo |

## Stack

**Backend** FastAPI (Python 3.12) · SQLAlchemy 2.0 async · PostgreSQL 16 + pgvector · Redis · Celery
**ML** statsmodels (Dixon-Coles) + XGBoost por ensamble ponderado · SHAP · MLflow
**RAG/LLM** LangChain + AWS Bedrock (Claude vía Converse API) · Titan Text Embeddings V2
**Frontend** Next.js 15 + TypeScript · Tailwind + shadcn/ui · TanStack Query · Recharts

Justificación de cada elección: [`docs/project_spec.md`](docs/project_spec.md) §5.

## Desarrollo

```bash
npm run audit:sdd    # valida referencias y trazabilidad RF↔tarea de la documentación
```

El resto de comandos y el protocolo test-first están en [`CLAUDE.md`](CLAUDE.md).
Antes de abrir un PR, revisa la [Definition of Done](docs/team-charter.md#6-definition-of-done-dod-inicial).
