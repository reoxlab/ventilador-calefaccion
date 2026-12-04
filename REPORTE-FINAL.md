# Reporte final — Ventilador y calefacción v0.1.0

Las dos corridas base y la corrida de malla gruesa llegaron a 300 s en Magi. Las tres mallas dieron `Mesh OK`. La simulación estimó 6,27 °C de aumento a 0,10 m del suelo con el ventilador. La temperatura con ventilador y la diferencia quedaron fuera de tolerancia frente al reel.

## Calibración a 300 s

La Tabla 1 muestra la desviación con signo respecto al extremo más próximo del intervalo del reel. Se aplicó una tolerancia de 1,00 °C.

| Magnitud (Tabla 1) | OpenFOAM (°C) | Reel (°C) | Desviación (°C) |
| --- | ---: | ---: | ---: |
| Tobillos, sin ventilador | 16,11 | 17–18 | −0,89 |
| Tobillos, con ventilador | 22,38 | 20–21 | +1,38 |
| Diferencia con menos sin ventilador | +6,27 | +3 a +4 | +2,27 |

La malla gruesa dio 17,00 °C en tobillos sin ventilador, 0,89 °C por encima de la base. Se impusieron 3,90 kJ de calor por rebanada. Las pérdidas estimadas por pared y ventana fueron de 0,726 kJ sin ventilador y 0,830 kJ con ventilador. El balance completo queda pendiente. Se usaron propiedades de frontera e impulsión estimadas y una rebanada bidimensional. [Modelo](docs/modelo.md) · [Verificación](docs/verificacion.md)

## Pruebas y entregables en Magi

Pasaron 5 pruebas y fallaron 2 de calibración en 0,45 s. Los fallos corresponden a la temperatura con ventilador y a la diferencia de la Tabla 1. Se ejecutó `nice -n 19 /home/rixuko/venvs/wifi-es-luz/bin/python -m pytest -q`.

El vídeo se renderizó en Magi. `ffprobe` confirmó 46,00 s, 1080 × 1920 px, 30 fps, H.264 y audio AAC estéreo. Se inspeccionaron la portada, la mitad de la animación y el veredicto. El MD5 es `cce7f392bdca6a36d26d368f0dac0a2c`. [Vídeo](out/ventilador-calefaccion-9x16.mp4)

La copia del texto sujeto a revisión está en `/home/rixuko/ventilador-calefaccion/entrega/texto-publicacion.md`. El vídeo y el texto quedaron en Magi para la entrega por la vía prevista. [Texto de publicación](entrega/texto-publicacion.md)

El grafo local se generó con 96 nodos, 156 aristas y 11 comunidades. Graphify informó que `pyproject.toml` no produjo nodos. Los archivos candidatos a control de versiones se mantuvieron por debajo de 10 MB. [Informe de Graphify](graphify-out/GRAPH_REPORT.md)

## Bloqueos y decisiones

- **Git y Gitea.** `git init -b dev` falló con `.git/hooks/: Read-only file system`. Quedaron pendientes la configuración del remoto, el commit, el push y la igualdad entre `ls-remote` y `HEAD`. La comprobación directa de SSH terminó antes de conectar, con `Bad owner or permissions on /etc/ssh/ssh_config.d/20-systemd-ssh-proxy.conf`.
- **Nota de Obsidian.** Se leyó la plantilla y se preparó la nota en `entrega/`. `sudo -n` quedó bloqueado por `no new privileges`. Quedaron pendientes la escritura en la bóveda, la asignación a `reox:reox` y la verificación de modos y ACL. [Nota preparada](<entrega/Ventilador calefacción — v0.1.0.md>)
- **Referencia y ejecución.** El clon de upstream falló porque el entorno no resolvió `github.com`. Se implementó un caso propio. PMIx no pudo abrir un socket con dos procesos, por lo que se usó uno por corrida con prioridad 19. Se usó la fuente volumétrica de 13 W tras una excepción con la condición de potencia superficial en el primer arranque en serie.
