"""Verifica los registros de producción OpenFOAM y los resultados exportados."""

import csv
import gzip
from pathlib import Path
import re

import numpy as np
import pytest

RAIZ = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize("nombre", ["sin-ventilador", "con-ventilador"])
def test_caso(nombre):
    """Verifica registros del solver (runs/ o logs/), mallas, series CSV y rejillas NPZ."""
    caso = RAIZ / "openfoam/runs" / nombre
    if caso.is_dir():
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
    else:
        carpeta_logs = RAIZ / "openfoam/logs" / nombre
        assert (carpeta_logs / "log.blockMesh").is_file()
        assert "Mesh OK" in (carpeta_logs / "log.checkMesh").read_text()
        with gzip.open(carpeta_logs / "log.solver.gz", "rt") as gz:
            log = gz.read()

    assert re.findall(r"^Time = ([0-9.]+)s$", log, re.M)[-1] == "300"
    assert log.rstrip().endswith("End")

    with (RAIZ / f"resultados/history_{nombre}.csv").open(newline="") as archivo:
        assert [float(fila["tiempo_s"]) for fila in csv.DictReader(archivo)] == list(range(0, 301, 5))

    with np.load(RAIZ / f"resultados/campos_{nombre}.npz") as npz:
        assert len(npz["x"]) == 80 and len(npz["z"]) == 70 and len(npz["t"]) == 61
        assert np.isfinite(npz["T"]).all() and np.isfinite(npz["U"]).all()
