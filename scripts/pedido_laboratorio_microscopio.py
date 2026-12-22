#!/usr/bin/env python3
"""Pedido: laboratorio horizontal SIN personaje, con "un microscopio grande con
un monitor que muestra celulas moviendose" en el centro.

Segunda de dos versiones para comparar (la otra, `pedido_laboratorio.py`, pone
un experimento conectado en el centro); se entregan como dos GIF separados.
Mismo pizarron que se escribe solo y misma mesa; cada pieza tiene su propio
reloj y todos los periodos dividen al ciclo para que la escena cierre junta.

Lectura del pedido
------------------
objeto   escena de laboratorio en horizontal: pizarron verde con marco de
         madera a la IZQUIERDA; al CENTRO un microscopio grande (ocular y tubo
         inclinado, cabeza, revolver con tres objetivos, platina con lamina
         portaobjetos, condensador, lampara en la base, brazo en C con perilla
         de enfoque y una camara en su puerto) sobre un carrito con ruedas, y
         arriba un monitor colgado en la pared, unido a la camara por un
         cable; a la DERECHA la mesa con matraz en soporte sobre un mechero,
         Erlenmeyer, gradilla con tubos, frascos, poster de molecula y repisa
         con libros; bajo el pizarron, una planta y un banco
accion   el pizarron se escribe solo (formulas, ejes, curva, atomo, triangulo,
         onda) y al final el borrador lo limpia; en el monitor, dentro de la
         vista circular del microscopio, cuatro celulas se mueven y se deforman
         y una se divide en dos; la lampara bajo la platina pulsa, por el cable
         sube un pulso de datos y, al cerrar el ciclo, la perilla gira y la
         imagen se desenfoca y se vuelve a enfocar
tono     curiosidad, "aqui se hace ciencia"; movimiento constante pero tranquilo
destino  video horizontal 16:9 (rectangulo acostado)

Formato
-------
Lienzo 128 x 72 celdas (16:9). A escala 9 (por defecto) sale de 1152 x 648
px; a escala 8, 1024 x 576; a escala 15, 1920 x 1080.

Piso: linea en la fila 70 (filas 70-71); lo que esta de pie apoya en la 69.

ZONA_MICROSCOPIO = (54, 0, 30, 70) en celdas: columnas 54..83, filas 0..69,
entre el pizarron (columnas 2..51) y la mesa (84..125). Todo lo del centro se
dibuja en una rejilla aparte y un assert comprueba en cada cuadro que no se
sale de ahi:
  monitor      columnas 54..83, filas 1..24 (soporte en la fila 0); pantalla
               negra con la vista circular CAMPO (centro 68.5, 11.5; radio 9.6)
  microscopio  plantilla de 25 x 31 con esquina en (56, 26): ocular arriba a la
               izquierda, base en las filas 52..56
  carrito      columnas 55..82, cubierta en la fila 57, entrepano en la 64 (caja
               de laminas y dos cajas de Petri), ruedas en la 68..69
  cable        bezier de la camara (74, 28) al monitor (80, 25), colgando

Monitor: celulas
----------------
Cada celula es una union de discos deformados (`_dibuja_celula`): el radio
depende del angulo, con una parte "ovalo" (elipse que gira: respira) y otra
"ameba" (tres bultos que rotan). Contorno terracota de una celda, citoplasma
terracota claro y nucleo de 2 x 2 terracota oscuro, sobre un campo claro
verdoso; la mascara redonda recorta lo que sale del campo.
  B  arriba a la izquierda, vuelta lenta (periodo 96)
  C  arriba a la derecha, va y viene (periodo 48)
  D  abajo, ameba que se arrastra (periodo 96)
  A  carril del medio: avanza al centro (0..36), se estira en dos lobulos y
     el nucleo se parte (36..56); la hija derecha sale del campo por la
     derecha (58..94) y la izquierda vuelve a donde empezo A: en t=96 la
     escena es la de t=0 (3 + 1 celulas -> 3 + 2 -> 3 + 1)
Ademas: cuatro particulas que flotan, cuatro marcas de reticula en el borde,
barra de escala sin numero y un punto de "grabando" que parpadea.

Guion (tiempos de 80 ms, ciclo de 96 = 7.68 s; la escena cambia cada 2 tiempos)
------------------------------------------------------------------------------
 0- 8  la perilla termina su vuelta y la imagen pasa de borrosa (mancha
       tramada) a casi nitida (sin contorno) a nitida
 0- 4  pizarron limpio, borrador en la repisa
 4-14  se escribe "E=MC" letra por letra y el "2" volado
10-18  se trazan los ejes (`trazo_parcial`, con punta de gis)
16-24  "F=MA"
18-30  la curva sube por los ejes, con `suave`
24-26  aparece el nucleo del atomo
26-40  se trazan las tres orbitas una tras otra
32-38  "X+Y"
36-56  la celula A se divide
38-48  el triangulo rectangulo
40-78  los electrones giran (periodo 24)
48-58  una onda en gis terracota entre el triangulo y los ejes
58-94  la hija derecha sale del campo; la izquierda regresa
76-80  el borrador sube de la repisa al pizarron
80-90  barre de izquierda a derecha (`suave`); detras queda polvo de gis
88-96  la perilla gira y la imagen se desenfoca (88 casi, 90-95 borrosa)
90-94  el borrador regresa a la repisa
siempre: lampara que pulsa (periodo 24: lente, haz al condensador y muestra
         iluminada), pulso de datos por el cable y punto de grabar (periodo
         16 y 8), flama de 3 formas (periodo 6), burbujas en matraz,
         Erlenmeyer y tubos (periodos 8, 12 y 16), vapor del Erlenmeyer
         (periodo 16); todos dividen a 96

Decisiones de diseno
--------------------
- Sin personaje: el centro lo llena el microscopio, que es lo que el pedido
  nombra; el monitor arriba ocupa la pared alta y hace que el centro pese lo
  mismo que el pizarron.
- Monitor en la pared y no en el carrito: asi la vista circular puede ser
  grande (radio 9.6, casi 20 celdas de alto); las celulas son de ~5 celdas y
  necesitan ese espacio para leerse.
- Pantalla negra alrededor del circulo, como la vineta real de una camara de
  microscopio: el campo claro destaca mas.
- Celulas en terracota (el acento) sobre verde claro: contraste calido/frio y
  lectura de "muestra tenida".
- Objetivos con anillo de color (dorado, terracota, azul), como los reales.
- El enfoque cierra el bucle: la imagen se desenfoca al final y se enfoca al
  inicio, y la perilla da una vuelta completa en esos 8 cuadros (45 grados por
  cuadro), asi que su muesca termina donde empezo.
- Se quedan la planta y el banco: equilibran la parte baja de la izquierda, y
  el banco queda a la altura del carrito, como asiento para el microscopio.
- Resolucion temporal de 2 tiempos (160 ms): 48 cuadros unicos en lugar de 96.
- Sin cifras que parezcan datos: formulas de libro, ejes y barra de escala
  sin numeros.
- El borrado y la division dan el bucle: el cuadro 96 es el 0.
- Tintas nuevas: pizarron 'Q', polvo de gis 'R', madera 'H' y 'J', vidrio
  'C', campo del microscopio 'F', citoplasma 'I', reticula y particulas 'O'.

Uso:  python3 pedido_laboratorio_microscopio.py DESTINO [--fondo claro|oscuro]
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
                        entra, hoja_contactos, normaliza, parpadea, por_tiempo,
                        pulso, suave, tramo, trazo_parcial)

NOMBRE = 'pedido-laboratorio-microscopio'
LIENZO = (128, 72)
CICLO = 96
TIEMPO_MS = 80
PASO_T = 2                      # la escena cambia cada 2 tiempos
ESCALA = 9                      # 1152 x 648 px
FONDOS = {'claro': (250, 249, 245), 'oscuro': (20, 20, 19)}

ZONA_MICROSCOPIO = (54, 0, 30, 70)      # x, y, ancho, alto: columnas 54..83, filas 0..69
PISO_Y = 70                             # linea de piso; se apoya en la 69

PALETA_LAB = {
    'Q': (44, 62, 54),      # pizarron
    'R': (74, 94, 84),      # polvo de gis sobre el pizarron
    'H': (163, 115, 74),    # madera
    'J': (108, 74, 48),     # madera oscura
    'C': (226, 236, 242),   # vidrio (tinte)
    'F': (212, 236, 228),   # campo del microscopio (claro verdoso)
    'I': (236, 178, 150),   # citoplasma (terracota claro)
    'O': (104, 156, 146),   # reticula y particulas (verde azulado)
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

# centro: carrito (x0, x1, fila de la cubierta), monitor (x0, y0, x1, y1),
# campo circular del monitor (centro y radio) y cable (bezier de 3 puntos)
CARRITO = (55, 82, 57)
MONITOR = (54, 1, 83, 24)
CAMPO = (68.5, 11.5, 9.6)
CABLE = ((74, 28), (81, 32), (80, 25))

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


# ---------------------------------------------------------------------------
# centro: microscopio en su carrito y monitor en la pared
# ---------------------------------------------------------------------------

def _redondeado(r, x, y, w, h, relleno, borde):
    """Rectangulo con contorno y esquinas recortadas (pieza de plastico)."""
    r.rect(x + 1, y, w - 2, h, relleno)
    r.rect(x, y + 1, w, h - 2, relleno)
    r.rect(x + 1, y, w - 2, 1, borde)
    r.rect(x + 1, y + h - 1, w - 2, 1, borde)
    r.rect(x, y + 1, 1, h - 2, borde)
    r.rect(x + w - 1, y + 1, 1, h - 2, borde)


def _foco(t):
    """Desenfoque de la imagen: 2 borrosa, 1 casi, 0 nitida.

    Al final del ciclo la perilla saca la imagen de foco y al inicio la
    regresa: es continuo a traves del bucle."""
    return {88: 1, 90: 2, 92: 2, 94: 2, 0: 2, 2: 2, 4: 1, 6: 1}.get(t, 0)


def _giro_perilla(t):
    """Paso (de 8, cada uno 45 grados) de la perilla de enfoque: da una vuelta
    completa en los 8 cuadros de enfoque (88..95 y 0..7) y queda quieta."""
    k = ((t - 88) % CICLO) // PASO_T
    return k % 8 if k < 8 else 0


def _dibuja_carrito(r, oscuro):
    x0, x1, y = CARRITO
    pie = PISO_Y - 1
    r.rect(x0, y, x1 - x0 + 1, 1, 'L' if oscuro else 'M')       # cubierta
    r.rect(x0, y + 1, x1 - x0 + 1, 1, 'G')
    for px in (x0 + 1, x1 - 1):                                  # postes
        r.rect(px, y + 2, 1, pie - y - 3, 'G')
    ye = y + 7                                                   # entrepano
    r.rect(x0 + 1, ye, x1 - x0 - 1, 1, 'M')
    r.rect(x0 + 1, ye + 1, x1 - x0 - 1, 1, 'G')
    for px in (x0 + 1, x1 - 1):                                  # ruedas
        r.disco(px, pie - 0.5, 1, 'M' if oscuro else 'N')
        r.pon(px, pie - 1, 'M')
    # caja de laminas portaobjetos y cajas de Petri apiladas
    r.rect(x0 + 4, ye - 4, 9, 4, 'K')
    r.rect(x0 + 4, ye - 4, 9, 1, 'A')
    r.rect(x0 + 6, ye - 2, 5, 1, 'B')
    for k in range(2):
        py = ye - 1 - 2 * k
        r.rect(x0 + 16, py, 9, 1, 'G')
        r.rect(x0 + 17, py - 1, 7, 1, 'L' if oscuro else 'C')
    r.pon(x0 + 19, ye - 2, 'T')                                  # colonias
    r.pon(x0 + 21, ye - 4, 'V')
    r.pon(x0 + 22, ye - 4, 'V')


MICROSCOPIO = (56, 26)          # esquina de la plantilla (columna, fila)
# Perfil del microscopio, de arriba abajo: ocular y tubo inclinado, camara en
# su puerto, cabeza, revolver con tres objetivos (anillos dorado, terracota y
# azul), lamina sobre la platina, condensador, lampara en la base y el brazo
# en C a la derecha. Las partes que se mueven se pintan encima.
MICROSCOPIO_PLANTILLA = '''
.NNNN....................
..NMNN.....GNNNNNG.......
...NNNN....NNNNNNN.......
....GLLG...NNNNNNN.......
.....GLLG..GNNNNNG.......
......GLLG...GLG.........
.......GLLG..GLG.........
........GLLG.GLG.........
.....GGGGGGGGGGGGGGG.....
....GLBBBBBBBLLLLLLLG....
....GLLLLLLLLLLLLLLLLG...
....GMMMMMMMMMMMMLLLLLG..
.....GGGGGGGGGGGGLLLLLG..
......GGGGGGGGG.GLLLLLG..
.......NNNNNNN...GLLLLLG.
......NN.NNN.NN..GLLBLLG.
......TT.DDD.AA..GLLBLLG.
.......N.NNN.N...GLLBLLG.
.........MMM.....GLLBLLG.
..GCCCCCCCCCCCG.GLLLLLG..
.NNNNNNNNNNNNNNNNGLLLLG..
..GGGGGGGGGGGGGGGLLLLLG..
........GGGGG...GLLLLLG..
.........MMM....GLLLLG...
...............GLLLLG....
.......GEEEEEG.GLLLLG....
..GGGGGGGGGGGGGGGGGGGGG..
.GLBBBBBBBBBBBBBBBBBBBLG.
.GLLLLLLLLLLLLLLLLLLLLLG.
.GMMMMMMMMMMMMMMMMMMMMMG.
..GGGGGGGGGGGGGGGGGGGGG..
'''


def _dibuja_microscopio(r, t, oscuro):
    ox, oy = MICROSCOPIO
    r.plantilla(ox, oy, MICROSCOPIO_PLANTILLA,
                {'N': 'M', 'C': 'L'} if oscuro else None)
    # lampara bajo la platina: la luz pulsa (periodo 24) y sube por el eje
    luz = pulso(t, 24)
    lente = 'Y' if luz > 0.66 else ('D' if luz > 0.33 else 'E')
    r.rect(ox + 8, oy + 25, 5, 1, lente)
    if luz > 0.33:
        r.rect(ox + 9, oy + 24, 3, 1, lente)     # haz hacia el condensador
        r.rect(ox + 9, oy + 23, 3, 1, lente)
    if luz > 0.66:                               # destello a los lados
        r.pon(ox + 7, oy + 24, 'Y')
        r.pon(ox + 13, oy + 24, 'Y')
    # muestra en la lamina, iluminada desde abajo
    r.rect(ox + 9, oy + 19, 3, 1, 'Y' if luz > 0.66 else 'I')
    r.pon(ox + 10, oy + 19, 'T')
    # foco de grabar en la camara
    r.pon(ox + 15, oy + 3, 'T' if parpadea(t, 8) else 'U')
    # perilla de enfoque sobre el brazo (gira mientras enfoca)
    px, py = ox + 19, oy + 22
    r.disco(px, py, 2, 'T')
    r.circulo(px, py, 2, 'U')
    a = math.radians(45 * _giro_perilla(t) - 90)
    r.pon(px + entero(1.6 * math.cos(a)), py + entero(1.6 * math.sin(a)), 'B')
    r.pon(px, py, 'U')


def _dibuja_celula(r, lobulos, nucleos, foco, mascara):
    """Celula como union de discos deformados (lobulos), con contorno de una
    celda y nucleos de 2 x 2.

    Cada lobulo es (x, y, radio, ovalo, ameba, fase): `ovalo` la aplasta como
    elipse que gira (respira) y `ameba` le saca tres bultos que rotan.
    `foco` 0 nitida, 1 casi (sin contorno), 2 mancha difusa (tramada)."""
    dentro = set()
    for (cx, cy, rad, ovalo, ameba, fase) in lobulos:
        for yy in range(math.floor(cy - rad - 3), math.ceil(cy + rad + 4)):
            for xx in range(math.floor(cx - rad - 3), math.ceil(cx + rad + 4)):
                dx, dy = xx - cx, yy - cy
                ang = math.atan2(dy, dx)
                limite = rad * (1 + ovalo * math.sin(2 * ang + fase)
                                + ameba * math.sin(3 * ang - 1.5 * fase))
                limite += 0.4 * foco             # desenfocada se ve mas grande
                if dx * dx + dy * dy < (limite + 0.3) ** 2:
                    dentro.add((xx, yy))
    for (xx, yy) in dentro:
        if not mascara(xx, yy):
            continue
        borde = any((xx + i, yy + j) not in dentro
                    for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1)))
        if foco == 2:
            if (xx + yy) % 2 == 0:
                r.pon(xx, yy, 'I')
        elif foco == 1:
            r.pon(xx, yy, 'I' if not borde or (xx + yy) % 2 else 'F')
        else:
            r.pon(xx, yy, 'T' if borde else 'I')
    for (nx, ny) in nucleos:
        for xx, yy in ((nx, ny), (nx + 1, ny), (nx, ny + 1), (nx + 1, ny + 1)):
            if not mascara(xx, yy):
                continue
            if foco == 0:
                r.pon(xx, yy, 'U')
            elif foco == 1 and (xx + yy) % 2 == 0:
                r.pon(xx, yy, 'T')


def _celulas(t):
    """Lista de (lobulos, nucleos) en el tiempo t, en celdas absolutas.

    Disenado para un campo de radio 8 y escalado a CAMPO. Ciclo de 96: la
    celula A va al centro, se divide (36..56) y una hija sale por la derecha
    mientras la otra vuelve al lugar donde empezo A. B, C y D giran o se
    arrastran en trayectorias de periodo 96 o 48."""
    cx, cy = CAMPO[0], CAMPO[1]
    e = CAMPO[2] / 8
    w = 2 * math.pi * t / CICLO
    resultado = []

    def lob(x, y, rad, ovalo, ameba, fase):
        return (cx + e * x, cy + e * y, e * rad, ovalo, ameba, fase)

    def nuc(x, y):
        return (entero(cx + e * x - 0.5), entero(cy + e * y - 0.5))

    # B: arriba a la izquierda, da una vuelta lenta y respira
    bx, by = -3.6 + 0.9 * math.cos(w), -4.4 + 0.7 * math.sin(w)
    resultado.append(([lob(bx, by, 2.2, 0.18, 0, 2 * w)],
                      [nuc(bx + 0.5 * math.cos(w + 1), by - 0.3)]))
    # C: arriba a la derecha, va y viene (periodo 48)
    ccx, ccy = 3.8 + 0.9 * math.sin(2 * w), -4.6 + 0.5 * math.cos(2 * w)
    resultado.append(([lob(ccx, ccy, 1.9, 0.2, 0, -2 * w + 1)],
                      [nuc(ccx - 0.3, ccy)]))
    # D: abajo, ameba que se arrastra y saca bultos
    dx, dy = 2.6 + 1.6 * math.sin(w + 1), 5.6 + 0.4 * math.cos(w + 1)
    resultado.append(([lob(dx, dy, 2.0, 0.08, 0.16, 2 * w + 2)],
                      [nuc(dx + 0.4 * math.sin(w), dy)]))
    # A: la que se divide, en el carril del medio
    p0, pm, y0 = -5.0, -1.0, 0.4
    if t < 36:
        ax = p0 + (pm - p0) * suave(tramo(t, 0, 36))
        resultado.append(([lob(ax, y0, 2.1, 0.12, 0, w)], [nuc(ax, y0)]))
    else:
        s = 5.2 * suave(tramo(t, 36, 56))        # separacion de las hijas
        izq = pm - s / 2 + (p0 - (pm - 2.6)) * suave(tramo(t, 56, 96))
        der = pm + s / 2 + 12 * entra(tramo(t, 58, 94))
        rad = 2.1 - 0.35 * math.sin(math.pi * tramo(t, 36, 60))
        lobs = [lob(izq, y0, rad, 0.12, 0, w), lob(der, y0, rad, 0.12, 0, -w)]
        if s < 1.2:
            nucs = [nuc((izq + der) / 2, y0)]
        else:
            nucs = [nuc(izq, y0), nuc(der, y0)]
        resultado.append((lobs, nucs))
    return resultado


def _dibuja_monitor(r, t, oscuro):
    x0, y0, x1, y1 = MONITOR
    # soporte en la pared
    r.rect(66, 0, 6, 1, 'M')
    r.rect(68, 1, 2, 1, 'G')
    # marco, pantalla negra y barbilla con su foco
    r.rect(x0, y0, x1 - x0 + 1, y1 - y0 + 1, 'G')
    r.rect(x0 + 1, y0 + 1, x1 - x0 - 1, y1 - y0 - 3, 'N')
    r.rect(x0 + 1, y1 - 1, x1 - x0 - 1, 1, 'M' if not oscuro else 'G')
    r.pon(x1 - 3, y1 - 1, 'V')
    # campo del microscopio: circulo claro con celulas
    cx, cy, rad = CAMPO
    foco = _foco(t)

    def mascara(xx, yy):
        return (xx - cx) ** 2 + (yy - cy) ** 2 <= rad * rad

    for yy in range(y0 + 1, y1 - 1):
        for xx in range(x0 + 1, x1):
            if mascara(xx, yy):
                r.pon(xx, yy, 'F')
    # particulas que flotan (deriva lenta, periodo 96 o 48)
    for i, (px, py, vx, vy) in enumerate(((-6, -1, 1, 0), (0, -7, 0, 1),
                                          (-2, 4, 2, -1), (5, 2, -1, 1))):
        f = t / CICLO
        xx = entero(cx + px + 3 * vx * math.sin(2 * math.pi * f + i))
        yy = entero(cy + py + 2 * vy * math.sin(2 * math.pi * f + 2 * i))
        if mascara(xx, yy) and foco < 2:
            r.pon(xx, yy, 'O')
    for lobulos, nucleos in _celulas(t):
        _dibuja_celula(r, lobulos, nucleos, foco, mascara)
    # reticula: cuatro marcas en el borde del campo
    for i, j in ((0, -1), (0, 1), (-1, 0), (1, 0)):
        for k in (rad - 0.5, rad - 1.5):
            xx, yy = entero(cx + i * k - 0.01), entero(cy + j * k - 0.01)
            if r.mira(xx, yy) == 'F':
                r.pon(xx, yy, 'O')
    # barra de escala (sin numero) y punto de grabando
    r.rect(x1 - 5, y1 - 4, 4, 1, 'B')
    r.pon(x1 - 5, y1 - 5, 'B')
    r.pon(x1 - 2, y1 - 5, 'B')
    if parpadea(t, 8):
        r.rect(x0 + 2, y0 + 2, 2, 2, 'T')


def _dibuja_cable(r, t, oscuro):
    """Cable de la camara del microscopio al monitor, con un pulso de datos
    que sube (periodo 16)."""
    p0, p1, p2 = CABLE
    pts = []
    for k in range(41):
        s = k / 40
        x = (1 - s) ** 2 * p0[0] + 2 * (1 - s) * s * p1[0] + s * s * p2[0]
        y = (1 - s) ** 2 * p0[1] + 2 * (1 - s) * s * p1[1] + s * s * p2[1]
        c = (entero(x), entero(y))
        if not pts or pts[-1] != c:
            pts.append(c)
    for c in pts:
        r.pon(*c, 'M' if oscuro else 'N')
    n = len(pts)
    paso = (t // PASO_T) % 8
    for k in (paso * n // 8, (paso * n // 8 + 1) % n):
        r.pon(*pts[k], 'A')


def _dibuja_centro(t, oscuro):
    """Todo lo del centro en una rejilla aparte, para comprobar que no se sale
    de ZONA_MICROSCOPIO."""
    c = Rejilla(*LIENZO)
    _dibuja_carrito(c, oscuro)
    _dibuja_cable(c, t, oscuro)
    _dibuja_microscopio(c, t, oscuro)
    _dibuja_monitor(c, t, oscuro)
    x, y, w, h = ZONA_MICROSCOPIO
    for yy in range(LIENZO[1]):
        for xx in range(LIENZO[0]):
            if c.g[yy][xx] != '.' and not (x <= xx < x + w and y <= yy < y + h):
                raise AssertionError(f'el centro se sale de su zona en ({xx}, {yy}), t={t}')
    return c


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
        centro = _dibuja_centro(t, oscuro)
        for yy in range(LIENZO[1]):
            for xx in range(LIENZO[0]):
                if centro.g[yy][xx] != '.':
                    r.pon(xx, yy, centro.g[yy][xx])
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
