import pytest
from src.tools import calcular_disponibilidad


def test_serie_tres_componentes():
    r = calcular_disponibilidad({"tipo": "serie", "componentes": [0.999, 0.999, 0.999]})
    assert r["ok"] is True
    assert r["porcentaje"] == pytest.approx(99.7003, abs=1e-4)
    assert r["caida_horas_anio"] == pytest.approx(26.25, abs=0.1)


def test_paralelo_dos_componentes():
    r = calcular_disponibilidad({"tipo": "paralelo", "componentes": [0.99, 0.99]})
    assert r["porcentaje"] == pytest.approx(99.99, abs=1e-4)
    assert r["caida_minutos_anio"] == pytest.approx(52.56, abs=0.01)


def test_mixto_serie_con_paralelo_anidado():
    r = calcular_disponibilidad(
        {"tipo": "serie", "componentes": [0.999, {"tipo": "paralelo", "componentes": [0.99, 0.99]}]}
    )
    assert r["porcentaje"] == pytest.approx(99.89001, abs=1e-4)


def test_acepta_porcentajes():
    r = calcular_disponibilidad({"tipo": "serie", "componentes": [99.9, 99.9]})
    assert r["porcentaje"] == pytest.approx(99.8001, abs=1e-4)


def test_un_solo_componente():
    assert calcular_disponibilidad(0.95)["porcentaje"] == pytest.approx(95.0)


@pytest.mark.parametrize("entrada", [
    {"tipo": "serie", "componentes": []},
    {"tipo": "serie", "componentes": [101, 0.9]},
    {"tipo": "serie", "componentes": [-0.2]},
    {"tipo": "serie", "componentes": ["alto"]},
    {"tipo": "serie", "componentes": [True]},
    {"tipo": "mixto", "componentes": [0.9]},
    {"tipo": "serie"},
    "texto",
    None,
])
def test_entradas_invalidas_devuelven_error(entrada):
    r = calcular_disponibilidad(entrada)
    assert r["ok"] is False
    assert r["error"]


def test_profundidad_excesiva():
    nodo = 0.99
    for _ in range(15):
        nodo = {"tipo": "serie", "componentes": [nodo]}
    assert calcular_disponibilidad(nodo)["ok"] is False
    
 
def test_disponibilidad_cero_serie():
    r = calcular_disponibilidad({
        "tipo": "serie",
        "componentes": [0, 0.99]
    })
    assert r["ok"] is True
    assert r["porcentaje"] == 0


def test_disponibilidad_cero_paralelo():
    r = calcular_disponibilidad({
        "tipo": "paralelo",
        "componentes": [0, 0.99]
    })
    assert r["ok"] is True
    assert r["porcentaje"] == pytest.approx(99)


def test_disponibilidad_perfecta():
    r = calcular_disponibilidad({
        "tipo": "paralelo",
        "componentes": [1, 0.99]
    })
    assert r["ok"] is True
    assert r["porcentaje"] == 100
    assert r["caida_minutos_anio"] == 0
