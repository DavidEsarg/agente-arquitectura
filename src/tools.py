"""Herramienta de cálculo de disponibilidad compuesta.

Serie:    A = A1 * A2 * ... * An          (todos deben funcionar)
Paralelo: A = 1 - (1-A1)*(1-A2)*...*(1-An) (falla solo si fallan todos)
"""

MINUTOS_ANIO = 365 * 24 * 60  # 525600
MAX_PROFUNDIDAD = 10


def _normalizar(valor):
    """Acepta 0.999 (fracción) o 99.9 (porcentaje). Devuelve una fracción entre 0 y 1."""
    if isinstance(valor, bool) or not isinstance(valor, (int, float)):
        raise ValueError(f"La disponibilidad debe ser un número, recibí: {valor!r}")
    if 1 < valor <= 100:
        valor = valor / 100
    if not 0 < valor <= 1:
        raise ValueError(
            f"La disponibilidad {valor} no es válida: debe estar entre 0 y 1 "
            "(o entre 0 y 100 si es porcentaje)"
        )
    return float(valor)


def _calcular(nodo, profundidad=0):
    if profundidad > MAX_PROFUNDIDAD:
        raise ValueError(f"La estructura es demasiado profunda (máximo {MAX_PROFUNDIDAD} niveles)")
    if isinstance(nodo, dict):
        tipo = nodo.get("tipo")
        componentes = nodo.get("componentes")
        if tipo not in ("serie", "paralelo"):
            raise ValueError(f"Tipo desconocido: {tipo!r}. Usa 'serie' o 'paralelo'")
        if not isinstance(componentes, list) or len(componentes) == 0:
            raise ValueError("'componentes' debe ser una lista con al menos un elemento")
        valores = [_calcular(c, profundidad + 1) for c in componentes]
        if tipo == "serie":
            resultado = 1.0
            for v in valores:
                resultado *= v
            return resultado
        prob_fallo = 1.0
        for v in valores:
            prob_fallo *= (1 - v)
        return 1 - prob_fallo
    return _normalizar(nodo)


def calcular_disponibilidad(estructura):
    """Calcula la disponibilidad de una estructura de componentes en serie y paralelo.

    Devuelve siempre un diccionario: {"ok": True, ...} o {"ok": False, "error": "..."}.
    """
    try:
        a = _calcular(estructura)
    except ValueError as e:
        return {"ok": False, "error": str(e)}
    return {
        "ok": True,
        "disponibilidad": a,
        "porcentaje": round(a * 100, 5),
        "caida_minutos_anio": round((1 - a) * MINUTOS_ANIO, 2),
        "caida_horas_anio": round((1 - a) * MINUTOS_ANIO / 60, 2),
    }