"""Comprueba el esqueleto maestro v0.2.0, el primer fotograma, la tarjeta y el MP4 final."""

import json
import os
from pathlib import Path
import subprocess
import sys

import numpy as np
import pygame as pg

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "render"))
from video_pygame import (  # noqa: E402
    ALTO, ANCHO, DURACION, FONDO, FPS, MUSICA, PANEL_X, PANEL_Y_INF,
    PANEL_Y_SUP, SALIDA_DEFECTO, SEGMENTOS, TAMANO, T_CAMBIO, T_CONTRASTE,
    T_GANCHO, T_NUCLEO, T_REFERENCIA, T_VEREDICTO, VINO, cargar_datos,
    crear_cabecera_fija, fotograma, numerico,
)


def _lienzo_y_datos():
    """Inicializa pygame sin ventana y carga casos, resumen y cabecera fija."""
    os.environ["SDL_VIDEODRIVER"] = "dummy"
    pg.font.init()
    casos, resumen = cargar_datos()
    lienzo = pg.Surface(TAMANO)
    cabecera = crear_cabecera_fija()
    return lienzo, casos, resumen, cabecera


def test_esqueleto_maestro_y_recursos():
    """Verifica la duración de 45,0 s, los 7 segmentos, resolución y música CC0."""
    assert DURACION == 45
    assert TAMANO == (1080, 1920)
    assert FPS == 30
    assert SEGMENTOS == (3, 7, 10, 4, 12, 6, 3)
    assert sum(SEGMENTOS) == DURACION
    assert (T_GANCHO, T_REFERENCIA, T_CAMBIO, T_NUCLEO,
            T_CONTRASTE, T_VEREDICTO) == (3.0, 10.0, 20.0, 24.0, 36.0, 42.0)
    assert MUSICA.is_file() and MUSICA.name == "heroic-age.mp3"
    assert SALIDA_DEFECTO.name == "ventilador-calefaccion-9x16-v020.mp4"


def test_formato_numerico_espanol():
    """Comprueba el formato con coma decimal española en 1 y 2 decimales."""
    assert numerico(16.105, 2) == "16,11"
    assert numerico(22.378, 2) == "22,38"
    assert numerico(6.273, 2) == "6,27"
    assert numerico(0.1, 1) == "0,1"


def test_primer_fotograma_simulacion_en_movimiento():
    """El fotograma 0 abre con los dos cuartos activos en movimiento, sin portada roja."""
    lienzo, casos, resumen, cabecera = _lienzo_y_datos()
    fotograma(lienzo, 0.0, casos, resumen, cabecera)
    f0 = pg.surfarray.array3d(lienzo).copy()
    fotograma(lienzo, 0.5, casos, resumen, cabecera)
    f1 = pg.surfarray.array3d(lienzo).copy()

    # No hay franja vino de portada; el fondo en la esquina es carbón.
    assert tuple(f0[0, 0]) == tuple(pg.Color(FONDO)[:3])
    # Ambos paneles muestran colores térmicos (no lienzo vacío) desde t=0.
    panel_sup = f0[PANEL_X:PANEL_X + ANCHO, PANEL_Y_SUP:PANEL_Y_SUP + ALTO]
    panel_inf = f0[PANEL_X:PANEL_X + ANCHO, PANEL_Y_INF:PANEL_Y_INF + ALTO]
    assert np.mean(panel_sup.max(axis=2) > 90) > 0.75
    assert np.mean(panel_inf.max(axis=2) > 90) > 0.75
    # Las líneas de corriente y los campos ya cambian entre t=0 y t=0,5 s.
    assert not np.array_equal(f0, f1)


def test_tarjeta_final_solo_en_ultimos_3_segundos():
    """La tarjeta final vino #80001E aparece únicamente en los últimos 3 s [42, 45)."""
    lienzo, casos, resumen, cabecera = _lienzo_y_datos()
    color_fondo = tuple(pg.Color(FONDO)[:3])
    color_vino = tuple(pg.Color(VINO)[:3])

    for instante in (0.0, 5.0, 15.0, 22.0, 30.0, 39.0, 41.9):
        fotograma(lienzo, instante, casos, resumen, cabecera)
        assert lienzo.get_at((0, 0))[:3] == color_fondo

    for instante in (42.0, 43.5, 44.9):
        fotograma(lienzo, instante, casos, resumen, cabecera)
        assert lienzo.get_at((0, 0))[:3] == color_vino


def test_video():
    """Exige un MP4 final de 45,0 s exactos, 1080 × 1920 px, 30 fps, h264 y audio."""
    salida = RAIZ / "out/ventilador-calefaccion-9x16-v020.mp4"
    assert salida.is_file()
    comando = ["ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", str(salida)]
    datos = json.loads(subprocess.check_output(comando))
    assert abs(float(datos["format"]["duration"]) - 45.0) <= 0.1
    video, = [pista for pista in datos["streams"] if pista["codec_type"] == "video"]
    assert video["codec_name"] == "h264"
    assert (video["width"], video["height"], video["avg_frame_rate"]) == (1080, 1920, "30/1")
    assert any(pista["codec_type"] == "audio" for pista in datos["streams"])
