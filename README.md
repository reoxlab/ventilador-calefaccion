# Ventilador y calefacción

Dos cuartos de techo alto parten de 16 °C. Un radiador bajo la ventana calienta cada cuarto durante 300 s. En uno de ellos se impulsa aire hacia el techo con un ventilador de piso. Se compara la temperatura media a 0,10 m del piso con OpenFOAM 13 y se representa el flujo mediante líneas de corriente.

## Reproducción en Magi

Se usa el entorno de Magi con OpenFOAM 13, NumPy, pytest, Pygame, fontTools, FFmpeg y Montserrat. `Allrun` carga OpenFOAM y genera el caso antes de ejecutar la malla, sus comprobaciones y el solver. Los nombres de corrida requieren directorios nuevos. En la ejecución verificada se usó un proceso por corrida.

```bash
python3 openfoam/generar_caso.py openfoam/runs/ejemplo sin-ventilador --nprocs 1
mkdir -p openfoam/runs
NPROCS=1 nohup nice -n 19 openfoam/Allrun sin-ventilador sin-ventilador > openfoam/runs/sin-ventilador.launch.log 2>&1 &
NPROCS=1 nohup nice -n 19 openfoam/Allrun con-ventilador con-ventilador > openfoam/runs/con-ventilador.launch.log 2>&1 &
NPROCS=1 nohup nice -n 19 openfoam/Allrun sin-ventilador sin-ventilador-gruesa --gruesa > openfoam/runs/sin-ventilador-gruesa.launch.log 2>&1 &
wait
PY=/home/rixuko/venvs/wifi-es-luz/bin/python
nice -n 19 "$PY" scripts/postprocesar.py --gruesa
nice -n 19 "$PY" render/video_pygame.py
nice -n 19 "$PY" -m pytest -q
```

## Resultados

La Tabla 1 muestra el promedio a 0,10 m del piso después de 300 s de calentamiento.

| Comparación (Tabla 1) | Temperatura (°C) |
| --- | ---: |
| Sin ventilador | 16,11 |
| Con ventilador | 22,38 |
| Diferencia con menos sin ventilador | +6,27 |

El ventilador elevó la temperatura a la altura de los tobillos en este modelo. La temperatura con ventilador y la diferencia superaron la tolerancia frente al reel. En la malla más gruesa se midieron 0,89 °C más sin ventilador. Se documentan el [modelo](docs/modelo.md) y la [verificación](docs/verificacion.md).

## Archivos locales

Los campos nativos, cortes, mallas generadas y registros originales en `openfoam/runs/` quedan fuera del control de versiones por volumen. Se conservan los registros de producción comprimidos y los campos de la rejilla para reproducir el vídeo. Los cortes sueltos `.vtp` y `.vtu`, el MP4, los fotogramas, los registros del render, las copias de entrega, la salida de Graphify, los entornos virtuales y las cachés quedan fuera del repositorio. El vídeo v0.2.0 (45,0 s, esqueleto maestro) se genera en `out/ventilador-calefaccion-9x16-v020.mp4` con `/home/rixuko/venvs/reoxlab-render/bin/python render/video_pygame.py`.

Música del vídeo: «Heroic Age», Kevin MacLeod (incompetech.com), Creative Commons Atribución 3.0. Se recorta el tramo para el vídeo y se aplica un fundido de salida. [Licencia CC BY 3.0](https://creativecommons.org/licenses/by/3.0/)
