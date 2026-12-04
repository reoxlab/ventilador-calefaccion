#!/usr/bin/env python3
"""Renderiza en Magi la comparación térmica a partir de los cortes de OpenFOAM."""

import argparse
from functools import lru_cache
from io import BytesIO
import json
import os
from pathlib import Path
import socket
import subprocess

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = "1"

from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
import numpy as np
import pygame as pg

RAIZ = Path(__file__).resolve().parents[1]
FUENTE = Path("/home/rixuko/.fonts/Montserrat-Variable.ttf")
TAMANO = (1080, 1920)
FPS = 30
FONDO = "#131315"
VINO = "#80001E"
ORO = "#CCA757"
BLANCO = "#F7F3EC"
ANCHO, ALTO = 648, 567
PALETA = np.array([[24, 64, 132], [51, 136, 193], [111, 187, 212],
                   [223, 210, 130], [242, 147, 67], [203, 64, 40], [130, 28, 36]])


@lru_cache(maxsize=2)
def fuente_estatica(negrita):
    """Devuelve Montserrat con peso 500 o 700 en bytes, para cargarla desde Pygame."""
    with TTFont(FUENTE) as variable:
        instancia = instantiateVariableFont(variable, {"wght": 700 if negrita else 500})
        buffer = BytesIO()
        instancia.save(buffer)
    return buffer.getvalue()


@lru_cache(maxsize=None)
def fuente(tamano, negrita):
    """Carga Montserrat en tamano de píxeles y devuelve una fuente con negrita opcional."""
    return pg.font.Font(BytesIO(fuente_estatica(negrita)), tamano)


def texto(lienzo, cadena, xy, tamano, color=BLANCO, negrita=False, centrado=False):
    """Dibuja cadena en lienzo en xy, con tamaño en píxeles y anclaje superior. No devuelve valor."""
    imagen = fuente(tamano, negrita).render(cadena, True, color)
    ancla = imagen.get_rect(midtop=xy) if centrado else imagen.get_rect(topleft=xy)
    if not lienzo.get_rect().contains(ancla):
        raise ValueError(f"Texto fuera del lienzo: {cadena} {ancla}")
    lienzo.blit(imagen, ancla)


def colores(T):
    """Devuelve colores RGB para T en °C con escala compartida y bandas isotérmicas de 1 °C."""
    niveles = np.clip(np.floor(T + 1e-7) + .5, 15, 30)
    niveles = np.where(T >= 30, 30, np.where(T <= 15, 15, niveles))
    nodos = np.linspace(15, 30, len(PALETA))
    return np.stack([np.interp(niveles, nodos, p) for p in PALETA.T], axis=-1).astype(np.uint8)


def velocidades_en(U, puntos):
    """Interpola U de centros uniformes en puntos (x,z) en m; devuelve las velocidades en m/s."""
    nz, nx = U.shape[:2]
    indices = np.clip(puntos * [nx/4, nz/3.5] - .5, [0, 0], [nx-1, nz-1])
    ix, iz = indices.astype(int).T
    jx, jz = np.minimum(ix+1, nx-1), np.minimum(iz+1, nz-1)
    fx, fz = (indices - indices.astype(int)).T[:, :, None]
    return (1-fz)*((1-fx)*U[iz, ix] + fx*U[iz, jx]) + fz*((1-fx)*U[jz, ix] + fx*U[jz, jx])


def lineas(U):
    """Integra líneas de corriente del campo instantáneo U. Devuelve trayectorias en píxeles del panel."""
    semillas = np.array([(x, z) for z in np.linspace(.18, 3.32, 7)
                         for x in np.linspace(.18, 3.82, 9)])
    semillas = np.vstack((semillas, [[x, .12] for x in (3.68, 3.75, 3.82)]))
    puntos = semillas.copy()
    activos = np.ones(len(semillas), dtype=bool)
    trazos = [puntos.copy()]
    for _ in range(32):
        u = velocidades_en(U, puntos)
        rapidez = np.linalg.norm(u, axis=1)
        candidatos = puntos + .047*u/np.maximum(rapidez[:, None], .001)
        activos &= rapidez > .003
        activos &= ((candidatos > [.015, .015]) & (candidatos < [3.985, 3.485])).all(axis=1)
        puntos = np.where(activos[:, None], candidatos, puntos)
        trazos.append(puntos.copy())
    pixel = np.stack(trazos, axis=1) * [ANCHO/4, -ALTO/3.5] + [0, ALTO]
    return [trazo[np.r_[True, np.linalg.norm(np.diff(trazo, axis=0), axis=1) > 1]]
            for trazo in pixel]


def dibujar_lineas(panel, U):
    """Dibuja líneas de corriente con flechas sobre panel a partir de U en m/s. No devuelve valor."""
    for camino in lineas(U):
        if len(camino) < 4:
            continue
        color = (23, 26, 33, 170)
        pg.draw.aalines(panel, color, False, camino)
        j = min(len(camino)//2, len(camino)-2)
        punta = camino[j+1]
        d = punta - camino[j]
        d /= np.linalg.norm(d)
        n = np.array([-d[1], d[0]])
        pg.draw.aalines(panel, color, False, [punta-9*d+4*n, punta, punta-9*d-4*n])


def numerico(valor, decimales=1):
    """Devuelve el número valor con coma decimal y la precisión indicada."""
    return f"{valor:.{decimales}f}".replace(".", ",")


def dibujar_panel(lienzo, y, titulo, T, U, tobillos, ventilador):
    """Dibuja a altura y un cuarto con campos T/U, temperatura de tobillos y su equipo."""
    texto(lienzo, titulo, (88, y-68), 33, negrita=True)
    texto(lienzo, f"{numerico(tobillos)} °C", (780, y-79), 49, ORO, True)
    texto(lienzo, "a 0,10 m del suelo", (780, y-15), 22)
    campo = pg.surfarray.make_surface(colores(T[::-1]).swapaxes(0, 1))
    panel = pg.transform.smoothscale(campo, (ANCHO, ALTO)).convert_alpha()
    dibujar_lineas(panel, U)
    lienzo.blit(panel, (88, y))
    pg.draw.rect(lienzo, "#888589", (88, y, ANCHO, ALTO), 5)
    pg.draw.rect(lienzo, "#DCEAF2", (80, y+round(ALTO*(3.5-3.2)/3.5), 13, round(ALTO*1.2/3.5)))
    pg.draw.rect(lienzo, "#F3DAC4", (88, y+round(ALTO*(3.5-.7)/3.5), 15, round(ALTO*.5/3.5)), border_radius=4)
    if ventilador:
        centro = 88 + round(ANCHO*3.75/4)
        pg.draw.ellipse(lienzo, "#17171C", (centro-27, y+ALTO-18, 54, 14))
        pg.draw.line(lienzo, "#C2B7AB", (centro-16, y+ALTO-13), (centro+16, y+ALTO-13), 2)


def escala(lienzo):
    """Dibuja la barra común de bandas isotérmicas en °C. No devuelve valor."""
    texto(lienzo, "Aire", (782, 596), 24, ORO, True)
    for j, color in enumerate(colores(np.arange(29.5, 14.5, -1))):
        pg.draw.rect(lienzo, color.tolist(), (783, 636+20*j, 30, 20))
    for valor in (30, 25, 20, 15):
        texto(lienzo, f"{valor} °C", (831, 619+20*(30-valor)), 24)


def portada(lienzo):
    """Dibuja la pregunta y el subtítulo de la portada. No devuelve valor."""
    pg.draw.rect(lienzo, VINO, (0, 540, 1080, 790))
    pg.draw.line(lienzo, ORO, (455, 638), (625, 638), 4)
    texto(lienzo, "Reox Lab", (540, 676), 44, ORO, True, True)
    for j, renglon in enumerate(("¿Ayuda el ventilador", "a la calefacción?")):
        texto(lienzo, renglon, (540, 827+99*j), 74, BLANCO, True, True)
    texto(lienzo, "Techo alto, radiador bajo la ventana", (540, 1115), 39, BLANCO, False, True)


def veredicto(lienzo, resumen):
    """Dibuja la tabla a 300 s y el sentido de la diferencia medida. No devuelve valor."""
    texto(lienzo, "A los 300 s", (540, 410), 42, ORO, True, True)
    texto(lienzo, "Temperatura a 0,10 m del suelo", (540, 495), 45, BLANCO, True, True)
    for j, (modo, etiqueta) in enumerate((("sin-ventilador", "Sin ventilador"),
                                          ("con-ventilador", "Con ventilador"))):
        y = 688+150*j
        pg.draw.rect(lienzo, VINO if j else "#27272C", (88, y, 904, 122), border_radius=12)
        texto(lienzo, etiqueta, (119, y+36), 39, negrita=True)
        temperatura = resumen["T_tobillos_C"][modo]["300"]
        texto(lienzo, f"{numerico(temperatura, 2)} °C", (735, y+33), 45, ORO, True)
    diferencia = resumen["diferencia_300_C"]
    texto(lienzo, f"{numerico(diferencia, 2)} °C", (540, 1090), 88, ORO, True, True)
    if abs(diferencia) < .005:
        mensaje = "Misma temperatura a la precisión mostrada"
    else:
        mensaje = "Mayor temperatura con ventilador" if diferencia > 0 else "Menor temperatura con ventilador"
    texto(lienzo, mensaje, (540, 1240), 37, BLANCO, True, True)


def cierre(lienzo):
    """Dibuja el lema, la cuenta y los créditos. No devuelve valor."""
    texto(lienzo, "Ciencia y tecnología sin humo", (540, 750), 54, BLANCO, True, True)
    texto(lienzo, "@reoxlab", (540, 850), 45, ORO, True, True)
    texto(lienzo, "Simulado con OpenFOAM", (540, 1020), 36, BLANCO, False, True)
    texto(lienzo, "Heroic Age · Kevin MacLeod · CC BY 3.0", (540, 1090), 30, BLANCO, False, True)


def fotograma(lienzo, segundo, casos, resumen):
    """Dibuja el instante segundo del vídeo usando casos CFD y resumen. No devuelve valor."""
    lienzo.fill(FONDO)
    if segundo < 3:
        portada(lienzo)
    elif segundo >= 44:
        cierre(lienzo)
    elif segundo >= 35:
        veredicto(lienzo, resumen)
    else:
        simulado = 300*(segundo-3)/(32-1/FPS)
        texto(lienzo, f"t = {simulado:.0f} s", (87, 94), 61, ORO, True)
        texto(lienzo, "Ambos cuartos parten de 16 °C", (88, 198), 37)
        for j, caso in enumerate(casos):
            i = np.searchsorted(caso["t"], simulado, side="right")-1
            fin = min(i+1, len(caso["t"])-1)
            peso = (simulado-caso["t"][i])/5 if i != fin else 0
            T = (1-peso)*caso["T"][i] + peso*caso["T"][fin]
            U = (1-peso)*caso["U"][i] + peso*caso["U"][fin]
            tobillos = np.interp(.1, caso["z"], T.mean(axis=1))
            titulo = ("SIN VENTILADOR", "CON VENTILADOR")[j]
            dibujar_panel(lienzo, 350+740*j, titulo, T, U, tobillos, bool(j))
        escala(lienzo)


def renderizar(destino):
    """Codifica en destino el MP4 de 46 s a 30 fps con música. Solo admite ejecución en Magi."""
    if socket.gethostname().split(".")[0].lower() != "magi":
        raise SystemExit("El render está autorizado solo en Magi")
    pg.display.init()
    pg.font.init()
    lienzo = pg.display.set_mode(TAMANO)
    carpeta = RAIZ / "resultados"
    casos = []
    for modo in ("sin-ventilador", "con-ventilador"):
        with np.load(carpeta / f"campos_{modo}.npz") as datos:
            casos.append({clave: datos[clave] for clave in datos.files})
    resumen = json.loads((carpeta / "resumen.json").read_text())
    destino.parent.mkdir(parents=True, exist_ok=True)
    temporal = destino.with_name(destino.stem + ".parcial.mp4")
    comando = ["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "rawvideo",
               "-filter_threads", "1", "-pix_fmt", "rgb24", "-s", "1080x1920", "-r", str(FPS), "-i", "pipe:0",
               "-stream_loop", "-1", "-i", str(RAIZ / "assets/heroic-age.mp3"),
               "-map", "0:v:0", "-map", "1:a:0", "-c:v", "libx264", "-threads", "2",
               "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p",
               "-c:a", "aac", "-b:a", "160k", "-af", "afade=t=out:st=44:d=2",
               "-shortest", "-movflags", "+faststart", str(temporal)]
    with subprocess.Popen(comando, stdin=subprocess.PIPE) as codificador:
        try:
            for n in range(46*FPS):
                fotograma(lienzo, n/FPS, casos, resumen)
                codificador.stdin.write(pg.image.tobytes(lienzo, "RGB"))
        finally:
            codificador.stdin.close()
        if codificador.wait():
            raise RuntimeError("Falló ffmpeg")
    temporal.replace(destino)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--salida", type=Path, default=RAIZ / "out/ventilador-calefaccion-9x16.mp4")
    renderizar(parser.parse_args().salida)
