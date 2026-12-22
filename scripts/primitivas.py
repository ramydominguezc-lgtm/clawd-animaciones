#!/usr/bin/env python3
"""Piezas basicas para inventar una animacion pixel art desde un pedido.

La skill no escoge de una galeria: cada pedido se convierte en una funcion
`cuadro(t) -> pose` escrita con estas piezas, se muestrea con `por_tiempo()` y
se exporta con `construir()` del motor. Los efectos de `efectos.py` y los
ejemplos de `ejemplos_pedidos.py` estan hechos asi y sirven de referencia, no
de catalogo.

    from primitivas import Rejilla, por_tiempo, suave, PALETA_BASE
    from animar_pixel import construir

    def cuadro(t):                      # t = 0 .. ciclo-1, en tiempos
        r = Rejilla(32, 16)
        x = round(2 + 26 * suave(t / 23))
        r.disco(x, 8, 3, 'N')
        return r.pose()

    poses, secuencia, lienzo = por_tiempo(cuadro, 24, (32, 16))
    construir('salida/bola', poses, secuencia, PALETA_BASE, nombre='bola',
              lienzo=lienzo, escala=16, tiempo_ms=80)

Piezas
------
Rejilla       lienzo de celdas: pon, rect, marco, linea, disco, circulo,
              plantilla (dibujo en texto), texto (letra de 3x5), relleno
Cuadros       acumula poses: deduplica cuadros iguales y fusiona tramos
por_tiempo    muestrea cuadro(t) en un ciclo y devuelve la Animacion
Curvas        lineal, suave, entra, sale, rebote, sobrepaso, pulso, tramo
trazo_parcial avanza un trazo (polilinea) celda por celda: "se dibuja"
parpadea      encendido/apagado por periodo (cursor, foco, alerta)
hoja_contactos imagen con N cuadros en reticula, para revisar antes de exportar
"""
import math

from PIL import Image

TRANSPARENTE = '.'

# Paleta neutra de la skill, sin colores de personaje. Tintas en MAYUSCULAS
# para no chocar con las recetas de Clawd ('#', '%', '@') ni con PALETA_NAVIDAD
# cuando se usan solo estas letras. El acento es un terracota mas oscuro que el
# del personaje, para que nunca se confundan.
PALETA_BASE = {
    'B': (250, 249, 245),   # crema / blanco hueso
    'L': (232, 230, 220),   # gris claro (fondos de pieza, rieles)
    'M': (176, 174, 165),   # gris medio (inactivo, sombras suaves)
    'G': (94, 93, 89),      # gris carbon (contornos, texto secundario)
    'N': (20, 20, 19),      # casi negro (texto, terminal)
    'T': (196, 98, 64),     # terracota (acento)
    'U': (150, 70, 45),     # terracota oscuro (sombra del acento)
    'V': (101, 140, 92),    # verde (exito)
    'W': (66, 99, 62),      # verde oscuro
    'A': (106, 155, 204),   # azul (informacion)
    'K': (62, 98, 140),     # azul oscuro
    'D': (229, 183, 72),    # dorado (luz, destello)
    'Y': (250, 232, 170),   # dorado claro (brillo)
    'E': (170, 124, 38),    # dorado oscuro
}


def fusionar_paletas(*paletas):
    """Une paletas. Falla si el mismo caracter tiene dos colores distintos."""
    total = {}
    for p in paletas:
        for ch, rgb in p.items():
            if ch in total and total[ch] != tuple(rgb):
                raise ValueError(f'la tinta {ch!r} tiene dos colores: '
                                 f'{total[ch]} y {tuple(rgb)}')
            total[ch] = tuple(rgb)
    return total


# ---------------------------------------------------------------------------
# contenedores
# ---------------------------------------------------------------------------

class Animacion(tuple):
    """Triple (poses, secuencia, lienzo) con metadatos.

    Se desempaca igual que una tupla de tres. Atributos extra:
      tiempo_ms  tiempo base en ms con el que se diseno (o None)
      duracion   unidades de tiempo por ciclo
      cuadro     funcion t -> pose, para pruebas de bucle
    """
    def __new__(cls, poses, secuencia, lienzo, tiempo_ms=None, cuadro=None):
        obj = super().__new__(cls, (poses, secuencia, tuple(lienzo)))
        obj.tiempo_ms = tiempo_ms
        obj.cuadro = cuadro
        return obj

    @property
    def poses(self):
        return self[0]

    @property
    def secuencia(self):
        return self[1]

    @property
    def lienzo(self):
        return self[2]

    @property
    def duracion(self):
        return sum(t for _, t in self[1])


class Rejilla:
    """Lienzo de celdas. `envolver` hace que lo que sale por un borde entre por
    el opuesto (nieve, guirnalda); si no, lo que sale se cuenta en `fuera`,
    que sirve para comprobar que nada se corta."""

    def __init__(self, w, h, envolver=False):
        self.w, self.h, self.envolver = w, h, envolver
        self.g = [[TRANSPARENTE] * w for _ in range(h)]
        self.fuera = 0

    def pon(self, x, y, ch):
        x, y = int(x), int(y)
        if self.envolver:
            x, y = x % self.w, y % self.h
        elif not (0 <= x < self.w and 0 <= y < self.h):
            self.fuera += 1
            return
        self.g[y][x] = ch

    def mira(self, x, y):
        if 0 <= x < self.w and 0 <= y < self.h:
            return self.g[y][x]
        return TRANSPARENTE

    def rect(self, x, y, w, h, ch):
        for j in range(h):
            for i in range(w):
                self.pon(x + i, y + j, ch)

    def marco(self, x, y, w, h, ch):
        """Contorno de un rectangulo de una celda de grueso."""
        for i in range(w):
            self.pon(x + i, y, ch)
            self.pon(x + i, y + h - 1, ch)
        for j in range(1, h - 1):
            self.pon(x, y + j, ch)
            self.pon(x + w - 1, y + j, ch)

    def linea(self, x0, y0, x1, y1, ch):
        """Bresenham: linea de un pixel, sin huecos ni esquinas dobles."""
        for x, y in puntos_linea(x0, y0, x1, y1):
            self.pon(x, y, ch)

    def disco(self, cx, cy, r, ch):
        """Circulo relleno. r en celdas; acepta medios (r=2.5)."""
        r2 = (r + 0.5) ** 2
        for y in range(math.floor(cy - r - 1), math.ceil(cy + r + 2)):
            for x in range(math.floor(cx - r - 1), math.ceil(cx + r + 2)):
                if (x - cx) ** 2 + (y - cy) ** 2 < r2:
                    self.pon(x, y, ch)

    def circulo(self, cx, cy, r, ch):
        """Solo el borde del circulo, de una celda de grueso."""
        dentro = (r - 0.5) ** 2
        fuera = (r + 0.5) ** 2
        for y in range(math.floor(cy - r - 1), math.ceil(cy + r + 2)):
            for x in range(math.floor(cx - r - 1), math.ceil(cx + r + 2)):
                d = (x - cx) ** 2 + (y - cy) ** 2
                if dentro <= d < fuera:
                    self.pon(x, y, ch)

    def plantilla(self, x, y, texto, mapa=None):
        """Pinta una rejilla de texto ('.' transparente) con esquina en x, y.
        `mapa` cambia tintas al vuelo: {'#': 'T'}."""
        for j, fila in enumerate(texto.strip('\n').split('\n')):
            for i, ch in enumerate(fila):
                if ch != TRANSPARENTE:
                    self.pon(x + i, y + j, (mapa or {}).get(ch, ch))

    def texto(self, x, y, cadena, ch, espacio=1):
        """Escribe con la letra de 3x5 (LETRA_3x5). Devuelve el ancho usado."""
        x0 = x
        for c in cadena.upper():
            glifo = LETRA_3x5.get(c, LETRA_3x5['?'])
            for j, fila in enumerate(glifo):
                for i, bit in enumerate(fila):
                    if bit == '#':
                        self.pon(x + i, y + j, ch)
            x += len(glifo[0]) + espacio
        return x - x0 - espacio

    def relleno(self, ch):
        self.rect(0, 0, self.w, self.h, ch)

    def pose(self):
        return (0, '\n' + '\n'.join(''.join(f) for f in self.g) + '\n')


def ancho_texto(cadena, espacio=1):
    return sum(len(LETRA_3x5.get(c, LETRA_3x5['?'])[0]) + espacio
               for c in cadena.upper()) - espacio


class Cuadros:
    """Acumula cuadros: deduplica poses identicas y fusiona tramos seguidos."""

    def __init__(self, prefijo):
        self.prefijo = prefijo
        self.poses, self.secuencia, self._por_texto = {}, [], {}

    def agrega(self, pose, tiempos):
        if tiempos <= 0:
            return None
        texto = normaliza(pose)
        clave = self._por_texto.get(texto)
        if clave is None:
            clave = f'{self.prefijo}{len(self.poses):03d}'
            self._por_texto[texto] = clave
            self.poses[clave] = pose
        if self.secuencia and self.secuencia[-1][0] == clave:
            self.secuencia[-1] = (clave, self.secuencia[-1][1] + tiempos)
        else:
            self.secuencia.append((clave, tiempos))
        return clave

    def animacion(self, lienzo, tiempo_ms, cuadro=None):
        return Animacion(self.poses, self.secuencia, lienzo, tiempo_ms, cuadro)


def normaliza(pose):
    """Texto canonico de una pose (sin espacios sobrantes)."""
    ini, txt = pose
    return f'{ini}|' + '\n'.join(f.rstrip() for f in txt.strip('\n').split('\n'))


def por_tiempo(cuadro, ciclo, lienzo, prefijo='f', tiempo_ms=80):
    """Muestrea cuadro(t) para t = 0..ciclo-1 (un tiempo cada uno).

    Es la forma normal de hacer una animacion nueva: se describe el estado en
    cada instante y esto se encarga de deduplicar y alargar los cuadros que no
    cambian (una pausa de 10 tiempos queda como un solo cuadro de 10).
    """
    c = Cuadros(prefijo)
    for t in range(ciclo):
        c.agrega(cuadro(t), 1)
    return c.animacion(lienzo, tiempo_ms, cuadro)


# ---------------------------------------------------------------------------
# tiempo: curvas y ayudas
# ---------------------------------------------------------------------------
# Todas reciben p en [0, 1] y devuelven el avance. Fuera de [0, 1] se recorta.

def _rec(p):
    return 0.0 if p < 0 else 1.0 if p > 1 else p


def lineal(p):
    return _rec(p)


def suave(p):
    """Arranca y frena (ease-in-out). La opcion por defecto."""
    p = _rec(p)
    return p * p * (3 - 2 * p)


def entra(p):
    """Arranca lento y acelera (ease-in): algo que cae o despega."""
    p = _rec(p)
    return p * p * p


def sale(p):
    """Arranca rapido y frena (ease-out): algo que llega y se asienta."""
    p = 1 - _rec(p)
    return 1 - p * p * p


def sobrepaso(p, fuerza=1.7):
    """Se pasa un poco y regresa (ease-out-back): aparecer con energia."""
    p = _rec(p) - 1
    return 1 + (fuerza + 1) * p ** 3 + fuerza * p ** 2


def rebote(p):
    """Cae y rebota dos veces (ease-out-bounce)."""
    p = _rec(p)
    n, d = 7.5625, 2.75
    if p < 1 / d:
        return n * p * p
    if p < 2 / d:
        p -= 1.5 / d
        return n * p * p + 0.75
    if p < 2.5 / d:
        p -= 2.25 / d
        return n * p * p + 0.9375
    p -= 2.625 / d
    return n * p * p + 0.984375


def pulso(t, periodo):
    """0 -> 1 -> 0 suave en cada periodo (respirar, latir, brillar)."""
    return 0.5 - 0.5 * math.cos(2 * math.pi * (t % periodo) / periodo)


def tramo(t, inicio, fin):
    """Avance de 0 a 1 dentro de la ventana [inicio, fin) de tiempos.

    Es la herramienta del guion: cada accion del pedido ocupa un tramo.
    Antes del inicio vale 0 y despues del fin vale 1.
    """
    if fin <= inicio:
        return 1.0 if t >= inicio else 0.0
    return _rec((t - inicio) / (fin - inicio))


def parpadea(t, periodo, encendido=None):
    """True durante la primera parte de cada periodo (cursor, alerta)."""
    encendido = periodo // 2 if encendido is None else encendido
    return (t % periodo) < encendido


def entero(x):
    """Redondeo que no tiembla: en pixel art .5 va siempre hacia abajo."""
    return math.floor(x + 0.5 - 1e-9)


# ---------------------------------------------------------------------------
# trazos
# ---------------------------------------------------------------------------

def puntos_linea(x0, y0, x1, y1):
    """Celdas de una linea de Bresenham, en orden de x0,y0 a x1,y1."""
    x0, y0, x1, y1 = int(x0), int(y0), int(x1), int(y1)
    pts = []
    dx, dy = abs(x1 - x0), -abs(y1 - y0)
    sx, sy = (1 if x0 < x1 else -1), (1 if y0 < y1 else -1)
    err = dx + dy
    while True:
        pts.append((x0, y0))
        if x0 == x1 and y0 == y1:
            break
        e2 = 2 * err
        if e2 >= dy:
            err += dy
            x0 += sx
        if e2 <= dx:
            err += dx
            y0 += sy
    return pts


def ruta(vertices):
    """Celdas de una polilinea, en orden y sin repetir las esquinas."""
    pts = []
    for (a, b), (c, d) in zip(vertices, vertices[1:]):
        tramo_ = puntos_linea(a, b, c, d)
        pts += tramo_ if not pts else tramo_[1:]
    return pts


def trazo_parcial(r, vertices, p, ch, grueso=1, punta=None):
    """Dibuja la fraccion p (0..1) de una polilinea: el trazo "se dibuja".

    grueso  1, 2 o 3 celdas (2 engrosa hacia abajo y a la derecha)
    punta   tinta de la ultima celda dibujada (el "lapiz"), opcional
    Devuelve cuantas celdas pinto.
    """
    pts = ruta(vertices)
    n = entero(len(pts) * _rec(p))
    vecinos = {1: [(0, 0)], 2: [(0, 0), (1, 0), (0, 1), (1, 1)],
               3: [(i, j) for i in (-1, 0, 1) for j in (-1, 0, 1)]}[grueso]
    for k, (x, y) in enumerate(pts[:n]):
        tinta = punta if (punta and k == n - 1) else ch
        for i, j in vecinos:
            r.pon(x + i, y + j, tinta)
    return n


# ---------------------------------------------------------------------------
# letra de 3x5 (terminal, cifras, etiquetas cortas)
# ---------------------------------------------------------------------------

def _g(*filas):
    return filas


LETRA_3x5 = {
    'A': _g('###', '#.#', '###', '#.#', '#.#'),
    'B': _g('##.', '#.#', '##.', '#.#', '##.'),
    'C': _g('###', '#..', '#..', '#..', '###'),
    'D': _g('##.', '#.#', '#.#', '#.#', '##.'),
    'E': _g('###', '#..', '##.', '#..', '###'),
    'F': _g('###', '#..', '##.', '#..', '#..'),
    'G': _g('###', '#..', '#.#', '#.#', '###'),
    'H': _g('#.#', '#.#', '###', '#.#', '#.#'),
    'I': _g('###', '.#.', '.#.', '.#.', '###'),
    'J': _g('..#', '..#', '..#', '#.#', '###'),
    'K': _g('#.#', '#.#', '##.', '#.#', '#.#'),
    'L': _g('#..', '#..', '#..', '#..', '###'),
    'M': _g('#.#', '###', '###', '#.#', '#.#'),
    'N': _g('##.', '#.#', '#.#', '#.#', '#.#'),
    'O': _g('###', '#.#', '#.#', '#.#', '###'),
    'P': _g('###', '#.#', '###', '#..', '#..'),
    'Q': _g('###', '#.#', '#.#', '###', '..#'),
    'R': _g('##.', '#.#', '##.', '#.#', '#.#'),
    'S': _g('###', '#..', '###', '..#', '###'),
    'T': _g('###', '.#.', '.#.', '.#.', '.#.'),
    'U': _g('#.#', '#.#', '#.#', '#.#', '###'),
    'V': _g('#.#', '#.#', '#.#', '#.#', '.#.'),
    'W': _g('#.#', '#.#', '###', '###', '#.#'),
    'X': _g('#.#', '#.#', '.#.', '#.#', '#.#'),
    'Y': _g('#.#', '#.#', '.#.', '.#.', '.#.'),
    'Z': _g('###', '..#', '.#.', '#..', '###'),
    '0': _g('###', '#.#', '#.#', '#.#', '###'),
    '1': _g('.#.', '##.', '.#.', '.#.', '###'),
    '2': _g('###', '..#', '###', '#..', '###'),
    '3': _g('###', '..#', '.##', '..#', '###'),
    '4': _g('#.#', '#.#', '###', '..#', '..#'),
    '5': _g('###', '#..', '###', '..#', '###'),
    '6': _g('###', '#..', '###', '#.#', '###'),
    '7': _g('###', '..#', '..#', '.#.', '.#.'),
    '8': _g('###', '#.#', '###', '#.#', '###'),
    '9': _g('###', '#.#', '###', '..#', '###'),
    ' ': _g('...', '...', '...', '...', '...'),
    '.': _g('.', '.', '.', '.', '#'),
    ',': _g('..', '..', '..', '.#', '#.'),
    ':': _g('.', '#', '.', '#', '.'),
    '!': _g('#', '#', '#', '.', '#'),
    '?': _g('###', '..#', '.##', '...', '.#.'),
    '-': _g('...', '...', '###', '...', '...'),
    '_': _g('...', '...', '...', '...', '###'),
    '+': _g('...', '.#.', '###', '.#.', '...'),
    '=': _g('...', '###', '...', '###', '...'),
    '/': _g('..#', '..#', '.#.', '#..', '#..'),
    '>': _g('#..', '.#.', '..#', '.#.', '#..'),
    '<': _g('..#', '.#.', '#..', '.#.', '..#'),
    '$': _g('.##', '##.', '.#.', '.##', '##.'),
    '%': _g('#.#', '..#', '.#.', '#..', '#.#'),
    '(': _g('.#', '#.', '#.', '#.', '.#'),
    ')': _g('#.', '.#', '.#', '.#', '#.'),
    '"': _g('#.#', '#.#', '...', '...', '...'),
    "'": _g('#', '#', '.', '.', '.'),
}


# ---------------------------------------------------------------------------
# revision
# ---------------------------------------------------------------------------

def hoja_contactos(anim, paleta, ruta_png, escala=6, columnas=8, fondo=(250, 249, 245),
                   maximo=32):
    """PNG con los cuadros unicos en reticula, en orden de aparicion.

    Es el paso de revision antes de exportar: se mira la hoja (con la
    herramienta de ver imagenes) y se corrige la funcion cuadro(t). Si hay mas
    de `maximo` cuadros se toma uno de cada tantos.
    """
    from animar_pixel import pintar
    poses, secuencia, lienzo = anim
    orden = list(dict.fromkeys(c for c, _ in secuencia))
    if len(orden) > maximo:
        paso = len(orden) / maximo
        orden = [orden[int(i * paso)] for i in range(maximo)]
    w, h = lienzo[0] * escala, lienzo[1] * escala
    filas = -(-len(orden) // columnas)
    sep = max(2, escala)
    hoja = Image.new('RGB', (columnas * (w + sep) + sep, filas * (h + sep) + sep),
                     (200, 198, 190))
    for i, n in enumerate(orden):
        base = Image.new('RGBA', (w, h), (*fondo, 255))
        base.alpha_composite(pintar(poses[n], paleta, lienzo, escala))
        hoja.paste(base.convert('RGB'), (sep + i % columnas * (w + sep),
                                         sep + i // columnas * (h + sep)))
    hoja.save(ruta_png)
    return ruta_png
