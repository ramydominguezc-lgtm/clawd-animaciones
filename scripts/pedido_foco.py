#!/usr/bin/env python3
"""Pedido: un foco que se enciende para una lamina de tips.

Pedido textual
--------------
"Un foco que se encienda para una lamina de tips".

Lectura del pedido
------------------
objeto   foco clasico: bulbo de vidrio, filamento en zigzag, rosca con franjas
accion   apagado -> chispa titubeante en el filamento -> se enciende de golpe
         con rayos que salen y despues laten -> brillo suave -> se apaga
tono     "idea": un instante de sorpresa (la chispa duda antes de prender) y
         luego calma, porque la lamina de tips se lee mientras el foco brilla
destino  icono junto al titulo de una lamina de tips; cuadrado, legible a
         480 px, sobre crema u oscuro

Guion (tiempos de 80 ms; ciclo de 60 tiempos = 4.8 s)
-------------------------------------------------------
  0-7    apagado: vidrio gris, filamento gris (reposo, se ve que es un foco)
  8-11   chispa: el filamento prende a medias, se apaga, prende completo con
         dos chispitas, se apaga (el titubeo de un foco viejo = anticipacion)
 12      se enciende de golpe: vidrio dorado claro, filamento dorado oscuro
 12-16   los rayos salen con sobrepaso escrito a mano: 3, 5, 5, 4, 4 celdas
         (salen, se pasan, se asientan)
 17-44   encendido: los rayos laten entre 4 y 3 celdas (`pulso`, periodo 8,
         empezando en el maximo para no saltar desde el 4)
         y un halo punteado alrededor aparece y desaparece al mismo ritmo
 45-48   se apaga: los rayos se recogen (`sale`), el vidrio vuelve a gris y el
         filamento se queda dos tiempos en dorado oscuro (se enfria)
 49-59   apagado; el cuadro 60 es el 0. Bucle sin salto.

Decisiones de diseno
--------------------
- El bulbo es una mascara (disco + cuello) y el contorno se calcula como
  las celdas de la mascara que tocan el exterior: cambiar el tamano del foco
  no obliga a redibujar nada.
- Los rayos no bajan: abajo esta la rosca y un rayo ahi se leeria como goteo.
- El "brillo suave" se hace con un halo de celdas sueltas en dorado claro (en
  oscuro, dorado oscuro): suave por densidad, no por transparencia, porque en
  pixel art no hay colores intermedios.
"""
import argparse
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

from animar_pixel import construir                               # noqa: E402
from primitivas import (PALETA_BASE, Rejilla, entero, hoja_contactos,  # noqa: E402
                        por_tiempo, pulso, ruta, sale, tramo)

NOMBRE = 'pedido-foco'
LIENZO = (48, 40)
CICLO = 60
FONDOS = {'claro': (250, 249, 245), 'oscuro': (20, 20, 19)}

CX, CY, RB = 24, 18, 9          # centro y radio del bulbo
R_RAYO = 12                     # donde empiezan los rayos
ANGULOS = [-90, -50, -130, -10, -170, 30, 150]
ENCIENDE = 12
APAGA = 45
PERIODO = 8
# largo de los rayos al encender: salen (3), se pasan (5, 5) y se asientan (4)
RAYOS_ENCIENDE = [3, 5, 5, 4, 4]

# filamento: postes (siempre grises) y zigzag (lo que brilla)
POSTES = [[(22, 28), (22, 22)], [(26, 22), (26, 28)]]
ZIGZAG = [(22, 22), (23, 20), (24, 22), (25, 20), (26, 22)]


def _mascara():
    m = set()
    r2 = (RB + 0.5) ** 2
    for y in range(CY - RB - 1, CY + RB + 2):
        for x in range(CX - RB - 1, CX + RB + 2):
            if (x - CX) ** 2 + (y - CY) ** 2 < r2:
                m.add((x, y))
    for y in range(24, 29):                # cuello
        for x in range(20, 29):
            m.add((x, y))
    borde = {(x, y) for x, y in m
             if any((x + i, y + j) not in m for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1)))}
    return m, borde


MASCARA, BORDE = _mascara()
ZIG = ruta(ZIGZAG)


def crear(sobre='claro'):
    paleta = dict(PALETA_BASE)
    oscuro = sobre == 'oscuro'
    vidrio_off = 'G' if oscuro else 'L'
    borde_off = 'M' if oscuro else 'G'
    fil_off = 'M' if oscuro else 'G'
    halo = 'E' if oscuro else 'Y'

    def estado(t):
        """(encendido, tinta del zigzag, fraccion del zigzag, chispas)."""
        if t == 8:
            return False, 'D', 0.5, False
        if t == 10:
            return False, 'D', 1.0, True
        if ENCIENDE <= t < APAGA:
            return True, 'E', 1.0, False
        if APAGA <= t < APAGA + 2:
            return False, 'E', 1.0, False      # se enfria
        return False, fil_off, 1.0, False

    def largo_rayo(t):
        if ENCIENDE <= t < ENCIENDE + len(RAYOS_ENCIENDE):
            return RAYOS_ENCIENDE[t - ENCIENDE]
        if ENCIENDE + 5 <= t < APAGA:
            return 3 + pulso(t - ENCIENDE - 5 + PERIODO // 2, PERIODO)
        if APAGA <= t < APAGA + 4:
            return 4 * (1 - sale(tramo(t + 1, APAGA, APAGA + 4)))
        return 0

    def cuadro(t):
        t %= CICLO
        r = Rejilla(*LIENZO)
        on, fil, frac, chispas = estado(t)
        # rayos
        L = entero(largo_rayo(t))
        for a in ANGULOS:
            c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
            for d in range(R_RAYO, R_RAYO + L):
                r.pon(CX + entero(d * c), CY + entero(d * s), 'D')
        # halo: celdas sueltas entre rayos, late con el pulso
        if ENCIENDE + 5 <= t < APAGA and pulso(t - ENCIENDE - 5 + PERIODO // 2, PERIODO) > 0.5:
            for k in range(28):
                ang = 2 * math.pi * k / 28
                x, y = CX + entero(11 * math.cos(ang)), CY + entero(11 * math.sin(ang))
                if y < 26 and k % 2 == 0:
                    r.pon(x, y, halo)
        # bulbo
        for x, y in MASCARA:
            r.pon(x, y, 'Y' if on else vidrio_off)
        for x, y in BORDE:
            r.pon(x, y, 'D' if on else borde_off)
        # reflejo del vidrio
        for x, y in ((19, 14), (19, 15), (20, 13), (21, 12)):
            r.pon(x, y, 'B')
        # filamento
        poste = 'M' if (oscuro and not on) else 'G'   # en oscuro, G = vidrio
        for a, b in POSTES:
            r.linea(*a, *b, poste)
        for x, y in ZIG[:entero(len(ZIG) * frac)]:
            r.pon(x, y, fil)
        if chispas:
            for x, y in ((21, 19), (27, 19), (24, 18)):
                r.pon(x, y, 'D')
        # rosca: franjas, y la punta
        for j in range(6):
            r.rect(20, 29 + j, 9, 1, 'G' if j % 2 == 0 else 'M')
        r.rect(21, 35, 7, 1, 'G')
        r.rect(23, 36, 3, 1, 'G')
        if r.fuera:
            raise ValueError(f'{NOMBRE}: {r.fuera} celdas fuera en t={t}')
        return r.pose()

    anim = por_tiempo(cuadro, CICLO, LIENZO, prefijo='f', tiempo_ms=80)
    if cuadro(CICLO) != cuadro(0):
        raise AssertionError('el bucle no cierra')
    return anim, paleta


# ---------------------------------------------------------------------------

def escala_para(lienzo, ancho=576):
    """Escala entera que deja el ancho entre 480 y 720 px, cerca de `ancho`."""
    e = max(1, round(ancho / lienzo[0]))
    while lienzo[0] * e > 720 and e > 1:
        e -= 1
    while lienzo[0] * e < 480:
        e += 1
    if e % 2 and (lienzo[0] % 2 or lienzo[1] % 2):
        e += 1                               # el MP4 necesita px pares
    return e


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[1])
    ap.add_argument('destino')
    ap.add_argument('--fondo', choices=sorted(FONDOS), default='claro')
    ap.add_argument('--escala', type=int, default=None)
    ap.add_argument('--instagram', choices=['4:5', '9:16'], default=None)
    a = ap.parse_args(argv)
    anim, paleta = crear(a.fondo)
    escala = a.escala or escala_para(anim.lienzo)
    destino = pathlib.Path(a.destino)
    poses, secuencia, lienzo = anim
    construir(destino, poses, secuencia, paleta, nombre=NOMBRE, lienzo=lienzo,
              escala=escala, fondo=FONDOS[a.fondo], tiempo_ms=80, fps_video=25,
              instagram=a.instagram)
    hoja_contactos(anim, paleta, destino / f'{NOMBRE}-contactos.png',
                   fondo=FONDOS[a.fondo], escala=5, columnas=8)
    w, h = lienzo
    print(f'{NOMBRE}: {len(poses)} cuadros unicos, ciclo {CICLO} tiempos '
          f'({CICLO * 0.08:.2f} s), {w * escala}x{h * escala} px -> {destino}')


if __name__ == '__main__':
    main()
