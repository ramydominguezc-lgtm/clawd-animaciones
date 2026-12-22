#!/usr/bin/env python3
"""Efectos genericos en pixel art, generados por codigo.

No dibuja personajes, mascotas ni logos: solo objetos y efectos (nieve, luces,
un regalo, destellos, un copo, una barra de progreso). Cada efecto devuelve un
triple `(poses, secuencia, lienzo)` listo para `construir()` de
`animar_pixel.py`, y todos son deterministas: misma semilla, mismos cuadros.

    from animar_pixel import construir
    from efectos import nieve, regalo, superponer, PALETA_NAVIDAD

    poses, secuencia, lienzo = nieve()
    construir('salida/nieve', poses, secuencia, PALETA_NAVIDAD,
              nombre='nieve', lienzo=lienzo, escala=12, tiempo_ms=80)

Lo que regresa cada efecto es una `Animacion`: se desempaca como el triple de
siempre, pero ademas trae `.tiempo_ms` (el tiempo base con el que se diseno) y
`.duracion` (unidades por ciclo). `superponer()` usa `.tiempo_ms` para validar
que las dos capas hablan el mismo idioma de tiempo.

Bucle sin salto
---------------
Cada efecto calcula su cuadro en funcion de `t` con formulas que regresan
exactamente al estado inicial en `t = ciclo`: la nieve recorre un multiplo
entero del alto, el vaiven es un seno con un numero entero de periodos, las
luces rotan por fases, el copo gira 60 grados (su simetria) y el regalo y la
barra empiezan y terminan en reposo.

Ciclos compatibles
------------------
Para que se puedan encimar sin que el ciclo comun se dispare, todas las
duraciones por defecto dividen a 96 tiempos (7.68 s a 80 ms): nieve 96,
luces 12, regalo 24, chispas 24, copo 12, barra 48. Si cambias un ciclo,
procura que siga dividiendo al de la otra capa.

Tinta
-----
Todas las tintas son MAYUSCULAS para no chocar con las recetas existentes (que
usan '#', '@' y minusculas). Ver PALETA_NAVIDAD.
"""
import argparse
import inspect
import math
import pathlib
import random
import sys
import time
import warnings
from bisect import bisect_right

# ---------------------------------------------------------------------------
# paleta
# ---------------------------------------------------------------------------

PALETA_NAVIDAD = {
    # nieve y luz
    'B': (250, 249, 245),   # blanco hueso — copo cercano, brillos
    'S': (196, 206, 217),   # gris azulado claro — sombra de nieve
    'A': (150, 166, 186),   # azul grisaceo — nieve lejana sobre claro
    'N': (98, 116, 140),    # pizarra — nieve lejana sobre oscuro, sombra
    # rojo
    'R': (191, 77, 67),     # rojo
    'Q': (138, 50, 44),     # rojo oscuro (sombra, foco apagado)
    # verde
    'V': (93, 134, 91),     # verde
    'W': (58, 92, 62),      # verde oscuro (sombra, foco apagado)
    # dorado
    'D': (229, 183, 72),    # dorado
    'E': (170, 124, 38),    # dorado oscuro (sombra, foco apagado)
    'Y': (247, 226, 160),   # dorado claro (destello)
    # azul de foco
    'Z': (98, 146, 201),    # azul foco
    'X': (52, 80, 118),     # azul foco apagado
    # estructura
    'C': (99, 72, 52),      # cafe — cable de la guirnalda
    'G': (88, 86, 80),      # gris carbon — casquillos, marco de la barra
}

# tono apagado de cada color de foco
APAGADO = {'R': 'Q', 'V': 'W', 'D': 'E', 'Z': 'X', 'B': 'S', 'Y': 'E',
           'S': 'N'}

FONDOS = {'claro': (250, 249, 245), 'oscuro': (20, 20, 19)}
TIEMPO_MS = 80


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
      cuadro     funcion t -> pose (opcional; t entero cualquiera, sin modulo
                 previo) que usan las pruebas para comprobar el bucle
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


class _Rejilla:
    """Lienzo de celdas. `envolver` hace que lo que sale por un borde entre por
    el opuesto (nieve, guirnalda); si no, lo que sale se cuenta en `fuera`."""

    def __init__(self, w, h, envolver=False):
        self.w, self.h, self.envolver = w, h, envolver
        self.g = [['.'] * w for _ in range(h)]
        self.fuera = 0

    def pon(self, x, y, ch):
        if self.envolver:
            x, y = x % self.w, y % self.h
        elif not (0 <= x < self.w and 0 <= y < self.h):
            self.fuera += 1
            return
        self.g[y][x] = ch

    def rect(self, x, y, w, h, ch):
        for j in range(h):
            for i in range(w):
                self.pon(x + i, y + j, ch)

    def linea(self, x0, y0, x1, y1, ch):
        """Bresenham: linea de un pixel, sin huecos ni esquinas dobles."""
        dx, dy = abs(x1 - x0), -abs(y1 - y0)
        sx, sy = (1 if x0 < x1 else -1), (1 if y0 < y1 else -1)
        err = dx + dy
        while True:
            self.pon(x0, y0, ch)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def plantilla(self, x, y, texto):
        """Pinta una rejilla de texto ('.' transparente) con esquina en x, y."""
        for j, fila in enumerate(texto.strip('\n').split('\n')):
            for i, ch in enumerate(fila):
                if ch != '.':
                    self.pon(x + i, y + j, ch)

    def pose(self):
        return (0, '\n' + '\n'.join(''.join(f) for f in self.g) + '\n')


class _Cuadros:
    """Acumula cuadros: deduplica poses identicas y fusiona tramos seguidos."""

    def __init__(self, prefijo):
        self.prefijo = prefijo
        self.poses, self.secuencia, self._por_texto = {}, [], {}

    def agrega(self, pose, tiempos):
        if tiempos <= 0:
            return
        texto = _normaliza(pose)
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


def _normaliza(pose):
    """Texto canonico de una pose (fila 0, sin espacios sobrantes)."""
    ini, txt = pose
    return f'{ini}|' + '\n'.join(f.rstrip() for f in txt.strip('\n').split('\n'))


def _por_tiempo(cuadro, ciclo, prefijo, lienzo, tiempo_ms):
    """Muestrea cuadro(t) para t = 0..ciclo-1 (un tiempo cada uno)."""
    c = _Cuadros(prefijo)
    for t in range(ciclo):
        c.agrega(cuadro(t), 1)
    return c.animacion(lienzo, tiempo_ms, cuadro)


# ---------------------------------------------------------------------------
# 1. nieve
# ---------------------------------------------------------------------------

def nieve(lienzo=(48, 48), copos=None, semilla=7, ciclo=None,
          vueltas=(1, 2, 3), reparto=(0.45, 0.33, 0.22), vaiven=(0.6, 1.0, 1.6),
          viento=0, colores=None, sobre='oscuro', solo_capas=None,
          tiempo_ms=TIEMPO_MS):
    """Nieve en 3 capas de parallax, en bucle exacto.

    lienzo     (w, h) en celdas
    copos      total de copos (por defecto w*h/36)
    ciclo      tiempos por ciclo (por defecto 2*h = 96 para h=48)
    vueltas    cuantas veces recorre cada capa el alto completo en un ciclo;
               enteros, de la capa lejana a la cercana. Con ciclo=2h salen
               0.5, 1 y 1.5 celdas por tiempo
    reparto    fraccion de copos en cada capa
    vaiven     amplitud (celdas) del balanceo lateral de cada capa
    viento     vueltas horizontales completas por ciclo (entero, 0 = sin viento)
    colores    tinta de cada capa (lejana, media, cercana, sombra del cercano);
               por defecto segun `sobre`
    sobre      'oscuro' o 'claro': elige colores que se vean sobre ese fondo
    solo_capas indices de las capas a pintar (p. ej. (0, 1) para poner la
               nieve lejana detras de algo y (2,) delante). Con la misma
               semilla los copos coinciden.

    La capa cercana usa copos de 2x2 con un pixel de sombra; las otras, de 1.
    Lo que sale por abajo entra por arriba: es un mosaico continuo.
    """
    w, h = lienzo
    ciclo = ciclo or 2 * h
    copos = copos or max(6, w * h // 36)
    if colores is None:
        colores = ('N', 'S', 'B', 'S') if sobre == 'oscuro' else ('S', 'A', 'N', 'A')
    for v in vueltas:
        if int(v) != v:
            raise ValueError('vueltas debe ser entero para que el bucle cierre')
    if int(viento) != viento:
        raise ValueError('viento debe ser entero')
    rng = random.Random(semilla)
    capas = []
    total_rep = sum(reparto)
    for k, (v, frac, amp) in enumerate(zip(vueltas, reparto, vaiven)):
        n = max(1, round(copos * frac / total_rep))
        lado = 2 if k == len(vueltas) - 1 else 1
        puestos = []
        intentos = 0
        while len(puestos) < n and intentos < 5000:
            intentos += 1
            x, y = rng.randrange(w), rng.randrange(h)
            # separacion minima toroidal dentro de la capa: evita grumos.
            # Toda la capa baja a la misma velocidad, asi que solo el vaiven
            # (hasta 2*amp de diferencia) puede juntar dos copos en x.
            sep_y = lado + 2
            sep_x = lado + 2 + 2 * math.ceil(amp)
            if all(min(abs(x - a), w - abs(x - a)) >= sep_x or
                   min(abs(y - b), h - abs(y - b)) >= sep_y for a, b, *_ in puestos):
                frec = rng.choice((1, 2, 3)) if amp else 0
                fase = rng.random()
                puestos.append((x, y, frec, fase))
        capas.append((k, v, amp, lado, puestos))

    pintar = set(range(len(capas))) if solo_capas is None else set(solo_capas)

    def cuadro(t):
        r = _Rejilla(w, h, envolver=True)
        for k, v, amp, lado, puestos in capas:
            if k not in pintar:
                continue
            for x0, y0, frec, fase in puestos:
                y = y0 + (v * h * t) // ciclo
                x = (x0 + (viento * w * t) // ciclo
                     + round(amp * math.sin(2 * math.pi * (frec * t / ciclo + fase))))
                if lado == 1:
                    r.pon(x, y, colores[k])
                else:
                    r.rect(x, y, 2, 2, colores[2])
                    r.pon(x + 1, y + 1, colores[3])
        return r.pose()

    return _por_tiempo(cuadro, ciclo, 'n', (w, h), tiempo_ms)


# ---------------------------------------------------------------------------
# 2. luces
# ---------------------------------------------------------------------------

def luces(ancho=48, separacion=6, amplitud=3, colores=('R', 'V', 'D', 'Z'),
          fases=3, tiempos_fase=4, patron='marquesina', cable='C',
          casquillo='G', brillo='B', sentido=1, tiempo_ms=TIEMPO_MS):
    """Guirnalda: cable ondulado y focos de 2x2 que parpadean por turnos.

    ancho        celdas. Si `separacion` divide al ancho, la tira es un
                 mosaico: se puede repetir en horizontal sin costura
    separacion   celdas entre focos (par: el foco cuelga del centro de cada
                 columpio de cable)
    amplitud     cuanto cuelga el cable entre ganchos
    colores      color de cada foco, en orden (el apagado sale de APAGADO)
    fases        'marquesina': en cada fase se apaga 1 de cada `fases` focos y
                 el hueco corre (con 3 fases y 4 colores, cada vez se apaga
                 un color distinto). 'alterno': pares y nones (fases=2)
    tiempos_fase cuanto dura cada fase (ciclo = fases * tiempos_fase)
    sentido      1 corre a la derecha, -1 a la izquierda
    """
    if patron == 'alterno':
        fases = 2
    if separacion % 2 or separacion < 4:
        raise ValueError('separacion debe ser par y >= 4 (el foco va al centro)')
    tramo = separacion                # un columpio de cable por foco
    arriba = 1

    def y_cable(x):
        # parabola muestreada al centro de la celda: simetrica en cada tramo,
        # con el foco colgando del fondo y el gancho de 2 celdas planas
        u = ((x % tramo) + 0.5) / tramo
        return arriba + math.floor(amplitud * 4 * u * (1 - u) + 0.5)

    focos = [x for x in range(separacion // 2 - 1, ancho - 1, separacion)]
    alto = arriba + amplitud + 1 + 2 + 1 + 1   # cable, casquillo, foco, 1 de aire

    def cuadro(t):
        p = (t // tiempos_fase) % fases
        r = _Rejilla(ancho, alto)
        # cable: una linea continua, sin saltos de mas de una fila
        prev = None
        for x in range(ancho):
            y = y_cable(x)
            if prev is not None and abs(y - prev) > 1:
                paso = 1 if y > prev else -1
                for yy in range(prev + paso, y, paso):
                    r.pon(x, yy, cable)
            r.pon(x, y, cable)
            prev = y
        for k, x in enumerate(focos):
            col = colores[k % len(colores)]
            if patron == 'alterno':
                prendido = (k + p) % 2 == 0
            else:
                prendido = (k - sentido * p) % fases != 0
            y = max(y_cable(x), y_cable(x + 1)) + 1
            r.rect(x, y, 2, 1, casquillo)
            if prendido:
                r.rect(x, y + 1, 2, 2, col)
                if brillo:
                    r.pon(x, y + 1, brillo)
            else:
                r.rect(x, y + 1, 2, 2, APAGADO.get(col, col))
        if r.fuera:
            raise ValueError('la guirnalda no cabe en el lienzo')
        return r.pose()

    return _por_tiempo(cuadro, fases * tiempos_fase, 'l', (ancho, alto), tiempo_ms)


# ---------------------------------------------------------------------------
# 3. regalo
# ---------------------------------------------------------------------------

MONO = {
    'reposo': '''
.DDD..DDD.
D..DDDD..D
D..EDDE..D
.DDDEEDDD.
''',
    'izq': '''
DDD...DDD.
D..DDDD..D
.D.EDDE..D
..DDEEDDD.
''',
    'der': '''
.DDD...DDD
D..DDDD..D
D..EDDE.D.
.DDDEEDD..
''',
}


def regalo(ancho_caja=14, alto_caja=10, chispas_n=7, semilla=5,
           caja='R', sombra='Q', liston='D', liston_sombra='E',
           sobre='claro', colores_chispa=None, tiempo_ms=TIEMPO_MS):
    """Caja de regalo: tiembla, la tapa salta, salen chispas y se cierra.

    Ciclo de 24 tiempos (1.92 s a 80 ms). Empieza y termina en reposo.
    ancho_caja     par (el liston va centrado y mide 2)
    caja, sombra   para una caja verde: caja='V', sombra='W'
    colores_chispa lista de (centro, brazo, punta) por chispa; por defecto
                   dorados sobre oscuro y dorado/rojo/verde sobre claro
    """
    if ancho_caja % 2:
        raise ValueError('ancho_caja debe ser par')
    if colores_chispa is None:
        colores_chispa = ([('B', 'Y', 'D'), ('Y', 'D', 'E')] if sobre == 'oscuro'
                          else [('Y', 'D', 'E'), ('D', 'R', 'Q'), ('D', 'V', 'W')])
    w = max(ancho_caja + 12, 28)
    salto_max = 9
    h = 1 + 6 + salto_max + 4 + 3 + alto_caja + 1   # aire, chispas, salto...
    suelo = h - 2                      # ultima fila de la caja
    cx = w // 2                        # el liston ocupa cx-1, cx

    # linea de tiempo, un tiempo por paso:
    # (dx de todo, aplaste de la caja, dy de la tapa, inclinacion, mono)
    linea = (
        [(0, 0, 0, 0, 'reposo')] * 4 +
        [(-1, 0, 0, 0, 'izq'), (1, 0, -1, 0, 'der'),
         (-1, 0, 0, 0, 'izq'), (1, 0, -1, 0, 'der')] +
        [(0, 1, 0, 0, 'reposo')] * 2 +
        [(0, 0, -4, 1, 'izq'), (0, 0, -8, 1, 'izq'), (0, 0, -9, 0, 'reposo'),
         (0, 0, -9, 0, 'der'), (0, 0, -6, -1, 'der'), (0, 0, -2, 0, 'reposo'),
         (0, 1, 0, 0, 'reposo'), (0, 0, -1, 0, 'reposo')] +
        [(0, 0, 0, 0, 'reposo')] * 6
    )
    ciclo = len(linea)
    salida = 10                        # tiempo en que la tapa se despega

    # chispas: trayectorias balisticas que salen de la boca de la caja, en
    # abanico (cada una en su propio sector de angulo, para que no se encimen)
    rng = random.Random(semilla)
    boca = suelo - alto_caja + 1
    chispas = []
    for i in range(chispas_n):
        for _ in range(400):
            nace = salida + (i * 4) // chispas_n
            # alternan izquierda y derecha; ninguna sale recta hacia arriba
            # (ahi va la tapa) y cada una abre un poco mas que la anterior
            lado = -1 if i % 2 == 0 else 1
            vx = lado * (0.9 + 1.5 * ((i // 2) + rng.uniform(0.1, 0.9)) / ((chispas_n + 1) // 2))
            vy = rng.uniform(-4.0, -3.1)
            x0 = cx + lado * rng.uniform(1, 3)
            vida = rng.randrange(5, 7)
            pts = []
            for a in range(vida):
                pts.append((round(x0 + vx * a), round(boca - 1 + vy * a + 0.35 * a * a)))
            if (nace + vida <= ciclo and
                    all(2 <= x < w - 2 and 2 <= y < boca - 1 for x, y in pts[1:])):
                chispas.append((nace, pts, colores_chispa[i % len(colores_chispa)]))
                break
    tam_por_edad = [1, 3, 5, 5, 3, 3, 1]

    def cuadro(t):
        dx, aplaste, dtapa, incl, mono = linea[t % ciclo]
        r = _Rejilla(w, h)
        cw = ancho_caja + 2 * aplaste
        ch = alto_caja - aplaste
        x0 = cx - cw // 2 + dx
        y0 = suelo - ch + 1
        lx = cx - 1 + dx               # primera columna del liston
        # caja: cuerpo, sombra a la derecha y abajo, liston vertical
        r.rect(x0, y0, cw, ch, caja)
        r.rect(x0 + cw - 2, y0, 2, ch, sombra)
        r.rect(x0, suelo, cw, 1, sombra)
        r.rect(lx, y0, 1, ch, liston)
        r.rect(lx + 1, y0, 1, ch, liston_sombra)
        # tapa: 3 filas, una celda mas ancha que la caja a cada lado.
        # Inclinada = el lado del liston sube una fila; el escalon cae
        # justo afuera del liston para no partirlo.
        tw, tx = cw + 2, x0 - 1
        ty = y0 - 3 + dtapa

        def sube(x):
            if incl > 0:
                return -1 if x <= lx + 1 else 0
            if incl < 0:
                return -1 if x >= lx else 0
            return 0

        for i in range(tw):
            x = tx + i
            for j in range(3):
                col = sombra if (j == 2 or i >= tw - 2) else caja
                if x == lx:
                    col = liston
                elif x == lx + 1:
                    col = liston_sombra
                r.pon(x, ty + j + sube(x), col)
        # mono encima de la tapa, centrado en el liston
        r.plantilla(lx - 4, ty - 4 + sube(lx), MONO[mono])
        # chispas: encima de todo, salen de la boca en abanico
        for nace, pts, cols in chispas:
            a = t % ciclo - nace
            if 0 <= a < len(pts):
                tam = 1 if a == len(pts) - 1 else tam_por_edad[min(a, 6)]
                _cruz(r, *pts[a], tam, *cols)
        if r.fuera:
            raise ValueError(f'regalo: {r.fuera} celdas fuera del lienzo en t={t}')
        return r.pose()

    return _por_tiempo(cuadro, ciclo, 'g', (w, h), tiempo_ms)


# ---------------------------------------------------------------------------
# 4. chispas
# ---------------------------------------------------------------------------

def _cruz(r, x, y, tam, centro, brazo, punta):
    if tam == 1:
        r.pon(x, y, brazo)
        return
    r.pon(x, y, centro)
    for ddx, ddy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        r.pon(x + ddx, y + ddy, brazo)
        if tam == 5:
            r.pon(x + 2 * ddx, y + 2 * ddy, punta)


def chispas(lienzo=(64, 32), cantidad=10, ciclo=24, semilla=3, colores=None,
            sobre='oscuro', margen=2, vida=(1, 3, 5, 5, 3, 1),
            tiempo_ms=TIEMPO_MS):
    """Destellos en cruz (1 -> 3 -> 5 -> 3 -> 1 celdas) que aparecen y se
    apagan en lugares distintos. Para fondos y titulos.

    cantidad  destellos por ciclo, repartidos en el tiempo
    colores   (centro, brazo, punta); por defecto segun `sobre`
    margen    celdas libres al borde; con 2 la cruz de 5 nunca se corta
    vida      tamanos de cada tiempo de vida de un destello
    """
    w, h = lienzo
    if colores is None:
        colores = ('B', 'Y', 'D') if sobre == 'oscuro' else ('Y', 'D', 'E')
    margen = max(margen, 2)
    rng = random.Random(semilla)
    n_vida = len(vida)
    eventos = []
    for i in range(cantidad):
        inicio = (i * ciclo) // cantidad
        for intento in range(500):
            x = rng.randrange(margen, w - margen)
            y = rng.randrange(margen, h - margen)
            choca = False
            for x2, y2, s2 in eventos:
                d = (inicio - s2) % ciclo
                juntos = d < n_vida or ciclo - d < n_vida
                dist = max(abs(x - x2), abs(y - y2))
                if (juntos and dist < 7) or dist < 3:
                    choca = True
                    break
            if not choca:
                break
        eventos.append((x, y, inicio))

    def cuadro(t):
        r = _Rejilla(w, h)
        for x, y, s in eventos:
            a = (t - s) % ciclo
            if a < n_vida:
                _cruz(r, x, y, vida[a], *colores)
        if r.fuera:
            raise ValueError('chispas fuera del lienzo')
        return r.pose()

    return _por_tiempo(cuadro, ciclo, 'c', (w, h), tiempo_ms)


# ---------------------------------------------------------------------------
# 5. copo grande
# ---------------------------------------------------------------------------

def _puntos_linea(x0, y0, x1, y1):
    """Celdas de una linea de Bresenham, en orden desde (x0, y0)."""
    pts = []
    dx, dy = abs(x1 - x0), -abs(y1 - y0)
    sx, sy = (1 if x0 < x1 else -1), (1 if y0 < y1 else -1)
    err = dx + dy
    while True:
        pts.append((x0, y0))
        if x0 == x1 and y0 == y1:
            return pts
        e2 = 2 * err
        if e2 >= dy:
            err += dy
            x0 += sx
        if e2 <= dx:
            err += dx
            y0 += sy


def copo_grande(radio=12, pasos=6, tiempos=2, colores=None, sobre='oscuro',
                ramas=((0.42, 0.34), (0.70, 0.24)), angulo_rama=50,
                tiempo_ms=TIEMPO_MS):
    """Copo de nieve de 6 brazos que gira. Como tiene simetria de 60 grados,
    girar 60 grados en `pasos` cuadros cierra el bucle exacto.

    radio        largo del brazo en celdas (lienzo = 2*radio+3)
    pasos        cuadros por cada 60 grados (6 = de 10 en 10 grados)
    tiempos      tiempos que dura cada cuadro
    colores      (brazo, ramas, centro y puntas); por defecto segun `sobre`
    ramas        (posicion en el brazo, largo) de cada par de ramas, en
                 fraccion del radio
    angulo_rama  grados entre el brazo y cada rama

    Las ramas nacen de una celda real del brazo ya rasterizado: si se
    redondearan por separado, en los angulos intermedios quedarian sueltas.
    """
    lado = 2 * radio + 3
    c = lado // 2
    if colores is None:
        colores = ('B', 'S', 'S') if sobre == 'oscuro' else ('N', 'A', 'A')
    brazo, rama, acento = colores

    def cuadro(t):
        k = t // tiempos
        theta = math.radians(-90 + 60 * k / pasos)
        rj = _Rejilla(lado, lado)
        trazos = []
        for j in range(6):
            a = theta + math.radians(60 * j)
            x1 = c + round(radio * math.cos(a))
            y1 = c + round(radio * math.sin(a))
            pts = _puntos_linea(c, c, x1, y1)
            trazos.append((pts, brazo))
            for frac, largo in ramas:
                bx, by = pts[min(len(pts) - 1, round(frac * (len(pts) - 1)))]
                for s in (-1, 1):
                    b = a + s * math.radians(angulo_rama)
                    ex = bx + round(radio * largo * math.cos(b))
                    ey = by + round(radio * largo * math.sin(b))
                    trazos.append((_puntos_linea(bx, by, ex, ey)[1:], rama))
        # ramas primero y brazos encima: el brazo queda continuo
        for pts, col in sorted(trazos, key=lambda p: p[1] == brazo):
            for x, y in pts:
                rj.pon(x, y, col)
        for pts, col in trazos:
            if col == brazo:
                rj.pon(*pts[-1], acento)
        for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
            rj.pon(c + dx, c + dy, acento if (dx or dy) else brazo)
        if rj.fuera:
            raise ValueError('el copo no cabe')
        return rj.pose()

    return _por_tiempo(cuadro, pasos * tiempos, 'k', (lado, lado), tiempo_ms)


# ---------------------------------------------------------------------------
# 6. barra de progreso
# ---------------------------------------------------------------------------

def barra_progreso(ancho=48, alto=10, segmentos=10, tiempos_segmento=2,
                   estilo='baston', parpadeos=3, marco='G',
                   relleno=('R', 'B'), relleno_sombra=('Q', 'S'),
                   destello='Y', lleno=('D', 'E'), huecos=False,
                   rayas_mueven=True, alinear=24, tiempo_ms=TIEMPO_MS):
    """Barra que se llena por segmentos, parpadea al 100 % y se vacia.

    estilo       'baston' (rayas diagonales de 2 celdas, tipo baston de
                 caramelo, con los dos colores de `relleno`) o 'solido'
                 (relleno[0])
    relleno_sombra  tintas de la ultima fila del relleno (da volumen)
    tiempos_segmento  tiempos entre un segmento y el siguiente; el segmento
                 nuevo se ve en `destello` el primer tiempo
    parpadeos    veces que la barra llena alterna con `lleno` (tinta, sombra)
    huecos       1 celda vacia entre segmentos (estilo bateria)
    rayas_mueven las rayas avanzan una celda por tiempo (periodo 4)
    alinear      la espera en vacio se alarga para que el ciclo sea multiplo
                 de este numero (asi combina con los otros efectos)
    """
    x_in, y_in = 3, 3                         # marco en 1, interior desde 3
    w_in, h_in = ancho - 6, alto - 6
    hueco = 1 if huecos else 0
    if w_in < segmentos * (1 + hueco) or h_in < 1:
        raise ValueError('barra muy chica para tantos segmentos')
    util = w_in - (segmentos - 1) * hueco
    cortes = [x_in + (util * i) // segmentos + i * hueco for i in range(segmentos + 1)]
    segs = [(cortes[i], cortes[i + 1] - cortes[i] - hueco) for i in range(segmentos)]
    segs[-1] = (segs[-1][0], x_in + w_in - segs[-1][0])

    # linea de tiempo: (segmentos llenos, segmento recien llegado, modo)
    linea = []
    espera = 4
    for i in range(segmentos):
        linea.append((i + 1, i, 'normal'))
        linea += [(i + 1, None, 'normal')] * (tiempos_segmento - 1)
    linea += [(segmentos, None, 'normal')] * 2
    for _ in range(parpadeos):
        linea += [(segmentos, None, 'lleno')] * 2 + [(segmentos, None, 'normal')] * 2
    for i in range(segmentos - 1, -1, -1):
        linea.append((i, None, 'normal'))
    total = len(linea) + espera
    if alinear:
        total = -(-total // alinear) * alinear
    if rayas_mueven and estilo == 'baston':
        total = -(-total // 4) * 4
    linea = [(0, None, 'normal')] * (total - len(linea)) + linea
    ciclo = len(linea)

    def cuadro(t):
        n, nuevo, modo = linea[t % ciclo]
        r = _Rejilla(ancho, alto)
        # marco de 1 celda con esquinas redondeadas
        r.rect(2, 1, ancho - 4, 1, marco)
        r.rect(2, alto - 2, ancho - 4, 1, marco)
        r.rect(1, 2, 1, alto - 4, marco)
        r.rect(ancho - 2, 2, 1, alto - 4, marco)
        corre = t if rayas_mueven else 0
        for i, (sx, sw) in enumerate(segs[:n]):
            for xx in range(sx, sx + sw):
                for yy in range(y_in, y_in + h_in):
                    abajo = yy == y_in + h_in - 1 and h_in > 2
                    if i == nuevo:
                        col = destello
                    elif modo == 'lleno':
                        col = lleno[1] if abajo else lleno[0]
                    else:
                        k = ((xx + yy - corre) // 2) % 2 if estilo == 'baston' else 0
                        col = relleno_sombra[k] if abajo else relleno[k]
                    r.pon(xx, yy, col)
        if r.fuera:
            raise ValueError('barra fuera del lienzo')
        return r.pose()

    return _por_tiempo(cuadro, ciclo, 'b', (ancho, alto), tiempo_ms)


# ---------------------------------------------------------------------------
# superponer
# ---------------------------------------------------------------------------

def _tiempo_comun(*vals):
    dados = {v for v in vals if v is not None}
    if len(dados) > 1:
        raise ValueError(f'las animaciones tienen tiempos base distintos {sorted(dados)}: '
                         'usa cambiar_tiempo() para llevarlas al mismo tiempo_ms')
    return dados.pop() if dados else None


def cambiar_tiempo(anim, nuevo_ms, tiempo_ms=None):
    """Reexpresa una animacion en otro tiempo base sin cambiar su ritmo real.

    Solo funciona si cada tramo, en ms, es multiplo de `nuevo_ms` (p. ej. de
    80 a 40 o a 20 siempre se puede; de 80 a 125 no). `tiempo_ms` es el tiempo
    base actual, si la animacion no lo trae.
    """
    poses, secuencia, lienzo = anim
    actual = getattr(anim, 'tiempo_ms', None) or tiempo_ms
    if actual is None:
        raise ValueError('falta el tiempo base actual (tiempo_ms=)')
    nueva = []
    for clave, t in secuencia:
        ms = t * actual
        if ms % nuevo_ms:
            raise ValueError(f'el tramo {clave} dura {ms} ms: no es multiplo de {nuevo_ms}')
        nueva.append((clave, ms // nuevo_ms))
    return Animacion(poses, nueva, lienzo, nuevo_ms)


def _indice(secuencia):
    fines, claves, acum = [], [], 0
    for clave, t in secuencia:
        acum += t
        fines.append(acum)
        claves.append(clave)
    return fines, claves


def muestrear(anim, t):
    """Clave de la pose visible en el tiempo t (con bucle)."""
    _, secuencia, _ = anim
    fines, claves = _indice(secuencia)
    return claves[bisect_right(fines, t % fines[-1])]


def superponer(base, efecto, lienzo=None, dx=0, dy=0, detras=False,
               tiempo_ms=None, aviso=480, tope=4800, prefijo='s'):
    """Encima dos animaciones (triples poses, secuencia, lienzo).

    dx, dy   posicion del efecto respecto a la esquina de la base
    lienzo   si es None, el lienzo crece para contener las dos (con dx o dy
             negativos la base se corre); si se da, la base va en (0, 0) y lo
             que sobre se recorta
    detras   pinta el efecto detras de la base
    tiempo_ms  tiempo base comun. LAS DOS DEBEN COMPARTIRLO: una secuencia de
             la base en unidades de 80 ms y otra de 125 ms no se pueden
             mezclar. Si los triples traen .tiempo_ms se comparan entre si y
             con este; si alguno difiere, ValueError (ver cambiar_tiempo()).
    aviso    si el ciclo comun pasa de este numero de tiempos, avisa
    tope     si pasa de este, falla (ajusta los ciclos para que se dividan)

    El ciclo resultante dura el minimo comun multiplo de los dos ciclos, asi
    las dos capas cierran su bucle a la vez. Los cuadros identicos se
    deduplican y los tramos seguidos iguales se fusionan.
    """
    from animar_pixel import componer
    pb, sb, lb = base
    pe, se, le = efecto
    tm = _tiempo_comun(getattr(base, 'tiempo_ms', None),
                       getattr(efecto, 'tiempo_ms', None), tiempo_ms)
    for nombre, sec in (('base', sb), ('efecto', se)):
        if not sec or any(int(t) != t or t <= 0 for _, t in sec):
            raise ValueError(f'la secuencia de {nombre} debe tener tiempos enteros positivos')
    tb = sum(t for _, t in sb)
    te = sum(t for _, t in se)
    ciclo = math.lcm(tb, te)
    if ciclo > tope:
        raise ValueError(f'ciclo comun de {ciclo} tiempos (base {tb}, efecto {te}): '
                         f'pasa el tope de {tope}. Ajusta los ciclos para que uno divida al otro.')
    if ciclo > aviso:
        warnings.warn(f'ciclo comun largo: {ciclo} tiempos (base {tb}, efecto {te})')

    if lienzo is None:
        x0, y0 = min(0, dx), min(0, dy)
        x1 = max(lb[0], dx + le[0])
        y1 = max(lb[1], dy + le[1])
        lienzo = (x1 - x0, y1 - y0)
        ob, oe = (-x0, -y0), (dx - x0, dy - y0)
    else:
        ob, oe = (0, 0), (dx, dy)

    fb, kb = _indice(sb)
    fe, ke = _indice(se)
    cortes = {0, ciclo}
    for fines, per in ((fb, tb), (fe, te)):
        for rep in range(0, ciclo, per):
            cortes.update(rep + f for f in fines)
    cortes = sorted(cortes)

    cache = {}
    c = _Cuadros(prefijo)
    for a, b in zip(cortes, cortes[1:]):
        cb = kb[bisect_right(fb, a % tb)]
        ce = ke[bisect_right(fe, a % te)]
        if (cb, ce) not in cache:
            capa_b = (pb[cb], *ob)
            capa_e = (pe[ce], *oe)
            capas = [capa_e, capa_b] if detras else [capa_b, capa_e]
            cache[(cb, ce)] = componer(lienzo, capas)
        c.agrega(cache[(cb, ce)], b - a)
    return c.animacion(lienzo, tm)


# ---------------------------------------------------------------------------
# catalogo y linea de comandos
# ---------------------------------------------------------------------------

EFECTOS = {
    'nieve': (nieve, 'oscuro'),
    'luces': (luces, 'oscuro'),
    'regalo': (regalo, 'claro'),
    'chispas': (chispas, 'oscuro'),
    'copo': (copo_grande, 'oscuro'),
    'barra': (barra_progreso, 'claro'),
}


def _fps(tiempo_ms):
    for fps in (25, 50, 30, 60):
        if tiempo_ms * fps % 1000 == 0:
            return fps
    return 60


def _escala(lienzo, ancho_px=560, escala=None):
    """px por celda. El MP4 (H.264 en yuv420p) exige ancho y alto pares: si el
    lienzo tiene un lado impar, la escala se sube al par siguiente."""
    e = escala or max(1, min(32, round(ancho_px / lienzo[0])))
    if e % 2 and (lienzo[0] % 2 or lienzo[1] % 2):
        e += 1
        if escala:
            print(f'aviso: escala {escala} -> {e} (el MP4 necesita px pares)')
    return e


def generar(nombre, destino, escala=None, fondo=None, **kw):
    """Genera un efecto del catalogo y lo construye en `destino`."""
    fn, fondo_def = EFECTOS[nombre]
    fondo = fondo or fondo_def
    if 'sobre' in inspect.signature(fn).parameters and 'sobre' not in kw:
        kw['sobre'] = fondo
    anim = fn(**kw)
    return _construir(anim, destino, f'efecto-{nombre}', escala, fondo)


def _construir(anim, destino, nombre, escala, fondo):
    from animar_pixel import construir
    poses, secuencia, lienzo = anim
    tm = getattr(anim, 'tiempo_ms', None) or TIEMPO_MS
    escala = _escala(lienzo, escala=escala)
    t0 = time.perf_counter()
    construir(destino, poses, secuencia, PALETA_NAVIDAD, nombre=nombre,
              lienzo=lienzo, escala=escala, fondo=FONDOS[fondo], tiempo_ms=tm,
              fps_video=_fps(tm))
    dt = time.perf_counter() - t0
    print(f'{nombre}: {len(poses)} cuadros unicos, ciclo {anim.duracion * tm / 1000:.2f} s, '
          f'{lienzo[0] * escala}x{lienzo[1] * escala} px, {dt:.1f} s -> {destino}')
    return dt


def ejemplos_combinados(destino, escala=None):
    """Nieve + regalo (nieve lejana detras, cercana delante) y nieve + luces."""
    destino = pathlib.Path(destino)
    tiempos = {}
    # nieve + regalo
    g = regalo(sobre='oscuro')
    lw, lh = 48, g.lienzo[1] + 4
    atras = nieve(lienzo=(lw, lh), solo_capas=(0, 1), ciclo=96)
    delante = nieve(lienzo=(lw, lh), solo_capas=(2,), ciclo=96)
    dx, dy = (lw - g.lienzo[0]) // 2, lh - g.lienzo[1]
    paso = superponer(atras, g, dx=dx, dy=dy)
    paso = superponer(paso, delante)
    tiempos['nieve-regalo'] = _construir(paso, destino / 'nieve-regalo',
                                         'nieve-regalo', escala, 'oscuro')
    # nieve + luces
    lz = luces(ancho=48)
    n = nieve(lienzo=(48, 40), ciclo=96)
    paso = superponer(n, lz)
    tiempos['nieve-luces'] = _construir(paso, destino / 'nieve-luces',
                                        'nieve-luces', escala, 'oscuro')
    return tiempos


def main(argv=None):
    ap = argparse.ArgumentParser(description='Efectos pixel art navidenos.')
    ap.add_argument('efecto', nargs='?', choices=sorted(EFECTOS))
    ap.add_argument('destino', nargs='?')
    ap.add_argument('--todos', metavar='DESTINO',
                    help='genera cada efecto en su subcarpeta y los combinados')
    ap.add_argument('--escala', type=int, default=None,
                    help='px por celda (por defecto ~560 px de ancho)')
    ap.add_argument('--fondo', choices=sorted(FONDOS), default=None,
                    help='fondo del GIF y del MP4 (por defecto, el de cada efecto)')
    a = ap.parse_args(argv)
    if a.todos:
        raiz = pathlib.Path(a.todos)
        for nombre in EFECTOS:
            generar(nombre, raiz / nombre, a.escala, a.fondo)
        ejemplos_combinados(raiz / 'combinados', a.escala)
    elif a.efecto and a.destino:
        generar(a.efecto, a.destino, a.escala, a.fondo)
    else:
        ap.error('indica <efecto> <destino> o --todos <destino>')


if __name__ == '__main__':
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
    main()
