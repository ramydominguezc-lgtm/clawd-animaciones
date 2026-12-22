# Pendientes y decisiones abiertas — animaciones de Clawd

Lista viva de las dos skills (`clawd-animaciones` y `clawd-biblioteca`). Se
actualiza en cada sesión. Última revisión: **22 de diciembre de 2026**.

Tres estados: **Decisión de Ramses** (no se toca sin su visto bueno porque
rompe algo), **Bloqueado** (falta información que solo él tiene), **Listo para
hacer** (no rompe nada, solo falta tiempo).

---

## Decisión de Ramses — rompen algo que ya funciona

| # | Qué | Por qué no se ha hecho |
|---|---|---|
| 3 | **Unir la rama `mejoras-motor-efectos` a main** (aquí y en `clawd-biblioteca`) | Motor 2-3 veces más rápido con salida idéntica byte a byte, efectos de temporada, Instagram, labels de diciembre. Falta que Ramses vea los efectos |
| 4 | **Clawd con efectos de temporada** (ej. confeti + nieve, paseo con luces) | `superponer()` ya lo permite con las recetas existentes. Se decide en Claude Code; aquí no se dibujaron poses nuevas de Clawd |

## Bloqueado — falta información que solo tiene Ramses

Nada.

## Listo para hacer — no rompe nada

| # | Qué | Nota |
|---|---|---|
| 5 | **Probar en la PC de Ramses** | Se probó en Linux (Pillow 13, numpy 2.5). En Windows: `python scripts\prueba_motor.py` y una receta grande (`clawd_paseo.py`) |
| 7 | **Un solo `main` para los pedidos** | Cada `pedido_*.py` trae su copia de `escala_para`/`main`. Moverlo a `primitivas.py` cuando se apruebe la forma |
| 8 | **`efectos.py` sobre `primitivas.py`** | `efectos.py` tiene su propia copia de `Rejilla` y `Cuadros`; unificar |
| 9 | **Letra con minúsculas** | La letra 3x5 solo tiene mayúsculas (el comando sale como NPM RUN BUILD) |
| 6 | **Rehacer el ZIP de las dos skills** | Cambiaron `animar_pixel.py`, `label_carga.py` y hay `efectos.py` |
| 1 | **Probar en claude.ai real** | La adaptación web se probó simulando el entorno en Windows (sin ffmpeg ni fuentes de Windows). Falta subir los ZIP a claude.ai y confirmar allá qué trae el contenedor |
| 2 | **Originales de Anthropic en X** | El artículo enlaza los 4 clips originales de @claudeai. Las réplicas salieron de la demo, que es a su vez una réplica. Compararlas contra los originales exige bajar los videos de X |

## Cerrado

- ~~Motor lento~~ → paleta del GIF con numpy y MP4 por tubería: paseo de 17.7 s a ~6 s (sin contar la verificación), salida idéntica byte a byte en las 7 recetas · 22/12
- ~~Sin cairosvg no se verificaban los SVG~~ → verificador propio · 22/12
- ~~MP4 fallaba con lados impares~~ → se rellena a par · 22/12

- ~~Adaptar a claude.ai web~~ → fuentes OFL incluidas, MP4 opcional, rutas y guía por entorno, ZIP nuevos · 16/09
- ~~Guía de uso (GUIA.md + PDF en el escritorio), revisión completa y ZIP de las dos skills~~ · 16/09
- ~~puppeteer-core solo existía en una carpeta temporal~~ → instalado en `scripts/node_modules` · 16/09
- ~~Aprobar los dos paseos y los 10 labels~~ → aprobados por Ramses · 16/09
- ~~Revisión final de los `.md` y conexión con la skill de marca~~ · 16/09
- ~~Paseo: patas que desaparecían, cuerpo que se deformaba y patas en diagonal~~ → v3 y v4 · 16/09
- ~~Labels de carga~~ → 10 predeterminados + generador propio · 16/09
- ~~Paseo: agacharse al mirar abajo~~ → v5 · 16/09
- ~~Tiempo de la caminata~~ → se queda en 80 ms; todos los formatos duran 2.64 s · 16/09
- ~~Confeti, pesas y bandera sin visto bueno~~ → aprobadas · 16/09
- ~~Paseo con errores~~ → rehecho por piezas, 50 fps · 16/09
- ~~Tamaño del paseo para redes~~ → recorrido recortado a 2 anchos, 1008×544 px · 16/09
- ~~Comentario "200 fps" en el CSS~~ → ahora dice "Tiempo base: N ms" (CSS y demo) · 16/09
- ~~Bandera a medias~~ → borrada y rehecha desde el código de la demo · 16/09
- ~~Replicar las animaciones de la página de Codrops~~ → confeti, paseo, pesas, bandera · 16/09
- ~~Caminata dentro de la skill generadora~~ → movida a la biblioteca · 16/09
- ~~Instalar y enlazar las skills~~ → uniones en `~/.claude/skills` · 16/09
- ~~CSS y demo con acentos rotos en Windows~~ · 16/09
- ~~Bloque HTML que el motor no generaba~~ · 16/09
