"""Verifica los casos generados, los registros del solver y sus series."""

import csv
from pathlib import Path
import re

import pytest

RAIZ = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize("nombre", ["sin-ventilador", "con-ventilador"])
def test_caso(nombre):
    """Verifica archivos, malla, final del solver y todas las muestras de 0 a 300 s para nombre."""
    caso = RAIZ / "openfoam/runs" / nombre
    archivos = [
        "system/blockMeshDict", "system/controlDict", "system/fvSchemes",
        "system/fvSolution", "system/decomposeParDict", "system/topoSetDict",
        "constant/g", "constant/physicalProperties", "constant/momentumTransport",
        "constant/thermophysicalTransport", "constant/fvModels", "log.blockMesh",
        "0/T", "0/U", "0/p", "0/p_rgh", "0/k", "0/epsilon", "0/nut", "0/alphat",
    ]
    if nombre == "con-ventilador":
        archivos += ["system/fvConstraints"]
    assert all((caso / archivo).is_file() for archivo in archivos)
    assert "Mesh OK" in (caso / "log.checkMesh").read_text()
    log = (caso / "log.solver").read_text()
    assert re.findall(r"^Time = ([0-9.]+)s$", log, re.M)[-1] == "300"
    assert log.rstrip().endswith("End")
    with (RAIZ / f"resultados/history_{nombre}.csv").open(newline="") as archivo:
        assert [float(fila["tiempo_s"]) for fila in csv.DictReader(archivo)] == list(range(0, 301, 5))
