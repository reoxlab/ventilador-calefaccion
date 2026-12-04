# Modelo térmico del cuarto

Se compara el calentamiento del mismo cuarto con el ventilador apagado y encendido. Los dos casos parten del reposo a 16 °C. El ancho es de 4,0 m, la altura de 3,5 m y el espesor de la rebanada de 0,05 m. El eje horizontal es `x`, el eje vertical es `z` y la gravedad apunta hacia abajo con magnitud de 9,81 m/s². En la dirección `y` se usa una celda y las dos caras se declaran `empty`.

El reel muestra una ventana alta a la izquierda, un radiador debajo y un ventilador de piso a la derecha. Se reprodujo esa disposición a partir de las lecturas suministradas. Los parámetros térmicos y mecánicos que la referencia no publica se fijaron como hipótesis del caso. El intento de clonar el repositorio de Inviscid AI terminó con `Could not resolve host: github.com`. Se construyó la geometría propia desde cero. [Reel de Inviscid AI (1)](https://www.instagram.com/reel/Dfl_VQjhltI/) · [Archivos de Inviscid AI (2)](https://github.com/InviscidAI/OpenfoamCases)

## Fuentes y fronteras

La ventana ocupa entre 2,0 y 3,2 m de altura. Se prescribe una temperatura exterior común de 10 °C, con coeficientes efectivos de 2 W/(m² K) en la ventana y 0,5 W/(m² K) en el resto de las paredes, incluido el piso y el techo. Se usa `externalTemperature` para calcular la pérdida a partir de la temperatura de la superficie y de la conductividad efectiva del solver. Se impone adherencia en el perímetro, sin intercambio de masa con el exterior.

El radiador ocupa de 0,20 a 0,70 m de altura y su zona de calentamiento se extiende 0,10 m desde la pared. Se inyectan 13 W en el volumen de la rebanada, equivalentes a 260 W por metro de profundidad. Se eligió una potencia común como hipótesis para calentar el aire durante cinco minutos. El aporte se aplica a `e` mediante `semiImplicitSource` en `constant/fvModels`. Esta representación prescribe la potencia térmica, sin resolver el metal ni el circuito de agua.

Se selecciona una zona de impulsión entre 3,60 y 3,90 m en horizontal y entre 0,10 y 0,20 m en vertical. El ventilador se representa con `meanVelocityForce` y velocidad axial media objetivo de 1 m/s en sentido ascendente. En OpenFOAM 13 se coloca en `system/fvConstraints`. Así se conserva el aire en el recinto, sin simular aspas ni prescribir la velocidad de entrada por el piso. La restricción se activa únicamente en el caso con ventilador.

## OpenFOAM 13

Se usa `foamRun` con el módulo `fluid`, el paquete `heRhoThermo`, transporte `const`, energía `sensibleInternalEnergy` y ecuación de estado de Boussinesq. La densidad de referencia es de 1,20 kg/m³, el coeficiente de expansión de 0,00347 K⁻¹, la capacidad térmica de 1005 J/(kg K) y la viscosidad dinámica de 1,8 × 10⁻⁵ Pa s. Los números de Prandtl molecular y turbulento son 0,71 y 0,85. Para la turbulencia se usa el cierre realizable k–épsilon.

Se parte de `0/T` y se transporta la energía interna específica `e`, en J/kg. El campo obligatorio `T` usa temperatura absoluta dentro del solver. En la prueba de humo, el archivo inicial y el corte inicial contienen el escalar nativo `289.15`, equivalente a 16 °C. El solver escribió a 30 s un `T` no uniforme con dimensiones de temperatura y el corte presentó valores de 13,842 a 25,538 °C al restar el desplazamiento de 273,15. Se realiza esa conversión una sola vez al exportar. Se consultó el tutorial instalado en `/opt/openfoam13/tutorials/fluid/hotRoomBoussinesq`.

La malla base contiene 80 × 70 celdas cuadradas de 0,05 m y la prueba de sensibilidad usa 40 × 35 celdas de 0,10 m. Se conservan la posición y la potencia de la fuente. PIMPLE usa un corrector externo y dos de presión. Se emplea GAMG para `p_rgh` y PBiCGStab para `U`, `e`, `k` y `epsilon`. Se parte de 0,005 s con paso adaptativo, máximo de 0,10 s y número de Courant objetivo máximo de 0,9.

Se conservan campos ASCII cada 10 s con `purgeWrite 1`. Se usa `adjustableRunTime` para alinear el paso con el corte cada 5 s y alcanzar exactamente 300 s. El escritor `vtk` de OpenFOAM 13 produce VTK clásico ASCII en el plano medio. El lector acepta también PolyData XML ASCII con datos por celda. Se reconstruye la rejilla a partir de los centros de los polígonos, se interpola a 0,10 m y se promedia sobre todo el ancho. En los NPZ se conservan `T[t,z,x]` en °C y `U[t,z,x,2]` con las componentes horizontal y vertical en m/s. La temperatura del techo es el máximo de la fila superior y la temperatura media del cuarto pondera por el área uniforme de las celdas.

La aproximación bidimensional restringe la recirculación al plano del cuarto. Las pérdidas, la potencia y la impulsión se estimaron como entradas del modelo. Se omiten la radiación, la masa de los muros, las infiltraciones, el mobiliario y la geometría tridimensional. Las lecturas del reel sirven para una comparación entre casos. La validación con mediciones independientes queda pendiente.
