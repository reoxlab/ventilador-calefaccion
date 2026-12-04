#!/usr/bin/env python3
"""Integra las temperaturas y exporta las rejillas de los cortes CFD en °C."""

import argparse
import csv
import json
from pathlib import Path
from xml.etree import ElementTree

import numpy as np

RAIZ = Path(__file__).resolve().parents[1]
CASOS = ("sin-ventilador", "con-ventilador")
COLUMNAS = ("tiempo_s", "T_tobillos_C", "T_media_C", "T_techo_C")


def leer_vtk(ruta):
    """Devuelve puntos en m, conectividad y campos T/U del VTK clásico ASCII en ruta."""
    datos = ruta.read_text().splitlines()
    if datos[2].strip() != "ASCII":
        raise ValueError(f"Se requiere VTK ASCII: {ruta}")
    tokens = " ".join(datos[4:]).split()
    pos = 0
    campos = {}
    while pos < len(tokens):
        etiqueta = tokens[pos]
        if etiqueta == "POINTS":
            cantidad = int(tokens[pos+1])
            pos += 3
            puntos = np.asarray(tokens[pos:pos+3*cantidad], dtype=float).reshape(-1, 3)
            pos += 3*cantidad
        elif etiqueta == "POLYGONS":
            cantidad = int(tokens[pos+2])
            pos += 3
            caras = np.asarray(tokens[pos:pos+cantidad], dtype=int).reshape(-1, 5)
            if np.any(caras[:, 0] != 4):
                raise ValueError("Se requieren polígonos cuadrangulares")
            caras = caras[:, 1:]
            pos += cantidad
        elif etiqueta == "CELL_DATA":
            pos += 2
        elif etiqueta == "FIELD":
            cantidad = int(tokens[pos+2])
            pos += 3
            for _ in range(cantidad):
                nombre, dim, filas, _ = tokens[pos:pos+4]
                ancho = int(dim)
                cuenta = ancho * int(filas)
                pos += 4
                campos[nombre] = np.asarray(tokens[pos:pos+cuenta], dtype=float).reshape(-1, ancho)
                pos += cuenta
        else:
            raise ValueError(f"Etiqueta inesperada {etiqueta} en {ruta}")
    return puntos, caras, campos


def matriz_xml(nodo, tipo):
    """Convierte el contenido ASCII de nodo DataArray a un arreglo NumPy del tipo solicitado."""
    if nodo is None or nodo.get("format", "ascii") != "ascii":
        raise ValueError("Se requiere un DataArray ASCII")
    ancho = int(nodo.get("NumberOfComponents", 1))
    return np.fromstring(nodo.text or "", sep=" ", dtype=tipo).reshape(-1, ancho)


def leer_vtp(ruta):
    """Devuelve puntos en m, conectividad y campos T/U de una pieza PolyData XML ASCII en ruta."""
    piezas = ElementTree.parse(ruta).findall("./PolyData/Piece")
    if len(piezas) != 1:
        raise ValueError(f"Se requiere una pieza PolyData en {ruta}")
    pieza = piezas[0]
    puntos = matriz_xml(pieza.find("./Points/DataArray"), float)
    caras = matriz_xml(pieza.find("./Polys/DataArray[@Name='connectivity']"), int)
    finales = matriz_xml(pieza.find("./Polys/DataArray[@Name='offsets']"), int).ravel()
    if np.any(np.diff(finales, prepend=0) != 4) or caras.size != 4*len(finales):
        raise ValueError("Se requieren polígonos cuadrangulares")
    campos = {nodo.get("Name"): matriz_xml(nodo, float) for nodo in pieza.findall("./CellData/DataArray")}
    return puntos, caras.reshape(-1, 4), campos


def rejilla(ruta):
    """Devuelve x, z, T en °C y las componentes Ux, Uz en m/s, ordenadas por altura y anchura."""
    lector = leer_vtp if ruta.suffix == ".vtp" else leer_vtk
    puntos, caras, campos = lector(ruta)
    centros = np.round(puntos[caras].mean(axis=1), 6)
    x, ix = np.unique(centros[:, 0], return_inverse=True)
    z, iz = np.unique(centros[:, 2], return_inverse=True)
    orden = np.argsort(iz*x.size + ix)
    if not np.array_equal((iz*x.size + ix)[orden], np.arange(z.size*x.size)):
        raise ValueError(f"Corte incompleto o con celdas repetidas: {ruta}")
    T = campos["T"][orden, 0].reshape(z.size, x.size) - 273.15
    U = campos["U"][orden][:, [0, 2]].reshape(z.size, x.size, 2)
    if not (np.isfinite(U).all() and np.isfinite(T).all()):
        raise ValueError(f"Campo no finito: {ruta}")
    return x, z, T, U


def procesar(caso, destino, final):
    """Exporta CSV y NPZ de caso; devuelve la historia como diccionario por tiempo en segundos."""
    cortes = {}
    for carpeta in (caso / "postProcessing" / "plano").iterdir():
        ruta = carpeta / "medio.vtp"
        cortes[float(carpeta.name)] = ruta if ruta.exists() else ruta.with_suffix(".vtk")
    t = np.asarray(sorted(cortes))
    if not np.array_equal(t, np.arange(0, final+1, 5)):
        raise ValueError(f"Se requieren cortes cada 5 s desde 0 hasta {final} s: {caso}")
    historia, temperaturas, velocidades = {}, [], []
    inicial_x, inicial_z, *_ = rejilla(cortes[0])
    for tiempo in t:
        x, z, T, U = rejilla(cortes[tiempo])
        if not (np.array_equal(x, inicial_x) and np.array_equal(z, inicial_z)):
            raise ValueError(f"Cambió la malla en {tiempo} s: {caso}")
        tobillos = np.interp(.1, z, T.mean(axis=1))
        historia[tiempo] = (float(tobillos), float(T.mean()), float(T[-1].max()))
        temperaturas.append(T.astype(np.float32))
        velocidades.append(U.astype(np.float32))
    with (destino / f"history_{caso.name}.csv").open("w", newline="") as archivo:
        salida = csv.writer(archivo)
        salida.writerow(COLUMNAS)
        salida.writerows((tiempo, *valores) for tiempo, valores in historia.items())
    np.savez_compressed(destino / f"campos_{caso.name}.npz", x=x, z=z, t=t,
                        T=np.stack(temperaturas), U=np.stack(velocidades))
    return historia


def exportar(carpeta, destino, gruesa):
    """Exporta las corridas de carpeta y escribe el resumen en destino. Incluye gruesa cuando se solicita."""
    destino.mkdir(parents=True, exist_ok=True)
    historias = {nombre: procesar(carpeta / nombre, destino, 300) for nombre in CASOS}
    resumen = {
        "T_tobillos_C": {nombre: {str(t): h[t][0] for t in (60, 180, 300)}
                         for nombre, h in historias.items()},
        "diferencia_300_C": historias[CASOS[1]][300][0] - historias[CASOS[0]][300][0],
    }
    if gruesa:
        h = procesar(carpeta / "sin-ventilador-gruesa", destino, 300)
        resumen["malla_gruesa_T_tobillos_300_C"] = h[300][0]
        resumen["malla_gruesa_menos_base_300_C"] = h[300][0] - historias[CASOS[0]][300][0]
    (destino / "resumen.json").write_text(json.dumps(resumen, ensure_ascii=False, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runs", type=Path, default=RAIZ / "openfoam/runs")
    parser.add_argument("--destino", type=Path, default=RAIZ / "resultados")
    parser.add_argument("--gruesa", action="store_true")
    args = parser.parse_args()
    exportar(args.runs, args.destino, args.gruesa)
