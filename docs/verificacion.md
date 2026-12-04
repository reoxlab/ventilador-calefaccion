# Verificación de la simulación

La prueba de humo terminó a 30 s con 5.600 celdas y un proceso. Se midieron 12,05 s de pared, equivalentes a 0,402 s de pared por segundo simulado. La extrapolación lineal da 241 s de pared acumulados para dos corridas de 300 s a la misma velocidad. La estimación usa el caso sin ventilador. El chorro reduce el paso adaptativo cuando aumenta el número de Courant.

La Tabla 1 registra los tiempos de pared y el resultado de `checkMesh`. Se conservan los registros completos en `openfoam/runs/` y su copia comprimida en `openfoam/logs/`. A 300 s la malla gruesa dio 16,998 °C a la altura de los tobillos y la base dio 16,105 °C. La diferencia de +0,893 °C muestra sensibilidad al tamaño de celda. Se dispuso de dos resoluciones y se probó únicamente el cuarto sin ventilador. La estimación del orden de convergencia queda pendiente.

La prueba inicial con dos procesos terminó antes de entrar al solver. PMIx devolvió `socket() failed with errno=1` y no encontró interfaces para sus conexiones. El primer arranque en serie usó potencia prescrita en el parche del radiador y terminó a 0,006 s con una excepción de coma flotante en `realizableKE`. Esa condición impone 520 W/m² sobre 0,025 m² y puede requerir un gradiente de temperatura elevado cerca de una pared al arranque. Se cambió la representación del radiador a una fuente volumétrica de la misma potencia junto a la pared, como admite la especificación. Las corridas de producción se ejecutaron en serie.

| Corrida (Tabla 1) | Celdas | Final (s) | Pared (s) | Malla | Courant máximo registrado |
| --- | ---: | ---: | ---: | --- | ---: |
| Humo | 5.600 | 30 | 12,05 | Mesh OK | 0,927 |
| Sin ventilador | 5.600 | 300 | 128,03 | Mesh OK | 0,927 |
| Con ventilador | 5.600 | 300 | 457,56 | Mesh OK | 0,931 |
| Sin ventilador, malla gruesa | 1.400 | 300 | 22,64 | Mesh OK | 0,790 |

Las tres corridas de producción alcanzaron `End` después de 300 s. Los mayores residuos finales de `U`, `e`, `k` y `epsilon` se mantuvieron por debajo de 10⁻⁸. El mayor residuo registrado al terminar un corrector de presión fue 0,0174 sin ventilador, 0,0352 con ventilador y 0,0225 en malla gruesa. El solver acotó valores negativos de `k` del orden de 10⁻¹¹ o menores en magnitud. El Courant registrado superó brevemente el objetivo de 0,9.

## Comparación con el reel

La Tabla 2 muestra la evolución de la temperatura media a 0,10 m. La Tabla 3 compara los resultados de cada caso a 300 s con los intervalos leídos en el reel. Se calcula la desviación con signo respecto al extremo más próximo. La tolerancia es de 1,00 °C sobre esa distancia y se aplica a ambos casos y a su diferencia.

| Tiempo (Tabla 2) | Sin ventilador (°C) | Con ventilador (°C) |
| ---: | ---: | ---: |
| 60 s | 15,64 | 18,68 |
| 180 s | 16,13 | 21,82 |
| 300 s | 16,11 | 22,38 |

| Magnitud a 300 s (Tabla 3) | Simulación (°C) | Reel (°C) | Desviación (°C) | Evaluación |
| --- | ---: | ---: | ---: | --- |
| Tobillos, sin ventilador | 16,11 | 17–18 | −0,89 | Dentro de tolerancia |
| Tobillos, con ventilador | 22,38 | 20–21 | +1,38 | Fuera de tolerancia |
| Diferencia con menos sin ventilador | +6,27 | +3 a +4 | +2,27 | Fuera de tolerancia |

La temperatura media del cuarto a 300 s fue de 19,80 °C sin ventilador y 19,70 °C con ventilador. El máximo en la fila junto al techo fue de 23,84 °C y 22,26 °C, respectivamente. La impulsión cambió la distribución térmica y elevó la temperatura a 0,10 m en este caso. La simulación conserva el signo del efecto del reel y lo estima con mayor magnitud.

La malla gruesa eleva la temperatura calculada sin ventilador en 0,89 °C, de modo que la predicción a 0,10 m depende de la resolución cerca del piso. La potencia del radiador, las pérdidas de las paredes y la velocidad del ventilador son hipótesis. La rebanada también restringe el retorno del aire al plano y puede concentrar el transporte de aire cálido por la zona baja. Se conserva la desviación medida. Para atribuirla a un parámetro haría falta variar ese parámetro o contar con los datos del cuarto del reel.

## Aporte y pérdidas

Se impusieron 13 W de calor en los dos casos durante 300 s, equivalentes a 3,90 kJ por rebanada. Se integró por trapecios la pérdida de pared y ventana a partir de `wallHeatFlux.dat`, con muestras cada 10 s y el valor inicial del registro igual a cero. Se obtuvieron 0,726 kJ de pérdida sin ventilador y 0,830 kJ con ventilador. A 300 s las pérdidas instantáneas fueron de 2,90 W y 3,56 W. Estas integrales estiman el intercambio térmico de frontera. El cierre completo de energía y el trabajo mecánico del ventilador quedan pendientes.

## Pruebas y vídeo

Se ejecutó `nice -n 19 /home/rixuko/venvs/wifi-es-luz/bin/python -m pytest -q` en Magi. Pasaron 5 de 7 pruebas. Fallaron las dos comparaciones indicadas en la Tabla 3 para el caso con ventilador y para la diferencia. Se conservó la tolerancia de 1,00 °C.

El contenedor verificado con `ffprobe` dura 46,00 s y contiene vídeo H.264 a 1080 × 1920 px, 30 fps y audio AAC estéreo. Se extrajeron e inspeccionaron tres fotogramas del MP4 final. Los rótulos quedan dentro del cuadro. Los colores se saturan en los extremos de la escala de 15 a 30 °C.

| Fotograma (Tabla 4) | Tiempo del vídeo | Observación |
| --- | ---: | --- |
| `out/portada.png` | 1 s | Título y subtítulo completos en Montserrat, sobre una franja vino y fondo carbón. |
| `out/mitad.png` | 19 s | Los dos paneles muestran el campo térmico y las flechas de corriente. Se lee la escala común en °C. Se distingue la recirculación grande del panel con ventilador y su ascenso por la derecha. |
| `out/veredicto.png` | 39 s | Se leen 16,11 °C y 22,38 °C a 300 s, con la diferencia de 6,27 °C. |
