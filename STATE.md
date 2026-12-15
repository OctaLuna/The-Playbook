# STATE — The Playbook (actualizado 2026-12-14)

## Post-defensa (14/12)

- **La defensa se hizo.** El tribunal observó que **todo debe estar desplegado** y aún pueden revisarlo.
  Es la brecha P1 #9 (ningún RF, tarea ni sprint cubría el despliegue). Siguiente trabajo: `005-despliegue`.
- Estado verificado: backend 243 passed / 1 skipped, frontend 62, `audit:sdd` 39 RF / 128 tareas / 0 errores.
  PR #43 con todo lo de la rama; árbol limpio.
- Bedrock operativo (P0 #1 resuelto). Guarda de contradicción afinada (falso positivo con "36 % victoria local").
- Demo reproducible: `python -m ml.data.demo_fixture --apply --partido local:visitante[:horas]` (repetible; reprograma
  los que ya tienen predicción). Los kickoffs de demo caducan.
- Sigue pendiente: muestra T022 (N=10) con datos reales, evidencia de quickstarts en ClickUp, retro,
  calibración (P1 #7), cuotas (P1 #10), calendario real (P1 #8), bug de `reindex_rag` (P2).

## Verificación del 14/12 (contra git, tasks.md y tests)

- `tasks.md`: 39+28+26+34 = **127/127** `[x]`; `npm run audit:sdd`: 39 RF, 127 tareas, 0 errores.
- **Sin commit:** backfill T023, optimización de Dixon-Coles y de `features/build.py`, cambios en
  `generate_predictions.py` y este STATE.md. Último commit: `b85a717` (solo RF-010 + alias).
- **Rama `data/5-ligas-reales` no existe en el remoto** → P0 #6 sigue abierto (falta push + PR).
- **Tests:** tras B10 (base `playbook_test` aislada), 224 passed / 1 skipped. Antes fallaban 3 —
  `test_persist.py` (2) y `test_backfill_predictions.py` (1). Causa: esperan base vacía y hay
  109 equipos reales. Es la deuda P2 #12, no un bug del código. Sin Docker, los tests de
  integración dan `ERROR` de conexión.
- **E2E verificado el 14/12 con Chrome automatizado** (frontend :3000, API :8000, Bedrock real, base con datos reales):
  lista (4 partidos) → ficha (señales + explicación con 5 evidencias enlazadas) → pregunta de seguimiento
  (Bedrock responde) → panel de track record (Premier: 50 partidos, acierto 1X2 46%). 0 errores de consola.
  Bedrock operativo con llaves nuevas (P0 #1 resuelto). Backfill repoblado: 248 predicciones.
- Para la demo hay 4 partidos locales: 3 de la Premier (Arsenal-City, Liverpool-Chelsea, United-Tottenham, con
  evidencia del Guardian ingestada por RSS) y AC Milan-Atalanta (sin evidencia: el RSS es solo Premier).
  Los fixtures se crearon con un script temporal; no están en el repo. Kickoffs a +10/14/18 h: caducan.
- **Frontend corregido (sin commit):** respuestas en markdown renderizadas (`components/Markdown.tsx`,
  react-markdown + remark-gfm, sin HTML crudo), nombres de equipo legibles (`lib/format.ts`; el slug sigue en
  la API, P2 #16), "versiones". Añadido `vitest.config.mts` (alias `@` y jsx). 58 pruebas, lint y tsc limpios.
- **Bug nuevo (P2):** `reindex_rag` falla con "Event loop is closed" (dos `asyncio.run` con el engine compartido).
  `ingest_news` por separado funciona.
- **Pulido de UI/UX (14/12):** barra 1X2 proporcional (antes eran tercios), líder según el % redondeado que ve
  el usuario, "Confianza baja", ficha sin hueco, skeletons oscuros, entradas escalonadas y feedback al pulsar
  (respeta `prefers-reduced-motion`), evidencia con icono de enlace, 6 eyebrows redundantes fuera, día del
  partido en vez de 01/02, 0 desbordes a 390 px. 62 pruebas frontend. Ver `frontend/lib/format.ts`.
- Pendiente: la explicación inicial sale a menudo como plantilla genérica (parece el fallback de groundedness).

Para Rodrigo (Product Owner / Scrum Master). Verificado contra el código de `develop` + rama
`data/5-ligas-reales`, contra el sistema levantado en local y contra la Definition of Sprint Done de
`docs/scrum/sprint-0X.md`. No contra ClickUp (fuente oficial de avance, `docs/team-charter.md` §2).
Repo público: aquí no va nada sensible.

## Estado

Sprints 1-8 cerrados en el calendario. `tasks.md`: 127/127 marcadas (incluye la nueva T023 de 003).
Pero la DoD de los sprints **no** se cumplía del Sprint 4 en adelante, porque todo corría sobre 84
partidos sintéticos de una sola liga y Bedrock no respondía. El 24-25/11 se cerró la brecha de datos.

| Sprint | DoD | Estado al 25/11 |
|---|---|---|
| 1-3 | Stack, contratos, núcleo ML/RAG | ✅ |
| 4 | Predicción de punta a punta + explicación vía Bedrock | ⚠️ predicción ✅; explicación da 503 (Bedrock) |
| 5 | Ficha con señales **y** explicación con evidencia | ❌ falta la explicación (Bedrock) |
| 6 | Track record con datos reales de partidos jugados | ✅ desde el 25/11 (backfill, T023) |
| 7 | Recorrido completo con datos reales de las 5 ligas | ⚠️ datos y panel ✅; falta explicación |
| 8 | Quickstarts sin fallos + evidencia en ClickUp + ensayo | ⚠️ falta quickstart 002, evidencia y ensayo |

## Hecho el 24-25/11 (rama `data/5-ligas-reales`)

- **Datos reales:** 8 908 partidos (5 ligas, temporadas 21/22 a 25/26) en `backend/ml/data/raw/`
  (ignorado por git). Fuente: espejo `github.com/datasets/football-datasets` de Football-Data.co.uk
  (el sitio original lo bloquea el proxy de la máquina de Rodrigo). **No trae columnas de cuotas.**
  `equipo_alias.csv`: 20 → 132 clubes. Los 84 partidos de `docs/scrum/Auditorias/notebooks/` eran
  sintéticos (lo dice `baseline_demo.py`); la base local se reinició sin ellos.
- **Bug RF-010 de 001** (lo tapaban los datos sintéticos): Dixon-Coles daba `KeyError` con un equipo
  ausente del entrenamiento (recién ascendido, p. ej. Sunderland 25/26) y `backend/ml/ensemble/generate.py`
  descartaba esos partidos en silencio. Ahora entran con fuerza promedio de la liga (Dixon-Coles) y
  NaN en las features de fuerza (XGBoost). TDD: 2 pruebas nuevas.
- **Rendimiento** (sin cambiar resultados, verificado contra la versión anterior):
  - `backend/ml/models/dixon_coles/train.py`: verosimilitud vectorizada con numpy. 1 520 partidos: 52 s → <0,1 s;
    8 908 partidos y 112 equipos: 1,1 s. Misma NLL hasta 1e-13.
  - `backend/ml/features/build.py`: índice por equipo y pareja en vez de recorrer todo por partido.
    8 908 partidos: ~35 s → 0,3 s. Salida idéntica, incluso con empates de kickoff.
  - Sin esto, `generate_predictions` con el histórico real no terminaba dentro del `timeout=120`.
- **T023 (003) — backfill del track record:** `python -m workers.tasks.backfill_predictions <desde> <hasta>`.
  Semana ISO por semana, entrena solo con partidos anteriores (sin fuga temporal), versión
  `backtest-<corte>-<hash>`, `generado_en` real. Reutiliza `persistir_predicciones` (extraída de
  `generate_predictions.py` sin cambiar su comportamiento). 20/04-25/05/2026: 248 predicciones en
  ~7,5 min; el panel queda con datos en las 5 ligas.

### Resultados con datos reales (para la defensa)

Baseline Premier League, 1 520 entrenamiento / 380 validación, w = 0.2. Log-loss (menor es mejor):

| Mercado | Dixon-Coles | XGBoost | Ensamble | Azar |
|---|---|---|---|---|
| 1X2 | 1.04 | 1.05 | 1.04 | 1.099 |
| O/U 2.5 | 0.69 | 0.69 | 0.69 | 0.693 |
| BTTS | 0.68 | 0.70 | 0.68 | 0.693 |

1X2 aprende algo; O/U no supera al azar y BTTS apenas; XGBoost no aporta sobre Dixon-Coles con este
feature set. Las cifras de antes (1.15 / 0.82 / 0.69) eran sobre 20 partidos sintéticos: no comparables.

Track record (backfill, ventana 50): acierto 1X2 entre 0.41 y 0.47 por liga, log-loss 1X2 1.03-1.09.

## Backlog y pendientes

Clasificación: **[Datos/Ops]** no cambia ningún spec · **[Tarea]** tarea nueva dentro de un spec
existente (cubre un RF que ya está escrito) · **[Spec]** requiere spec nuevo o cambiar uno (Art. VII:
el alcance se cambia en el spec primero).

### P0 — bloquean la defensa
| # | Qué | Tipo | Dueño |
|---|---|---|---|
| 1 | Credenciales AWS Bedrock válidas → `/explanation` responde (hoy 503) | Datos/Ops | Rodrigo |
| 2 | Rehacer la muestra T022 (N=10) con datos reales — la de 26/10 y la de `a33aeff` quedaron en la base borrada | Datos/Ops | Rodrigo |
| 3 | Evidencia de los 4 quickstarts en ClickUp (capturas JSON y frontend) | Datos/Ops | Equipo |
| 4 | Retro con la tabla de `docs/scrum/review-final-sprint-08.md` (declarar que la rama `qa` del charter nunca existió) | — | Equipo |
| 5 | Ensayo de la demo de 6-8 min. El fixture de demo ahora sale de cualquier liga (hoy: AC Milan vs Atalanta) | — | Octavio |
| 6 | PR de `data/5-ligas-reales` a `develop` + push de `39a52b1`/`a33aeff` | — | Rodrigo |

### P1 — brechas contra los specs
| # | Qué | Spec/RF | Tipo |
|---|---|---|---|
| 7 | **Calibración nunca se persiste.** `construir_tabla_calibracion` existe y tiene pruebas, pero ningún job la llama: `CalibraciónHistórica` queda vacía y la confianza es siempre "baja". Además se busca por `version_modelo`, que cambia en cada reentrenamiento (`ensemble-<fecha>-<hash>`), así que nunca coincidiría. Falta el "job de backtesting" que menciona `calibracion_historica.py`. Con T023 ya hay predicciones y evaluaciones para alimentarlo | 001 RF-005/005b | Tarea (+ decisión: calibrar por familia de modelo, no por versión exacta → ADR) |
| 8 | **No hay fuente de partidos próximos reales.** Nada carga el calendario: la lista de próximos solo tiene el fixture de demo. `project_spec.md` §6 nombra API-Football / football-data.org como fuente operativa, pero ninguna tarea la implementa | 001 RF-001/RF-007, 004 RF-001 | Tarea (ingesta de fixtures + job Celery) |
| 9 | **Despliegue operativo.** Está en el product goal, en `project_spec.md` (Vercel + Railway/Render) y es la "Entrada" de 004, pero **ningún RF ni tarea ni sprint** lo cubre | product goal | Spec nuevo `005-despliegue` (RNF de disponibilidad, secretos, migraciones, worker + beat, costos) |
| 10 | Baseline de mercado sin cuotas: el espejo no trae B365 y no hay loader de `CuotaMercado` (`avg_market_log_loss` queda `null`) | 003 RF-004 | Tarea (loader de cuotas desde los CSV originales de Football-Data) |
| 11 | La guía de demo levanta solo el worker: sin **Celery beat** no corren los jobs programados (predicción, track record diario, RAG) | 003 RF-008, RNF-002 | Datos/Ops (quickstart) |

### P2 — calidad y deuda
| # | Qué | Tipo |
|---|---|---|
| 12 | ✅ Resuelto el 14/12 (B10 de 001): la suite corre en `<base>_test`, se crea y migra sola. 224 passed, 1 skipped | Tarea (B10 de 001) |
| 13 | Track record sin partidos devolvía `hit_rate`/`brier`/`log_loss` en 0 en vez de `null` (un log-loss 0 se lee "perfecto") | Tarea (003) |
| 14 | Avisos masivos `y_prob values do not sum to one` de sklearn (redondeo de XGBoost) | Tarea (001) |
| 15 | Con datos reales O/U y BTTS no superan al azar y XGBoost no aporta: features de goles/fuerza no alcanzan. Mejorar el modelo es iteración posterior (no hay meta de precisión: CE-003 de 001) | Spec (iteración posterior) |
| 16 | `Equipo.nombre` guarda el slug (`ac-milan`) y la API lo devuelve como nombre | Tarea (001) |
| 17 | `CLAUDE.md` §8 desactualizado; reaplicar el stash de graphify | Datos/Ops |
| 18 | Limpieza local: volúmenes Docker anónimos, worktrees `pb-t022`, `pb-alias`, `pb-audit` | Datos/Ops |

## Cómo reproducir los datos reales

```powershell
docker compose -f infra/docker-compose.yml up -d postgres redis
cd backend
.venv\Scripts\python.exe -m alembic upgrade heads
Get-ChildItem ml\data\raw\*.csv | ForEach-Object {
  .venv\Scripts\python.exe -m ml.data.cargar $_.FullName ($_.BaseName -replace '_\d{4}$','')
}
.venv\Scripts\python.exe -m workers.tasks.backfill_predictions 2026-04-20 2026-05-25
# luego el job diario de track record (update_track_record) y el fixture de demo
```

## Decisiones
- Solo `specs/*/tasks.md` se marca `[x]`.
- Reparto vigente (26/10): Rodrigo PO/SM; Octavio Backend-core. El charter aún dice otra cosa.
- Equipo sin historial → fuerza promedio de la liga (aproximación: un ascendido suele ser más débil);
  lo marca `low_data_warning`.
- Predicciones reconstruidas se identifican como `backtest-*` y nunca se presentan como hechas en vivo.
