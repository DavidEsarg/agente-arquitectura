import pytest
from src.clasificador import clasificar


@pytest.mark.parametrize("pregunta, tipo, accion", [
    ("Calcula la disponibilidad de 3 servicios al 99.9% en serie", "calculo", "herramienta"),
    ("¿Cuánto es la disponibilidad de dos réplicas de 99,5 % en paralelo?", "calculo", "herramienta"),
    ("Hola", "saludo", "directo"),
    ("¡Gracias!", "saludo", "directo"),
    ("¿Qué es el patrón circuit breaker?", "conceptual", "rag"),
    ("Explícame qué es un presupuesto de errores", "conceptual", "rag"),
    ("¿Cuándo conviene una arquitectura de microkernel?", "seleccion", "rag"),
    ("¿Qué estilo debería usar para un sistema con plugins?", "seleccion", "rag"),
    ("¿Cuáles son las ventajas y desventajas de microservicios?", "compromisos", "rag"),
    ("Diferencia entre monolito y microservicios", "compromisos", "rag"),
])
def test_clasificacion_esperada(pregunta, tipo, accion):
    r = clasificar(pregunta)
    assert r["tipo"] == tipo
    assert r["accion"] == accion


def test_disponibilidad_sin_numeros_no_es_calculo():
    r = clasificar("¿Qué es la disponibilidad en serie?")
    assert r["accion"] == "rag"


def test_hola_con_pregunta_no_es_saludo():
    r = clasificar("Hola, ¿qué es CQRS?")
    assert r["tipo"] == "conceptual"


def test_resultado_incluye_regla_y_razon():
    r = clasificar("algo sin sentido")
    assert r["regla"] == "R6_por_defecto"
    assert r["razon"]


def test_pregunta_conceptual_con_numero_no_es_calculo():
    # Caso real de decisión incorrecta (v1 la enviaba a la herramienta)
    r = clasificar("¿Qué significa una disponibilidad del 99.9%?")
    assert r["tipo"] == "conceptual" and r["accion"] == "rag"
    r2 = clasificar("¿Qué es un SLA de 99.9% de disponibilidad?")
    assert r2["accion"] == "rag"