#!/usr/bin/env python3
"""Pedido: "Un reloj de arena para 'quedan pocos dias'".

Ejemplo de prompt -> animacion: el reloj se define por su perfil (ancho de
vidrio por fila) y la arena por conteo de granos; el giro se rasteriza
rotando el dibujo completo.

Lectura del pedido
------------------
objeto   reloj de arena con tapas de madera, dos postes y vidrio
accion   la arena baja de arriba a abajo; cuando se vacia, el reloj gira y
         vuelve a empezar
tono     urgencia tranquila: el tiempo corre de forma constante y el giro es
         un golpe rapido que frena (`sale`)
destino  lamina o story de "quedan pocos dias", "ultima semana"; el reloj va
         solo, el texto lo pone la lamina

Guion (tiempos de 80 ms, ciclo de 48 = 3.84 s)
---------------------------------------------
 0-40  la arena cae: 1 grano de cada `PASO` se pasa abajo por tiempo
       - arriba se vacia por capas, la de mas arriba primero (y en cada capa,
         de afuera hacia el centro: queda el embudo)
       - el chorro es una columna de 1 celda cuyas celdas parpadean bajando
       - abajo crece un cono: se llenan primero las celdas mas bajas y mas
         centrales
40-43  vacio y quieto: se ve que se acabo
43     anticipacion: se inclina -10 grados
44-46  gira con `sale` (118, 168 grados: arranca rapido y frena) y se pasa
       a 187 grados
47     asienta en 180: el reloj volteado con la arena abajo es identico al
       cuadro 0 con la arena arriba, asi que 47 y 0 son un solo cuadro de 2

Decisiones de diseno
--------------------
- Conservacion de arena: los granos que salen de arriba son exactamente los
  que entran abajo (mismo conteo). Para que el bucle cierre, el bulbo de
  arriba empieza lleno y el de abajo termina lleno: el giro de 180 grados
  convierte uno en el otro celda por celda.
- Lienzo y reloj de lados impares con el centro en una celda: girar 180
  grados es una permutacion exacta de celdas, sin redondeo.
- El brillo del vidrio esta arriba a la izquierda y abajo a la derecha: es
  simetrico al girar 180, asi no "salta" al cerrar el bucle.
- El giro se dibuja rotando el reloj completo (vidrio, madera y arena) por
  muestreo inverso al vecino mas cercano. Con 4 cuadros basta: el ojo
  completa el giro y el frenado de `sale` vende el peso. Al muestrear se
  junta el mapeo inverso con el directo: con solo el inverso, los postes de
  1 celda salen punteados en los angulos intermedios.
- Tintas nuevas para madera ('H', 'J') y vidrio ('C'); la arena es el dorado
  de la paleta base.

Uso:  python3 pedido_reloj.py DESTINO [--fondo claro|oscuro] [--escala N]
                                     [--instagram 4:5|9:16]
"""
import argparse
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

from primitivas import (PALETA_BASE, Rejilla, fusionar_paletas,  # noqa: E402
                        hoja_contactos, normaliza, por_tiempo, sale)

NOMBRE = 'pedido-reloj'
CICLO = 48
TIEMPO_MS = 80
ESCALA = 14
FONDOS = {'claro': (250, 249, 245), 'oscuro': (20, 20, 19)}

PALETA_RELOJ = {
    'H': (163, 115, 74),    # madera
    'J': (108, 74, 48),     # madera oscura (veta, sombra)
    'C': (226, 236, 242),   # vidrio (tinte)
}

RW, RH = 23, 33                 # reloj en reposo: impar x impar
RC = (RW // 2, RH // 2)         # centro (11, 16)
LADO = 41                       # lienzo cuadrado que contiene cualquier giro
LIENZO = (LADO, LADO)
OFF = ((LADO - RW) // 2, (LADO - RH) // 2)

T_CAE, T_VACIO = 40, 43
# giro: anticipacion, dos cuadros de `sale` (rapido y frenando) y uno que se
# pasa 7 grados; en t = 47 ya esta en 180 (identico al cuadro 0)
GIRO = [-10.0, 180 * sale(0.3), 180 * sale(0.6), 187.0]


def _medio_ancho(d):
    """Medio ancho del vidrio a `d` filas del cuello (0 = cuello)."""
    if d <= 0:
        return 0
    f = d / 13
    return 0.4 + 7.0 * math.sin(min(1.0, f * 1.15) * math.pi / 2) ** 1.2 - (1.0 if d == 14 else 0)


def _forma():
    """Celdas del reloj en reposo: vidrio, borde del vidrio, madera."""
    cx, cy = RC
    vidrio, borde = set(), set()
    for y in range(2, RH - 2):
        d = abs(y - cy)
        hw = _medio_ancho(d)
        for x in range(RW):
            if abs(x - cx) <= hw + 0.01:
                vidrio.add((x, y))
    for x, y in vidrio:
        if any(v not in vidrio for v in ((x + 1, y), (x - 1, y))):
            borde.add((x, y))
    interior = vidrio - borde
    madera = {}
    for y in (0, 1, RH - 2, RH - 1):                    # tapas
        for x in range(RW):
            madera[(x, y)] = 'J' if y in (1, RH - 2) else 'H'
    for y in range(2, RH - 2):                          # postes
        for x in (1, RW - 2):
            madera[(x, y)] = 'H'
    for x in (0, RW - 1):                               # remates de las tapas
        for y in (0, RH - 1):
            madera.pop((x, y), None)
    return interior, borde, madera


INTERIOR, BORDE, MADERA = _forma()
ARRIBA = sorted((c for c in INTERIOR if c[1] < RC[1]),
                key=lambda c: (c[1], -abs(c[0] - RC[0])))       # orden en que se vacia
ABAJO = sorted((c for c in INTERIOR if c[1] > RC[1]),
               key=lambda c: (-(c[1] + 0.0) + 0.55 * abs(c[0] - RC[0]), abs(c[0] - RC[0])))
GRANOS = len(ARRIBA)
assert GRANOS == len(ABAJO), 'los dos bulbos deben tener la misma capacidad'
BRILLO = {(RC[0] - 4, 5), (RC[0] - 5, 6), (RC[0] - 5, 7)}
BRILLO |= {(RW - 1 - x, RH - 1 - y) for x, y in BRILLO}         # simetrico al girar


def _reloj(t, tintas):
    """Dibujo del reloj en reposo en el tiempo t: dict celda -> tinta."""
    vid, bord, arena, chorro, brillo = tintas
    caidos = GRANOS if t >= T_CAE else round(GRANOS * t / T_CAE)
    quedan = set(ARRIBA[caidos:])
    abajo = set(ABAJO[:caidos])
    g = {}
    for c in INTERIOR:
        g[c] = arena if (c in quedan or c in abajo) else vid
    for c in BRILLO:
        if g.get(c) == vid:
            g[c] = brillo
    for c in BORDE:
        g[c] = bord
    cx, cy = RC
    g[(cx, cy)] = arena if 0 < t < T_CAE else vid       # cuello
    if 0 < t < T_CAE:                                   # chorro
        y = cy + 1
        while (cx, y) in INTERIOR and (cx, y) not in abajo:
            if (y + t) % 3 != 0:
                g[(cx, y)] = chorro
            y += 1
    g.update(MADERA)
    return g


def _girado(g, grados):
    """Rota el dibujo alrededor del centro por muestreo inverso."""
    a = math.radians(grados)
    co, si = math.cos(a), math.sin(a)
    cx, cy = RC[0] + OFF[0], RC[1] + OFF[1]
    out = {}
    for y in range(LADO):
        for x in range(LADO):
            dx, dy = x - cx, y - cy
            sx = round(co * dx + si * dy) + RC[0]
            sy = round(-si * dx + co * dy) + RC[1]
            if (sx, sy) in g:
                out[(x, y)] = g[(sx, sy)]
    # mapeo directo: tapa los huecos que el inverso deja en trazos finos
    for (sx, sy), c in g.items():
        dx, dy = sx - RC[0], sy - RC[1]
        x = round(co * dx - si * dy + cx)
        y = round(si * dx + co * dy + cy)
        out.setdefault((x, y), c)
    return out


def crear(sobre='claro'):
    """Devuelve (anim, paleta). `sobre` = 'claro' u 'oscuro' (fondo 20,20,19)."""
    if sobre == 'oscuro':
        tintas = ('.', 'L', 'D', 'Y', 'M')     # sobre oscuro el vidrio va sin tinte
    else:
        tintas = ('C', 'M', 'D', 'E', 'B')

    def angulo(t):
        if t < T_VACIO:
            return 0.0
        k = t - T_VACIO
        return GIRO[k] if k < len(GIRO) else 180.0

    def cuadro(t):
        t %= CICLO
        if t < T_VACIO:
            dibujo = _reloj(t, tintas)
            dibujo = {(x + OFF[0], y + OFF[1]): c for (x, y), c in dibujo.items()}
        else:
            dibujo = _girado(_reloj(T_CAE, tintas), angulo(t))
        r = Rejilla(*LIENZO)
        for (x, y), c in dibujo.items():
            if c != '.':
                r.pon(x, y, c)
        if r.fuera:
            raise ValueError(f'se sale del lienzo en t={t}: {r.fuera} celdas')
        return r.pose()

    anim = por_tiempo(cuadro, CICLO, LIENZO, prefijo='r', tiempo_ms=TIEMPO_MS)
    # bucle: el reloj lleno abajo y girado 180 debe ser el cuadro 0
    lleno_girado = Rejilla(*LIENZO)
    for (x, y), c in _girado(_reloj(T_CAE, tintas), 180).items():
        if c != '.':
            lleno_girado.pon(x, y, c)
    if normaliza(lleno_girado.pose()) != normaliza(cuadro(0)):
        raise AssertionError('el bucle no cierra: el giro de 180 no da el cuadro 0')
    return anim, fusionar_paletas(PALETA_BASE, PALETA_RELOJ)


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
