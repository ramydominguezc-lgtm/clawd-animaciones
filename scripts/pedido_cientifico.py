#!/usr/bin/env python3
"""Pedido: un cientifico con bata y lentes usando un tubo de ensayo.

Pedido textual
--------------
"Un cientifico en medio con la bata y lentes usando un tubo de ensayo",
hecho por separado de la escena del laboratorio (despues se juntan).

Lectura del pedido
------------------
objeto   una persona original (no es Clawd ni se le parece): pelo castano con
         raya de lado, piel, lentes redondos de armazon oscuro, bata blanca
         larga y abierta con camisa azul claro y corbata vino, pluma en el
         bolsillo, pantalon gris azulado y zapatos cafes
accion   respira y parpadea; levanta el tubo a la altura de los ojos, lo agita
         con anticipacion, el liquido cambia de azul a verde y burbujea; salta
         un poco con el puno arriba ("lo logre") y vuelve a la pose inicial
tono     curiosidad -> concentracion -> sorpresa -> alegria; nada robotico
destino  personaje de pie que se encima en el hueco ESPACIO_PERSONAJE de
         pedido_laboratorio.py; tambien sirve solo para una lamina vertical

Guion (tiempos de 80 ms; ciclo de 96 tiempos = 7.68 s, igual que el lab)
-------------------------------------------------------------------------
  0-15  pose inicial: tubo con liquido azul a la altura del pecho, la otra
        mano colgando. Respira (el torso sube 1 fila la mitad de cada periodo
        de 24) y parpadea en 6-7
 14-23  levanta el tubo a la altura de los ojos con `sobrepaso` (se pasa una
        fila y asienta); los ojos se van al tubo desde el tiempo 16
 24-27  anticipacion: el tubo se inclina hacia atras y baja una fila
 28-39  tres sacudidas (inclinacion 2, 0, -2, 0; la ultima mas chica) y
        burbujas blancas dentro del liquido; la boca se aprieta
 40-41  destello: el liquido se pone dorado claro y salen 4 chispas
 42-83  liquido verde; burbujitas verdes suben de la boca del tubo
 42-47  sorpresa: boca en "o"
 48-50  anticipacion del salto: el torso baja una fila; el brazo libre sube
 51-56  salto de 2 filas con el puno arriba; ojos felices tras los lentes
 57     aterriza con una fila de aplastamiento; 58-69 sonrisa y el puno
        "bombea" dos veces
 70-81  baja el puno y el tubo regresa al pecho con `suave`
 80-81  parpadeo
 84-89  el liquido vuelve a azul de arriba hacia abajo (reaccion oscilante,
        como la de Briggs-Rauscher): asi el bucle cierra sin cortes
 88-93  un brillo cruza los dos lentes en diagonal
 94-95  reposo; el cuadro 96 es el 0

Decisiones de diseno
--------------------
- Persona, no mascota: cabeza de 14 filas sobre 48 (unas 3.4 cabezas), cuello,
  hombros redondeados, brazos con codo y manos de piel, piernas separadas y
  zapatos. Nada de naranja ni terracota en el cuerpo; la piel es un beige
  calido con sombra, el acento de color lo ponen la corbata y el liquido.
- Lentes legibles a 28 celdas: cada aro es un circulo de 5x5 con vidrio
  tenido (azul muy claro) y la pupila de 1x2 adentro. El vidrio claro es lo
  que hace que se lean como lentes y no como ojeras.
- Bata blanca sobre fondo crema: lleva contorno gris carbon y una franja de
  sombra; asi no se pierde en el fondo claro y brilla en el oscuro.
- Brazos: trazo con pincel de 3x3 en gris y luego una linea blanca encima
  (manga de 3 celdas con contorno), puno de manga gris claro y mano de piel.
  La mano que sostiene el tubo se dibuja ENCIMA del vidrio: los dedos lo
  rodean.
- El tubo se inclina girando alrededor de la mano: cada fila se corre en
  proporcion a su distancia al agarre.
- Tintas extra solo en minusculas para no chocar con las mayusculas que usa
  la escena del laboratorio (Q, R, H, J, C...).

Encimarlo en el laboratorio
---------------------------
    import pedido_laboratorio, pedido_cientifico
    from efectos import superponer
    from primitivas import fusionar_paletas

    escena, pal_e = pedido_laboratorio.crear('claro')
    cientifico, pal_c = pedido_cientifico.crear('claro')
    x, y, w, h = pedido_laboratorio.ESPACIO_PERSONAJE      # (54, 22, 28, 48)
    assert (w, h) == pedido_cientifico.LIENZO
    anim = superponer(escena, cientifico, dx=x, dy=y)
    paleta = fusionar_paletas(pal_e, pal_c)

Los dos ciclos son de 96 tiempos de 80 ms, asi que `superponer` no alarga el
bucle. Los zapatos estan en la fila 47 del personaje = fila 69 de la escena,
sobre la linea del piso (70).

Uso:  python3 pedido_cientifico.py DESTINO [--fondo claro|oscuro] [--escala N]
                                          [--instagram 4:5|9:16]
"""
import argparse
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

from animar_pixel import construir                               # noqa: E402
from primitivas import (PALETA_BASE, Rejilla, entero, entra,  # noqa: E402
                        hoja_contactos, por_tiempo, ruta, sale, sobrepaso,
                        suave, tramo)

NOMBRE = 'pedido-cientifico'
LIENZO = (28, 48)
CICLO = 96
TIEMPO_MS = 80
ESCALA = 12                     # 336 x 576 px
FONDOS = {'claro': (250, 249, 245), 'oscuro': (20, 20, 19)}

# Tintas propias, todas en minuscula (la escena del lab usa mayusculas extra)
PALETA_CIENTIFICO = {
    'p': (233, 190, 154),   # piel
    's': (196, 140, 106),   # sombra de piel (mandibula, orejas, nariz, boca)
    'h': (92, 60, 42),      # pelo castano
    'q': (128, 88, 62),     # brillo del pelo
    'k': (38, 38, 46),      # armazon de los lentes
    'l': (212, 230, 240),   # vidrio de los lentes y del tubo (tinte azul)
    'c': (184, 206, 230),   # camisa azul claro
    'r': (128, 42, 60),     # corbata vino
    'n': (66, 72, 92),      # pantalon gris azulado
    'z': (104, 70, 50),     # zapatos cafes
}

# ---------------------------------------------------------------------------
# cabeza (14 x 14), esquina en (7, 2). Los ojos se pintan aparte dentro de
# los aros: interior 3x3 en (2..4, 7..9) y (9..11, 7..9) de la plantilla.
# ---------------------------------------------------------------------------
PELO = """
.....hhh.hh...
...hhhqqhhhhh.
..hhhqqhhhhhhh
.hhhhhhhhhhhhh
.hhhhhhhhhhhhh
.hhpphhhhhhhph
"""


def _cabeza(r, x0, y0, ojos, boca, brillo):
    """Pelo + cara + lentes + ojos. ojos: 'centro', 'derecha', 'cerrados',
    'felices'. boca: 'neutra', 'aprieta', 'o', 'sonrisa'. brillo: None o
    fase 0..5 del destello que cruza los lentes."""
    r.plantilla(x0, y0, PELO)
    # cara: filas 5..13 (frente, mejillas, menton redondeado)
    filas_cara = {5: (2, 12), 6: (1, 12), 7: (1, 12), 8: (1, 12), 9: (1, 12),
                  10: (1, 12), 11: (1, 12), 12: (2, 11), 13: (4, 9)}
    for y, (a, b) in filas_cara.items():
        for x in range(a, b + 1):
            if y > 5 or r.mira(x0 + x, y0 + y) == '.':
                r.pon(x0 + x, y0 + y, 'p')
    for x, y in ((1, 11), (12, 11), (2, 12), (11, 12), (4, 13), (9, 13)):
        r.pon(x0 + x, y0 + y, 's')               # mandibula en sombra
    # orejas
    for y in (7, 8, 9):
        r.pon(x0, y0 + y, 'p')
        r.pon(x0 + 13, y0 + y, 'p')
    r.pon(x0, y0 + 8, 's')
    r.pon(x0 + 13, y0 + 8, 's')
    # cejas
    for x in (2, 3, 4, 9, 10, 11):
        r.pon(x0 + x, y0 + 5, 'h')
    # lentes: dos aros de 5x5 y el puente
    for cx in (1, 8):
        aro = ['.kkk.', 'k...k', 'k...k', 'k...k', '.kkk.']
        for j, fila in enumerate(aro):
            for i, ch in enumerate(fila):
                if ch == 'k':
                    r.pon(x0 + cx + i, y0 + 6 + j, 'k')
                elif ch == '.' and 1 <= i <= 3 and 1 <= j <= 3:
                    r.pon(x0 + cx + i, y0 + 6 + j, 'l')
    r.pon(x0 + 6, y0 + 7, 'k')                   # puente
    r.pon(x0 + 7, y0 + 7, 'k')
    # nariz: dos celdas de sombra bajo el puente
    r.pon(x0 + 6, y0 + 10, 's')
    r.pon(x0 + 7, y0 + 10, 's')
    # ojos dentro de cada aro (interior: columnas cx+1..cx+3, filas 7..9)
    for cx in (1, 8):
        ix, iy = x0 + cx + 1, y0 + 7
        if ojos == 'cerrados':
            for i in range(3):
                r.pon(ix + i, iy + 1, 'N')       # parpado: linea tras el vidrio
        elif ojos == 'felices':
            r.pon(ix + 1, iy + 1, 'k')
            r.pon(ix, iy + 2, 'k')
            r.pon(ix + 2, iy + 2, 'k')
        else:
            dx = 2 if ojos == 'derecha' else 1
            r.pon(ix + dx, iy + 1, 'N')          # pupila de 1 celda
        if brillo is not None:
            # franja diagonal que barre el vidrio de arriba-izquierda a
            # abajo-derecha
            for j in range(3):
                for i in range(3):
                    if i + j == brillo - 1 or i + j == brillo - 2:
                        if ojos != 'cerrados' or j == 0:
                            r.pon(ix + i, iy + j, 'B')
    # boca (fila 12)
    by = y0 + 12
    if boca == 'neutra':
        r.pon(x0 + 5, by, 's')
        r.pon(x0 + 6, by, 'r')
        r.pon(x0 + 7, by, 'r')
        r.pon(x0 + 8, by, 's')
    elif boca == 'aprieta':
        r.pon(x0 + 7, by, 'r')
        r.pon(x0 + 8, by, 'r')
        r.pon(x0 + 9, by - 1, 's')
    elif boca == 'o':
        r.pon(x0 + 6, by, 'N')
        r.pon(x0 + 7, by, 'N')
        r.pon(x0 + 6, by + 1, 'r')
        r.pon(x0 + 7, by + 1, 'r')
    elif boca == 'sonrisa':
        r.pon(x0 + 4, by - 1, 'r')
        r.pon(x0 + 9, by - 1, 'r')
        for x in range(5, 9):
            r.pon(x0 + x, by, 'N')
        r.pon(x0 + 6, by + 1, 'r')
        r.pon(x0 + 7, by + 1, 'r')


# ---------------------------------------------------------------------------
# cuerpo
# ---------------------------------------------------------------------------

def _piernas(r, oy):
    """Pantalon y zapatos. oy: desplazamiento vertical (salto)."""
    for y in range(30, 45):
        for x in list(range(9, 13)) + list(range(15, 19)):
            r.pon(x, y + oy, 'n')
        if y >= 36:
            r.pon(12, y + oy, 'G' if y >= 40 else 'n')
            r.pon(15, y + oy, 'G' if y >= 40 else 'n')
    # zapatos: punta hacia afuera, suela oscura
    for x in range(9, 13):
        r.pon(x, 45 + oy, 'z')
    for x in range(15, 19):
        r.pon(x, 45 + oy, 'z')
    for x in range(7, 13):
        r.pon(x, 46 + oy, 'z')
        r.pon(x, 47 + oy, 'N')
    for x in range(15, 21):
        r.pon(x, 46 + oy, 'z')
        r.pon(x, 47 + oy, 'N')


def _medio_ancho(y):
    """Columnas de la bata en la fila y (relativa al hombro = 17)."""
    if y == 17:
        return 8, 19
    if y < 31:
        return 7, 20
    return 6, 21


def _abertura(y):
    """Columnas abiertas al frente (camisa, corbata o pantalon)."""
    if y <= 20:
        return 10, 17
    if y <= 25:
        return 11, 16
    if y <= 29:
        return 12, 15
    return 13, 14


def _bata(r, oy):
    """Cuello, bata abierta, camisa, corbata. oy desplaza el torso."""
    # cuello
    for x in range(12, 16):
        r.pon(x, 15 + oy, 'p')
        r.pon(x, 16 + oy, 's')                   # sombra bajo la barbilla
    for y in range(17, 40):
        a, b = _medio_ancho(y)
        for x in range(a, b + 1):
            r.pon(x, y + oy, 'B')
        r.pon(a, y + oy, 'G')
        r.pon(b, y + oy, 'G')
        r.pon(b - 1, y + oy, 'L')              # sombra del lado derecho
        oa, ob = _abertura(y)
        for x in range(oa, ob + 1):
            r.pon(x, y + oy, 'c' if y < 30 else 'n')
        if y < 39:
            r.pon(oa - 1, y + oy, 'M')         # borde de las solapas
            r.pon(ob + 1, y + oy, 'M')
    # dobladillo
    for x in range(6, 22):
        if r.mira(x, 39 + oy) in ('B', 'L'):
            r.pon(x, 39 + oy, 'G')
    # cinturon
    r.pon(13, 30 + oy, 'N')
    r.pon(14, 30 + oy, 'N')
    # corbata: nudo y caida
    r.pon(13, 17 + oy, 'r')
    r.pon(14, 17 + oy, 'r')
    for y in range(18, 28):
        r.pon(13, y + oy, 'r')
        r.pon(14, y + oy, 'r')
    r.pon(13, 28 + oy, 'r')
    # cuello de la camisa (picos)
    r.pon(11, 17 + oy, 'B')
    r.pon(16, 17 + oy, 'B')
    r.pon(12, 18 + oy, 'B')
    r.pon(15, 18 + oy, 'B')
    # bolsillo del pecho con pluma (lado izquierdo de la imagen)
    for x in range(8, 11):
        r.pon(x, 22 + oy, 'M')
    r.pon(8, 23 + oy, 'M')
    r.pon(10, 23 + oy, 'M')
    r.pon(9, 20 + oy, 'K')
    r.pon(9, 21 + oy, 'A')
    # bolsillos de cadera
    for x in range(8, 11):
        r.pon(x, 33 + oy, 'M')
    for x in range(17, 20):
        r.pon(x, 33 + oy, 'M')


def _brazo(r, hombro, codo, mano, oy):
    """Manga con contorno (pincel 3x3 gris + linea blanca) y puno."""
    pts = [(hombro[0], hombro[1] + oy), (codo[0], codo[1] + oy),
           (mano[0], mano[1] + oy)]
    celdas = ruta([(entero(x), entero(y)) for x, y in pts])
    for x, y in celdas:
        for i in (-1, 0, 1):
            for j in (-1, 0, 1):
                r.pon(x + i, y + j, 'G')
    for x, y in celdas:
        r.pon(x, y, 'B')
    return celdas


def _mano_colgada(r, x, y):
    """Mano relajada bajo el puno (x, y = ultima celda de la manga)."""
    r.pon(x - 1, y, 'L')
    r.pon(x, y, 'L')
    r.pon(x + 1, y, 'L')
    r.pon(x - 1, y + 1, 'p')
    r.pon(x, y + 1, 'p')
    r.pon(x - 1, y + 2, 'p')
    r.pon(x, y + 2, 's')


def _puno_arriba(r, x, y):
    """Puno cerrado hacia arriba (x, y = ultima celda de la manga)."""
    r.pon(x - 1, y, 'L')
    r.pon(x, y, 'L')
    r.pon(x + 1, y, 'L')
    for j in (1, 2, 3):
        for i in (-1, 0, 1):
            r.pon(x + i, y - j, 'p')
    r.pon(x - 1, y - 3, 's')
    r.pon(x + 1, y - 1, 's')
    r.pon(x, y - 2, 's')


def _tubo(r, hx, hy, incl, liquido, nivel_azul, burbujas, chispas):
    """Tubo de ensayo de 4 x 10 sostenido en (hx, hy) por la mano.

    hx, hy   celda de la mano (los dedos cubren hx-1..hx+2, filas hy..hy+1)
    incl     inclinacion: cuantas columnas se corre la boca del tubo
    liquido  tinta del liquido
    nivel_azul  filas del liquido (de arriba hacia abajo) que ya regresaron
             a azul (reaccion oscilante al final del ciclo)
    burbujas lista de (columna 0/1, fila 0..9) dentro del tubo, en 'B'
    """
    top = hy - 6
    for j in range(10):
        dx = entero(incl * (6 - j) / 6)
        y = top + j
        x = hx - 1 + dx
        if j == 0:
            for i in range(4):
                r.pon(x + i, y, 'G')         # borde de la boca
            continue
        if j == 9:
            r.pon(x + 1, y, 'G')
            r.pon(x + 2, y, 'G')
            continue
        r.pon(x, y, 'G')
        r.pon(x + 3, y, 'G')
        for i in (1, 2):
            tinta = 'l'
            if j >= 4:
                tinta = liquido
                if liquido == 'V' and (j - 4) < nivel_azul:
                    tinta = 'A'
            if (i - 1, j) in burbujas:
                tinta = 'B'
            r.pon(x + i, y, tinta)
    # chispas del destello
    if chispas:
        bx = hx - 1 + entero(incl)
        for x, y in ((bx - 2, top - 1), (bx + 5, top - 1), (bx - 1, top - 3),
                     (bx + 4, top - 3)):
            r.pon(x, y, 'D')
    return hx - 1 + entero(incl), top


def _mano_tubo(r, hx, hy):
    """Dedos que rodean el tubo, encima del vidrio."""
    for i in range(-1, 3):
        r.pon(hx + i, hy, 'p')
        r.pon(hx + i, hy + 1, 'p')
    r.pon(hx + 2, hy + 1, 's')
    r.pon(hx - 1, hy + 1, 's')


# ---------------------------------------------------------------------------
# guion
# ---------------------------------------------------------------------------

PECHO = (17, 24)                # mano del tubo en reposo
CODO_PECHO = (21, 26)
OJOS_TUBO = (22, 12)            # mano del tubo a la altura de los ojos
CODO_ARRIBA = (24, 20)
HOMBRO_D = (20, 18)
HOMBRO_I = (7, 18)
MANO_COLGADA = (6, 31)
CODO_COLGADO = (6, 25)
PUNO_ARRIBA = (3, 10)
CODO_PUNO = (3, 16)

# inclinacion del tubo, tiempo a tiempo, en 24..39
INCL = {24: -1, 25: -1, 26: -1, 27: -1,
        28: 1, 29: 2, 30: 0, 31: -2, 32: 0, 33: 2, 34: 0, 35: -2,
        36: 1, 37: 0, 38: -1, 39: 0}
# burbujas dentro del liquido mientras se agita (columna, fila del tubo)
BURBUJAS_AGITA = {30: [(0, 8)], 31: [(1, 7)], 32: [(0, 6), (1, 8)],
                  33: [(1, 5)], 34: [(0, 7), (1, 6)], 35: [(0, 5)],
                  36: [(1, 6), (0, 8)], 37: [(1, 5)], 38: [(0, 6)]}


def _mezcla(a, b, p):
    return (a[0] + (b[0] - a[0]) * p, a[1] + (b[1] - a[1]) * p)


def _estado(t):
    """Todo lo que cambia en el tiempo t."""
    e = {}
    # --- respirar (no durante el salto)
    respira = -1 if (t % 24) >= 12 else 0
    if 46 <= t < 60:
        respira = 0
    # --- salto
    salto = {51: -1, 52: -2, 53: -2, 54: -2, 55: -2, 56: -1}.get(t, 0)
    agacha = 1 if t in (48, 49, 50, 57) else 0
    e['torso'] = respira + agacha + salto
    e['piernas'] = salto
    # --- mano del tubo: x e y con curvas distintas para que la mano haga un
    # arco por fuera de la cara (sale hacia un lado, luego sube; al regresar
    # baja primero y entra al pecho al final)
    if t < 14:
        px = py = 0.0
    elif t < 24:
        a = tramo(t, 14, 24)
        px, py = sale(min(1.0, a * 1.5)), sobrepaso(a, 1.2)
    elif t < 70:
        px = py = 1.0
    else:
        b = tramo(t, 70, 82)
        px, py = 1 - entra(b), 1 - suave(b)
    mano = (PECHO[0] + (OJOS_TUBO[0] - PECHO[0]) * px,
            PECHO[1] + (OJOS_TUBO[1] - PECHO[1]) * py)
    codo = _mezcla(CODO_PECHO, CODO_ARRIBA, min(1.0, py))
    if t in (25, 26):
        mano = (mano[0], mano[1] + 1)          # anticipacion: baja un poco
    incl = INCL.get(t, 0)
    e['mano_tubo'] = (entero(mano[0]), entero(mano[1]))
    e['codo_tubo'] = (entero(codo[0]), entero(codo[1]))
    e['incl'] = incl
    # --- brazo libre: cuelga, sube el puno, bombea, baja
    if t < 48:
        q = 0.0
    elif t < 54:
        q = sobrepaso(tramo(t, 48, 54), 1.4)
    elif t < 70:
        q = 1.0
    else:
        q = 1 - sale(tramo(t, 70, 78))
    e['brazo_arriba'] = q > 0.5
    if q > 0.5:
        bombea = 1 if t in (60, 61, 65, 66) else 0
        hq = (q - 0.5) * 2
        mano_l = _mezcla((4, 22), PUNO_ARRIBA, hq)
        codo_l = _mezcla((4, 22), CODO_PUNO, min(1.0, hq * 1.5))
        mano_l = (mano_l[0], mano_l[1] + bombea)
    else:
        hq = q * 2
        mano_l = _mezcla(MANO_COLGADA, (4, 22), hq)
        codo_l = _mezcla(CODO_COLGADO, (4, 22), hq)
    e['mano_libre'] = (entero(mano_l[0]), entero(mano_l[1]))
    e['codo_libre'] = (entero(codo_l[0]), entero(codo_l[1]))
    # --- liquido
    if t < 40:
        e['liquido'] = 'A'
    elif t < 42:
        e['liquido'] = 'Y'
    else:
        e['liquido'] = 'V'
    e['nivel_azul'] = 0 if t < 84 else min(5, t - 84 + 1)
    if t >= 89:
        e['liquido'] = 'A'
    e['chispas'] = t in (40, 41, 42)
    e['burbujas'] = BURBUJAS_AGITA.get(t, [])
    # burbujitas verdes que suben de la boca del tubo (42..79)
    e['burbujas_fuera'] = []
    if 42 <= t < 80:
        for fase, col in ((0, 1), (5, 2), (10, 0)):
            k = (t - 42 + fase) % 10
            if k < 5:
                e['burbujas_fuera'].append((col + (k // 3) % 2, k))
    # --- cara
    if t in (6, 7, 80, 81):
        ojos = 'cerrados'
    elif 51 <= t < 70:
        ojos = 'felices'
    elif 16 <= t < 51 or 70 <= t < 76:
        ojos = 'derecha'
    else:
        ojos = 'centro'
    e['ojos'] = ojos
    if 28 <= t < 40:
        boca = 'aprieta'
    elif 40 <= t < 48:
        boca = 'o'
    elif 48 <= t < 72:
        boca = 'sonrisa'
    else:
        boca = 'neutra'
    e['boca'] = boca
    e['brillo'] = (t - 88) if 88 <= t < 94 else None
    return e


def crear(sobre='claro'):
    """Devuelve (anim, paleta). `sobre` = 'claro' u 'oscuro' (fondo 20,20,19).

    El personaje usa las mismas tintas en los dos fondos: la bata lleva
    contorno gris carbon y el pelo es castano medio, asi se lee en crema y en
    casi negro. `sobre` se acepta para que la firma sea igual a la del lab.
    """
    del sobre
    paleta = dict(PALETA_BASE)
    paleta.update(PALETA_CIENTIFICO)

    def cuadro(t):
        t %= CICLO
        e = _estado(t)
        r = Rejilla(*LIENZO)
        oy, py = e['torso'], e['piernas']
        _piernas(r, py)
        _bata(r, oy)
        _cabeza(r, 7, 2 + oy, e['ojos'], e['boca'], e['brillo'])
        # brazo libre (lado izquierdo de la imagen)
        celdas = _brazo(r, HOMBRO_I, e['codo_libre'], e['mano_libre'], oy)
        mx, my = celdas[-1]
        if e['brazo_arriba']:
            _puno_arriba(r, mx, my)
        else:
            _mano_colgada(r, mx, my)
        # brazo del tubo
        hx, hy = e['mano_tubo']
        _brazo(r, HOMBRO_D, e['codo_tubo'], (hx + 1, hy + 2), oy)
        bx, by = _tubo(r, hx, hy + oy, e['incl'], e['liquido'], e['nivel_azul'],
                       e['burbujas'], e['chispas'])
        _mano_tubo(r, hx, hy + oy)
        for i, k in e['burbujas_fuera']:
            r.pon(bx + i, by - 1 - k, 'V')
        if r.fuera:
            raise ValueError(f'{NOMBRE}: {r.fuera} celdas fuera en t={t}')
        return r.pose()

    anim = por_tiempo(cuadro, CICLO, LIENZO, prefijo='f', tiempo_ms=TIEMPO_MS)
    if cuadro(CICLO) != cuadro(0):
        raise AssertionError('el bucle no cierra')
    return anim, paleta


# ---------------------------------------------------------------------------

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[1])
    ap.add_argument('destino')
    ap.add_argument('--fondo', choices=sorted(FONDOS), default='claro')
    ap.add_argument('--escala', type=int, default=ESCALA)
    ap.add_argument('--instagram', choices=['4:5', '9:16'], default=None)
    a = ap.parse_args(argv)
    anim, paleta = crear(a.fondo)
    destino = pathlib.Path(a.destino)
    poses, secuencia, lienzo = anim
    construir(destino, poses, secuencia, paleta, nombre=NOMBRE, lienzo=lienzo,
              escala=a.escala, fondo=FONDOS[a.fondo], tiempo_ms=TIEMPO_MS,
              fps_video=25, instagram=a.instagram)
    hoja_contactos(anim, paleta, destino / f'{NOMBRE}-contactos.png',
                   fondo=FONDOS[a.fondo], escala=6, columnas=12, maximo=48)
    w, h = lienzo
    print(f'{NOMBRE}: {len(poses)} cuadros unicos, ciclo {CICLO} tiempos '
          f'({CICLO * TIEMPO_MS / 1000:.2f} s), {w * a.escala}x{h * a.escala} px '
          f'-> {destino}')


if __name__ == '__main__':
    main()
