#!/usr/bin/env python3
"""Genera la rebanada de un cuarto cerrado para OpenFOAM 13."""

import argparse
from pathlib import Path
import shutil


def escribir(caso, ruta, clase, contenido):
    """Escribe contenido con cabecera de clase OpenFOAM en ruta relativa a caso. No devuelve valor."""
    destino = caso / ruta
    destino.write_text(
        f'FoamFile {{ version 2.0; format ascii; class {clase}; '
        f'location "{destino.parent.name}"; object {destino.name}; }}\n{contenido}'
    )


def indices(valores):
    """Convierte una secuencia de índices enteros en una lista de OpenFOAM."""
    return "(" + " ".join(map(str, valores)) + ")"


def malla(caso, gruesa):
    """Escribe blockMeshDict en caso, con celdas de 0.05 m o 0.10 m si gruesa. No devuelve valor."""
    alturas = (0, .2, .7, 2, 3.2, 3.5)
    vertices = [(x, y, z) for z in alturas for y in (0, .05) for x in (0, 4)]
    parches = {nombre: [] for nombre in ("pared", "ventana", "radiador", "frenteFondo")}
    bloques = []
    paso = .1 if gruesa else .05
    for j, (z0, z1) in enumerate(zip(alturas, alturas[1:])):
        a, b, c, d, e, f, g, h = [4*j+i for i in (0, 1, 3, 2, 4, 5, 7, 6)]
        bloques.append(f"hex {indices((a,b,c,d,e,f,g,h))} ({round(4/paso)} 1 {round((z1-z0)/paso)}) simpleGrading (1 1 1)")
        izquierda = {1: "radiador", 3: "ventana"}.get(j, "pared")
        parches[izquierda].append((a,e,h,d))
        parches["pared"].append((b,c,g,f))
        parches["frenteFondo"].extend(((a,b,f,e), (d,h,g,c)))
        if j == 0:
            parches["pared"].append((a,d,c,b))
        if j == len(alturas)-2:
            parches["pared"].append((e,f,g,h))
    contornos = []
    for nombre, caras in parches.items():
        tipo = "empty" if nombre == "frenteFondo" else "wall"
        contornos.append(f"{nombre} {{ type {tipo}; faces ({' '.join(map(indices, caras))}); }}")
    escribir(caso, "system/blockMeshDict", "dictionary",
             f"convertToMeters 1; vertices ({' '.join(map(indices, vertices))}); "
             f"blocks ({' '.join(bloques)}); edges (); boundary ({' '.join(contornos)});")


def campos(caso):
    """Escribe los ocho campos de arranque en caso. Las temperaturas de entrada se convierten a kelvin."""
    inicial = 16 + 273.15
    exterior = 10 + 273.15
    datos = {
        "T": ("0 0 0 1", str(inicial), f"type externalTemperature; Ta constant {exterior}; h constant 0.5; value uniform {inicial};"),
        "U": ("0 1 -1 0", "(0 0 0)", "type noSlip;"),
        "p": ("1 -1 -2 0", "0", "type calculated; value uniform 0;"),
        "p_rgh": ("1 -1 -2 0", "0", "type fixedFluxPressure; value uniform 0;"),
        "k": ("0 2 -2 0", "0.0001", "type kqRWallFunction; value uniform 0.0001;"),
        "epsilon": ("0 2 -3 0", "0.0001", "type epsilonWallFunction; value uniform 0.0001;"),
        "nut": ("0 2 -1 0", "0", "type nutkWallFunction; value uniform 0;"),
        "alphat": ("1 -1 -1 0", "0", "type compressible::alphatJayatillekeWallFunction; Prt 0.85; value uniform 0;"),
    }
    for nombre, (dim, valor, pared) in datos.items():
        ventana = pared.replace("constant 0.5", "constant 2") if nombre == "T" else pared
        radiador = "type zeroGradient;" if nombre == "T" else pared
        clase = "volVectorField" if nombre == "U" else "volScalarField"
        escribir(caso, f"0/{nombre}", clase, f"""
dimensions [{dim} 0 0 0];
internalField uniform {valor};
boundaryField {{
 pared {{ {pared} }}
 ventana {{ {ventana} }}
 radiador {{ {radiador} }}
 frenteFondo {{ type empty; }}
}}
""")


def generar(args):
    """Crea el caso definido por args en un directorio nuevo. El final y paso máximo están en segundos."""
    caso = args.destino
    caso.mkdir(parents=True, exist_ok=False)
    for nombre in ("0", "constant", "system"):
        (caso / nombre).mkdir()
    malla(caso, args.gruesa)
    campos(caso)
    escribir(caso, "constant/g", "uniformDimensionedVectorField", "dimensions [0 1 -2 0 0 0 0]; value (0 0 -9.81);")
    escribir(caso, "constant/physicalProperties", "dictionary", f"""
thermoType {{ type heRhoThermo; mixture pureMixture; transport const;
thermo eConst; equationOfState Boussinesq; specie specie; energy sensibleInternalEnergy; }}
mixture {{
 specie {{ molWeight 28.9; }}
 equationOfState {{ rho0 1.20; T0 {16 + 273.15}; beta 0.00347; }}
 thermodynamics {{ Cv 1005; hf 0; }}
 transport {{ mu 1.8e-5; Pr 0.71; }}
}}
""")
    escribir(caso, "constant/momentumTransport", "dictionary",
             "simulationType RAS; RAS { model realizableKE; turbulence on; }")
    escribir(caso, "constant/thermophysicalTransport", "dictionary",
             "RAS { model eddyDiffusivity; Prt 0.85; }")
    zona_ventilador = """
{ name fanZone; type cellZoneSet; action new; source boxToCell;
 box (3.6 -0.01 0.1) (3.9 0.06 0.2); }
""" if args.modo == "con-ventilador" else ""
    escribir(caso, "system/topoSetDict", "dictionary", f"""
actions ({{ name heaterZone; type cellZoneSet; action new; source boxToCell;
 box (0 -0.01 0.2) (0.10 0.06 0.7); }} {zona_ventilador});
""")
    escribir(caso, "constant/fvModels", "dictionary", """
radiador { type semiImplicitSource; cellZone heaterZone; volumeMode absolute;
 sources { e { explicit 13; implicit 0; } } }
""")
    if args.modo == "con-ventilador":
        escribir(caso, "system/fvConstraints", "dictionary",
                 "ventilador { type meanVelocityForce; cellZone fanZone; Ubar (0 0 1); }")
    for nombre in ("fvSchemes", "fvSolution"):
        shutil.copyfile(Path(__file__).with_name("plantilla") / nombre, caso / "system" / nombre)
    escribir(caso, "system/controlDict", "dictionary", f"""
solver fluid;
startFrom startTime; startTime 0; stopAt endTime; endTime {args.fin};
deltaT 0.005; adjustTimeStep yes; maxCo 0.9; maxDeltaT {args.paso};
writeControl adjustableRunTime; writeInterval 10; purgeWrite 1;
writeFormat ascii; writePrecision 10; writeCompression off; runTimeModifiable false;
functions {{
 plano {{ type surfaces; libs ("libsampling.so"); writeFormat ascii;
 writeControl adjustableRunTime; writeInterval 5; surfaceFormat vtk;
 interpolationScheme cell; fields (U T);
 surfaces (medio {{ type cutPlane; planeType pointAndNormal;
 pointAndNormalDict {{ point (0 0.025 0); normal (0 1 0); }}
 interpolate false; }}); }}
 paredTermica {{ type wallHeatFlux; libs ("libfieldFunctionObjects.so");
 patches (pared ventana radiador); writeControl writeTime; }}
}}
""")
    escribir(caso, "system/decomposeParDict", "dictionary",
             f"numberOfSubdomains {args.nprocs}; method scotch;")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destino", type=Path)
    parser.add_argument("modo", choices=("sin-ventilador", "con-ventilador"))
    parser.add_argument("--fin", type=int, default=300)
    parser.add_argument("--paso", type=float, default=.1)
    parser.add_argument("--nprocs", type=int, choices=(1, 2), default=2)
    parser.add_argument("--gruesa", action="store_true")
    generar(parser.parse_args())
