#!/usr/bin/env python3
"""Pedido: "Un laboratorio donde se hace ciencia, con un pizarron de fondo".

Ejemplo de prompt -> escena: varias piezas independientes (pizarron que se
escribe solo, mechero, matraces, gradilla) cada una con su propio reloj, todas
con periodos que dividen al ciclo para que la escena cierre junta.

Lectura del pedido
------------------
objeto   escena de laboratorio en horizontal: pizarron verde con marco de
         madera a la IZQUIERDA, hueco libre en el CENTRO para un personaje
         (un cientifico que se dibuja aparte) y mesa de laboratorio a la
         DERECHA con matraz en soporte sobre un mechero, matraz Erlenmeyer,
         gradilla con tres tubos de ensayo, frascos en el entrepano y, en la
         pared, un poster de molecula y una repisa con libros; bajo el
         pizarron, una planta en maceta y un banco de laboratorio
accion   en el pizarron se escriben solas formulas (E=MC2, F=MA, X+Y), unos
         ejes con una curva, un triangulo y un atomo cuyos electrones giran;
         en la mesa suben burbujas, sale vapor y la flama parpadea; al final
         el borrador limpia el pizarron y regresa a la repisa
tono     curiosidad, "aqui se hace ciencia"; movimiento constante pero tranquilo
destino  video horizontal 16:9 (rectangulo acostado) con un personaje encimado

Formato
-------
Lienzo 128 x 72 celdas (16:9). A escala 9 (por defecto) sale de 1152 x 648
px; a escala 8, 1024 x 576; a escala 15, 1920 x 1080.

Piso: linea en la fila 70 (filas 70-71); lo que esta de pie apoya en la 69.

ESPACIO_PERSONAJE = (54, 22, 28, 48) en celdas: columnas 54..81, filas
22..69, en el centro, entre el pizarron (columnas 2..51) y la mesa (84..125),
con los pies sobre el piso. Ahi no se dibuja nada (lo comprueba un assert en
cada cuadro). Arriba, filas 0..21, solo hay pared lisa, asi que un personaje
un poco mas alto tambien cabe. Para encimarlo:

    from efectos import superponer
    from pedido_laboratorio import crear, ESPACIO_PERSONAJE
    from primitivas import fusionar_paletas

    escena, paleta = crear('claro')
    x, y, w, h = ESPACIO_PERSONAJE
    pw, ph = personaje.lienzo                  # otra Animacion (poses, secuencia, lienzo)
    anim = superponer(escena, personaje,
                      dx=x + (w - pw) // 2,    # centrado en el hueco
                      dy=y + h - ph)           # pies en la fila 69
    paleta = fusionar_paletas(paleta, paleta_personaje)

El ciclo de la escena es 96 tiempos de 80 ms: el del personaje debe dividirlo
(12, 16, 24, 32, 48 o 96) para que el ciclo comun no crezca. Las tintas de la
escena son todas MAYUSCULAS, asi que no chocan con las del personaje, que usa
minusculas.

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
siempre: flama de 3 formas (periodo 6), burbujas en los cinco recipientes
         (periodos 8, 12 y 16), vapor del Erlenmeyer (periodo 16); todos
         dividen a 96

Decisiones de diseno
--------------------
- Resolucion temporal de 2 tiempos (160 ms): la escena es grande y cada
  cuadro unico pesa; asi quedan ~48 cuadros unicos en lugar de 96.
- Composicion en tres tercios: pizarron (masa oscura) a la izquierda,
  personaje al centro, mesa con objetos pequenos a la derecha. La pared sobre
  la mesa lleva un poster y una repisa para que el tercio derecho pese lo
  mismo que el pizarron sin competir con el.
- Sin cifras que parezcan datos: formulas de libro y ejes sin numeros.
- Colores de gis: blanco para texto, azul para el atomo, dorado para la curva
  y terracota para el nucleo y la onda. El acento terracota se repite en el
  liquido que hierve: lo caliente es lo importante de la mesa.
- El pizarron se escribe solo (no hay mano): el gis aparece con una punta
  clara en el trazo, que es lo que vende que "se esta escribiendo".
- El borrado da el bucle: el cuadro 96 vuelve al pizarron limpio del 0.
- Tintas nuevas: pizarron 'Q', polvo de gis 'R', madera 'H' y 'J', vidrio 'C'.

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
                        hoja_contactos, normaliza, por_tiempo, pulso, suave,
                        tramo, trazo_parcial)

NOMBRE = 'pedido-laboratorio'
LIENZO = (128, 72)
CICLO = 96
TIEMPO_MS = 80
PASO_T = 2                      # la escena cambia cada 2 tiempos
ESCALA = 9                      # 1152 x 648 px
FONDOS = {'claro': (250, 249, 245), 'oscuro': (20, 20, 19)}

ESPACIO_PERSONAJE = (54, 22, 28, 48)    # x, y, ancho, alto en celdas
PISO_Y = 70                             # linea de piso; se apoya en la 69

PALETA_LAB = {
    'Q': (44, 62, 54),      # pizarron
    'R': (74, 94, 84),      # polvo de gis sobre el pizarron
    'H': (163, 115, 74),    # madera
    'J': (108, 74, 48),     # madera oscura
    'C': (226, 236, 242),   # vidrio (tinte)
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
# bajo el pizarron: banco de laboratorio y cesto
# ---------------------------------------------------------------------------

def _dibuja_piso_izq(r, metal):
    pie = PISO_Y - 1
    # banco: asiento redondo, poste, aro para los pies y cuatro patas abiertas
    bx, sy = 40, 55                              # centro y fila del asiento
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
    px, py, pw, ph = 91, 5, 13, 15
    r.rect(px, py, pw, ph, 'B')
    r.marco(px, py, pw, ph, 'M')
    r.pon(px + pw // 2, py - 1, metal)           # chincheta
    cx, cy = px + 6, py + 7
    hexa = [(cx + entero(4 * math.cos(math.radians(30 + 60 * k))),
             cy + entero(4 * math.sin(math.radians(30 + 60 * k)))) for k in range(7)]
    for (a, b), (c, d) in zip(hexa, hexa[1:]):
        r.linea(a, b, c, d, 'G')
    for k, (a, b) in enumerate(hexa[:6]):
        r.disco(a, b, 0.5, 'K' if k % 2 else 'A')
    r.linea(cx, cy - 4, cx, cy - 6, 'G')         # enlace arriba con atomo rojo
    r.pon(cx, cy - 6, 'T')
    r.linea(cx, cy + 4, cx, cy + 6, 'G')
    r.pon(cx, cy + 6, 'T')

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
    vx = x0 + 1
    r.rect(vx, ym - 27, 1, 27, metal)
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
    _burbujas(r, (cx - 2, cx, cx + 2), cy + 3, cy, t, 8, 0, 'Y')
    if pulso(t, 8) > 0.5:                        # burbuja que revienta arriba
        r.pon(cx + 1, cy - 1, 'Y')

    # Erlenmeyer con liquido verde y vapor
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
    _burbujas(r, (ex - 2, ex + 1), ym - 2, ym - 8, t, 12, 3, 'B')
    for i in range(2):                           # vapor: anillos que suben
        k = ((t + 8 * i) % 16) / 16
        vy = ym - 17 - entero(10 * k)
        vx2 = ex + (1 if (t // 4 + i) % 2 else -1)
        if k < 0.85:
            r.pon(vx2, vy, 'M')
            if 0.3 < k < 0.7:
                r.pon(vx2 + 1, vy, 'M')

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


def _libre(r):
    x, y, w, h = ESPACIO_PERSONAJE
    return all(r.g[yy][xx] == '.' for yy in range(y, y + h) for xx in range(x, x + w))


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
        if not _libre(r):
            raise AssertionError('hay algo dibujado en ESPACIO_PERSONAJE')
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
