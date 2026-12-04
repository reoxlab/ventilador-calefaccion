"""Comprueba el contenedor y las pistas del MP4 final."""

import json
from pathlib import Path
import subprocess

RAIZ = Path(__file__).resolve().parents[1]


def test_video():
    """Exige un MP4 final de 40 a 50 s, 1080 × 1920 px, 30 fps y pista de audio."""
    salida = RAIZ / "out/ventilador-calefaccion-9x16.mp4"
    assert salida.is_file()
    comando = ["ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", str(salida)]
    datos = json.loads(subprocess.check_output(comando))
    assert 40 <= float(datos["format"]["duration"]) <= 50
    video, = [pista for pista in datos["streams"] if pista["codec_type"] == "video"]
    assert (video["width"], video["height"], video["avg_frame_rate"]) == (1080, 1920, "30/1")
    assert any(pista["codec_type"] == "audio" for pista in datos["streams"])
