---
name: clawd-animaciones
description: Generador de animaciones de Claude — pixel art de Clawd (poses medidas, motor por fotogramas, réplica desde código o video), animaciones nuevas de objetos y escenas inventadas desde lo que pide el prompt (piezas básicas + método, no una galería), efectos que se enciman sobre cualquier animación, MP4 listo para Instagram (4:5, 9:16) y labels de carga con la estrella animada ("✻ Thinking…", también con copo para diciembre). Úsala para crear desde un pedido, replicar o regenerar una animación pixel art, un efecto o un label de carga. Lo terminado se guarda y se entrega desde la skill clawd-biblioteca.
---

# Clawd — generador de animaciones

Clawd se anima **por cuadros, no por interpolación**: entre dos formas de pixel
art no hay tween posible. Todo aquí parte de eso.

**Dos skills enlazadas:**

| Skill | Carpeta | Hace |
|---|---|---|
| `clawd-animaciones` (esta) | `Desktop\Animaciones - Clawd` | Genera: método, motor, recetas |
| `clawd-biblioteca` | `Desktop\Clawd - Biblioteca` | Almacena y entrega: archivos terminados, `CATALOGO.md`, fuentes |

Aquí no se guarda ninguna animación terminada. **Antes de generar, leer el
`CATALOGO.md` de `clawd-biblioteca`**: si ya existe, se entrega desde la
biblioteca y no se gasta nada más.

**Hay una tercera skill que consume de la biblioteca:** `anthro-pic-brand`
(`Desktop\anthro-pic-brand`) compone los posts y mete animaciones en ellos.
Hoy usa `paseo` en su pieza de terminal, en PNG fijo y en MP4. Regenerar `paseo`
cambia esa pieza: avisar antes.

## Dónde corre

Se recomienda **Claude Code en la terminal de la PC de Ramses**, donde está todo
probado. También funciona en **claude.ai web**, con estas diferencias:

| | Claude Code (recomendado) | claude.ai web |
|---|---|---|
| Carpetas | `Desktop\Animaciones - Clawd` y `Desktop\Clawd - Biblioteca` | La carpeta donde está montada cada skill. No hay escritorio |
| Dónde sale lo generado | Directo en la biblioteca | En la carpeta de salida de la conversación, para descargar. Las skills son de solo lectura: lo nuevo **no** queda en la biblioteca hasta volver a subir su ZIP o generarlo en Claude Code |
| Comando | `python` | `python3` |
| GIF, WebP, SVG, hoja, CSS, bloque HTML | Sí | Sí (Pillow y numpy) |
| MP4 | Sí | Solo si hay ffmpeg. Si no hay, probar `pip install imageio-ffmpeg`; si tampoco se puede, el script avisa y entrega lo demás |
| Labels de carga | Sí, con Cascadia Mono y Segoe UI Symbol de Windows | Sí, con las fuentes de `assets/fuentes/` (Cascadia Mono y Noto Sans Symbols 2). La estrella cambia apenas de trazo |
| Verificar SVG (`cairosvg`) | Sí | Si falta, se avisa y se sigue |
| Replicar desde el código de una página | Sí | **No**: necesita Chrome y abrir páginas web |
| Replicar desde video | Sí | Solo si hay ffmpeg |

En claude.ai, al empezar, correr `python3 -c "import PIL, numpy"` y `ffmpeg -version`
para saber qué hay antes de prometer formatos.

## Input — estricto

Cada pedido trae exactamente estos campos. **Si falta uno obligatorio, se
pregunta; no se inventa.**

| Campo | Obligatorio | Valores |
|---|---|---|
| `modo` | sí | `entregar` · `replicar` · `crear` |
| `nombre` | sí | `clawd-<accion>` en minúsculas con guiones: `clawd-confeti` |
| `destino` | sí | web · WhatsApp/Notion · Instagram · sitio propio · Claude Design · pose suelta |
| `fuente` | solo en `replicar` | ruta o URL de la referencia **y** cuál animación dentro de ella |
| `guion` | solo en `crear` | la acción por tiempos (ver abajo) |
| `fondo` | no | crema `#faf9f5` (por defecto). Para blanco u oscuro se entrega el GIF transparente o el WebP; un MP4 sobre oscuro se regenera pasando `fondo=(20, 20, 19)` a `construir()` en la receta. Nunca naranja |

**`guion` (modo `crear`)** — la secuencia de poses, cada una con su duración en
tiempos de 1/12 s, y si hace bucle:

```
caminando.quieto 5 · caminando.parpadeo 1 · confeti.A1 1 · confeti.A2 2 · confeti.A3 1   bucle: sí
```

Cada pose se nombra `archivo.pose`. Poses con nombre para mezclar:

- `caminando.`: `quieto`, `parpadeo`, `frente`, `a1`–`a5`, `b1`–`b5`
- `confeti.`: `AGACHADO`, `A1`–`A3`, `B1`–`B3`

Las dos comparten retícula (28 columnas, patas en 6–21). El suelo está en la
fila 19 en la caminata y en la 25 en el confeti: las de la caminata se bajan 6
filas con `desplazar(pose, 6)`. Las poses de `paseo`, `pesas` y `bandera` son
transcripciones numeradas y **no** se mezclan: `paseo` y `paseo_arriba` además usan otro dibujo
(brazos de 20U). Si el guion pide una pose que no existe, se dibuja sobre la
retícula canónica partiendo de `QUIETO` o `AGACHADO` y **se muestra una hoja de
contactos para aprobarla antes de exportar**.

**Lo que no se pide porque es fijo:** paleta, retícula, carpeta de salida
(`<biblioteca>/<accion>/` en Claude Code; la carpeta de salida en claude.ai) y
verificación.

## Flujo por modo

- **entregar**: es tarea de `clawd-biblioteca`. Si no está en la biblioteca pero
  tiene receta, se regenera aquí hacia la biblioteca.
- **replicar**: `references/animacion-pixel.md`.
  - Si la fuente es **código** (una página con SVG/GSAP), Parte A2:
    1. extraer el módulo;
    2. `capturar_gsap.js` lo corre con el GSAP real y guarda el SVG de cada instante
       (o, con `GEOMETRIA=1`, la geometría de cada pieza si hay rotaciones);
    3. `transcribir_svg.py` lo pasa a la retícula (`transcribir()` o `piezas_a_rejilla()`);
    4. se escribe la receta.
  - Si la fuente es **video**, Parte A.
- **crear**: guion → poses (reusar antes que dibujar) → receta → generar.

En los tres casos se termina así: generar en la biblioteca → verificar → escribir
`LEEME.md` y la comparativa → agregar la fila en `CATALOGO.md`.

Generar, desde la carpeta de esta skill: `python scripts/clawd_<accion>.py <destino>/<accion>`
(`<destino>` es la biblioteca en Claude Code, `C:\Users\alfav\OneDrive\Desktop\Clawd - Biblioteca`,
o la carpeta de salida en claude.ai).

**Verificación mínima antes de entregar:**
- `SVG infieles: ninguno` en la salida del script. Ya no depende de `cairosvg`:
  si falta, `verificar()` usa un rasterizador propio que lee el formato de `a_svg()`.
- IoU de silueta contra la fuente, con las diferencias explicadas en el `LEEME`.
- Comparativa lado a lado guardada junto a la animación.
- Cada formato decodificado y mirado.

## Crear desde el pedido (objetos y escenas)

La skill **no escoge de una galería**. Cada pedido se convierte en una función
`cuadro(t) -> pose` escrita con las piezas de `scripts/primitivas.py`, se
muestrea con `por_tiempo()` y se exporta con `construir()`. Lo que ya existe
(`pedido_*.py`, `efectos.py`) se lee como ejemplo de *cómo* se resolvió otro
pedido, no se entrega tal cual salvo que el pedido sea idéntico.

**Método**

1. **Leer el pedido** y escribirlo arriba del archivo nuevo `scripts/pedido_<nombre>.py`,
   en un docstring: objeto, acción, tono (calmado, enérgico, serio), destino
   (lámina, reel, web) y duración. Si falta el destino, se pregunta.
2. **Guion por tramos.** Repartir el ciclo en tiempos de 80 ms y anotar qué pasa
   en cada tramo: entrada, acción principal, remate, pausa, regreso al inicio.
   Toda acción tiene anticipación (se agacha, tiembla, duda) y asentamiento
   (sobrepaso, rebote). Una pausa larga al final da tiempo de leer.
3. **Retícula y paleta.** Lienzo en celdas pensando en el destino (4:5 para
   lámina, 9:16 para reel; 40–80 celdas de ancho para un objeto, 80–100 para una
   escena). Colores de `PALETA_BASE`; si hacen falta más, letras mayúsculas
   nuevas con `fusionar_paletas()`. Sin tonos intermedios.
4. **Dibujar por geometría, no a ojo.** `Rejilla` (rect, marco, línea, disco,
   círculo, plantilla de texto, letra de 3x5) y `trazo_parcial()` para lo que
   "se dibuja solo". Las piezas que giran se calculan (engranes, reloj de arena);
   las que se teclean se escriben con la letra 3x5.
5. **Tiempo con curvas.** `tramo(t, inicio, fin)` da el avance de cada acción y
   las curvas le dan carácter: `suave` por defecto, `entra` para despegar o caer,
   `sale` para llegar, `sobrepaso` para aparecer con energía, `rebote`, `pulso`
   para latir y `parpadea` para cursores y focos.
6. **Bucle exacto.** `cuadro(CICLO)` igual a `cuadro(0)`, o el último cuadro
   encadena al primero. Comprobar con un assert, y `Rejilla.fuera == 0` para que
   nada se corte.
7. **Revisar antes de exportar.** `hoja_contactos(anim, paleta, 'x.png')` y
   mirarla. Corregir al menos una vez: legibilidad, ritmo (¿se ve robótico?),
   bordes. Luego `construir()` y, si va a redes, `--instagram 4:5` o `9:16`.

Todos los `pedido_*.py` se corren igual:
`python scripts/pedido_<nombre>.py <destino> [--fondo oscuro] [--escala N] [--instagram 4:5]`.

| Ejemplo | Qué enseña |
|---|---|
| `pedido_cursor.py` | Teclear con ritmo humano, cursor que parpadea, salida de terminal |
| `pedido_check.py` | Trazo que se dibuja y se borra en el mismo orden, rebote al final |
| `pedido_grafica.py` | Barras escalonadas con sobrepaso, cifra que cuenta con la barra |
| `pedido_foco.py` | Encender con titubeo, rayos que laten |
| `pedido_cohete.py` | Cuenta regresiva, aceleración, estela, salir del cuadro y volver |
| `pedido_engrane.py` | Geometría que gira con relación de dientes y bucle por simetría |
| `pedido_lupa.py` | Aumento real dentro de un vidrio, trayectoria con duda |
| `pedido_sobre.py` | Solapa que gira por capas, carta que sale con sobrepaso |
| `pedido_reloj.py` | Arena que se conserva, giro de 180° que cierra el bucle |
| `pedido_laboratorio.py` | Escena 16:9: pizarrón que se escribe solo, burbujas, mechero, y un hueco `ESPACIO_PERSONAJE` al centro para encimar otra animación |
| `pedido_cientifico.py` | Personaje original (persona con bata, lentes y tubo de ensayo): respirar, parpadear, anticipar, reaccionar y celebrar; mide justo el hueco del laboratorio |

## Efectos de temporada (sin personaje)

`scripts/efectos.py` genera por código, con semilla fija, efectos que no son
personajes: `nieve` (3 capas con parallax), `luces` (guirnalda que parpadea),
`regalo` (tiembla, salta la tapa, chispas), `chispas` (destellos en cruz),
`copo_grande` (gira) y `barra_progreso` (bastón de caramelo). Cada uno devuelve
una `Animacion` que se desempaca como `(poses, secuencia, lienzo)` y trae
`tiempo_ms`. Todos cierran el bucle exacto y sus ciclos dividen a 96 tiempos.

`superponer(base, efecto, dx, dy, detras=False)` encima dos animaciones: el ciclo
dura el mínimo común múltiplo de las dos, y los cuadros repetidos se fusionan.
Las dos tienen que usar el mismo `tiempo_ms` (`cambiar_tiempo()` convierte).
Para meter un objeto *dentro* de la nieve: nieve lejana detrás
(`solo_capas=(0, 1)`) y cercana delante (`solo_capas=(2,)`).

Las tintas de `PALETA_NAVIDAD` van en mayúsculas para no chocar con las de las
recetas (`#`, `%`, `@`). Para juntar paletas: `fusionar_paletas()`, que falla si
dos colores comparten carácter.

```
python scripts/efectos.py nieve <destino>/nieve [--fondo oscuro] [--escala 12]
python scripts/efectos.py --todos <destino>/efectos
```

## Instagram

Instagram no acepta GIF ni HTML y un MP4 del tamaño del sprite sale diminuto o
recortado. `exportar_instagram(ruta, poses, secuencia, paleta, formato='4:5')`
pone la animación centrada en 1080×1350 (`4:5`, feed), 1080×1920 (`9:16`, reel)
o 1080×1080 (`1:1`), con **escala entera** (en pixel art una escala con decimales
deja celdas desiguales) y repite el ciclo hasta pasar `segundos_min` (6 por
defecto). `posicion=(0.5, 0.12)` la sube, por ejemplo para una guirnalda arriba.

Desde cualquier receta, sin tocarla: `CLAWD_INSTAGRAM=4:5,9:16 python scripts/clawd_<accion>.py <destino>`.

## Atajos del motor (variables de entorno)

| Variable | Qué hace |
|---|---|
| `CLAWD_FORMATOS=gif,webp` | Solo esos formatos. Para iterar rápido: el MP4 y los PNG son lo más lento |
| `CLAWD_FONDO=oscuro` | Fondo del GIF y el MP4 sin editar la receta (`claro`, `oscuro` o `r,g,b`) |
| `CLAWD_INSTAGRAM=9:16` | Además, el MP4 para Instagram |

Formatos válidos: `png, svg, hoja, gif, webp, mp4, css, html`.

## Labels de carga (aparte del pixel art)

La estrella animada con palabra que brilla (`✻ Thinking…`). No usa el motor de
pixel art: es texto, con su propio script. Especificación leída del código de
Claude Code en `references/labels-carga.md`.

**Input estricto:** `palabra` (sin los tres puntos) y, opcionalmente, `modo`
(`solicitando` por defecto, o `pensando`) y `tamano` (px de letra, 40 por
defecto). Antes de generar, revisar `labels/` en `clawd-biblioteca`: hay 10 hechos.

```
python scripts/label_carga.py "Investigando" <destino>/labels [--modo pensando] [--tamano 64]
python scripts/label_carga.py --predeterminados <destino>/labels
python scripts/label_carga.py --lista "Revisando,Publicando" <destino>/labels
python scripts/label_carga.py --navidad <destino>/labels-navidad
python scripts/label_carga.py "Decorando" <destino>/labels --estrella copo
```

`--navidad` saca 6 labels en español (Envolviendo, Decorando, Horneando,
Brindando, Celebrando y Nevando) con `--estrella copo`: el mismo ritmo de la
estrella de Claude Code, con copos (· ✧ ❆ ❅ ❄). El copo no es de Claude Code; es
una variante propia de diciembre.

Salen GIF y MP4 claro y oscuro, WebP transparente por tema y bloque HTML en vivo.

## El personaje no se dibuja a ojo

Retícula canónica, confirmada por la captura de la caminata y por el SVG de las
demos: **cuerpo 16U, banda de brazos 24U, ojos 2U×2U, patas 2U**, con U = 16/3 px
en las demos. Dibujar a ojo sobre una retícula inventada da proporciones
sistemáticamente equivocadas.

Colores: cuerpo `#d97757`, sombra `#b8654a`, ojo `#141413`. La sombra es el
naranja × 0.85: una razón medida, no un criterio. Los colores de capturas o
demos (`#d46c4d`, `#DD775B`) no se usan para Clawd. Los objetos (confeti,
mancuerna, bandera) conservan los hex de su fuente.

**En pixel art no hay media celda.** Cuando la fuente mueve algo fracciones de
unidad, se redondea el desplazamiento a celdas enteras y la pieza se transcribe
una sola vez (confeti, bandera). Cuando rota, se transcribe cuadro por cuadro
por piezas desde su geometría exacta: cada pieza con tamaño fijo, el cuerpo sin rotar y las patas rectas corridas hacia su lado (paseo).

## Archivos

| Qué | Dónde |
|---|---|
| Método: video (A), código (A2), dibujo (B), destinos (C) | `references/animacion-pixel.md` |
| Motor (no sabe nada de Clawd) | `scripts/animar_pixel.py` |
| Captura de componentes SVG+GSAP en Chrome | `scripts/capturar_gsap.js` + `gsap.min.js` (3.14.2) |
| SVG → rejilla de texto | `scripts/transcribir_svg.py` |
| Vectorizador de pixel art exacto | `scripts/vectorizar_pixelart.py` |
| Labels de carga: script y especificación | `scripts/label_carga.py` · `references/labels-carga.md` |
| Piezas básicas para crear desde el pedido | `scripts/primitivas.py` |
| Ejemplos de pedidos resueltos | `scripts/pedido_*.py` |
| Efectos de temporada y `superponer()` | `scripts/efectos.py` · pruebas `scripts/prueba_efectos.py` |
| Pruebas del motor | `scripts/prueba_motor.py` |
| Recetas | `scripts/clawd_caminando.py` · `clawd_saltando.py` · `clawd_confeti.py` · `clawd_paseo.py` · `clawd_paseo_arriba.py` · `clawd_pesas.py` · `clawd_bandera.py` |
| Guía para quien pide (input, alcances, limitaciones) | `GUIA.md` |
| Pendientes y decisiones abiertas | `PENDIENTES.md` |

Dependencias (en la PC de Ramses están todas; probado el 16/09/2026 desde una carpeta limpia):
- **Siempre:** Python 3 con Pillow y numpy.
- **MP4:** `ffmpeg` en el PATH, o `pip install imageio-ffmpeg`. Sin ninguno, se
  avisa y salen los demás formatos.
- **Verificar los SVG:** `cairosvg` si está; si no, el verificador propio del motor.
- **Labels:** Cascadia Mono y Segoe UI Symbol de Windows, o las de `assets/fuentes/`
  (OFL, con sus licencias). Se usan solas.
- **Replicar desde código (solo Claude Code):** Node, Chrome y `puppeteer-core`,
  que vive en `scripts/node_modules`. Si falta, `npm install` dentro de `scripts/`.

En Windows el comando es `python`; en claude.ai, `python3`.

## Formatos

Antes de entregar algo hecho con el motor, correr `python scripts/prueba_motor.py`
si se tocó `animar_pixel.py`.

El motor escribe todos en cada corrida (o los de `CLAWD_FORMATOS`): WebP, GIF (crema y transparente), MP4,
hoja de sprites + CSS, bloque HTML, y PNG/SVG por pose. La tabla de qué usar
para cada destino está en `clawd-biblioteca`. Dos datos del motor:

- **Tiempos:** se redondean de forma acumulada. El GIF, que solo admite
  centésimas, alterna 120 y 130 ms para que 125 ms dé 1 s exacto por cada 8
  cuadros.
- **MP4:** los cuadros van crudos por la entrada de ffmpeg (sin PNG temporales).
  Si el ancho o el alto en px es impar, se rellena a par con el color de fondo en
  vez de fallar (H.264 los exige pares).
- **Hoja de sprites:** si pasa de 16 384 px de ancho, se parte en filas y el CSS
  usa las dos coordenadas.

## Reglas que no son de gusto

1. **Nunca sobre fondo naranja.** Clawd es naranja y desaparece.
2. **No mezclar dibujos distintos** en una pieza: canónico, el de los paseos (brazos
   de 20U) y `clawd-base` de la skill de marca.
3. **No va en piezas fijas.** En un flyer o PDF se congela: ahí va un Clawd
   quieto de `anthro-pic-brand`.

**Qué NO vive aquí.** Los Clawd sueltos (base, café, audífonos, lupa, patineta)
viven en `anthro-pic-brand/assets/clawd/`, igual que la paleta general, la
tipografía y la composición. Las animaciones terminadas viven en
`clawd-biblioteca`. `vectorizar_pixelart.py` está copiado en la skill de marca
porque las dos lo usan.
