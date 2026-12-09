"""Verifica los números medidos a 300 s y las desviaciones documentadas frente al reel."""

import json
from pathlib import Path

import numpy as np
import pytest

RAIZ = Path(__file__).resolve().parents[1]


def test_valores_medidos_no_cambian():
    """Los valores medidos a 0,10 m tras 300 s coinciden exactamente con el SPEC."""
    resumen = json.loads((RAIZ / "resultados/resumen.json").read_text())
    t_sin = resumen["T_tobillos_C"]["sin-ventilador"]["300"]
    t_con = resumen["T_tobillos_C"]["con-ventilador"]["300"]
    dif = resumen["diferencia_300_C"]
    assert round(t_sin, 2) == 16.11
    assert round(t_con, 2) == 22.38
    assert round(dif, 2) == 6.27
    assert round(resumen["malla_gruesa_menos_base_300_C"], 2) == 0.89
    assert t_con > t_sin

    # Ambos cuartos parten de 16 °C en t = 0 s.
    for nombre in ("sin-ventilador", "con-ventilador"):
        with np.load(RAIZ / f"resultados/campos_{nombre}.npz") as npz:
            assert np.allclose(npz["T"][0], 16.0, atol=1e-4)


@pytest.mark.parametrize(("caso", "bajo", "alto", "desv_esperada"), [
    ("sin-ventilador", 17, 18, -0.89),
    ("con-ventilador", 20, 21, 1.38),
    ("diferencia", 3, 4, 2.27),
])
def test_calibracion_documentada_frente_a_reel(caso, bajo, alto, desv_esperada):
    """Comprueba la desviación con signo frente al reel documentada en docs/verificacion.md."""
    resumen = json.loads((RAIZ / "resultados/resumen.json").read_text())
    valor = resumen["diferencia_300_C"] if caso == "diferencia" else resumen["T_tobillos_C"][caso]["300"]
    if valor < bajo:
        desviacion = valor - bajo
    elif valor > alto:
        desviacion = valor - alto
    else:
        desviacion = 0.0
    assert abs(round(desviacion, 2) - desv_esperada) <= 0.01
