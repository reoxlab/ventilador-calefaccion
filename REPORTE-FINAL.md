# Reporte final — Ventilador y calefacción v0.2.0

Re-render de `ventilador-calefaccion` a **v0.2.0** según `SPEC.md` (esqueleto maestro de 45,0 s, guía de marca §2.3) en Skynet usando `/home/rixuko/venvs/reoxlab-render`. Las corridas de OpenFOAM 13 y todos los números medidos de `resultados/` se conservan intactos sin re-ejecutar el CFD. `texto-publicacion.md` se conserva sin cambios.

## Números medidos (sin cambios, 300 s, a 0,10 m del suelo)

| Magnitud (Tabla 1) | OpenFOAM (°C) | Reel (°C) | Desviación (°C) |
| --- | ---: | ---: | ---: |
| Tobillos, sin ventilador | 16,11 | 17–18 | −0,89 |
| Tobillos, con ventilador | 22,38 | 20–21 | +1,38 |
| Diferencia con menos sin ventilador | +6,27 | +3 a +4 | +2,27 |

Ambos cuartos parten de 16 °C. En la malla más gruesa se midieron 17,00 °C sin ventilador (+0,89 °C respecto a la malla base). Detalle completo en [Modelo](docs/modelo.md) y [Verificación](docs/verificacion.md).

## Vídeo v0.2.0 y verificación

- Archivo: `out/ventilador-calefaccion-9x16-v020.mp4` (17.538.928 bytes)
- MD5: `8fe6d7f97d8a81d95c0657ad07674e3d`
- `ffprobe`: `45.000000` s exactos, `1080 × 1920`, `30/1` fps (`1350` fotogramas), vídeo `h264` (`yuv420p`), pista de audio `aac` estéreo (`44100` Hz, `45.000000` s) con `assets/heroic-age.mp3` (sin voz genérica, sin narración, sin leyenda de crédito al autor en el vídeo).
- Estructura implementada en `render/video_pygame.py`:
  - Capas fijas (0–42 s): logotipo v2 gráfico (`/home/rixuko/v2-sitio/logotipo-horizontal-v2-blanco.png`) + `REOX LAB` en cabecera y pastilla `Simulado con OpenFOAM` en `y = 126–176`, dejando libres las zonas seguras.
  - 0–3 s (Gancho): ambos cuartos ya en movimiento desde el fotograma 0 con líneas de corriente animadas y pregunta en una línea («¿Ayuda el ventilador a la calefacción?»), sin portada roja.
  - 3–10 s (Referencia): ambos cuartos parten de 16 °C, ventana alta, radiador debajo, banda a 0,10 m (tobillos) y ventilador de piso apuntando al techo.
  - 10–20 s (Cambio): calentamiento de 0 a 300 s mostrando cómo el chorro ascendente rompe la estratificación.
  - 20–24 s (Núcleo técnico): malla `blockMesh` 80 × 70 (`5.600` celdas de `0,05` m), zonas `heaterZone` y `fanZone`, y fragmento fijo de 6 líneas reales de `openfoam/generar_caso.py` sobre la simulación.
  - 24–36 s (Contraste): ambos cuartos a 300 s con la misma escala isotérmica (15–30 °C) y valores en tobillos (`16,11 °C` frente a `22,38 °C`).
  - 36–42 s (Veredicto): diferencia medida `+6,27 °C` (`22,38 °C` vs `16,11 °C` a 0,10 m).
  - 42–45 s (Tarjeta final, 3 s): fondo vino `#80001E`, logo v2, `¡Suscríbete!` en dorado, `Ciencia y tecnología sin humo` en blanco y `@reoxlab` en dorado.
- Fotogramas inspeccionados en el MP4 final: `t ≈ 0 s`, `t ≈ 22 s`, `t ≈ 39 s` y `t ≈ 43,5 s`.

## Pruebas (`pytest`)

- Comando: `/home/rixuko/venvs/reoxlab-render/bin/python -m pytest -v`
- Resultado: **12 passed in 21.50s** (0 fallos): calibración y preservación de cifras medidas, registros OpenFOAM de producción (`openfoam/logs/`) + CSV/NPZ, unidades SI en textos, y validaciones del render v0.2.0 (esqueleto 45,0 s, fotograma 0 en movimiento, tarjeta final solo en `[42, 45)` s, `ffprobe`).

## Notas de entorno en Skynet

- Entorno de render: `/home/rixuko/venvs/reoxlab-render` (Python 3.14.4, pygame 2.6.1, numpy 2.5.5, pytest 9.2.0).
- Rutas locales de Skynet resueltas automáticamente en `render/video_pygame.py` con respaldo a rutas de Magi: logo v2 en `/home/rixuko/v2-sitio/logotipo-horizontal-v2-blanco.png` y tipografía Montserrat en `/home/rixuko/logisticarl-revision-v103/assets/fonts/Montserrat-Variable.ttf`.
- Crons: sin acceso a crons de publicación desde Skynet (`crontabs/rixuko/: Permission denied`); la actualización de ruta en los 3 crons (IG/Threads, FB/YT, X) queda pendiente en Magi.
