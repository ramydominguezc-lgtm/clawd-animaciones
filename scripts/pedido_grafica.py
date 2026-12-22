#!/usr/bin/env python3
"""Pedido: grafica de barras que crece para un post de datos.

Pedido textual
--------------
"Grafica de barras que crezca para un post de datos".

Lectura del pedido
------------------
objeto   grafica de 5 barras con ejes y lineas guia tenues
accion   las barras crecen una tras otra, se pasan un poco y se asientan; la
         mas alta (el dato del post) va en terracota y su cifra cuenta hacia
         arriba mientras crece
tono     informativo con un golpe de energia: el sobrepaso da vida, el resto
         es sobrio (barras grises, sin sombras, sin adornos)
destino  lamina de datos en carrusel o fondo de reel: la cifra es lo unico
         que se lee, asi que va encima de su barra y sigue su movimiento

Guion (tiempos de 80 ms; ciclo de 70 tiempos = 5.6 s)
-------------------------------------------------------
  0-2    ejes vacios
  3-26   las barras arrancan cada 4 tiempos (3, 7, 11, 15, 19). Cada una crece
         en 7 tiempos con `sobrepaso` (se pasa ~10 % y regresa). La barra de
         acento (la 4a) dura 9: el ojo tiene que quedarse en ella
 15-24   la cifra 42% cuenta de 0 a 42 encima de la barra de acento y sube y
         baja con ella durante el sobrepaso
 25-60   pausa larga: la grafica completa, quieta, para que se lea
 61-66   reinicio limpio: todas las barras caen juntas con `entra` (aceleran
         hacia el eje) y la cifra se va con la suya
 67-69   ejes vacios; el cuadro 70 es el 0. Bucle sin salto.

Decisiones de diseno
--------------------
- Las barras no rebotan al caer: el rebote es para llegar, no para irse. La
  salida es rapida y seca para que la pausa larga sea lo que se recuerde.
- La cifra cuenta con el avance real de la barra (no con el tiempo), asi
  que durante el sobrepaso llega a 46 y regresa a 42: se siente medido.
- La cifra va sin signo '+': con el, a 3x5 mide 15 celdas y en los primeros
  tiempos (barra chica) se encimaba con la barra vecina. Sin signo mide 11 y
  cabe en el hueco entre las barras 3 y 5 a cualquier altura.
- Ejes y guias usan grises distintos en claro y en oscuro; el acento es el
  mismo terracota en los dos fondos.
"""
import argparse
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

from animar_pixel import construir                               # noqa: E402
from primitivas import (PALETA_BASE, Rejilla, ancho_texto, entero,  # noqa: E402
                        entra, hoja_contactos, por_tiempo, sobrepaso, tramo)

NOMBRE = 'pedido-grafica'
LIENZO = (56, 44)
CICLO = 70
FONDOS = {'claro': (250, 249, 245), 'oscuro': (20, 20, 19)}

EJE_Y = 5                       # columna del eje vertical
EJE_X = 40                      # fila del eje horizontal
BARRAS_X = [9, 18, 27, 36, 45]
ANCHO_BARRA = 6
ALTOS = [14, 20, 17, 30, 23]
ACENTO = 3
VALOR = 42
INICIOS = [3, 7, 11, 15, 19]
DURA = [7, 7, 7, 9, 7]
CAIDA = (61, 67)


def crear(sobre='claro'):
    paleta = dict(PALETA_BASE)
    oscuro = sobre == 'oscuro'
    eje = 'M' if oscuro else 'G'
    guia = 'G' if oscuro else 'L'
    barra, acento = 'M', 'T'

    def cuadro(t):
        t %= CICLO
        r = Rejilla(*LIENZO)
        # guias punteadas cada 10 celdas de alto
        for g in (10, 20, 30):
            for x in range(EJE_Y + 2, 53, 2):
                r.pon(x, EJE_X - g, guia)
        # ejes
        r.linea(EJE_Y, 3, EJE_Y, EJE_X, eje)
        r.linea(EJE_Y, EJE_X, 52, EJE_X, eje)
        for g in (10, 20, 30):
            r.pon(EJE_Y - 1, EJE_X - g, eje)       # marcas del eje

        caida = 1 - entra(tramo(t, *CAIDA))
        for i, (x, alto) in enumerate(zip(BARRAS_X, ALTOS)):
            p = sobrepaso(tramo(t + 1, INICIOS[i], INICIOS[i] + DURA[i]))
            if t < INICIOS[i]:
                p = 0.0
            h = entero(alto * p * caida)
            if h <= 0:
                continue
            tinta = acento if i == ACENTO else barra
            r.rect(x, EJE_X - h, ANCHO_BARRA, h, tinta)
            if i == ACENTO and t < CAIDA[0]:
                cifra = f'{entero(VALOR * p)}%'
                cx = x + ANCHO_BARRA // 2
                r.texto(cx - ancho_texto(cifra) // 2, EJE_X - h - 7, cifra, acento)
        if r.fuera:
            raise ValueError(f'{NOMBRE}: {r.fuera} celdas fuera en t={t}')
        return r.pose()

    anim = por_tiempo(cuadro, CICLO, LIENZO, prefijo='g', tiempo_ms=80)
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
