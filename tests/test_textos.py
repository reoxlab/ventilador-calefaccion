"""Verifica el uso de la escala térmica del proyecto en código y textos."""

import os
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]


def test_unidades_en_textos():
    """Busca unidades excluidas en cada archivo Python, Markdown o TXT del proyecto."""
    prohibidas = (chr(176) + "F", "Fahren" + "heit")
    exclusiones = {".git", ".venv", "__pycache__", ".pytest_cache", ".agents", ".aws", ".codex"}
    for carpeta, dirs, archivos in os.walk(RAIZ):
        dirs[:] = sorted(set(dirs) - exclusiones)
        for nombre in archivos:
            ruta = Path(carpeta) / nombre
            if ruta.suffix in {".py", ".md", ".txt"}:
                assert not any(unidad in ruta.read_text() for unidad in prohibidas), ruta.relative_to(RAIZ)
