# SPEC — Ventilador de calefacción v0.2.0 (RE-RENDER, esqueleto maestro)

## Contexto

Re-render de `ventilador-calefaccion` v0.1.0 a v0.2.0 (la tabla
del programa decía v1.0.0 por error; el git dice v0.1.0).
La v0.1.0 NO cumple el esqueleto maestro (guía de marca §2.3):
dura 46 s, abre con portada estática roja de 3 s («¿Ayuda el
ventilador a la calefacción?», sin simulación) y no tiene
fragmento de código a mitad del vídeo. La simulación OpenFOAM
y los números medidos NO cambian. El texto de publicación se
conserva tal cual (`texto-publicacion.md` en el repo).
**Agendado dom 27 dic 2026 19:00 CST en las 5 redes.**

Repo: `/home/rixuko/ventilador-calefaccion` (rama `dev`, remoto
`origin` Gitea `fpena/ventilador-calefaccion`). OpenFOAM 13
(2D, 300 s). Entorno Magi: el venv del proyecto según README
(pygame, numpy, pytest). Música CC0: `assets/heroic-age.mp3`
(ya en el repo). Logo v2:
`/home/rixuko/logotipo-horizontal-v2-blanco.png`.

## PROHIBIDO re-correr el CFD

Los dos casos (sin ventilador y con ventilador) YA están
simulados y medidos. **NO se regeneran los casos ni se relanzan
las corridas.** El re-render es SOLO un re-corte del vídeo a
partir de los campos y el resumen que ya existen
(`resultados/`, `out/`).

## Entrega

- Vídeo: `out/ventilador-calefaccion-9x16-v020.mp4`, **45,0 s
  exactos**, 1080×1920, 30 fps, h264, **con pista de audio real**
  (música CC0, sin voz genérica, sin narración).
- Español en pantalla, unidades SI (°C, m, s), **una cifra por
  plano**.
- Sin leyenda de crédito al autor original en el vídeo.
- Toda función nueva o tocada lleva comentario/docstring en español.
- Tests en verde (pytest del proyecto).
- Commit en `dev` + push a `origin/dev`. Informe con HEAD, tests,
  md5 del vídeo y números medidos.

## Esqueleto maestro (45 s, guía §2.3)

Capas fijas: logo v2 (gráfico, no solo texto) en cabecera desde el
fotograma 0 junto a `REOX LAB`; pastilla «Simulado con OpenFOAM»
bajo la cabecera (y ≈ 130–200); simulación a cuadro completo 9:16;
música CC0; zonas seguras libres. Crédito de herramienta fijo:
«Modelado con OpenFOAM» visible (regla 2026-12-03; la v0.1.0 ya
lo llevaba: ahora en la pastilla bajo la cabecera, nunca en la
franja inferior).

1. **0–3 s — Gancho:** los dos cuartos YA en movimiento desde el
   fotograma 0 (el calor estratificado arriba sin ventilador y
   el chorro ascendente con ventilador, con las líneas de
   corriente animadas), con la pregunta en grande encima
   (1 línea): «¿Ayuda el ventilador a la calefacción?». Cero
   código. Nada de portada estática roja.
2. **3–10 s — Referencia:** dos cuartos idénticos de techo alto
   parten de 16 °C; radiador bajo la ventana alta a la izquierda;
   se señala la región de interés (0,10 m del suelo, los
   tobillos) y la condición que se va a variar (ventilador de
   piso apuntando al techo, o nada).
3. **10–20 s — Cambio:** el calentamiento durante 300 s con el
   ventilador apagado y encendido; se ve la estratificación
   romperse con el chorro ascendente.
4. **20–24 s — Núcleo técnico:** sobre la simulación, fragmento
   FIJO de 1–6 líneas clave, letra grande. En CFD son líneas
   clave del diccionario + malla + parámetros reales (guía §2.3):
   usar líneas reales del caso OpenFOAM (solver, malla, 300 s) y
   mostrar la malla. El archivo completo queda en el repo y
   enlazado en la descripción.
5. **24–36 s — Contraste:** los dos cuartos con la misma escala
   de color (15–30 °C) a 300 s; se señala dónde divergen (los
   tobillos: 16,11 °C sin ventilador frente a 22,38 °C con él).
6. **36–42 s — Veredicto:** se responde la pregunta inicial con
   el número MEDIDO: a 0,10 m del suelo tras 300 s, con
   ventilador 22,38 °C frente a 16,11 °C sin él: **+6,27 °C**.
   (El reel original declaraba 3–4 °C: el valor medido es 6,27 °C
   y es el que se publica; la diferencia frente al reel queda
   documentada en `docs/verificacion.md`, no se ajusta.)
7. **42–45 s — Tarjeta final (3 s, diseño único):** fondo vino
   `#80001E`, «¡Suscríbete!» en dorado, lema «Ciencia y tecnología
   sin humo» en blanco, `@reoxlab` en dorado. Solo al final.

## Números (NO cambian; 300 s, a 0,10 m del suelo)

| Caso | Temperatura media a 0,10 m (°C) |
|---|---:|
| Sin ventilador | 16,11 |
| Con ventilador | 22,38 |
| Diferencia | **+6,27** |

Ambos cuartos parten de 16 °C. En la malla más gruesa se midieron
0,89 °C más sin ventilador (documentado en `docs/verificacion.md`).

## Qué quitar respecto a v0.1.0

- La portada estática roja de 0–3 s.
- La duración 46 s (ahora 45,0 s exactos).
- La tarjeta final de solo texto (ahora el diseño vino único).

## Render

Reutilizar `render/video_pygame.py` adaptando duraciones y escenas
al esqueleto de arriba (los campos no cambian). Añadir/actualizar
tests: duración 45,0 s; 1080×1920; 30 fps; pista de audio presente;
primer fotograma con simulación en movimiento (no portada);
tarjeta final solo en los últimos 3 s.

## Verificación antes de entregar

- `ffprobe`: 1080×1920, 30 fps, 45,0 s, pista de audio presente.
- Fotogramas leídos: t≈0 (gancho en movimiento), t≈22 (núcleo
  técnico), t≈39 (veredicto), t≈43,5 (tarjeta).
- `md5sum` del vídeo anotado en el informe.
- `git log --oneline -3` y `git status` limpio tras el push;
  HEAD = origin/dev.
- Crons (SOLO tras verificar): actualizar la ruta del vídeo en sus
  3 crons (IG/Threads, FB/YT, X).
