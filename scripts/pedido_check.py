#!/usr/bin/env python3
"""Pedido: un check que se dibuja solo y rebota al terminar.

Pedido textual
--------------
"Un check que se dibuje solo, como si alguien lo trazara, con un pequeno
rebote al final".

Lectura del pedido
------------------
objeto   insignia de exito: aro verde y palomita gruesa adentro
accion   el aro se traza, despues la palomita; al cerrar, la insignia hace
         "pop" (crece un poco, se pasa hacia adentro y se asienta)
tono     satisfaccion breve, nada de fiesta: el rebote es chico y rapido
destino  icono de lamina ("hecho", "aprobado") o cierre de un reel; tiene que
         funcionar en cuadrado y sobre crema u oscuro

Guion (tiempos de 80 ms; ciclo de 58 tiempos = 4.64 s)
--------------------------------------------------------
  0-2    vacio: un respiro antes de empezar
  3-12   el aro se traza en el sentido del reloj desde arriba (curva `suave`:
         la mano arranca, corre y frena al cerrar). La punta va en verde
         oscuro, como la tinta fresca del lapiz
 13      la mano se detiene un instante (anticipacion)
 14-19   la palomita: el brazo corto lento, el largo de un latigazo (avance
         escrito en AVANCE_CHECK). Trazo de 3 celdas
 20-25   pop: escala 1.10 1.16 1.04 0.96 1.02 1.00 (sube, se pasa hacia
         adentro, se asienta) y 8 rayitas salen del aro durante 4 tiempos
 26-41   pausa: la insignia quieta para que se lea
 42-47   se borra la palomita en el orden en que se dibujo
 48-55   se borra el aro en el mismo orden (curva `entra`: arranca lento)
 56-57   vacio, y el cuadro 58 es el 0. Bucle sin salto.

Decisiones de diseno
--------------------
- Todo es geometria con centro y radio: el pop no es un dibujo aparte, es la
  misma insignia recalculada con radio x escala, asi que no hay cuadros
  "a mano" que se desalineen.
- El aro tiene 2 celdas de grueso y sus celdas se ordenan por angulo: dibujar
  una fraccion es tomar las primeras n celdas. Lo mismo para borrar.
- Borrar en orden (no desvanecer con colores intermedios) respeta la regla de
  pixel art: no hay tintas que no esten en la paleta.
"""
import argparse
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

from animar_pixel import construir                               # noqa: E402
from primitivas import (PALETA_BASE, Rejilla, entero, entra,      # noqa: E402
                        hoja_contactos, por_tiempo, ruta, suave, tramo)

NOMBRE = 'pedido-check'
LIENZO = (45, 45)
CICLO = 58
FONDOS = {'claro': (250, 249, 245), 'oscuro': (20, 20, 19)}
CX = CY = 22
RADIO = 13

ARO = (3, 13)
CHECK = (14, 20)
POP = 20
ESCALAS_POP = [1.10, 1.16, 1.04, 0.96, 1.02, 1.00]
BORRA_CHECK = (42, 48)
# avance de la palomita por tiempo: el brazo corto (un tercio de la ruta) en
# tres tiempos, el largo de un latigazo en los otros tres
AVANCE_CHECK = [0.12, 0.24, 0.34, 0.60, 0.86, 1.0]
BORRA_ARO = (48, 56)


def celdas_aro(r):
    """Celdas de un aro de 2 de grueso, ordenadas en el sentido del reloj
    empezando arriba."""
    dentro, fuera = (r - 1.5) ** 2, (r + 0.5) ** 2
    pts = []
    for y in range(CY - r - 2, CY + r + 3):
        for x in range(CX - r - 2, CX + r + 3):
            d = (x - CX) ** 2 + (y - CY) ** 2
            if dentro <= d < fuera:
                ang = (math.atan2(y - CY, x - CX) + math.pi / 2) % (2 * math.pi)
                pts.append((ang, d, x, y))
    pts.sort()
    return [(x, y) for _, _, x, y in pts]


def celdas_check(s):
    """Ruta de la palomita (centro de un trazo de 3) para una escala s."""
    v = [(-6, 1), (-2, 5), (7, -5)]
    return ruta([(CX + entero(dx * s), CY + entero(dy * s)) for dx, dy in v])


def pintar_tramo(r, pts, a, b, ch, grueso=1, punta=None):
    """Pinta las celdas de la fraccion [a, b) de una lista ordenada."""
    n = len(pts)
    i0, i1 = entero(n * a), entero(n * b)
    vec = [(0, 0)] if grueso == 1 else [(i, j) for i in (-1, 0, 1) for j in (-1, 0, 1)]
    for k in range(i0, i1):
        x, y = pts[k]
        tinta = punta if (punta and k == i1 - 1 and b < 1) else ch
        for i, j in vec:
            r.pon(x + i, y + j, tinta)


def crear(sobre='claro'):
    paleta = dict(PALETA_BASE)
    verde, punta = 'V', 'W'
    if sobre == 'oscuro':
        punta = 'Y'                          # tinta fresca clara sobre oscuro

    def cuadro(t):
        t %= CICLO
        r = Rejilla(*LIENZO)
        s = ESCALAS_POP[t - POP] if POP <= t < POP + len(ESCALAS_POP) else 1.0
        aro = celdas_aro(entero(RADIO * s))
        chk = celdas_check(s)

        # aro: se traza, se queda, se borra en orden
        if t >= BORRA_ARO[0]:
            a, b = entra(tramo(t + 1, *BORRA_ARO)), 1.0
        else:
            a, b = 0.0, suave(tramo(t + 1, *ARO))
        pintar_tramo(r, aro, a, b, verde, punta=punta)

        # palomita
        if t >= BORRA_CHECK[0]:
            a, b = suave(tramo(t + 1, *BORRA_CHECK)), 1.0
        elif t >= CHECK[1]:
            a, b = 0.0, 1.0
        elif t >= CHECK[0]:
            a, b = 0.0, AVANCE_CHECK[t - CHECK[0]]
        else:
            a = b = 0.0
        pintar_tramo(r, chk, a, b, verde, grueso=3)

        # rayitas del pop: 8 direcciones, salen del aro y se van
        e = t - POP
        if 0 <= e < 4:
            for k in range(8):
                ang = k * math.pi / 4
                for d in (RADIO + 3 + e, RADIO + 4 + e):
                    if e == 3 and d == RADIO + 3 + e:
                        continue                 # ultima vez: solo la punta
                    r.pon(CX + entero(d * math.cos(ang)), CY + entero(d * math.sin(ang)),
                          verde)
        if r.fuera:
            raise ValueError(f'{NOMBRE}: {r.fuera} celdas fuera en t={t}')
        return r.pose()

    anim = por_tiempo(cuadro, CICLO, LIENZO, prefijo='k', tiempo_ms=80)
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
