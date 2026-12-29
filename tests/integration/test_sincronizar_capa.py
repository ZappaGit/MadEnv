from datetime import UTC, datetime

import pytest
from sqlalchemy import select

from app.capas import Capa, Registro
from app.models import Equipamiento
from app.repositories.equipamientos import (
    ImportacionSospechosa,
    buscar_en_radio,
    capas_con_datos,
    sincronizar_capa,
)

CAPA = Capa(
    id="prueba", categoria="educacion", fuente="Fuente", licencia="CC BY 4.0", url="https://x.test"
)
DIA_1 = datetime(2026, 1, 1, tzinfo=UTC)
DIA_2 = datetime(2026, 2, 1, tzinfo=UTC)
A = Registro("a", "Colegio A", 40.4169, -3.7035)
B = Registro("b", "Colegio B", 40.4179, -3.7035)


def filas(sesion):
    sesion.expire_all()
    return {
        e.id_externo: e for e in sesion.scalars(select(Equipamiento).order_by(Equipamiento.id))
    }


def test_carga_los_registros_con_su_trazabilidad(sesion):
    resumen = sincronizar_capa(sesion, CAPA, [A, B], DIA_1)

    assert (resumen.recibidos, resumen.retirados) == (2, 0)
    [cercano] = buscar_en_radio(sesion, A.lat, A.lon, 10)
    e = cercano.elemento
    assert (e.nombre, e.categoria, e.fuente, e.licencia, e.descargado_en) == (
        "Colegio A", "educacion", "Fuente", "CC BY 4.0", DIA_1,
    )  # fmt: skip


def test_reimportar_no_duplica_y_actualiza_lo_modificado(sesion):
    sincronizar_capa(sesion, CAPA, [A, B], DIA_1)
    ids = {k: e.id for k, e in filas(sesion).items()}

    movido = Registro("a", "Colegio A renovado", 40.4269, -3.7035)
    sincronizar_capa(sesion, CAPA, [movido, B], DIA_2)

    despues = filas(sesion)
    assert {k: e.id for k, e in despues.items()} == ids
    assert despues["a"].nombre == "Colegio A renovado"
    assert despues["b"].descargado_en == DIA_2
    [cercano] = buscar_en_radio(sesion, 40.4269, -3.7035, 10)
    assert cercano.elemento.id_externo == "a"


def test_retira_lo_que_ya_no_esta_en_la_fuente_sin_tocar_otras_capas(sesion):
    otra = Capa(id="otra", categoria="salud", fuente="F", licencia="L", url="https://x.test")
    sincronizar_capa(sesion, otra, [Registro("b", "Centro de salud", 40.0, -3.0)], DIA_1)
    sincronizar_capa(sesion, CAPA, [A, B], DIA_1)

    resumen = sincronizar_capa(sesion, CAPA, [A], DIA_2)

    assert resumen.retirados == 1
    assert {(e.capa, e.id_externo) for e in sesion.scalars(select(Equipamiento))} == {
        ("prueba", "a"),
        ("otra", "b"),
    }


@pytest.mark.parametrize("recibidos", [0, 4])
def test_una_descarga_vacia_o_incompleta_no_borra_datos(sesion, recibidos):
    registros = [Registro(str(i), f"Colegio {i}", 40.4, -3.7) for i in range(10)]
    sincronizar_capa(sesion, CAPA, registros, DIA_1)

    with pytest.raises(ImportacionSospechosa):
        sincronizar_capa(sesion, CAPA, registros[:recibidos], DIA_2)

    assert len(filas(sesion)) == 10


def test_capas_con_datos(sesion):
    assert capas_con_datos(sesion) == set()
    sincronizar_capa(sesion, CAPA, [A], DIA_1)
    assert capas_con_datos(sesion) == {"prueba"}
