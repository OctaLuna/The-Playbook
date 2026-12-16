# Contrato operativo: Ingesta de datos reales vigentes

**Basado en:** `specs/006-datos-reales-vigentes/spec.md` y `plan.md`. No cambia ningún endpoint de producto.

## 1. Fuentes

| Dato | Fuente | Formato | Hora |
|---|---|---|---|
| Resultados de la temporada | `https://www.football-data.co.uk/mmz4281/2627/{E0,SP1,I1,D1,F1}.csv` | CSV con `Date` (dd/mm/yyyy), `Time`, `HomeTeam`, `AwayTeam`, `FTHG`, `FTAG` | Reino Unido |
| Calendario de la temporada | `https://raw.githubusercontent.com/openfootball/<repo>/master/2026-27/<archivo>.txt` | Texto: `▪ Matchday N`, línea de fecha (`Sat Aug 22`), línea de partido (`15:00  Local  v  Visitante  [m-n (m-n)]`) | Local del país de la liga |

| Liga | Código de resultados | Calendario |
|---|---|---|
| Premier League | `E0` | `england/2026-27/1-premierleague.txt` |
| LaLiga | `SP1` | `espana/2026-27/1-liga.txt` |
| Serie A | `I1` | `italy/2026-27/1-seriea.txt` |
| Bundesliga | `D1` | `deutschland/2026-27/1-bundesliga.txt` |
| Ligue 1 | `F1` | **No disponible** (RF-010) |

La temporada en curso es un parámetro (`TEMPORADA=2026-27`), no una constante del código: al empezar la siguiente se cambia la configuración.

## 2. Tarea periódica

| Atributo | Valor |
|---|---|
| Nombre | `workers.tasks.ingest_football_data.ingest_football_data` |
| Planificación | cada 6 horas (`crontab(minute=5, hour="*/6")`) |
| Proceso | worker de Celery; **nunca** el proceso HTTP (RNF-003) |
| Tiempo máximo por descarga | 20 s |
| Resultado | `{"<liga>": {"creados": n, "actualizados": n, "sin_cambios": n}, ...}` más la lista de ligas omitidas o fallidas con su motivo |

Reglas:
- Cada liga se procesa en su **propia transacción**; el fallo de una no afecta a las demás.
- Si la descarga falla, devuelve un código de estado de error o el contenido no tiene la forma esperada (sin la fila de encabezado o con cero filas), la liga se omite y se registra el motivo. No se escribe nada de esa liga.
- Si algún nombre de equipo no tiene alias, no se escribe nada de esa liga y se registran **todos** los nombres faltantes.

## 3. Comando manual

Desde el contenedor del worker o `backend/`:

```bash
python -m ml.data.ingesta --temporada 2026-27            # todas las ligas
python -m ml.data.ingesta --temporada 2026-27 --liga premier_league
python -m ml.data.ingesta --temporada 2026-27 --solo-verificar   # no escribe; reporta alias faltantes
```

Código de salida `0` si todas las ligas con fuente se procesaron; `1` si alguna falló o tiene alias faltantes.

## 4. Política de alias

`backend/ml/data/equipo_alias.csv` es la única fuente de equivalencias (`alias, equipo_id, liga`). Esta feature agrega:
- los nombres con que openfootball llama a los 80 equipos de las cuatro ligas con calendario;
- los equipos recién ascendidos de 2026/27 que Football-Data trae y el archivo aún no conoce.

Nunca se infiere un equipo por similitud de nombres.

## 5. Generación de predicciones

`VENTANA_PREDICCION` pasa de 24 horas a 7 días: toda la lista de próximos partidos de la semana tiene predicción, calculada solo con partidos jugados antes de su inicio.
