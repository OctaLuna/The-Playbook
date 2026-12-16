"""Parser del calendario de la temporada (006, RF-002/RF-006).

Formato de la fuente (openfootball): `▪ Matchday N`, línea de fecha (`Sat Aug 15 2026`, y
en las siguientes sin año) y línea de partido (`19:30  Local  v  Visitante  [m-n (m-n)]`).
La hora es la local del país de la liga; si la línea no la trae se usa 15:00 local
(convención de `ml.data.loader`) y el registro lo marca.

Nunca lee cuotas (Art. V): la fuente no las trae.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import UTC, datetime
from zoneinfo import ZoneInfo

from app.models.partido import Liga
from ml.data.loader import _HORA_KICKOFF_CONVENCIONAL, _ZONA_HORARIA_POR_LIGA

_MESES = {
    mes: numero
    for numero, mes in enumerate(
        ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"),
        start=1,
    )
}
_FECHA = re.compile(
    r"^\s+(?:Mon|Tue|Wed|Thu|Fri|Sat|Sun)\s+([A-Z][a-z]{2})\s+(\d{1,2})(?:\s+(\d{4}))?\s*$"
)
_PARTIDO = re.compile(
    r"^\s+(?:(?P<hora>\d{1,2})[:.](?P<minuto>\d{2})\s+)?"
    r"(?P<local>\S.*?)\s+v\s+(?P<visitante>\S.*?)"
    r"(?:\s+(?P<gl>\d+)-(?P<gv>\d+)(?:\s+\(\d+-\d+\))?)?\s*$"
)
# La temporada europea arranca en julio/agosto y termina antes de julio.
_PRIMER_MES_DE_TEMPORADA = 7


@dataclass(frozen=True)
class RegistroCalendario:
    """Un partido del calendario: programado (sin goles) o ya jugado (con marcador)."""

    fecha_kickoff: datetime
    equipo_local_raw: str
    equipo_visitante_raw: str
    goles_local: int | None
    goles_visitante: int | None
    hora_convencional: bool


def parsear_calendario(texto: str, liga: Liga, anio_inicio: int) -> list[RegistroCalendario]:
    """Convierte el texto del calendario en registros con kickoff en UTC."""
    zona = ZoneInfo(_ZONA_HORARIA_POR_LIGA[liga])
    registros: list[RegistroCalendario] = []
    fecha: tuple[int, int, int] | None = None

    for linea in texto.splitlines():
        coincidencia_fecha = _FECHA.match(linea)
        if coincidencia_fecha:
            mes = _MESES[coincidencia_fecha.group(1)]
            dia = int(coincidencia_fecha.group(2))
            anio = anio_inicio if mes >= _PRIMER_MES_DE_TEMPORADA else anio_inicio + 1
            fecha = (anio, mes, dia)
            continue

        coincidencia = _PARTIDO.match(linea)
        if not coincidencia or fecha is None or linea.lstrip().startswith(("#", "▪", "=")):
            continue

        convencional = coincidencia.group("hora") is None
        hora, minuto = (
            _HORA_KICKOFF_CONVENCIONAL
            if convencional
            else (int(coincidencia.group("hora")), int(coincidencia.group("minuto")))
        )
        kickoff = datetime(*fecha, hora, minuto, tzinfo=zona).astimezone(UTC)
        goles_local = coincidencia.group("gl")
        goles_visitante = coincidencia.group("gv")
        registros.append(
            RegistroCalendario(
                fecha_kickoff=kickoff,
                equipo_local_raw=coincidencia.group("local"),
                equipo_visitante_raw=coincidencia.group("visitante"),
                goles_local=int(goles_local) if goles_local is not None else None,
                goles_visitante=int(goles_visitante) if goles_visitante is not None else None,
                hora_convencional=convencional,
            )
        )
    return registros
