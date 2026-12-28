import pytest

from app.services.proximity import Cercano, dentro_del_radio


def test_descarta_lo_que_queda_fuera_del_radio():
    cercanos = [Cercano("dentro", 499.9), Cercano("fuera", 500.1)]

    assert dentro_del_radio(cercanos, 500) == [Cercano("dentro", 499.9)]


def test_incluye_lo_que_esta_exactamente_en_el_limite():
    assert dentro_del_radio([Cercano("limite", 500.0)], 500) == [Cercano("limite", 500.0)]


def test_ordena_de_mas_cerca_a_mas_lejos():
    cercanos = [Cercano("c", 300.0), Cercano("a", 10.0), Cercano("b", 200.0)]

    assert [c.elemento for c in dentro_del_radio(cercanos, 500)] == ["a", "b", "c"]


def test_a_igual_distancia_conserva_el_orden_de_entrada():
    cercanos = [Cercano("primero", 100.0), Cercano("segundo", 100.0)]

    assert [c.elemento for c in dentro_del_radio(cercanos, 500)] == ["primero", "segundo"]


def test_sin_elementos_devuelve_lista_vacia():
    assert dentro_del_radio([], 500) == []


@pytest.mark.parametrize("radio", [0, -1, float("nan"), float("inf")])
def test_rechaza_radios_no_validos(radio):
    with pytest.raises(ValueError, match="radio"):
        dentro_del_radio([], radio)
