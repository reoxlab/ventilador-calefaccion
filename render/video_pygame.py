#!/usr/bin/env python3
"""Renderiza el vídeo vertical v0.2.0 (45,0 s, esqueleto maestro) desde los campos OpenFOAM."""

import argparse
from functools import lru_cache
from io import BytesIO
import json
import os
from pathlib import Path
import subprocess

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = "1"

from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
import numpy as np
from PIL import Image, ImageFilter
import pygame as pg

RAIZ = Path(__file__).resolve().parents[1]
RUTAS_FUENTE = (
    Path("/home/rixuko/.fonts/Montserrat-Variable.ttf"),
    Path("/home/rixuko/logisticarl-revision-v103/assets/fonts/Montserrat-Variable.ttf"),
)
FUENTE_MONO = Path("/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf")
FUENTE_SANS_RESPALDO = Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")
FUENTE_BOLD_RESPALDO = Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")
RUTAS_LOGO = (
    Path("/home/rixuko/v2-sitio/logotipo-horizontal-v2-blanco.png"),
    Path("/home/rixuko/logotipo-horizontal-v2-blanco.png"),
    RAIZ / "assets/logotipo-horizontal-v2-blanco.png",
)
MUSICA = RAIZ / "assets/heroic-age.mp3"
SALIDA_DEFECTO = RAIZ / "out/ventilador-calefaccion-9x16-v020.mp4"

TAMANO = (ANCHO_LIENZO, ALTO_LIENZO) = (1080, 1920)
FPS = 30
DURACION = 45
SEGMENTOS = (3, 7, 10, 4, 12, 6, 3)

# Fronteras temporales del esqueleto maestro (en segundos, suma = 45 s).
T_GANCHO = 3.0
T_REFERENCIA = 10.0
T_CAMBIO = 20.0
T_NUCLEO = 24.0
T_CONTRASTE = 36.0
T_VEREDICTO = 42.0

# Paleta de marca Reox Lab.
FONDO = "#131315"
PANEL_BG = "#202025"
BORDE_SUAVE = "#3A3943"
VINO = "#80001E"
ORO = "#CCA757"
BLANCO = "#F7F3EC"
BLANCO_PURO = "#FFFFFF"
GRIS_SUAVE = "#BCB7BD"

# Geometría de los paneles del cuarto (4,0 m x 3,5 m) dentro de zonas seguras.
ANCHO, ALTO = 640, 560
PANEL_X = 72
PANEL_Y_SUP = 356
PANEL_Y_INF = 994

PALETA = np.array([
    [24, 64, 132], [51, 136, 193], [111, 187, 212],
    [223, 210, 130], [242, 147, 67], [203, 64, 40], [130, 28, 36],
])


def resolver_ruta(candidatas):
    """Devuelve el primer Path existente en candidatas o None si ninguno existe."""
    for ruta in candidatas:
        if ruta.is_file():
            return ruta
    return None


@lru_cache(maxsize=2)
def fuente_estatica(negrita):
    """Devuelve Montserrat con peso 500 o 700 en bytes para cargarla desde Pygame."""
    ruta = resolver_ruta(RUTAS_FUENTE)
    if ruta is None:
        respaldo = FUENTE_BOLD_RESPALDO if negrita else FUENTE_SANS_RESPALDO
        return respaldo.read_bytes()
    with TTFont(ruta) as variable:
        instancia = instantiateVariableFont(variable, {"wght": 700 if negrita else 500})
        buffer = BytesIO()
        instancia.save(buffer)
    return buffer.getvalue()


@lru_cache(maxsize=None)
def fuente(tamano, negrita=False, mono=False):
    """Carga la fuente en tamano de píxeles con negrita opcional o monoespaciada."""
    if mono:
        return pg.font.Font(str(FUENTE_MONO), tamano)
    return pg.font.Font(BytesIO(fuente_estatica(negrita)), tamano)


def ancho_texto(cadena, tamano, negrita=False, mono=False):
    """Devuelve el ancho en píxeles de cadena para la tipografía solicitada."""
    return fuente(tamano, negrita, mono).size(str(cadena))[0]


def texto(lienzo, cadena, xy, tamano, color=BLANCO, negrita=False,
          centrado=False, derecha=False, mono=False):
    """Dibuja cadena en lienzo en xy, validando que permanezca dentro del cuadro."""
    imagen = fuente(tamano, negrita, mono).render(str(cadena), True, color)
    if centrado:
        ancla = imagen.get_rect(midtop=xy)
    elif derecha:
        ancla = imagen.get_rect(topright=xy)
    else:
        ancla = imagen.get_rect(topleft=xy)
    if not lienzo.get_rect().contains(ancla):
        raise ValueError(f"Texto fuera del lienzo: {cadena} {ancla}")
    lienzo.blit(imagen, ancla)
    return ancla


@lru_cache(maxsize=4)
def cargar_logo_v2(alto):
    """Carga el logotipo horizontal v2 blanco, refuerza los trazos del emblema R y escala a alto px."""
    ruta = resolver_ruta(RUTAS_LOGO)
    if ruta is None:
        raise FileNotFoundError(f"No se encontró el logotipo v2 en {RUTAS_LOGO}")
    imagen = Image.open(ruta).convert("RGBA")
    arr = np.array(imagen)
    ys, xs = np.where(arr[:, :, 3] > 10)
    recorte = imagen.crop((int(xs.min()), int(ys.min()),
                           int(xs.max()) + 1, int(ys.max()) + 1))
    # Refuerza el grosor y contraste de las pistas finas del emblema R (20 % izquierdo).
    carr = np.array(recorte)
    r_fin = int(recorte.width * 0.20)
    emblema = Image.fromarray(carr[:, :r_fin], "RGBA").filter(ImageFilter.MaxFilter(3))
    e_arr = np.array(emblema).astype(np.float32)
    e_arr[:, :, 3] = np.clip(e_arr[:, :, 3] * 1.35, 0.0, 255.0)
    carr[:, :r_fin] = e_arr.astype(np.uint8)
    reforzado = Image.fromarray(carr, "RGBA")
    ancho = max(1, round(reforzado.width * alto / reforzado.height))
    escalado = reforzado.resize((ancho, alto), Image.Resampling.LANCZOS)
    return pg.image.frombytes(escalado.tobytes(), escalado.size, "RGBA")


def crear_cabecera_fija():
    """Construye la capa transparente fija (0–42 s) con logo v2 y pastilla OpenFOAM."""
    capa = pg.Surface(TAMANO, pg.SRCALPHA)
    logo = cargar_logo_v2(52)
    capa.blit(logo, (48, 52))
    texto(capa, "/  CALEFACCIÓN", (48 + logo.get_width() + 22, 65),
          22, GRIS_SUAVE, mono=True)
    # Pastilla bajo la cabecera en y = 126..176 (dentro de y ≈ 130–200).
    pg.draw.rect(capa, (32, 27, 34, 245), (48, 126, 386, 50), border_radius=25)
    pg.draw.rect(capa, ORO, (48, 126, 386, 50), width=2, border_radius=25)
    texto(capa, "Simulado con OpenFOAM", (241, 138), 22, BLANCO,
          negrita=False, centrado=True)
    return capa


def colores(T):
    """Devuelve colores RGB para T en °C con escala compartida y bandas isotérmicas de 1 °C."""
    niveles = np.clip(np.floor(T + 1e-7) + .5, 15, 30)
    niveles = np.where(T >= 30, 30, np.where(T <= 15, 15, niveles))
    nodos = np.linspace(15, 30, len(PALETA))
    return np.stack([np.interp(niveles, nodos, p) for p in PALETA.T], axis=-1).astype(np.uint8)


def velocidades_en(U, puntos):
    """Interpola U de centros uniformes en puntos (x, z) en m; devuelve velocidades en m/s."""
    nz, nx = U.shape[:2]
    indices = np.clip(puntos * [nx / 4.0, nz / 3.5] - .5, [0, 0], [nx - 1, nz - 1])
    ix, iz = indices.astype(int).T
    jx, jz = np.minimum(ix + 1, nx - 1), np.minimum(iz + 1, nz - 1)
    fx, fz = (indices - indices.astype(int)).T[:, :, None]
    return (1 - fz) * ((1 - fx) * U[iz, ix] + fx * U[iz, jx]) + fz * ((1 - fx) * U[jz, ix] + fx * U[jz, jx])


def lineas(U, ancho=ANCHO, alto=ALTO):
    """Integra líneas de corriente de U y devuelve trayectorias en píxeles del panel."""
    semillas = np.array([(x, z) for z in np.linspace(.18, 3.32, 7)
                         for x in np.linspace(.18, 3.82, 9)])
    semillas = np.vstack((semillas, [[x, .12] for x in (3.68, 3.75, 3.82)]))
    puntos = semillas.copy()
    activos = np.ones(len(semillas), dtype=bool)
    trazos = [puntos.copy()]
    for _ in range(32):
        u = velocidades_en(U, puntos)
        rapidez = np.linalg.norm(u, axis=1)
        candidatos = puntos + .047 * u / np.maximum(rapidez[:, None], .001)
        activos &= rapidez > .003
        activos &= ((candidatos > [.015, .015]) & (candidatos < [3.985, 3.485])).all(axis=1)
        puntos = np.where(activos[:, None], candidatos, puntos)
        trazos.append(puntos.copy())
    pixel = np.stack(trazos, axis=1) * [ancho / 4.0, -alto / 3.5] + [0, alto]
    resultado = []
    for trazo in pixel:
        filtrado = trazo[np.r_[True, np.linalg.norm(np.diff(trazo, axis=0), axis=1) > 1]]
        if len(filtrado) >= 4:
            resultado.append(filtrado)
    return resultado


def longitudes_acumuladas(trazo):
    """Devuelve las longitudes acumuladas en píxeles de una polilínea."""
    pasos = np.linalg.norm(np.diff(trazo, axis=0), axis=1)
    return np.concatenate([[0.0], np.cumsum(pasos)])


def punto_y_tangente(trazo, acumulado, distancia):
    """Devuelve (px, py) y el vector unitario tangente en distancia a lo largo de trazo."""
    total = float(acumulado[-1])
    if total <= 0:
        return trazo[0], np.array([1.0, 0.0])
    d = distancia % total
    i = int(np.clip(np.searchsorted(acumulado, d) - 1, 0, len(trazo) - 2))
    tramo = float(acumulado[i + 1] - acumulado[i])
    f = 0.0 if tramo == 0.0 else (d - float(acumulado[i])) / tramo
    p = trazo[i] + f * (trazo[i + 1] - trazo[i])
    vec = trazo[i + 1] - trazo[i]
    norma = float(np.linalg.norm(vec))
    t = vec / norma if norma > 1e-6 else np.array([1.0, 0.0])
    return p, t


def dibujar_lineas_animadas(panel, caminos, fase, escala_x=1.0, escala_y=1.0):
    """Dibuja líneas de corriente con flechas y trazadores animados según fase en segundos."""
    color_linea = (20, 24, 32, 165)
    for trazo, acumulado in caminos:
        escalado = trazo * [escala_x, escala_y] if (escala_x != 1.0 or escala_y != 1.0) else trazo
        pg.draw.aalines(panel, color_linea, False, escalado)
        total = float(acumulado[-1])
        if total < 24.0:
            continue
        paso = 110.0
        n_marcadores = max(1, int(total // paso))
        for k in range(n_marcadores):
            p, d = punto_y_tangente(trazo, acumulado, fase * 80.0 + k * paso)
            px, py = p[0] * escala_x, p[1] * escala_y
            n = np.array([-d[1], d[0]])
            punta = np.array([px, py])
            pg.draw.circle(panel, (248, 244, 236, 225), (round(px), round(py)), 3)
            pg.draw.aalines(panel, color_linea, False, [
                punta - 8 * d + 4 * n, punta, punta - 8 * d - 4 * n
            ])


def numerico(valor, decimales=1):
    """Devuelve valor formateado con coma decimal española y decimales indicados."""
    return f"{valor:.{decimales}f}".replace(".", ",")


def a_panel(x_m, z_m, x0=PANEL_X, y0=PANEL_Y_SUP, ancho=ANCHO, alto=ALTO):
    """Convierte coordenadas físicas (x, z) en m a píxeles absolutos en el lienzo."""
    return x0 + x_m / 4.0 * ancho, y0 + (3.5 - z_m) / 3.5 * alto


def recta_punteada(lienzo, color, p0, p1, trazo=10, hueco=7, grosor=2):
    """Dibuja un segmento punteado entre p0 y p1 sobre lienzo."""
    x0, y0 = p0
    x1, y1 = p1
    dx, dy = x1 - x0, y1 - y0
    dist = float(np.hypot(dx, dy))
    if dist < 1:
        return
    ux, uy = dx / dist, dy / dist
    pos = 0.0
    while pos < dist:
        fin = min(dist, pos + trazo)
        pg.draw.line(lienzo, color,
                     (round(x0 + ux * pos), round(y0 + uy * pos)),
                     (round(x0 + ux * fin), round(y0 + uy * fin)), grosor)
        pos += trazo + hueco


def dibujar_panel(lienzo, x0, y0, titulo, T, caminos, ventilador, fase,
                  ancho=ANCHO, alto=ALTO, color_titulo=BLANCO,
                  color_borde="#888589", grosor_borde=4, etiqueta_der=None,
                  color_der=ORO):
    """Dibuja en (x0, y0) un panel térmico con líneas de corriente animadas y equipo."""
    texto(lienzo, titulo, (x0, y0 - 38), 28, color_titulo, negrita=True)
    if etiqueta_der:
        texto(lienzo, etiqueta_der, (x0 + ancho, y0 - 36), 24, color_der,
              negrita=True, derecha=True)
    campo = pg.surfarray.make_surface(colores(T[::-1]).swapaxes(0, 1))
    panel = pg.transform.smoothscale(campo, (ancho, alto))
    if caminos:
        capa_lineas = pg.Surface((ancho, alto), pg.SRCALPHA)
        dibujar_lineas_animadas(capa_lineas, caminos, fase, ancho / ANCHO, alto / ALTO)
        panel.blit(capa_lineas, (0, 0))
    lienzo.blit(panel, (x0, y0))
    pg.draw.rect(lienzo, color_borde, (x0, y0, ancho, alto), grosor_borde)
    # Ventana alta a la izquierda (z = 2,0..3,2 m) y radiador debajo (z = 0,2..0,7 m).
    pg.draw.rect(lienzo, "#DCEAF2",
                 (x0 - 6, y0 + round(alto * (3.5 - 3.2) / 3.5), 11, round(alto * 1.2 / 3.5)))
    pg.draw.rect(lienzo, "#F3DAC4",
                 (x0, y0 + round(alto * (3.5 - .7) / 3.5), 14, round(alto * .5 / 3.5)),
                 border_radius=4)
    if ventilador:
        centro = x0 + round(ancho * 3.75 / 4.0)
        pg.draw.ellipse(lienzo, "#17171C", (centro - 26, y0 + alto - 18, 52, 14))
        pg.draw.line(lienzo, "#C2B7AB", (centro - 15, y0 + alto - 13),
                     (centro + 15, y0 + alto - 13), 2)


def escala(lienzo, x=778, y=445):
    """Dibuja la barra compartida de bandas isotérmicas (15–30 °C) en (x, y)."""
    texto(lienzo, "Aire (°C)", (x, y - 38), 24, ORO, negrita=True)
    bandas = colores(np.arange(29.5, 14.5, -1))
    alto_banda = 20
    for j, color in enumerate(bandas):
        pg.draw.rect(lienzo, color.tolist(), (x, y + alto_banda * j, 30, alto_banda))
    pg.draw.rect(lienzo, BORDE_SUAVE, (x, y, 30, alto_banda * len(bandas)), 1)
    for valor in (30, 25, 20, 15):
        py = y + alto_banda * (30 - valor)
        pg.draw.line(lienzo, BLANCO, (x + 30, py), (x + 38, py), 2)
        texto(lienzo, f"{valor} °C", (x + 44, py - 12), 23, BLANCO)


def interpolar_caso(caso, simulado):
    """Devuelve (T, U, caminos) del caso interpolado al instante simulado en segundos."""
    i = int(np.searchsorted(caso["t"], simulado, side="right")) - 1
    i = max(0, min(i, len(caso["t"]) - 1))
    fin = min(i + 1, len(caso["t"]) - 1)
    peso = (simulado - caso["t"][i]) / 5.0 if i != fin else 0.0
    T = (1.0 - peso) * caso["T"][i] + peso * caso["T"][fin]
    U = (1.0 - peso) * caso["U"][i] + peso * caso["U"][fin]
    caminos = caso["caminos"][fin if peso > 0.5 else i]
    return T, U, caminos


def escena_gancho(lienzo, casos, segundo):
    """Escena 1 (0–3 s): ambos cuartos ya en movimiento desde el fotograma 0 y pregunta."""
    texto(lienzo, "¿Ayuda el ventilador a la calefacción?",
          (ANCHO_LIENZO // 2, 212), 42, BLANCO_PURO, negrita=True, centrado=True)
    texto(lienzo, "Mismo cuarto frío · con y sin ventilador de piso",
          (ANCHO_LIENZO // 2, 268), 23, ORO, centrado=True)
    simulado = 210.0 + 30.0 * segundo
    for j, caso in enumerate(casos):
        T, _, caminos = interpolar_caso(caso, simulado)
        y0 = PANEL_Y_SUP if j == 0 else PANEL_Y_INF
        titulo = "SIN VENTILADOR" if j == 0 else "CON VENTILADOR"
        dibujar_panel(lienzo, PANEL_X, y0, titulo, T, caminos, bool(j), segundo)
    escala(lienzo)


def escena_referencia(lienzo, casos, segundo):
    """Escena 2 (3–10 s): cuartos a 16 °C, geometría y zona de los tobillos (0,10 m)."""
    texto(lienzo, "Parten de 16 °C · techo alto", (48, 202), 42, BLANCO_PURO, negrita=True)
    texto(lienzo, "Radiador bajo la ventana · foco a 0,10 m del suelo",
          (48, 258), 24, ORO)
    for j, caso in enumerate(casos):
        T, _, _ = interpolar_caso(caso, 0.0)
        y0 = PANEL_Y_SUP if j == 0 else PANEL_Y_INF
        titulo = "SIN VENTILADOR" if j == 0 else "CON VENTILADOR"
        dibujar_panel(lienzo, PANEL_X, y0, titulo, T, [], bool(j), segundo)
        # Banda de los tobillos a z = 0,10 m del suelo.
        _, y_tob = a_panel(0.0, 0.10, PANEL_X, y0)
        recta_punteada(lienzo, ORO, (PANEL_X + 4, y_tob), (PANEL_X + ANCHO - 4, y_tob),
                       trazo=12, hueco=8, grosor=3)
        texto(lienzo, "Tobillos (0,10 m)", (746, round(y_tob) - 22), 23, ORO, negrita=True)
        if j == 0:
            # Etiquetas de ventana alta y radiador en el panel superior.
            vx, vy = a_panel(0.18, 2.6, PANEL_X, y0)
            pg.draw.rect(lienzo, (19, 19, 21), (round(vx), round(vy - 18), 165, 32), border_radius=8)
            texto(lienzo, "Ventana alta", (round(vx) + 10, round(vy) - 14), 21, BLANCO)
            rx, ry = a_panel(0.18, 0.48, PANEL_X, y0)
            pg.draw.rect(lienzo, (19, 19, 21), (round(rx), round(ry - 18), 122, 32), border_radius=8)
            texto(lienzo, "Radiador", (round(rx) + 10, round(ry) - 14), 21, "#F3DAC4")
            texto(lienzo, "Sin equipo en el piso", (746, y0 + 425), 22, GRIS_SUAVE)
        else:
            # Flecha ascendente del ventilador de piso apuntando al techo.
            fx, fy0 = a_panel(3.75, 0.25, PANEL_X, y0)
            _, fy1 = a_panel(3.75, 1.35, PANEL_X, y0)
            desplazamiento = (segundo - T_GANCHO) * 40.0 % 40.0
            pg.draw.line(lienzo, ORO, (round(fx), round(fy0)), (round(fx), round(fy1)), 4)
            pg.draw.polygon(lienzo, ORO, [
                (round(fx), round(fy1 - 12)),
                (round(fx - 9), round(fy1 + 4)),
                (round(fx + 9), round(fy1 + 4)),
            ])
            pg.draw.circle(lienzo, BLANCO_PURO, (round(fx), round(fy0 - desplazamiento * 3.2)), 4)
            texto(lienzo, "Ventilador", (746, y0 + 360), 25, ORO, negrita=True)
            texto(lienzo, "apunta al techo", (746, y0 + 392), 23, BLANCO)
    escala(lienzo)


def escena_cambio(lienzo, casos, segundo):
    """Escena 3 (10–20 s): calentamiento de 0 a 300 s rompiendo la estratificación."""
    simulado = min(300.0, 300.0 * (segundo - T_REFERENCIA) / (T_CAMBIO - T_REFERENCIA))
    texto(lienzo, f"Calentamiento · t = {simulado:.0f} s",
          (48, 202), 42, BLANCO_PURO, negrita=True)
    texto(lienzo, "El chorro ascendente rompe la estratificación",
          (48, 258), 24, ORO)
    for j, caso in enumerate(casos):
        T, _, caminos = interpolar_caso(caso, simulado)
        y0 = PANEL_Y_SUP if j == 0 else PANEL_Y_INF
        titulo = "SIN VENTILADOR" if j == 0 else "CON VENTILADOR"
        dibujar_panel(lienzo, PANEL_X, y0, titulo, T, caminos, bool(j), segundo)
    texto(lienzo, "Calor atrapado", (746, PANEL_Y_SUP + 430), 24, GRIS_SUAVE)
    texto(lienzo, "en el techo", (746, PANEL_Y_SUP + 462), 24, GRIS_SUAVE)
    texto(lienzo, "El chorro mezcla", (746, PANEL_Y_INF + 420), 24, ORO, negrita=True)
    texto(lienzo, "todo el cuarto", (746, PANEL_Y_INF + 452), 24, ORO, negrita=True)
    escala(lienzo)


def dibujar_malla_panel(lienzo, x0, y0, ancho, alto, nx, nz):
    """Superpone la malla estructurada blockMesh y las zonas heaterZone/fanZone."""
    malla = pg.Surface((ancho, alto), pg.SRCALPHA)
    for ix in range(0, nx + 1, 2):
        px = round(ix / nx * ancho)
        pg.draw.line(malla, (255, 255, 255, 70), (px, 0), (px, alto), 1)
    for iz in range(0, nz + 1, 2):
        py = round(iz / nz * alto)
        pg.draw.line(malla, (255, 255, 255, 70), (0, py), (ancho, py), 1)
    # heaterZone: x in [0, 0.10], z in [0.20, 0.70]
    hx1, hy0 = a_panel(0.10, 0.70, 0, 0, ancho, alto)
    _, hy1 = a_panel(0.0, 0.20, 0, 0, ancho, alto)
    pg.draw.rect(malla, (255, 138, 101, 220),
                 (0, round(hy0), max(4, round(hx1)), max(4, round(hy1 - hy0))), 3)
    # fanZone: x in [3.60, 3.90], z in [0.10, 0.20]
    fx0, fy0 = a_panel(3.60, 0.20, 0, 0, ancho, alto)
    fx1, fy1 = a_panel(3.90, 0.10, 0, 0, ancho, alto)
    pg.draw.rect(malla, (102, 217, 239, 220),
                 (round(fx0), round(fy0), round(fx1 - fx0), max(4, round(fy1 - fy0))), 3)
    lienzo.blit(malla, (x0, y0))


def escena_nucleo(lienzo, casos, segundo):
    """Escena 4 (20–24 s): malla visible y fragmento fijo de 6 líneas OpenFOAM 13."""
    texto(lienzo, "Núcleo CFD · malla y OpenFOAM 13",
          (48, 202), 40, BLANCO_PURO, negrita=True)
    texto(lienzo, "Rebanada 2D (4,0 × 3,5 m) · parámetros reales del caso",
          (48, 258), 23, ORO)

    # Panel superior con malla superpuesta (con-ventilador a 300 s).
    w_malla, h_malla = 560, 490
    T_con, _, cam_con = interpolar_caso(casos[1], 300.0)
    dibujar_panel(lienzo, 56, 336, "Malla blockMesh · con ventilador",
                  T_con, cam_con, True, segundo, ancho=w_malla, alto=h_malla)
    dibujar_malla_panel(lienzo, 56, 336, w_malla, h_malla, 80, 70)

    texto(lienzo, "5.600 celdas", (650, 360), 34, ORO, negrita=True)
    texto(lienzo, "80 × 70 (0,05 m)", (650, 406), 24, BLANCO)
    pg.draw.rect(lienzo, "#FF8A65", (650, 474, 18, 18), border_radius=4)
    texto(lienzo, "heaterZone · 13 W", (680, 470), 22, BLANCO)
    pg.draw.rect(lienzo, "#66D9EF", (650, 520, 18, 18), border_radius=4)
    texto(lienzo, "fanZone · 1 m/s", (680, 516), 22, BLANCO)
    texto(lienzo, "Boussinesq · 300 s", (650, 586), 22, GRIS_SUAVE)

    # Fondo inferior animado (sin-ventilador) para mantener simulación en cuadro completo.
    T_sin, _, cam_sin = interpolar_caso(casos[0], 300.0)
    dibujar_panel(lienzo, 380, 1380, "Contraste · sin ventilador",
                  T_sin, cam_sin, False, segundo, ancho=320, alto=280,
                  color_titulo=GRIS_SUAVE)

    # Tarjeta fija translúcida con 6 líneas clave reales de openfoam/generar_caso.py.
    cx0, cy0, cw, ch = 44, 838, 992, 476
    tarjeta = pg.Surface((cw, ch), pg.SRCALPHA)
    pg.draw.rect(tarjeta, (22, 22, 26, 240), (0, 0, cw, ch), border_radius=24)
    pg.draw.rect(tarjeta, (56, 36, 43, 245), (0, 0, cw, 62),
                 border_top_left_radius=24, border_top_right_radius=24)
    pg.draw.rect(tarjeta, (204, 167, 87, 235), (0, 0, cw, ch), width=3, border_radius=24)
    lienzo.blit(tarjeta, (cx0, cy0))

    texto(lienzo, "controlDict · blockMeshDict · fvModels · fvConstraints",
          (cx0 + 28, cy0 + 18), 20, ORO, mono=True)
    lineas_codigo = [
        [("solver fluid;   endTime 300;   maxCo 0.9;", "#66D9EF")],
        [("// malla blockMesh: 80 x 1 x 70 (celdas 0.05 m)", "#8E8A94")],
        [("equationOfState ", "#F7F3EC"), ("Boussinesq;  ", "#A6E22E"),
         ("model ", "#F7F3EC"), ("realizableKE;", "#66D9EF")],
        [("radiador ", "#F7F3EC"), ("{ type semiImplicitSource; explicit ", "#CCA757"),
         ("13", "#AE81FF"), ("; }", "#CCA757")],
        [("ventilador ", "#F7F3EC"), ("{ type meanVelocityForce; Ubar ", "#CCA757"),
         ("(0 0 1)", "#AE81FF"), ("; }", "#CCA757")],
        [("internalField uniform ", "#F7F3EC"), ("289.15", "#AE81FF"),
         (";  // 16 °C, corte cada 5 s", "#8E8A94")],
    ]
    for fila, tokens in enumerate(lineas_codigo):
        y_lin = cy0 + 88 + fila * 52
        x_lin = cx0 + 28
        for trozo, color in tokens:
            ancla = texto(lienzo, trozo, (x_lin, y_lin), 21, color, mono=True)
            x_lin = ancla.right

    pg.draw.line(lienzo, "#4B4146", (cx0 + 28, cy0 + 414), (cx0 + cw - 28, cy0 + 414), 2)
    texto(lienzo, "Caso completo en openfoam/generar_caso.py · enlace en la descripción",
          (ANCHO_LIENZO // 2, cy0 + 438), 21, GRIS_SUAVE, centrado=True)


def escena_contraste(lienzo, casos, resumen, segundo):
    """Escena 5 (24–36 s): contraste a 300 s con misma escala y foco en 0,10 m."""
    texto(lienzo, "A los 300 s · misma escala (15–30 °C)",
          (48, 202), 39, BLANCO_PURO, negrita=True)
    texto(lienzo, "Dónde divergen: altura de los tobillos (0,10 m)",
          (48, 258), 24, ORO)

    t_sin = resumen["T_tobillos_C"]["sin-ventilador"]["300"]
    t_con = resumen["T_tobillos_C"]["con-ventilador"]["300"]
    valores = (t_sin, t_con)

    for j, caso in enumerate(casos):
        T, _, caminos = interpolar_caso(caso, 300.0)
        y0 = PANEL_Y_SUP if j == 0 else PANEL_Y_INF
        titulo = "SIN VENTILADOR" if j == 0 else "CON VENTILADOR"
        es_con = j == 1
        dibujar_panel(
            lienzo, PANEL_X, y0, titulo, T, caminos, es_con, segundo,
            color_titulo=ORO if es_con else BLANCO,
            color_borde=ORO if es_con else "#888589",
            grosor_borde=5 if es_con else 4,
        )
        _, y_tob = a_panel(0.0, 0.10, PANEL_X, y0)
        recta_punteada(lienzo, ORO if es_con else BLANCO_PURO,
                       (PANEL_X + 4, y_tob), (PANEL_X + ANCHO - 4, y_tob),
                       trazo=12, hueco=8, grosor=3)
        y_dato = y0 + ALTO - 122
        texto(lienzo, f"{numerico(valores[j], 2)} °C",
              (746, y_dato), 50, ORO if es_con else BLANCO_PURO, negrita=True)
        texto(lienzo, "a 0,10 m del suelo",
              (746, y_dato + 62), 23, BLANCO if es_con else GRIS_SUAVE)
    escala(lienzo)


def escena_veredicto(lienzo, resumen):
    """Escena 6 (36–42 s): veredicto medido a 300 s (+6,27 °C en los tobillos)."""
    t_sin = resumen["T_tobillos_C"]["sin-ventilador"]["300"]
    t_con = resumen["T_tobillos_C"]["con-ventilador"]["300"]
    diferencia = resumen["diferencia_300_C"]

    texto(lienzo, "¿Ayuda el ventilador a la calefacción?",
          (48, 206), 40, BLANCO_PURO, negrita=True)
    texto(lienzo, "Resultado medido a 0,10 m del suelo tras 300 s",
          (48, 262), 24, ORO)

    # Tarjeta principal con la diferencia medida.
    pg.draw.rect(lienzo, "#201B22", (64, 344, 952, 390), border_radius=26)
    pg.draw.rect(lienzo, VINO, (64, 344, 952, 390), width=4, border_radius=26)
    texto(lienzo, "DIFERENCIA EN TOBILLOS", (ANCHO_LIENZO // 2, 392),
          25, ORO, negrita=True, centrado=True)
    texto(lienzo, f"+{numerico(diferencia, 2)} °C", (ANCHO_LIENZO // 2, 462),
          104, ORO, negrita=True, centrado=True)
    texto(lienzo, "más cálido con el ventilador encendido",
          (ANCHO_LIENZO // 2, 622), 34, BLANCO_PURO, negrita=True, centrado=True)

    # Tarjetas comparativas por caso.
    filas = (
        ("Con ventilador", t_con, VINO, ORO, ORO),
        ("Sin ventilador", t_sin, "#27272C", BORDE_SUAVE, BLANCO_PURO),
    )
    for j, (etiqueta, valor, fondo, borde, color_val) in enumerate(filas):
        y = 782 + 174 * j
        pg.draw.rect(lienzo, fondo, (64, y, 952, 146), border_radius=22)
        pg.draw.rect(lienzo, borde, (64, y, 952, 146), width=3, border_radius=22)
        texto(lienzo, etiqueta, (108, y + 48), 38, BLANCO_PURO, negrita=True)
        texto(lienzo, f"{numerico(valor, 2)} °C", (972, y + 42), 50,
              color_val, negrita=True, derecha=True)

    # Nota de contexto dentro de zona segura.
    pg.draw.rect(lienzo, PANEL_BG, (64, 1152, 952, 268), border_radius=22)
    pg.draw.rect(lienzo, BORDE_SUAVE, (64, 1152, 952, 268), width=2, border_radius=22)
    texto(lienzo, "Ambos cuartos parten de 16 °C (rebanada 2D, 300 s).",
          (104, 1196), 27, BLANCO_PURO, negrita=True)
    texto(lienzo, "El chorro rompe la estratificación térmica del techo",
          (104, 1254), 24, GRIS_SUAVE)
    texto(lienzo, "y distribuye el aire caliente hacia la zona baja.",
          (104, 1292), 24, GRIS_SUAVE)
    texto(lienzo, "OpenFOAM 13 · Boussinesq + k-épsilon realizable · 5.600 celdas",
          (104, 1352), 22, ORO)


def tarjeta_final(lienzo):
    """Escena 7 (42–45 s): tarjeta final única sobre fondo vino #80001E."""
    lienzo.fill(VINO)
    pg.draw.rect(lienzo, ORO, (52, 260, 976, 1280), width=4, border_radius=46)
    logo = cargar_logo_v2(84)
    lienzo.blit(logo, ((ANCHO_LIENZO - logo.get_width()) // 2, 372))
    texto(lienzo, "¡Suscríbete!", (ANCHO_LIENZO // 2, 646),
          68, ORO, negrita=True, centrado=True)
    texto(lienzo, "Ciencia y tecnología", (ANCHO_LIENZO // 2, 844),
          60, BLANCO_PURO, negrita=True, centrado=True)
    texto(lienzo, "sin humo", (ANCHO_LIENZO // 2, 932),
          68, BLANCO_PURO, negrita=True, centrado=True)
    texto(lienzo, "@reoxlab", (ANCHO_LIENZO // 2, 1172),
          54, ORO, negrita=True, centrado=True)


def cargar_datos():
    """Carga los NPZ de ambos casos y resumen.json, y precalcula sus líneas de corriente."""
    carpeta = RAIZ / "resultados"
    casos = []
    for modo in ("sin-ventilador", "con-ventilador"):
        with np.load(carpeta / f"campos_{modo}.npz") as datos:
            caso = {clave: datos[clave] for clave in datos.files}
        caminos = []
        for idx in range(len(caso["t"])):
            caminos.append([(tr, longitudes_acumuladas(tr)) for tr in lineas(caso["U"][idx])])
        caso["caminos"] = caminos
        casos.append(caso)
    resumen = json.loads((carpeta / "resumen.json").read_text())
    return casos, resumen


def fotograma(lienzo, segundo, casos, resumen, cabecera_fija):
    """Dibuja el instante segundo (0–45 s) del vídeo v0.2.0 sobre lienzo."""
    if segundo >= T_VEREDICTO:
        tarjeta_final(lienzo)
        return
    lienzo.fill(FONDO)
    if segundo < T_GANCHO:
        escena_gancho(lienzo, casos, segundo)
    elif segundo < T_REFERENCIA:
        escena_referencia(lienzo, casos, segundo)
    elif segundo < T_CAMBIO:
        escena_cambio(lienzo, casos, segundo)
    elif segundo < T_NUCLEO:
        escena_nucleo(lienzo, casos, segundo)
    elif segundo < T_CONTRASTE:
        escena_contraste(lienzo, casos, resumen, segundo)
    else:
        escena_veredicto(lienzo, resumen)
    lienzo.blit(cabecera_fija, (0, 0))


def renderizar(destino):
    """Codifica en destino el MP4 v0.2.0 de 45,0 s a 30 fps con música CC0."""
    pg.display.init()
    pg.font.init()
    lienzo = pg.display.set_mode(TAMANO)
    casos, resumen = cargar_datos()
    cabecera_fija = crear_cabecera_fija()
    destino = Path(destino)
    destino.parent.mkdir(parents=True, exist_ok=True)
    temporal = destino.with_name(destino.stem + ".parcial.mp4")
    comando_video = [
        "ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "rawvideo",
        "-pix_fmt", "rgb24", "-s", f"{ANCHO_LIENZO}x{ALTO_LIENZO}",
        "-r", str(FPS), "-i", "pipe:0", "-an",
        "-c:v", "libx264", "-threads", "2", "-preset", "veryfast", "-crf", "19",
        "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(temporal),
    ]
    total_cuadros = DURACION * FPS
    with subprocess.Popen(comando_video, stdin=subprocess.PIPE) as codificador:
        try:
            cuadro_estatico = None
            clave_anterior = None
            for n in range(total_cuadros):
                segundo = n / FPS
                clave_estatica = (
                    "veredicto" if T_CONTRASTE <= segundo < T_VEREDICTO
                    else "final" if segundo >= T_VEREDICTO
                    else None
                )
                if clave_estatica is None or clave_estatica != clave_anterior:
                    fotograma(lienzo, segundo, casos, resumen, cabecera_fija)
                    cuadro_estatico = pg.image.tobytes(lienzo, "RGB")
                    clave_anterior = clave_estatica
                codificador.stdin.write(cuadro_estatico)
        finally:
            codificador.stdin.close()
        if codificador.wait():
            raise RuntimeError("Falló ffmpeg al codificar el vídeo")

    final = destino.with_name(destino.stem + ".musica.mp4")
    comando_audio = [
        "ffmpeg", "-nostdin", "-v", "error", "-y",
        "-i", str(temporal), "-i", str(MUSICA),
        "-map", "0:v:0", "-map", "1:a:0",
        "-t", str(DURACION),
        "-af", f"afade=t=out:st={DURACION - 3}:d=3",
        "-c:v", "copy", "-c:a", "aac", "-b:a", "160k",
        "-movflags", "+faststart", str(final),
    ]
    subprocess.run(comando_audio, check=True)
    final.replace(destino)
    temporal.unlink(missing_ok=True)
    return destino


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--salida", type=Path, default=SALIDA_DEFECTO)
    renderizar(parser.parse_args().salida)
