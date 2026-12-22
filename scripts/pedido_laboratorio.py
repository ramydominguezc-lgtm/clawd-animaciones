#!/usr/bin/env python3
"""Pedido: "Un laboratorio donde se hace ciencia, con un pizarron de fondo".

Ejemplo de prompt -> escena: varias piezas independientes (pizarron que se
escribe solo, mechero, matraces, tubos con liquido, tanque) cada una con su
propio reloj, todas con periodos que dividen al ciclo para que la escena
cierre junta. La escena va SIN personaje: el centro lo ocupa un "experimento
conectado".

Lectura del pedido
------------------
objeto   escena de laboratorio en horizontal: pizarron verde con marco de
         madera a la IZQUIERDA; al CENTRO un tanque de vidrio sobre un
         gabinete con manometro, alimentado por tubos de vidrio que vienen de
         la mesa; a la DERECHA la mesa con matraz en soporte sobre un mechero,
         matraz Erlenmeyer, gradilla con tres tubos de ensayo, frascos en el
         entrepano y, en la pared, un poster de molecula y una repisa con
         libros; bajo el pizarron, una planta, un banco y el vaso que recibe
         lo que sale del tanque
accion   en el pizarron se escriben solas formulas (E=MC2, F=MA, X+Y), unos
         ejes con una curva, un triangulo y un atomo cuyos electrones giran;
         al final el borrador limpia el pizarron. En la mesa hierve el matraz
         y burbujea el Erlenmeyer; de cada uno sale un tubo por el que viajan
         gotas de su color (terracota y verde) hasta el tanque, donde caen y
         se mezclan en un liquido dorado. El tanque se llena, y en la segunda
         mitad se abre la llave de abajo y se vacia gota a gota en el vaso
tono     curiosidad, "aqui se hace ciencia"; movimiento constante pero tranquilo
destino  video horizontal 16:9 (rectangulo acostado)

Formato
-------
Lienzo 128 x 72 celdas (16:9). A escala 9 (por defecto) sale de 1152 x 648
px; a escala 8, 1024 x 576; a escala 15, 1920 x 1080.

Piso: linea en la fila 70 (filas 70-71); lo que esta de pie apoya en la 69.

ZONA_EXPERIMENTO = (54, 12, 29, 58) en celdas: columnas 54..82, filas
12..69, entre el pizarron (columnas 2..51) y la mesa (84..125). Ahi van el
tanque (vidrio en columnas 58..78, filas 37..57, tapa en 35..36), su
gabinete y patas (filas 58..69), la chimenea de vapor y la bajada de los
dos tubos. Los tubos salen de la zona hacia la mesa (filas 15..25) y la llave
de salida hacia la izquierda, al vaso (columnas 41..54).

Experimento conectado
---------------------
Cada tubo es una ruta (`ruta()` de primitivas) de 4 celdas de grueso: pared
gris y 2 celdas de interior. Las gotas son tramos de 3 celdas (frente claro,
cuerpo, cola oscura) cada 8 celdas que avanzan 1 celda por cuadro hacia el
final de la ruta: periodo 16 tiempos, que divide a 96. El frente claro y la
cola oscura dicen hacia donde corre el liquido: de la mesa al tanque.

  TUBO_ERLEN   del Erlenmeyer (tubo hundido en el liquido, sale por el tapon),
               sube, cruza por arriba con una valvula y baja al tanque. Verde
  TUBO_MATRAZ  brazo lateral del cuello del matraz que hierve (destilacion),
               cruza y baja al tanque. Terracota
  TUBO_SALIDA  de la base del tanque, con llave, al vaso del piso. Dorado;
               solo suelta gotas con la llave abierta (ABIERTA, tiempos 48..95)

Al llegar al final de su tubo cada gota cae dentro del tanque (o del vaso) y
salpica al tocar la superficie.

Guion (tiempos de 80 ms, ciclo de 96 = 7.68 s; la escena cambia cada 2 tiempos)
------------------------------------------------------------------------------
 0- 4  pizarron limpio, borrador en la repisa
 4-14  se escribe "E=MC" letra por letra y el "2" volado
10-18  se trazan los ejes (`trazo_parcial`, con punta de gis)
16-24  "F=MA"
18-30  la curva sube por los ejes, con `suave`
24-26  aparece el nucleo del atomo
26-40  se trazan las tres orbitas una tras otra
32-38  "X+Y"
38-48  el triangulo rectangulo
40-78  los electrones giran (periodo 24)
48-58  una onda en gis terracota entre el triangulo y los ejes
76-80  el borrador sube de la repisa al pizarron
80-90  barre de izquierda a derecha (`suave`); detras queda polvo de gis
90-94  regresa a la repisa
 0-48  el tanque se llena (`pulso` de periodo 96: fila 49 -> 43); la llave
       de salida esta cerrada (palanca de pie)
48-96  la llave se abre (palanca a lo largo del tubo), sale una fila de gotas
       doradas al vaso y el tanque baja a su nivel inicial; las gotas que ya
       salieron terminan su camino despues de cerrar, ya en la vuelta
siempre: gotas por los tubos (periodo 16), aguja del manometro que sigue al
         nivel, foco que parpadea (periodo 8), vapor de la chimenea (periodo
         24), flama de 3 formas (periodo 6), burbujas en matraz, Erlenmeyer,
         tubos de ensayo y tanque (periodos 8, 12, 16 y 24); todos dividen a 96

Decisiones de diseno
--------------------
- Sin personaje: el centro lo llena el experimento, que ademas une los dos
  lados de la escena (los tubos salen de la mesa y la salida llega al piso
  bajo el pizarron).
- Resolucion temporal de 2 tiempos (160 ms): la escena es grande y cada
  cuadro unico pesa; asi quedan 48 cuadros unicos en lugar de 96.
- Composicion en tres tercios: pizarron (masa oscura) a la izquierda,
  tanque al centro, mesa con objetos pequenos a la derecha. El tubo largo del
  Erlenmeyer cruza la pared alta y hace de "techo" del experimento; el poster
  sube para dejarlo pasar.
- Rutas en L sin cruces: el tubo del Erlenmeyer va por fuera (mas alto y mas
  a la izquierda) y el del matraz por dentro, con la chimenea entre los dos.
- Tubos de 2 celdas de interior: con 1 la gota se perdia en el vidrio.
- Colores: cada tubo lleva el color de su recipiente; la mezcla es dorada
  (la tinta de "luz" de la paleta), igual que lo que cae al vaso. El acento
  terracota sigue en lo caliente y en las dos valvulas.
- El Erlenmeyer ya no echa vapor (esta tapado); el vapor sale del tanque.
- El soporte universal es mas corto para que el brazo del matraz pase encima.
- Sin cifras que parezcan datos: formulas de libro, ejes y manometro sin
  numeros.
- El pizarron se escribe solo (no hay mano): el gis aparece con una punta
  clara en el trazo, que es lo que vende que "se esta escribiendo".
- El borrado y el nivel del tanque dan el bucle: el cuadro 96 es el 0.
- Tintas nuevas: pizarron 'Q', polvo de gis 'R', madera 'H' y 'J', vidrio
  'C', frente de gota verde 'P' y terracota 'S'.

Uso:  python3 pedido_laboratorio.py DESTINO [--fondo claro|oscuro]
                                            [--escala N]
                                            [--instagram 4:5|9:16|1:1]

Para horizontal lo natural es el MP4 normal (16:9, sirve tal cual para
YouTube, presentaciones o un post horizontal). `--instagram` ademas pone la
escena centrada en un lienzo vertical o cuadrado: queda como una franja con
mucho margen arriba y abajo.
"""
import argparse
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

from primitivas import (PALETA_BASE, Rejilla, entero, fusionar_paletas,  # noqa: E402
                        hoja_contactos, normaliza, parpadea, por_tiempo, pulso,
                        ruta, suave, tramo, trazo_parcial)

NOMBRE = 'pedido-laboratorio'
LIENZO = (128, 72)
CICLO = 96
TIEMPO_MS = 80
PASO_T = 2                      # la escena cambia cada 2 tiempos
ESCALA = 9                      # 1152 x 648 px
FONDOS = {'claro': (250, 249, 245), 'oscuro': (20, 20, 19)}

ZONA_EXPERIMENTO = (54, 12, 29, 58)     # x, y, ancho, alto: tanque y su soporte
PISO_Y = 70                             # linea de piso; se apoya en la 69

PALETA_LAB = {
    'Q': (44, 62, 54),      # pizarron
    'R': (74, 94, 84),      # polvo de gis sobre el pizarron
    'H': (163, 115, 74),    # madera
    'J': (108, 74, 48),     # madera oscura
    'C': (226, 236, 242),   # vidrio (tinte)
    'P': (150, 192, 132),   # verde claro: frente de la gota verde
    'S': (226, 146, 112),   # terracota claro: frente de la gota del matraz
}

# pizarron: marco columnas 2..50, filas 5..42; repisa filas 43..44
PIZ = (2, 5, 49, 38)            # marco: x, y, ancho, alto
PIZ_IN = (4, 7, 45, 33)         # interior: columnas 4..48, filas 7..39
REPISA_Y = 43
BORRADOR = (8, 3)               # ancho, alto
BORRADOR_REPOSO = (36, 40)      # descansa sobre el marco inferior y la repisa
BARRIDO_Y = 22                  # fila del borrador mientras borra

# mesa: cubierta en la fila MESA_Y, columnas MESA_X0..MESA_X1
MESA_X0, MESA_X1, MESA_Y = 84, 125, 51

# experimento conectado: tanque al centro, tubos desde la mesa
TANQUE = (58, 37, 21, 21)       # vidrio: x, y, ancho, alto (columnas 58..78, filas 37..57)
TANQUE_CX = 68                  # eje del tanque (chimenea de vapor)
NIVEL_BAJO, NIVEL_ALTO = 49, 43  # fila de la superficie del liquido
# rutas (centro del tubo) del recipiente de origen al interior del tanque
# (cada punto es la esquina superior izquierda del interior de 2 x 2)
TUBO_ERLEN = [(101, 46), (101, 16), (63, 16), (63, 39)]
TUBO_MATRAZ = [(87, 23), (73, 23), (73, 39)]
TUBO_SALIDA = [(56, 53), (48, 53), (48, 57)]   # llave de vaciado al vaso
VASO = (42, 60, 12, 10)         # vaso de precipitados en el piso: x, y, ancho, alto
ABIERTA = (48, CICLO)           # tiempos con la llave de salida abierta
GOTA_SEP = 8                    # una gota de 3 celdas cada 8; avanza 1 celda
                                # por cuadro (2 tiempos): periodo 16, divide a 96

ATOMO = (38, 17, 9, 3)          # centro, radios de las orbitas
EJES = [(33, 27), (33, 38), (47, 38)]
CURVA = [(34, 37), (37, 36), (40, 35), (42, 33), (43, 31), (44, 29), (46, 28)]
TRIANGULO = [(7, 38), (17, 38), (7, 31), (7, 38)]
ONDA = [(19 + k, 34 + entero(2 * math.sin(k * math.pi / 5))) for k in range(0, 12)]

LLAMAS = ['''
..T..
..D..
.DYD.
.DYD.
DYYYD
.DYD.
''', '''
.T...
.DD..
.DYD.
DYYD.
DYYYD
.DYD.
''', '''
.....
...T.
..DD.
.DYD.
DYYYD
.DYD.
''']


def _elipse(cx, cy, rx, ry, giro, n=36):
    g = math.radians(giro)
    pts = []
    for k in range(n + 1):
        a = 2 * math.pi * k / n
        x, y = rx * math.cos(a), ry * math.sin(a)
        pts.append((entero(cx + x * math.cos(g) - y * math.sin(g)),
                    entero(cy + x * math.sin(g) + y * math.cos(g))))
    return pts


def _escribe(r, x, y, cadena, tinta, p, punta='Y'):
    """Muestra las primeras letras segun p; la ultima recien puesta lleva
    punta de gis en su esquina inferior derecha."""
    n = entero(len(cadena) * p)
    if n <= 0:
        return
    ancho = r.texto(x, y, cadena[:n], tinta)
    if p < 1:
        r.pon(x + ancho + 1, y + 4, punta)


# ---------------------------------------------------------------------------
# pizarron
# ---------------------------------------------------------------------------

def _pizarron(t, tintas):
    """Contenido de gis en el tiempo t, en una rejilla aparte (para borrar)."""
    gis, azul, oro, rojo = tintas
    g = Rejilla(*LIENZO)
    _escribe(g, 7, 10, 'E=MC', gis, tramo(t, 4, 12))
    if t >= 12:
        g.texto(23, 8, '2', gis)
    trazo_parcial(g, EJES, suave(tramo(t, 10, 18)), gis, punta='Y' if t < 18 else None)
    if t >= 14:                                  # puntas de flecha de los ejes
        for dx, dy in ((-1, 1), (1, 1)):
            g.pon(EJES[0][0] + dx, EJES[0][1] + dy, gis)
        for dx, dy in ((-1, -1), (-1, 1)):
            g.pon(EJES[2][0] + dx, EJES[2][1] + dy, gis)
    _escribe(g, 7, 18, 'F=MA', gis, tramo(t, 16, 24))
    trazo_parcial(g, CURVA, suave(tramo(t, 18, 30)), oro, punta='B' if t < 30 else None)
    _escribe(g, 7, 25, 'X+Y', gis, tramo(t, 32, 38))
    trazo_parcial(g, TRIANGULO, tramo(t, 38, 48), gis, punta='Y' if t < 48 else None)
    if t >= 46:                                  # escuadra del angulo recto
        g.pon(9, 36, gis)
        g.pon(8, 36, gis)
        g.pon(9, 37, gis)
    trazo_parcial(g, ONDA, tramo(t, 48, 58), rojo, punta='Y' if t < 58 else None)
    cx, cy, rx, ry = ATOMO
    for i, giro in enumerate((0, 60, 120)):
        ini = 26 + 4 * i + (2 if i else 0)
        trazo_parcial(g, _elipse(cx, cy, rx, ry, giro), tramo(t, ini, ini + 6), azul)
    if t >= 24:
        g.disco(cx, cy, 1.5 if t >= 26 else 0.5, rojo)
        if t >= 26:
            g.pon(cx, cy - 1, 'Y')
    if t >= 40:                                  # electrones
        for i, giro in enumerate((0, 60, 120)):
            a = 2 * math.pi * ((t - 40) / 24 + i / 3)
            x, y = rx * math.cos(a), ry * math.sin(a)
            gg = math.radians(giro)
            ex = entero(cx + x * math.cos(gg) - y * math.sin(gg))
            ey = entero(cy + x * math.sin(gg) + y * math.cos(gg))
            g.pon(ex, ey, 'Y')
    return g


def _borrador_pos(t):
    """Esquina superior izquierda del borrador."""
    rx, ry = BORRADOR_REPOSO
    ini = (PIZ_IN[0], BARRIDO_Y)
    fin = (PIZ_IN[0] + PIZ_IN[2] - BORRADOR[0], BARRIDO_Y)
    if t < 76 or t >= 94:
        return rx, ry
    if t < 80:
        f = suave(tramo(t, 76, 80))
        return entero(rx + (ini[0] - rx) * f), entero(ry + (ini[1] - ry) * f)
    if t < 90:
        f = suave(tramo(t, 80, 90))
        return entero(ini[0] + (fin[0] - ini[0]) * f), ini[1]
    f = suave(tramo(t, 90, 94))
    return entero(fin[0] + (rx - fin[0]) * f), entero(fin[1] + (ry - fin[1]) * f)


def _dibuja_pizarron(r, t, tintas):
    x, y, w, h = PIZ
    r.rect(x, y, w, h, 'H')
    r.marco(x, y, w, h, 'J')
    ix, iy, iw, ih = PIZ_IN
    r.rect(ix, iy, iw, ih, 'Q')
    # repisa: un poco mas ancha que el marco, con gises
    r.rect(x - 1, REPISA_Y, w + 2, 1, 'H')
    r.rect(x, REPISA_Y + 1, w, 1, 'J')
    for gx, tinta in ((10, 'B'), (15, 'Y'), (19, 'A')):
        r.rect(gx, REPISA_Y - 1, 3, 1, tinta)
    gis = _pizarron(t, tintas)
    bx, by = _borrador_pos(t)
    borrando = 80 <= t < 90
    limite = bx + BORRADOR[0] if borrando else (ix + iw if t >= 90 else -1)
    for yy in range(iy, iy + ih):
        for xx in range(ix, ix + iw):
            c = gis.g[yy][xx]
            if c == '.':
                continue
            if xx < limite:
                # polvo: lo recien borrado deja una mancha que se apaga
                if borrando and bx - 6 <= xx < bx and (xx + yy) % 2 == 0:
                    r.pon(xx, yy, 'R')
                continue
            r.pon(xx, yy, c)
    if borrando:                                 # estela vertical del barrido
        for yy in range(iy + 1, iy + ih - 1, 3):
            r.pon(bx - 1, yy + (t // 2) % 3, 'R')
    # borrador: madera arriba, fieltro abajo
    r.rect(bx, by, BORRADOR[0], 1, 'J')
    r.rect(bx, by + 1, BORRADOR[0], BORRADOR[1] - 1, 'M' if t < 76 or t >= 94 else 'L')
    r.rect(bx + 1, by, BORRADOR[0] - 2, 1, 'H')


# ---------------------------------------------------------------------------
# bajo el pizarron: banco y planta
# ---------------------------------------------------------------------------

def _dibuja_piso_izq(r, metal):
    pie = PISO_Y - 1
    # banco: asiento redondo, poste, aro para los pies y cuatro patas abiertas
    bx, sy = 29, 55                              # centro y fila del asiento
    r.rect(bx - 5, sy, 11, 1, 'K')
    r.rect(bx - 4, sy - 1, 9, 1, 'A')
    r.rect(bx - 4, sy + 1, 9, 1, 'K')
    r.rect(bx, sy + 2, 1, 4, metal)
    r.rect(bx - 3, sy + 6, 7, 1, metal)
    for dx in (-3, 3):
        r.linea(bx + dx, sy + 6, bx + dx + (2 if dx > 0 else -2), pie, metal)
    r.rect(bx - 4, sy + 9, 9, 1, metal)          # aro para los pies
    # planta en maceta
    r.plantilla(9, 51, '''
.....V....
..V..VW...
.VVW.VW.V.
..VWVVWVV.
V..VWVWV..
VV.VVWW..V
.VWWVWVWVV
..VVWWWV..
...VWWV...
''')
    mx, my = 10, 60
    r.rect(mx, my, 8, 2, 'G')                    # borde de la maceta
    r.rect(mx + 1, my + 2, 6, pie - my - 2, 'M')
    r.rect(mx + 1, my + 3, 6, 1, 'L')
    r.rect(mx + 1, pie, 6, 1, 'G')


# ---------------------------------------------------------------------------
# pared de la derecha: poster de molecula y repisa con libros
# ---------------------------------------------------------------------------

def _dibuja_pared(r, metal):
    # poster: hoja crema con borde, anillo hexagonal con dos enlaces
    # (sube hasta la fila 1 para dejar pasar el tubo del Erlenmeyer, filas 15..17)
    px, py, pw, ph = 91, 1, 13, 13
    r.rect(px, py, pw, ph, 'B')
    r.marco(px, py, pw, ph, 'M')
    cx, cy = px + 6, py + 6
    hexa = [(cx + entero(4 * math.cos(math.radians(30 + 60 * k))),
             cy + entero(4 * math.sin(math.radians(30 + 60 * k)))) for k in range(7)]
    for (a, b), (c, d) in zip(hexa, hexa[1:]):
        r.linea(a, b, c, d, 'G')
    for k, (a, b) in enumerate(hexa[:6]):
        r.disco(a, b, 0.5, 'K' if k % 2 else 'A')
    r.pon(cx, cy - 5, 'T')                       # enlaces arriba y abajo
    r.pon(cx, cy + 5, 'T')
    r.pon(px + pw // 2, py - 1, metal)           # chincheta

    # repisa con libros y un frasco
    sx0, sx1, sy = 108, 124, 17
    r.rect(sx0, sy, sx1 - sx0 + 1, 1, 'H')
    r.rect(sx0 + 1, sy + 1, sx1 - sx0 - 1, 1, 'J')
    r.rect(sx0 + 2, sy + 2, 1, 2, 'J')           # mensulas
    r.rect(sx1 - 2, sy + 2, 1, 2, 'J')
    x = sx0 + 1
    for ancho, alto, tinta, lomo in ((2, 8, 'K', 'A'), (3, 9, 'U', 'T'),
                                     (2, 7, 'W', 'V'), (2, 8, 'E', 'D')):
        r.rect(x, sy - alto, ancho, alto, tinta)
        r.rect(x, sy - alto + 2, ancho, 1, lomo)
        x += ancho
    # frasco con tapa
    fx = x + 2
    r.rect(fx, sy - 5, 4, 5, 'A')
    r.rect(fx, sy - 6, 4, 1, 'G')
    r.rect(fx + 1, sy - 3, 2, 1, 'B')


# ---------------------------------------------------------------------------
# mesa
# ---------------------------------------------------------------------------

def _burbujas(r, celdas_x, fondo_y, tope_y, t, periodo, fase, tinta):
    """Burbujas de 1 celda que suben de fondo_y a tope_y en `periodo`."""
    alto = fondo_y - tope_y
    for i, x in enumerate(celdas_x):
        k = ((t + fase + i * periodo // len(celdas_x)) % periodo) / periodo
        y = fondo_y - entero(alto * k)
        r.pon(x, y, tinta)


def _dibuja_mesa(r, t, vidrio, borde_vidrio, metal):
    x0, x1, ym = MESA_X0, MESA_X1, MESA_Y
    # cubierta, faldon, patas y entrepano
    r.rect(x0, ym, x1 - x0 + 1, 1, 'H')
    r.rect(x0, ym + 1, x1 - x0 + 1, 1, 'J')
    r.rect(x0 + 1, ym + 2, x1 - x0 - 1, 1, 'H')
    for px in (x0 + 1, x1 - 2):
        r.rect(px, ym + 3, 2, PISO_Y - ym - 3, 'J')
    ye = ym + 11                                 # entrepano
    r.rect(x0 + 3, ye, x1 - x0 - 5, 1, 'H')
    for bx, alto, tinta in ((x0 + 7, 6, 'K'), (x0 + 12, 4, 'J'),
                            (x0 + 27, 5, 'W'), (x0 + 33, 3, 'U')):
        r.rect(bx, ye - alto, 4, alto, tinta)
        r.rect(bx + 1, ye - alto - 1, 2, 1, tinta)
        r.rect(bx, ye - alto + 2, 4, 1, 'B')

    # soporte universal: varilla, pie, pinza y aro
    vx = x0 + 1                                  # (corta: el brazo del matraz pasa encima)
    r.rect(vx, ym - 25, 1, 25, metal)
    r.rect(x0, ym - 1, 5, 1, metal)
    r.rect(vx + 1, ym - 24, 3, 1, metal)
    r.rect(vx + 2, ym - 16, 7, 1, metal)
    # mechero
    r.rect(x0 + 3, ym - 2, 7, 2, metal)
    r.rect(x0 + 5, ym - 9, 3, 7, 'M')
    r.pon(x0 + 5, ym - 9, metal)
    r.pon(x0 + 7, ym - 9, metal)
    r.plantilla(x0 + 4, ym - 15, LLAMAS[(t // 2) % 3])
    # matraz de fondo redondo con liquido que hierve
    cx, cy = x0 + 6, ym - 21
    r.disco(cx, cy, 3.5, vidrio)
    for yy in range(cy - 1, cy + 5):
        for xx in range(cx - 4, cx + 5):
            if (xx - cx) ** 2 + (yy - cy) ** 2 < 3.6 ** 2:
                r.pon(xx, yy, 'T')
    r.circulo(cx, cy, 4, borde_vidrio)
    r.rect(cx - 1, cy - 9, 3, 6, borde_vidrio)
    r.rect(cx, cy - 8, 1, 5, vidrio)
    r.rect(cx - 2, cy - 9, 5, 1, borde_vidrio)
    r.rect(cx - 1, cy - 10, 3, 1, 'J')           # tapon: el vapor sale por el brazo
    r.pon(cx, cy - 11, 'H')
    _burbujas(r, (cx - 2, cx, cx + 2), cy + 3, cy, t, 8, 0, 'Y')
    if pulso(t, 8) > 0.5:                        # burbuja que revienta arriba
        r.pon(cx + 1, cy - 1, 'Y')

    # Erlenmeyer con liquido verde (tapado: su tubo lleva el liquido al tanque)
    ex = x0 + 18
    r.rect(ex - 2, ym - 15, 5, 1, borde_vidrio)
    for yy in range(ym - 14, ym):
        hw = 1 if yy < ym - 11 else 1 + entero((yy - (ym - 11)) * 3 / 8 + 0.4)
        for xx in range(ex - hw, ex + hw + 1):
            dentro = abs(xx - ex) < hw and yy < ym - 1
            if dentro:
                r.pon(xx, yy, 'V' if yy >= ym - 8 else vidrio)
            else:
                r.pon(xx, yy, borde_vidrio)
    _burbujas(r, (ex - 2, ex + 2), ym - 2, ym - 8, t, 12, 3, 'B')

    # gradilla con tres tubos de ensayo
    gx = x0 + 26
    for i, (tx, liquido) in enumerate(((gx, 'A'), (gx + 5, 'D'), (gx + 10, 'V'))):
        for yy in range(ym - 18 - (i % 2), ym - 1):
            r.pon(tx, yy, borde_vidrio)
            r.pon(tx + 3, yy, borde_vidrio)
            for xx in (tx + 1, tx + 2):
                r.pon(xx, yy, liquido if yy >= ym - 11 - i else vidrio)
        r.rect(tx + 1, ym - 1, 2, 1, borde_vidrio)
        _burbujas(r, (tx + 1 + i % 2,), ym - 2, ym - 10 - i, t, 16 - 4 * (i % 2),
                  5 * i, 'B')
    r.rect(gx - 1, ym - 13, 16, 1, 'H')
    r.rect(gx - 1, ym - 1, 16, 1, 'H')
    r.rect(gx - 1, ym - 12, 1, 11, 'J')
    r.rect(gx + 14, ym - 12, 1, 11, 'J')


# ---------------------------------------------------------------------------
# experimento conectado: tubos y tanque
# ---------------------------------------------------------------------------

def _bloque(x, y):
    """Las 2 x 2 celdas de interior que tapa el punto (x, y) de una ruta."""
    return ((x, y), (x + 1, y), (x, y + 1), (x + 1, y + 1))


def _tubo_paredes(r, pts, pared):
    """Tubo de vidrio de 4 celdas de grueso: 2 de interior (la ruta marca su
    esquina superior izquierda) y una de pared a cada lado."""
    for x, y in pts:
        for i in range(-1, 3):
            for j in range(-1, 3):
                r.pon(x + i, y + j, pared)


def _tubo_interior(r, pts, t, vidrio, gota, ventana=None):
    """Interior del tubo con gotas que avanzan del inicio de la ruta al final.

    `gota` son las tintas de la gota del frente hacia atras (brillo, cuerpo,
    sombra): el frente claro y la cola oscura dicen hacia donde va. Cada gota
    se repite cada GOTA_SEP celdas y avanza una celda por cuadro.
    """
    avance = t // PASO_T
    for k, (x, y) in enumerate(pts):
        f = (avance - k) % GOTA_SEP              # 0 = frente de la gota
        sale = _emitida(avance - k - f, ventana)
        tinta = gota[f] if f < len(gota) and sale else vidrio
        for c in _bloque(x, y):
            r.pon(*c, tinta)


def _emitida(cuadro, ventana=None):
    """True si en ese cuadro (de PASO_T tiempos) el recipiente soltaba gotas.

    Sin ventana, siempre. Con ventana (inicio, fin) en tiempos, solo dentro de
    ella, contando en ciclo: asi las gotas que salieron antes de cerrar la
    llave terminan su recorrido aunque el ciclo de la vuelta."""
    if ventana is None:
        return True
    n = CICLO // PASO_T
    return ventana[0] // PASO_T <= cuadro % n < ventana[1] // PASO_T


def _gotea(r, pts, t, superficie, gota, fondo, ventana=None):
    """Gota que cae del extremo del tubo dentro del tanque hasta el liquido.

    Sale justo cuando la cola de la ultima gota deja el tubo, baja 2 filas
    por cuadro y al tocar la superficie deja una salpicadura."""
    ex, ey = pts[-1]
    r.pon(ex, ey + 2, fondo)                     # boca abierta del tubo
    r.pon(ex + 1, ey + 2, fondo)
    avance = t // PASO_T
    f0 = (avance - (len(pts) - 1)) % GOTA_SEP
    f = f0 - len(gota)
    if f < 0 or not _emitida(avance - (len(pts) - 1) - f0, ventana):
        return
    y = ey + 3 + 2 * f
    if y < superficie:
        r.pon(ex, y, gota[1])
        r.pon(ex + 1, y, gota[1])
        if y + 1 < superficie:
            r.pon(ex, y + 1, gota[2])
            r.pon(ex + 1, y + 1, gota[2])
    elif y - 2 < superficie:                     # acaba de llegar: salpica
        r.pon(ex - 1, superficie - 1, 'Y')
        r.pon(ex + 2, superficie - 1, 'Y')
        r.pon(ex - 2, superficie - 2, 'Y')
        r.pon(ex + 3, superficie - 2, 'Y')


def _dibuja_vaso(r, vidrio, borde_vidrio, brillo):
    """Vaso de precipitados que recibe lo que sale por la llave."""
    x, y, w, h = VASO
    x1, y1 = x + w - 1, y + h - 1
    r.rect(x + 1, y, w - 2, h - 1, vidrio)
    r.rect(x + 1, y + 4, w - 2, h - 5, 'D')
    r.rect(x + 1, y + 4, w - 2, 1, 'Y')
    r.rect(x + 1, y1 - 1, w - 2, 1, 'E')
    for yy in range(y, y1 + 1):
        r.pon(x, yy, borde_vidrio)
        r.pon(x1, yy, borde_vidrio)
    r.rect(x, y1, w, 1, borde_vidrio)
    r.pon(x - 1, y, borde_vidrio)                # pico
    r.pon(x1 + 1, y, borde_vidrio)
    for yy in (y + 2, y + 5, y + 7):             # graduacion
        r.rect(x1 - 2, yy, 2 if yy == y + 5 else 1, 1, borde_vidrio)
    for yy in range(y + 1, y + 4):
        r.pon(x + 2, yy, brillo)


def _nivel(t):
    """Fila de la superficie del liquido del tanque: sube y baja suave."""
    return NIVEL_BAJO - entero((NIVEL_BAJO - NIVEL_ALTO) * pulso(t, CICLO))


def _dibuja_experimento(r, t, oscuro):
    vidrio = '.' if oscuro else 'C'
    borde_vidrio = 'L' if oscuro else 'G'
    pared = 'M'
    brillo = 'G' if oscuro else 'B'
    x, y, w, h = TANQUE
    x1, y1 = x + w - 1, y + h - 1
    sup = _nivel(t)

    # --- soporte: gabinete azul con manometro y focos, patas de metal ---
    gy = y1 + 1                                  # fila 58
    r.rect(x - 2, gy, w + 4, 9, 'K')
    r.rect(x - 2, gy, w + 4, 1, 'A')
    r.rect(x - 1, gy + 8, w + 2, 1, 'G')
    for px in (x - 1, x1 - 1):                   # patas
        r.rect(px, gy + 9, 3, PISO_Y - gy - 9, 'G')
    # manometro: la aguja sigue al nivel del liquido
    mx, my = x + 5, gy + 4
    r.disco(mx, my, 2.5, 'B')
    r.circulo(mx, my, 3, 'G')
    frac = (NIVEL_BAJO - sup) / (NIVEL_BAJO - NIVEL_ALTO)
    ang = math.radians(-60 + 120 * frac)
    r.linea(mx, my, mx + entero(2.2 * math.sin(ang)), my - entero(2.2 * math.cos(ang)), 'T')
    r.pon(mx, my, 'N')
    # focos: verde fijo, dorado que parpadea; rejilla de ventilacion
    r.rect(x + 11, gy + 2, 2, 2, 'V')
    r.rect(x + 14, gy + 2, 2, 2, 'D' if parpadea(t, 8) else 'E')
    for k in range(3):
        r.rect(x + 11, gy + 5 + k, 7, 1, 'A' if k % 2 == 0 else 'K')

    # --- salida: tubo de la base del tanque a un vaso en el piso ---
    salida = ruta(TUBO_SALIDA)
    _tubo_paredes(r, salida, pared)
    _dibuja_vaso(r, vidrio, borde_vidrio, brillo)

    # --- tanque de vidrio con liquido dorado (la mezcla) ---
    r.rect(x + 1, y, w - 2, h - 1, vidrio)
    for yy in range(sup, y1):
        r.rect(x + 1, yy, w - 2, 1, 'Y' if yy == sup else ('E' if yy >= y1 - 2 else 'D'))
    r.marco(x, y - 1, w, h + 1, borde_vidrio)
    for yy in range(y + 2, y1 - 1):              # reflejo en el vidrio
        if yy < sup:
            r.pon(x + 2, yy, brillo)
    for yy in range(y + 3, y1 - 1, 3):           # graduacion
        r.rect(x1 - 2, yy, 2 if (yy - y) % 6 == 3 else 1, 1, borde_vidrio)
    abierta = ABIERTA[0] <= t < ABIERTA[1]
    gota_oro = ('Y', 'D', 'E')
    _tubo_interior(r, salida, t, vidrio, gota_oro, ABIERTA)
    r.pon(x, TUBO_SALIDA[0][1], r.mira(x + 1, TUBO_SALIDA[0][1]))      # boca en
    r.pon(x, TUBO_SALIDA[0][1] + 1, r.mira(x + 1, TUBO_SALIDA[0][1] + 1))  # el tanque
    _gotea(r, salida, t, VASO[1] + 4, gota_oro, '.', ABIERTA)
    # llave: palanca a lo largo del tubo = abierta; de pie = cerrada
    lx, ly = 52, TUBO_SALIDA[0][1] - 2
    r.rect(lx, ly, 2, 1, 'G')
    if abierta:
        r.rect(lx - 2, ly - 1, 6, 1, 'T')
        r.pon(lx - 3, ly - 1, 'U')
    else:
        r.rect(lx, ly - 4, 2, 4, 'T')
        r.rect(lx, ly - 5, 2, 1, 'U')
    # burbujas que suben dentro del liquido
    for i, bx in enumerate((x + 5, x + 8, x + 11, x + 14, x + 17)):
        periodo = (12, 16, 12, 16, 24)[i]
        k = ((t + 5 * i) % periodo) / periodo
        by = y1 - 2 - entero((y1 - 2 - sup) * k)
        if by > sup:
            r.pon(bx, by, 'Y' if i % 2 else 'B')
    # tapa de metal y chimenea con vapor
    r.rect(x - 1, y - 2, w + 2, 2, 'G')
    r.rect(x, y - 2, w, 1, 'M')
    cx = TANQUE_CX
    pts_ch = ruta([(cx, y - 3), (cx, y - 7)])
    _tubo_paredes(r, pts_ch, pared)
    for px, py in pts_ch:
        for c in _bloque(px, py):
            r.pon(*c, vidrio)
    r.rect(cx, y - 8, 2, 1, '.')                 # boca abierta de la chimenea
    for i in range(3):                           # vapor: bocanadas que suben
        k = ((t + 8 * i) % 24) / 24
        vy = y - 10 - entero(8 * k)
        vx = cx - 1 + (t // 4 + i) % 2 + (i == 1)      # columnas 67..70
        if k < 0.9:
            r.pon(vx, vy, 'M')
            if 0.25 < k < 0.65:
                r.pon(vx + 1, vy, 'M')

    # --- tubos: del Erlenmeyer (verde) y del matraz (terracota) al tanque ---
    rutas = [(ruta(TUBO_ERLEN), ('P', 'V', 'W')), (ruta(TUBO_MATRAZ), ('S', 'T', 'U'))]
    for pts, _ in rutas:
        _tubo_paredes(r, pts, pared)
    # tapon del Erlenmeyer, con el tubo pasando por el centro
    ex = TUBO_ERLEN[0][0]
    r.rect(ex - 2, MESA_Y - 16, 6, 2, 'J')
    r.rect(ex - 2, MESA_Y - 16, 6, 1, 'H')
    # valvula en el tubo largo: volante terracota sobre un vastago
    vx, vy = 84, TUBO_ERLEN[1][1] - 2
    r.rect(vx, vy, 2, 1, 'G')
    r.rect(vx - 2, vy - 1, 6, 1, 'T')
    r.rect(vx, vy - 2, 2, 1, 'U')
    for pts, gota in rutas:
        _tubo_interior(r, pts, t, vidrio, gota)
    # el brazo del matraz se abre en el cuello
    mx0, my0 = TUBO_MATRAZ[0]
    r.pon(mx0 + 2, my0, vidrio)
    r.pon(mx0 + 2, my0 + 1, vidrio)
    for pts, gota in rutas:
        _gotea(r, pts, t, sup, gota, vidrio)


def crear(sobre='claro'):
    """Devuelve (anim, paleta). `sobre` = 'claro' u 'oscuro' (fondo 20,20,19)."""
    oscuro = sobre == 'oscuro'
    vidrio = '.' if oscuro else 'C'
    borde_vidrio = 'L' if oscuro else 'G'
    metal = 'M' if oscuro else 'G'
    piso = 'G' if oscuro else 'M'
    tintas = ('B', 'A', 'D', 'T')                # gis: blanco, azul, oro, rojo

    def cuadro(t):
        t = (t % CICLO) // PASO_T * PASO_T
        r = Rejilla(*LIENZO)
        _dibuja_pizarron(r, t, tintas)
        _dibuja_pared(r, metal)
        _dibuja_piso_izq(r, metal)
        _dibuja_mesa(r, t, vidrio, borde_vidrio, metal)
        _dibuja_experimento(r, t, oscuro)
        # el contenido de gis no se sale del interior del pizarron
        ix, iy, iw, ih = PIZ_IN
        gis = _pizarron(t, tintas)
        for yy in range(LIENZO[1]):
            for xx in range(LIENZO[0]):
                if gis.g[yy][xx] != '.' and not (ix <= xx < ix + iw and iy <= yy < iy + ih):
                    raise AssertionError(f'gis fuera del pizarron en ({xx}, {yy}), t={t}')
        r.rect(0, PISO_Y, LIENZO[0], 1, piso)
        if not oscuro:
            r.rect(0, PISO_Y + 1, LIENZO[0], LIENZO[1] - PISO_Y - 1, 'L')
        if r.fuera:
            raise ValueError(f'se sale del lienzo en t={t}: {r.fuera} celdas')
        return r.pose()

    anim = por_tiempo(cuadro, CICLO, LIENZO, prefijo='b', tiempo_ms=TIEMPO_MS)
    if normaliza(cuadro(CICLO)) != normaliza(cuadro(0)):
        raise AssertionError('el bucle no cierra')
    return anim, fusionar_paletas(PALETA_BASE, PALETA_LAB)


def main(argv=None):
    from animar_pixel import construir
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('destino')
    ap.add_argument('--fondo', choices=sorted(FONDOS), default='claro')
    ap.add_argument('--escala', type=int, default=ESCALA)
    ap.add_argument('--instagram', choices=('4:5', '9:16', '1:1'), default=None,
                    help='ademas del MP4 16:9, uno vertical o cuadrado con la '
                         'escena centrada (para horizontal basta el MP4 normal)')
    a = ap.parse_args(argv)
    anim, paleta = crear(a.fondo)
    poses, secuencia, lienzo = anim
    destino = pathlib.Path(a.destino)
    construir(destino, poses, secuencia, paleta, nombre=NOMBRE, lienzo=lienzo,
              escala=a.escala, fondo=FONDOS[a.fondo], tiempo_ms=TIEMPO_MS,
              fps_video=25, instagram=a.instagram)
    hoja_contactos(anim, paleta, destino / f'{NOMBRE}-contactos.png', escala=3,
                   columnas=6, fondo=FONDOS[a.fondo])
    print(f'{NOMBRE}: {len(poses)} cuadros unicos, ciclo {CICLO} tiempos '
          f'({CICLO * TIEMPO_MS / 1000:.2f} s), {lienzo[0] * a.escala}x{lienzo[1] * a.escala} px')


if __name__ == '__main__':
    main()
