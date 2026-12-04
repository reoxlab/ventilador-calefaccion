"""Compara la simulación a 300 s con los intervalos leídos del reel."""

import json
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize(("caso", "bajo", "alto"), [
    ("sin-ventilador", 17, 18),
    ("con-ventilador", 20, 21),
    ("diferencia", 3, 4),
])
def test_calibracion(caso, bajo, alto):
    """Exige para caso una distancia máxima de 1 °C al intervalo [bajo, alto] del reel."""
    resumen = json.loads((RAIZ / "resultados/resumen.json").read_text())
    valor = resumen["diferencia_300_C"] if caso == "diferencia" else resumen["T_tobillos_C"][caso]["300"]
    assert bajo-1 <= valor <= alto+1, f"{caso}: {valor:.3f} °C frente a [{bajo}, {alto}] °C"
