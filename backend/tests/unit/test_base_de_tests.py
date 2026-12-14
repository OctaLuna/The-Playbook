"""Aislamiento de la base de tests (Art. IX, deuda P2 #12 de STATE.md).

Los tests de integración corren contra Postgres real, pero NUNCA contra la base del sistema:
una base con datos reales rompe los tests que esperan una base vacía, y un test mal escrito
podría ensuciar datos reales.
"""

import pytest
from sqlalchemy.engine import make_url

from tests.db_aislada import derivar_url_de_test

URL_SISTEMA = "postgresql+asyncpg://playbook:playbook@localhost:5432/playbook"


def test_deriva_la_base_de_test_agregando_sufijo():
    url = make_url(derivar_url_de_test(URL_SISTEMA))

    assert url.database == "playbook_test"
    assert (url.host, url.port, url.username) == ("localhost", 5432, "playbook")
    assert url.drivername == "postgresql+asyncpg"


def test_no_duplica_el_sufijo_si_la_url_ya_es_de_test():
    url = make_url(derivar_url_de_test("postgresql+asyncpg://u:p@localhost/playbook_test"))

    assert url.database == "playbook_test"


def test_el_override_explicito_tiene_prioridad():
    override = "postgresql+asyncpg://u:p@otro-host:5433/mi_base_test"

    assert derivar_url_de_test(URL_SISTEMA, override=override) == override


def test_rechaza_un_override_que_no_termina_en_test():
    with pytest.raises(ValueError, match="_test"):
        derivar_url_de_test(URL_SISTEMA, override=URL_SISTEMA)
