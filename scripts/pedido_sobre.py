#!/usr/bin/env python3
"""Pedido: "Un sobre que se abra y salga una carta, para anunciar una convocatoria".

Ejemplo de prompt -> animacion: el sobre se arma por capas (fondo, carta,
bolsa delantera, solapa) y la solapa "gira" escalando su altura con un coseno.

Lectura del pedido
------------------
objeto   un sobre cerrado con sello y una carta con renglones y una estrella
accion   el sobre tiembla (algo hay adentro), la solapa se abre, la carta sale
         con energia, se queda a la vista, regresa y el sobre se cierra
tono     anuncio, expectativa, "tienes una invitacion": anticipacion clara y
         una salida con rebote
destino  post o story que anuncia una convocatoria; el texto real de la
         convocatoria va en la lamina, no en la carta (la carta solo sugiere
         renglones para servir a cualquier anuncio)

Guion (tiempos de 80 ms, ciclo de 60 = 4.8 s)
--------------------------------------------
 0- 6  quieto y cerrado
 6-12  tiembla: +1 -1 +1 -1 +1 columnas, la ultima sacudida mas chica
12-13  se agacha una fila (anticipacion antes de abrir)
13-18  la solapa se abre: altura = alto * cos(180 * suave(p)); en el cuadro
       de canto es solo una linea; al pasar de 90 grados se ve su cara
       interior y queda detras de la carta
18-26  la carta sube 13 filas con `sobrepaso` (se pasa 2 y asienta)
26-29  la estrella de la carta aparece y destella
29-42  pausa: chispas alrededor que titilan con `parpadea`
42-50  la carta baja con `suave`
50-55  la solapa se cierra (el mismo coseno al reves) y el sello vuelve
55-57  asienta: sube una fila y regresa
57-60  quieto: el cuadro 60 es el 0

Decisiones de diseno
--------------------
- Capas en orden: solapa abierta, interior, carta, bolsa delantera, solapa
  cerrada. La bolsa tiene el borde de arriba en V: por eso la carta se ve
  "dentro" del sobre en cuanto la solapa se levanta.
- El sobre es neutro (gris claro) y el acento terracota se reserva para el
  sello y la estrella: lo que importa es la carta.
- La carta nunca sale completa: su base sigue en la bolsa, asi se lee que
  sale de ese sobre y no que flota.
- Sobre oscuro, el sobre se mantiene claro (papel) y solo se aclaran los
  bordes y las chispas.

Uso:  python3 pedido_sobre.py DESTINO [--fondo claro|oscuro] [--escala N]
                                     [--instagram 4:5|9:16]
"""
import argparse
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

from primitivas import (PALETA_BASE, Rejilla, entero, hoja_contactos,  # noqa: E402
                        normaliza, parpadea, por_tiempo, sobrepaso, suave, tramo)

NOMBRE = 'pedido-sobre'
LIENZO = (48, 50)
CICLO = 60
TIEMPO_MS = 80
ESCALA = 12                     # 576 x 600 px
FONDOS = {'claro': (250, 249, 245), 'oscuro': (20, 20, 19)}

X0, W = 7, 33                   # sobre: columnas 7..39, centro 23
Y_TOP, H = 22, 24               # filas 22..45
CX = X0 + W // 2
SOLAPA = 12                     # alto de la solapa cerrada
V = 6                           # hondura de la V de la bolsa delantera
CARTA = (11, 25, 20)            # x, ancho, alto de la carta (cabe en el sobre)
SUBE = 13                       # filas que sube la carta: su base no sale

ESTRELLA = '''
..#..
..#..
#####
.###.
.#.#.
'''
SACUDIDA = {6: 1, 7: -1, 8: 1, 9: -1, 10: 1, 11: 0}


def _media(dx):
    """Fraccion 1 en el centro del sobre, 0 en las orillas."""
    return max(0.0, 1 - abs(dx) / (W / 2))


def _guion(t):
    """Estado del sobre en el tiempo t: (dx, dy, alto_solapa, subida)."""
    dx = SACUDIDA.get(t, 0)
    dy = 1 if t == 12 else (-1 if t == 55 else 0)
    if t < 13:
        ang = 0.0
    elif t < 50:
        ang = math.pi * suave(tramo(t, 13, 18))
    else:
        ang = math.pi * (1 - suave(tramo(t, 50, 55)))
    alto = SOLAPA * math.cos(ang)
    if t < 42:
        sube = SUBE * sobrepaso(tramo(t, 18, 26), fuerza=1.4)
    else:
        sube = SUBE * (1 - suave(tramo(t, 42, 50)))
    return dx, dy, alto, entero(sube)


def _solapa(r, ox, oy, alto, relleno, borde, sello, sombra=None):
    """Triangulo con base en la orilla superior y punta a `alto` filas
    (negativo = hacia arriba). Con alto ~ 0 queda solo la linea."""
    a = entero(alto)
    for x in range(X0, X0 + W):
        h = entero(a * _media(x - CX))
        paso = 1 if h >= 0 else -1
        for k in range(0, h + paso, paso):
            orilla = k == h or x in (X0, X0 + W - 1)
            r.pon(x + ox, Y_TOP + k + oy, borde if orilla else relleno)
        if sombra and h > 0 and X0 < x < X0 + W - 1:   # sombra bajo la orilla
            r.pon(x + ox, Y_TOP + h + 1 + oy, sombra)
    if sello and a > 6:                      # sello de lacre en la punta
        sx, sy = CX + ox, Y_TOP + a - 3 + oy
        r.disco(sx, sy, 2, sello[0])
        r.pon(sx, sy, sello[1])
        r.pon(sx - 1, sy - 1, sello[1])


def _carta(r, ox, oy, sube, t, tintas):
    papel, borde, renglon, titulo = tintas
    x, w, h = CARTA
    y = Y_TOP + 2 - sube + oy
    x += ox
    r.rect(x, y, w, h, papel)
    r.marco(x, y, w, h, borde)
    r.rect(x + 3, y + 3, 11, 1, titulo)             # encabezado
    for j, largo in zip((7, 10, 13, 16), (19, 17, 19, 12)):
        r.rect(x + 3, y + j, largo, 1, renglon)
    if t >= 26 and sube > 8:                       # estrella de la convocatoria
        k = t - 26
        if k == 0:
            r.pon(x + w - 6, y + 4, 'D')
        else:
            r.plantilla(x + w - 8, y + 2, ESTRELLA, {'#': 'T'})
            if k in (1, 2):
                r.pon(x + w - 6, y + 4, 'Y')
                for d in (3, 4):
                    for ddx, ddy in ((d, 0), (-d, 0), (0, -d - 1)):
                        r.pon(x + w - 6 + ddx, y + 4 + ddy, 'D')


def _chispas(r, ox, oy, sube, t, tinta, tinta_b):
    """Chispas en las esquinas de la carta durante la pausa."""
    if not 29 <= t < 42:
        return
    x, w, _ = CARTA
    y = Y_TOP + 2 - sube + oy
    for i, (cx, cy) in enumerate(((x - 3, y + 3), (x + w + 2, y + 8), (x - 2, y + 13))):
        if parpadea(t + 2 * i, 6, 3):
            r.pon(cx + ox, cy, tinta)
            if parpadea(t + 2 * i, 6, 1):
                for ddx, ddy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    r.pon(cx + ox + ddx, cy + ddy, tinta_b)


def crear(sobre='claro'):
    """Devuelve (anim, paleta). `sobre` = 'claro' u 'oscuro' (fondo 20,20,19)."""
    oscuro = sobre == 'oscuro'
    frente, borde, interior = 'L', ('M' if oscuro else 'G'), 'M'
    linea = 'M'
    chispa, chispa_b = 'Y', 'D'
    carta = ('B', 'M', 'M', 'G')               # papel, borde, renglon, encabezado

    def cuadro(t):
        t %= CICLO
        dx, dy, alto, sube = _guion(t)
        r = Rejilla(*LIENZO)
        if alto < 0:                                # solapa abierta, atras
            _solapa(r, dx, dy, alto, interior, borde, None)
        r.rect(X0 + dx, Y_TOP + dy, W, H, interior)
        _carta(r, dx, dy, sube, t, carta)
        # bolsa delantera con la orilla superior en V
        for x in range(X0, X0 + W):
            arriba = Y_TOP + entero(V * _media(x - CX))
            for y in range(arriba, Y_TOP + H):
                orilla = y == arriba or y == Y_TOP + H - 1 or x in (X0, X0 + W - 1)
                r.pon(x + dx, y + dy, borde if orilla else frente)
        # pliegues de abajo: de las esquinas inferiores hacia el centro
        r.linea(X0 + 1 + dx, Y_TOP + H - 2 + dy, CX - 5 + dx, Y_TOP + V + 5 + dy, linea)
        r.linea(X0 + W - 2 + dx, Y_TOP + H - 2 + dy, CX + 5 + dx, Y_TOP + V + 5 + dy, linea)
        if alto >= 0:                               # solapa cerrada, encima
            # sobre claro la solapa es del color del sobre y se separa con una
            # sombra; sobre oscuro va mas clara (papel con luz)
            _solapa(r, dx, dy, alto, 'B' if oscuro else frente, borde, ('T', 'U'),
                    sombra='M')
        _chispas(r, dx, dy, sube, t, chispa, chispa_b)
        if r.fuera:
            raise ValueError(f'se sale del lienzo en t={t}: {r.fuera} celdas')
        return r.pose()

    anim = por_tiempo(cuadro, CICLO, LIENZO, prefijo='s', tiempo_ms=TIEMPO_MS)
    if normaliza(cuadro(CICLO - 1)) != normaliza(cuadro(0)):
        raise AssertionError('el bucle no cierra: el ultimo cuadro no es el reposo')
    return anim, dict(PALETA_BASE)


def main(argv=None):
    from animar_pixel import construir
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('destino')
    ap.add_argument('--fondo', choices=sorted(FONDOS), default='claro')
    ap.add_argument('--escala', type=int, default=ESCALA)
    ap.add_argument('--instagram', choices=('4:5', '9:16', '1:1'), default=None)
    a = ap.parse_args(argv)
    anim, paleta = crear(a.fondo)
    poses, secuencia, lienzo = anim
    destino = pathlib.Path(a.destino)
    construir(destino, poses, secuencia, paleta, nombre=NOMBRE, lienzo=lienzo,
              escala=a.escala, fondo=FONDOS[a.fondo], tiempo_ms=TIEMPO_MS,
              fps_video=25, instagram=a.instagram)
    hoja_contactos(anim, paleta, destino / f'{NOMBRE}-contactos.png', escala=5,
                   columnas=8, fondo=FONDOS[a.fondo])
    print(f'{NOMBRE}: {len(poses)} cuadros unicos, ciclo {CICLO} tiempos '
          f'({CICLO * TIEMPO_MS / 1000:.2f} s), {lienzo[0] * a.escala}x{lienzo[1] * a.escala} px')


if __name__ == '__main__':
    main()
