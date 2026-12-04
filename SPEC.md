# ESPECIFICACIÓN — Proyecto Reox Lab «ventilador-calefaccion» (una sola pasada)

Eres el implementador. Trabajas en Magi como rixuko, en `~/ventilador-calefaccion`.
Alcance autorizado por Francisco (2026-12-04 13:28 CST): repo Gitea NUEVO
`fpena/ventilador-calefaccion`, privado, rama `dev`, en Magi. Programar, probar,
commitear y pushear a Gitea. SIN GitHub. Solo ese repo/rama/máquina.
Si un comando te bloquea o algo no funciona tras UN intento de diagnóstico,
NO lo rodees con atajos: documenta el estado exacto y sigue con el resto;
el reporte final debe decir qué quedó bloqueado y por qué.

OJO: en Magi corren otros trabajos (etapa F de la escudería, el finisher de
triangulo-arrastre, el coordinador de dzhanibekov): usa `nice 19` en todo lo
pesado y como máximo 2 procesos por corrida OpenFOAM.

REGLAS DURAS
- TODA función en español comentada (docstring: qué hace, parámetros,
  qué devuelve, supuestos/unidades/casos límite). Sin excepciones:
  helpers, scripts, tests.
- Render de vídeo SOLO en Magi, nunca en otra máquina.
- NO Argon. NO Opus 5.5. Tú eres gpt-6.2-sol (Codex, cuenta gabbellence).
- NO inventes datos: toda cifra del caso viene de la referencia o de tus
  corridas. Si un valor difiere de la referencia, explícalo, no lo escondas.
- Temperaturas SIEMPRE en °C. Excluir la escala térmica imperial de todos los
  archivos del proyecto (código, documentación y texto de publicación).

REFERENCIA (reel verificado por navegador 2026-12-04 12:22–12:32 CST)
- Reel @inviscidai (Inviscid AI) «Does a fan help the heating in a room
  with a high ceiling?» (https://www.instagram.com/reel/Dfl_VQjhltI/),
  ~1:50 min reales en bucle, simulación de 0:00 a ~5:00 min simulados,
  animación CFD vertical 9:16, fondo negro, texto blanco en inglés,
  SIN narración, solo música («Workday» de Scott Dugdale, con licencia —
  NOSOTROS NO LA USAMOS).
- Dos cuartos idénticos apilados, techo alto, ventana alta a la izquierda
  y radiador blanco/gris debajo de ella (abajo a la izquierda de cada
  panel); franja gris de la derecha es la pared. Escala «air temperature»
  de 15 a 30 °C, nota «both rooms start at 16 °C».
- Panel superior «no fan»: a la altura de los tobillos 17 °C (luego
  18 °C); el calor queda estratificado: capa cálida roja/naranja pegada
  al techo, zona baja azul fría.
- Panel inferior «fan aimed at the ceiling»: ventilador de piso pequeño
  (disco negro/gris en la esquina inferior derecha) apuntando recto hacia
  el techo; tobillos 20 °C (luego 21 °C); el chorro ascendente genera un
  gran remolino que mezcla el aire.
- Diferencia final: 3–4 °C a favor del ventilador. Flujo dibujado con
  líneas finas negras curvas (streamlines) que forman remolinos.
- Pie: calentaron el mismo cuarto frío de un piso viejo de Berlín dos
  veces, con el radiador bajo la ventana alta, una vez solo y otra con un
  ventilador pequeño apuntando al techo; archivos del caso en
  github.com/InviscidAI/OpenfoamCases (referencia en docs, NO copiar su
  caso tal cual: el nuestro es propio).
- UPSTREAM: intenta clonar github.com/InviscidAI/OpenfoamCases en Magi y
  busca el caso de este reel (cuarto de techo alto con ventilador y
  calefacción); si lo encuentras, copia ESA carpeta a
  `referencia/upstream/` (sin `.git`) y cita la fuente en `docs/modelo.md`.
  Si no está o no se puede clonar, construye el caso propio desde cero
  con los números del reel como referencia y documenta que el upstream no
  se pudo usar.

TAREA 1 — REPO Y ESTRUCTURA
- `cd ~/ventilador-calefaccion && git init -b dev` (el repo Gitea YA existe,
  vacío, rama por defecto dev; NO lo recrees).
- Remoto: `git remote add origin ssh://git@192.168.1.113:2222/fpena/ventilador-calefaccion.git`
  (mismo patrón que `~/ac-vs-ventilador`: verifica con `git remote -v` allí
  si dudas; la llave SSH de rixuko en Magi ya está registrada en Gitea).
- Estructura:
  ```
  ventilador-calefaccion/
    README.md  docs/modelo.md  docs/verificacion.md  texto-publicacion.md
    referencia/upstream/  (si se pudo clonar)
    openfoam/  (generador del caso + Allrun + logs de corrida)
    scripts/   (postproceso, exportación de campos)
    resultados/ (history_<caso>.csv, resumen.json, campos_<caso>.npz)
    render/    (renderer pygame + escenas)
    tests/     (pytest)
    out/       (vídeo final ventilador-calefaccion-9x16.mp4)
    assets/    (heroic-age.mp3)
    pyproject.toml  .gitignore
  ```
- `.gitignore`: `graphify-out/`, `.venv/`, `__pycache__/`, `openfoam/runs/`
  (los campos voluminosos NO se commitean), `*.vtp`, `*.vtu`, `out/*.mp4`
  (el vídeo NO va al repo; solo se entrega en la VM). Límite: ningún
  archivo commiteado > 10 MB; lista en README.md lo que queda fuera y por qué.

TAREA 2 — CASO OPENFOAM 13 (verificado por Rixuko; investiga lo que falta
con el tutorial)
- OpenFOAM 13 en Magi: `/opt/openfoam13`, cargar con
  `export HWLOC_COMPONENTS=-gl; . /opt/openfoam13/etc/bashrc` en cada
  invocación (quirk de shells no interactivos). Referencias hermanas:
  `~/ventilador-techo` (mira `ESPECIFICACION-CODEX.md`,
  `openfoam/generar_caso.py`, `system/` y `constant/`: ahí está la receta
  OF13 completa) y `~/ventilador-dentro-fuera/repo/openfoam` (template,
  mesh, planos, resultados).
- En OF13 `buoyantBoussinesqPimpleFoam` YA NO EXISTE como binario. El
  equivalente es el solver MODULAR `fluid`, invocado con `foamRun`:
  `controlDict` lleva `solver fluid;` (NO `application ...`).
- Boussinesq en OF13 se configura por `constant/physicalProperties`
  (mira `/opt/openfoam13/tutorials/fluid/hotRoomBoussinesq/`):
  `thermoType { type heRhoThermo; mixture pureMixture; transport const;
  thermo eConst; equationOfState Boussinesq; specie specie;
  energy sensibleInternalEnergy; }`, con `rho0 1.20`, `T0 289.15` (16 °C),
  `beta 0.00347`, `Cv 1005`, `mu 1.8e-5` (rho*nu), `Pr 0.71`, `Prt 0.85`.
  Y `constant/momentumTransport` con `simulationType RAS; RAS { model
  realizableKE; ... }`.
- INVESTIGA Y VERIFICA la convención T/e en OF13 como hizo ventilador-techo
  (mira su `docs/modelo.md` y su `ESPECIFICACION-CODEX.md`): haz una
  corrida corta y CONFIRMA que T inicial es 289.15 K y que los campos
  escritos contienen T en kelvin. Documenta la convención en `docs/modelo.md`.
- Geometría (rebanada 2D, una celda de espesor, `empty` delante/detrás —
  como el original, que es una vista lateral): cuarto 4,0 m de ancho ×
  3,5 m de alto (techo alto). Ventana alta en la pared izquierda (franja
  en la parte superior izquierda); radiador bajo la ventana, junto a la
  pared izquierda, en la parte inferior izquierda (placa de ~0,5 m de alto).
  Ventilador de piso pequeño en la esquina inferior derecha: zona de
  ~0,3 m de ancho que impulsa aire hacia arriba (meanVelocityForce
  vertical o parche de velocidad fija — decide y documenta; el chorro debe
  apuntar recto al techo, como en el original).
- Radiador: temperatura fija (p. ej. 50 °C) o fuente de calor documentada;
  elige lo que reproduzca la estratificación del original y documenta la
  elección y su potencia equivalente.
- Paredes: pérdida de calor al exterior documentada (h y T exterior; el
  cuarto empieza frío a 16 °C y se calienta solo por el radiador).
- `constant/g`: `(0 0 -9.81)` si el eje vertical es z, o su equivalente
  según la orientación de tu malla (documenta la orientación elegida).
- `fvOptions`: conserva `meanVelocityForce` del ventilador (VERIFICA que
  existe en OF13; si cambió de nombre o sintaxis, adapta y documenta) y
  la fuente del radiador.
- `system/fvSchemes` y `system/fvSolution`: adapta de ventilador-techo
  (PIMPLE, nOuterCorrectors 1, nCorrectors 2; `p_rgh` GAMG;
  `(U|e|k|epsilon)` PBiCGStab — en OF13 con thermo `e`, el campo de
  energía es `e`, no `T`).
- Malla: blockMesh estructurada; celda ~0,05 m (80×70 ≈ 5.600 celdas en
  la rebanada); `checkMesh` debe decir Mesh OK. Refinamiento local junto
  al radiador y al ventilador si hace falta (documenta).
- `controlDict`: endTime 300, deltaT ajustable con maxCo 0.9,
  writeControl runTime, writeInterval 10 s, purgeWrite 1,
  writeFormat ascii (NO binary: el postproceso lee ASCII), y el
  functionObject `surfaces` (plano medio, fields (U T), writeInterval
  5–10 s) para el postproceso y el renderer.
- Sensibilidad de malla: repite el caso SIN ventilador con malla 2× más
  gruesa y compara la temperatura en tobillos a 300 s; documenta la
  diferencia en `docs/verificacion.md`. Si el tiempo no alcanza, haz al
  menos la comparación con la malla base en dos pasos de tiempo distintos
  y documenta lo que se hizo y lo que quedó pendiente.

TAREA 3 — CORRER LOS DOS CASOS (sin-ventilador / con-ventilador)
- Primero PRUEBA DE HUMO: genera el caso sin ventilador, corre hasta
  t=30 s, mide segundos de pared por segundo simulado y proyecta el total
  de las 2 corridas a 300 s.
- Las DOS corridas, cada una con NPROCS=2 como máximo (con `nice 19`),
  lanzadas con nohup y sus logs en `openfoam/runs/<caso>/log.*`.
- Verifica en cada log: `Mesh OK` en checkMesh, que el solver avanza
  (tiempo final 300), y que no hay divergencia (residuales acotados).
  Guarda `log.blockMesh`, `log.checkMesh`, `log.solver` por caso.

TAREA 4 — POSTPROCESO Y CALIBRACIÓN
- NO hay pandas ni pyvista en Magi y NO los instales: parsea los `.vtp`
  de `postProcessing` con stdlib (`xml.etree`) + numpy (como
  ventilador-techo; mira su `scripts/postprocesar.py`).
  (Si `pip install` de algo hace falta, usa SOLO un venv del proyecto.)
- `scripts/postprocesar.py`: para cada caso y cada instante, temperatura
  media a la altura de los tobillos (z = 0,10 m, media sobre la anchura
  del cuarto) en °C; también T media del cuarto y T máxima (techo) para
  documentar la estratificación.
- Salidas en `resultados/`: `history_<caso>.csv` (tiempo + T_tobillos +
  T_media + T_techo en °C), `resumen.json` (T en tobillos a 60/180/300 s
  por caso, diferencia a 300 s), `campos_<caso>.npz` (rejilla x, z y
  T[t,z,x] en °C y U[t,z,x] en m/s, para el renderer; comprime con
  `np.savez_compressed`).
- Calibración: compara con el original: sin ventilador 17–18 °C a ~300 s;
  con ventilador 20–21 °C; diferencia 3–4 °C. Tolerancia ±1,0 K por valor
  (el original se leyó de la pantalla, no es un CSV). Escribe la tabla en
  `docs/verificacion.md` con TODAS las desviaciones; si algún valor cae
  fuera de ±1,0 K, explícalo (no lo escondas). Si el veredicto cambia de
  signo (el ventilador NO ayuda), el veredicto es el medido: el vídeo dice
  lo que salió, no lo que decía el original.

TAREA 5 — TESTS (pytest, en Magi, TODO en verde)
- Usa el venv verificado `/home/rixuko/venvs/wifi-es-luz/bin/python`
  (Python 3.11.18, pygame 2.6.1) para pytest y para el render; si
  prefieres un venv propio del proyecto, créalo en `.venv` con pytest,
  numpy y pygame. `pyproject.toml` con `testpaths = ["tests"]`.
- `tests/test_calibracion.py`: T en tobillos a 300 s por caso vs original
  con tolerancia ±1,0 K (usa `resultados/resumen.json`; si un valor está
  fuera, el test FALLA y el reporte debe explicarlo — no subas la
  tolerancia para que pase).
- `tests/test_caso.py`: existen todos los archivos del caso generado
  (blockMeshDict, 0/, constant/, system/), `checkMesh` dice Mesh OK,
  los dos `history_*.csv` existen y terminan en t=300.
- `tests/test_video.py`: existe `out/ventilador-calefaccion-9x16.mp4` y
  `ffprobe` da duración 40–50 s y resolución 1080×1920.
- `tests/test_textos.py`: ningún archivo `.py`, `.md` o `.txt` del
  proyecto contiene el símbolo ni el nombre de la escala térmica imperial.
- Corre pytest `-q` y deja TODO en verde. Reporta el número de tests.

TAREA 6 — VÍDEO 1080×1920, 40–50 s, con música (render SOLO en Magi)
- `render/video_pygame.py` con pygame headless (`SDL_VIDEODRIVER=dummy`,
  sin pantalla), ensamblado con ffmpeg por tubería (mira como referencia
  `~/ac-vs-ventilador/render/video_pygame.py` y
  `~/ventilador-techo/render/video_pygame.py`: estructura, tubería ffmpeg,
  y cómo dibujan campos; usa Montserrat de `/home/rixuko/.fonts/
  Montserrat-Variable.ttf`, NO DejaVu).
- Música: copia `/home/rixuko/volumen-cilindricas/assets/heroic-age.mp3`
  a `assets/heroic-age.mp3` («Heroic Age» de Kevin MacLeod, CC-BY 3.0,
  acreditada en el cierre y en el README).
- Formato: 1080×1920, 30 fps, 40–50 s, CON audio (música), salida
  `out/ventilador-calefaccion-9x16.mp4`.
- Estructura:
  - 0–3 s: portada carbón con título «¿Ayuda el ventilador a la
    calefacción?» + «Techo alto, radiador bajo la ventana» + «Reox Lab».
  - 3–35 s: animación: DOS paneles apilados (SIN VENTILADOR / CON
    VENTILADOR), cada uno la vista lateral del cuarto con el campo T
    (ISOTERMAS: escala de color ÚNICA 15–30 °C para los dos paneles,
    barra a la derecha, en °C) y las LÍNEAS DE FLUJO del campo U real
    (con flechitas, no solo color), reloj «t = 87 s» (tiempo simulado
    0–300 s). Dibuja la ventana alta a la izquierda, el radiador como
    franja cálida bajo ella, y en el panel inferior el ventilador de piso
    con su chorro ascendente. Valores en vivo por panel: T en los
    tobillos (0,10 m), actualizándose con el tiempo.
  - 35–44 s: RESULTADO: tabla de T en tobillos a 300 s por caso +
    diferencia + veredicto con TUS valores medidos («Con ventilador, los
    tobillos llegan a X °C frente a Y °C sin él: Z °C de diferencia»,
    o el veredicto medido si difiere del original).
  - 44–46 s: lema «Ciencia y tecnología sin humo» + @reoxlab + crédito
    «Simulado con OpenFOAM» + crédito de la música.
- Marca: vino #80001E, dorado #CCA757, carbón #131315, Montserrat.
- Verifica el vídeo: `ffprobe` (duración, 1080×1920, con pista de audio),
  extrae 3 fotogramas (portada, mitad, veredicto) y míralos con tus
  propios ojos (descríbelos en `docs/verificacion.md`): que no haya
  texto cortado, que las líneas de flujo se vean y que la escala diga °C.

TAREA 7 — TEXTOS Y DOCS
- `README.md`: qué es, cómo se reproduce (generar caso, correr, postprocesar,
  tests, render), resultados en una tabla, límites, qué NO se commitea.
- `docs/verificacion.md`: calibración (tabla completa), tests, verificación
  del vídeo (fotogramas), desviaciones y decisiones.
- `texto-publicacion.md`: título, descripción y hashtags para Instagram/
  TikTok/YouTube Shorts (en español, con los datos medidos, sin unidad imperial de temperatura,
  marcado como «sujeto a revisión de Francisco»). NO publiques nada.
- Copia `texto-publicacion.md` TAMBIÉN a la ruta que te diga el reporte
  final (el vídeo y el texto se entregan en la VM por otra vía; tú NO
  los copies a la VM).

TAREA 8 — NOTA OBSIDIAN (en Magi)
- Mira primero la plantilla:
  `/home/reox/reoxlab/ReoxLab/Notas/Proyectos/ventilador-dentro-fuera/
  Ventilador dentro-fuera — v0.1.0.md` y replica su formato.
- Crea `/home/reox/reoxlab/ReoxLab/Notas/Proyectos/ventilador-calefaccion/
  Ventilador calefacción — v0.1.0.md` con resumen, datos, resultados,
  calibración, límites y enlace al repo.
- Permisos (TODO bajo `sudo -n`, en UN solo comando, NUNCA chown antes
  que chmod como rixuko): propietario `reox:reox`, directorio modo 2775,
  archivos 664, ACL `user:rixuko:rw-` en los archivos. Patrón:
  `sudo -n chown -R reox:reox <carpeta> && sudo -n chmod 2775 <carpeta> &&
  sudo -n chmod 664 <archivos> && sudo -n setfacl -m u:rixuko:rw- <archivos> &&
  sudo -n setfacl -m m::rw- <archivos>`.
  Verifica después con `ls -l` y `getfacl` que reox puede leer el archivo.

TAREA 9 — GRAPHIFY (local, en Magi)
- En `~/ventilador-calefaccion`, con `~/.local/bin` en el PATH (SSH no
  interactivo): `graphify extract . --code-only` y luego
  `graphify cluster-only . --no-label` (mira `~/ac-vs-ventilador/
  graphify-out/` como ejemplo de resultado). `graphify-out/` va al
  `.gitignore` (NO se commitea). Si `graphify` no está en el PATH,
  usa la ruta completa `~/.local/bin/graphify`.

TAREA 10 — COMMIT Y PUSH
- `git add` todo menos lo ignorado; `git commit` en `dev` con mensaje
  claro (v0.1.0 + qué incluye). `git push -u origin dev`.
- Verifica: `git ls-remote origin dev` == `git rev-parse HEAD`.
- NO toques ninguna otra rama. NO GitHub.

REPORTE FINAL (escríbelo en `REPORTE-FINAL.md` en el repo y devuélvelo
como tu resultado):
- HEAD del commit en dev + confirmación ls-remote == local.
- Tests en verde (número exacto) y comando usado.
- Vídeo: md5, duración y resolución (ffprobe), ruta `out/`.
- Tabla de calibración: T en tobillos a 300 s por caso (tuyo vs original,
  desviación) y diferencia.
- Calor aportado / balance si lo mediste.
- Cualquier límite, desviación o bloqueo, con el estado exacto.
