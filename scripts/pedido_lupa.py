#!/usr/bin/env python3
"""Pedido: "Una lupa que busque sobre un documento y encuentre algo".

Ejemplo de prompt -> animacion: la hoja, la lupa y el aumento salen de reglas
(renglones generados, aumento por muestreo), no de dibujos guardados.

Lectura del pedido
------------------
objeto   una hoja con renglones de texto y una lupa
accion   la lupa recorre la hoja buscando; duda; se lanza a un renglon; ese
         renglon se resalta en acento con un destello; la lupa regresa
tono     curiosidad y hallazgo: barrido tranquilo, una pausa de "mmm", un
         arranque decidido que se pasa un poco y asienta, y el "aqui esta"
destino  lamina (post 4:5 o slide de "investigacion", "encontrar el dato");
         sin texto legible para que sirva en cualquier idioma

Guion (tiempos de 80 ms, ciclo de 60 = 4.8 s)
--------------------------------------------
 0- 4  lupa quieta arriba a la izquierda (A)
 4-14  barre el segundo renglon hacia la derecha (A -> B, `suave`)
14-20  baja en diagonal hacia la izquierda (B -> C, `suave`)
20-22  duda: se queda quieta sobre C
22-27  se lanza al renglon buscado (C -> D) con `sobrepaso`: se pasa y asienta
27-31  el renglon se pinta en acento de izquierda a derecha (`trazo_parcial`)
       con banda de marcatextos detras
29-35  destello en el borde de la lupa: crece, brilla y se apaga
35-46  pausa: se lee el hallazgo
46-48  se apaga la banda; 50 el renglon vuelve a gris
46-56  la lupa regresa a A con `suave`
56-60  quieta en A: el cuadro 60 es el 0

Decisiones de diseno
--------------------
- Aumento real: dentro del vidrio cada celda muestrea la hoja en
  centro + (celda - centro) / 2. Por eso un renglon de 1 px se ve de 2 px y
  el renglon resaltado se ve grueso dentro de la lupa sin dibujarlo dos veces.
- El vidrio lleva un tinte azul muy claro (tinta nueva 'C') sobre el papel y
  un brillo en la esquina superior: sin eso no se distingue el aumento.
- Renglones como palabras: longitudes fijas por semilla, huecos de 1 celda;
  no hay letras, asi que no hay nada que "leer" ni traducir.
- Ritmo: la pausa en C (2 tiempos) y el sobrepaso al llegar son los que dan
  intencion; sin ellos la lupa parece un cursor que sigue una ruta.
- Sobre oscuro la hoja sigue blanca (es papel); el aro de la lupa pasa a ser
  doble (claro por fuera, oscuro por dentro) para leerse sobre papel y fondo.

Uso:  python3 pedido_lupa.py DESTINO [--fondo claro|oscuro] [--escala N]
                                    [--instagram 4:5|9:16]
"""
import argparse
import math
import pathlib
import random
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

from primitivas import (PALETA_BASE, Rejilla, entero, fusionar_paletas,  # noqa: E402
                        hoja_contactos, normaliza, por_tiempo, sobrepaso, suave,
                        tramo, trazo_parcial)

NOMBRE = 'pedido-lupa'
LIENZO = (64, 52)
CICLO = 60
TIEMPO_MS = 80
ESCALA = 10                     # 640 x 520 px
FONDOS = {'claro': (250, 249, 245), 'oscuro': (20, 20, 19)}

PALETA_LUPA = {'C': (222, 234, 242)}    # vidrio: tinte azul muy claro

HOJA = (8, 4, 42, 44)           # x, y, ancho, alto
RENGLONES = [10, 14, 18, 22, 26, 30, 34, 38, 42]
BUSCADO = 5                     # indice del renglon que se encuentra (y = 30)
RADIO = 9                       # aro de la lupa; vidrio hasta RADIO - 1
MANGO = 8                       # largo del mango en celdas

# centro de la lupa en cada parada del guion
A, B, C, D = (19, 13), (38, 15), (22, 23), (31, 30)


def _palabras(semilla=11):
    """Renglones como corridas de palabras: [(x0, x1), ...] por renglon."""
    rnd = random.Random(semilla)
    x_ini, x_fin = HOJA[0] + 4, HOJA[0] + HOJA[2] - 4
    lineas = []
    for i, _ in enumerate(RENGLONES):
        fin = x_fin - (rnd.randint(6, 14) if i in (3, len(RENGLONES) - 1) else rnd.randint(0, 3))
        x, tramos_ = x_ini + (3 if i in (0, 4) else 0), []
        while x < fin - 2:
            largo = min(rnd.randint(3, 7), fin - x)
            tramos_.append((x, x + largo - 1))
            x += largo + 2
        lineas.append(tramos_)
    return lineas


PALABRAS = _palabras()


def sombra_hueco(xx, yy, x, y, w):
    """Lo que queda bajo la esquina cortada: la sombra solo en su orilla."""
    return '.'


def _hoja(t, tinta_hoja, tinta_borde, tinta_sombra):
    """Rejilla con solo la hoja (para muestrear el aumento)."""
    r = Rejilla(*LIENZO)
    x, y, w, h = HOJA
    r.rect(x + 1, y + 1, w, h, tinta_sombra)
    r.rect(x, y, w, h, tinta_hoja)
    r.marco(x, y, w, h, tinta_borde)
    # esquina doblada: se quita el triangulo de arriba a la derecha y la
    # diagonal queda como borde; debajo, la solapa en gris claro
    k = 5
    for j in range(k):
        for i in range(k):
            xx, yy = x + w - k + i, y + j
            if i > j:
                r.pon(xx, yy, sombra_hueco(xx, yy, x, y, w))
            elif i == j or i == 0 or j == k - 1:
                r.pon(xx, yy, tinta_borde)
            else:
                r.pon(xx, yy, 'L')
    # renglones
    banda = t >= 27 and t < 46
    linea_acento = 27 <= t < 50
    for i, (yy, tramos_) in enumerate(zip(RENGLONES, PALABRAS)):
        if i == BUSCADO and banda:
            x0, x1 = tramos_[0][0] - 1, tramos_[-1][1] + 1
            p = tramo(t, 27, 31)
            fin = x0 + entero((x1 - x0) * suave(p))
            for xx in range(x0, fin + 1):
                r.pon(xx, yy - 1, 'Y')
                r.pon(xx, yy + 1, 'Y')
        for a, b in tramos_:
            for xx in range(a, b + 1):
                r.pon(xx, yy, 'M')
        if i == BUSCADO and linea_acento:
            pts = [(tramos_[0][0], yy), (tramos_[-1][1], yy)]
            trazo_parcial(r, pts, suave(tramo(t, 27, 31)), 'T')
            for xx in range(tramos_[0][0], tramos_[-1][1] + 1):   # respeta huecos
                if not any(a <= xx <= b for a, b in tramos_):
                    r.pon(xx, yy, 'Y' if banda else tinta_hoja)
    return r


def _centro(t):
    """Posicion de la lupa segun el guion."""
    def mezcla(p, q, f):
        return (p[0] + (q[0] - p[0]) * f, p[1] + (q[1] - p[1]) * f)
    if t < 4:
        pos = A
    elif t < 14:
        pos = mezcla(A, B, suave(tramo(t, 4, 14)))
    elif t < 20:
        pos = mezcla(B, C, suave(tramo(t, 14, 20)))
    elif t < 22:
        pos = C
    elif t < 46:
        pos = mezcla(C, D, sobrepaso(tramo(t, 22, 27), fuerza=1.6))
    elif t < 56:
        pos = mezcla(D, A, suave(tramo(t, 46, 56)))
    else:
        pos = A
    return entero(pos[0]), entero(pos[1])


def _destello(r, x, y, t, t0=29):
    """Estrella de 4 puntas que crece y se apaga en 6 tiempos."""
    k = t - t0
    if not 0 <= k < 6:
        return
    tam = [1, 2, 4, 4, 2, 1][k]
    tinta = 'Y' if k in (2, 3) else 'D'
    r.pon(x, y, 'Y' if k else 'D')
    for d in range(1, tam + 1):
        for dx, dy in ((d, 0), (-d, 0), (0, d), (0, -d)):
            r.pon(x + dx, y + dy, tinta if d < tam else 'D')
    if k in (2, 3):
        for d in (1, 2):
            for dx, dy in ((d, d), (-d, d), (d, -d), (-d, -d)):
                r.pon(x + dx, y + dy, 'D' if d == 2 else 'Y')
    if k in (3, 4):                    # chispa chica de acompanante
        r.pon(x - 6, y + 2, 'D')
        r.pon(x + 3, y + 6, 'Y' if k == 3 else 'D')


def crear(sobre='claro'):
    """Devuelve (anim, paleta). `sobre` = 'claro' u 'oscuro' (fondo 20,20,19)."""
    oscuro = sobre == 'oscuro'
    borde = 'M'
    sombra = 'G' if oscuro else 'L'
    # sobre oscuro el aro es doble: claro por fuera (se lee contra el fondo)
    # y casi negro por dentro (se lee contra el papel)
    aro, aro_in = ('L', 'N') if oscuro else ('N', 'G')
    mango, mango_luz = ('G', 'L') if oscuro else ('N', 'G')

    def cuadro(t):
        t %= CICLO
        hoja = _hoja(t, 'B', borde, sombra)
        r = Rejilla(*LIENZO)
        r.g = [fila[:] for fila in hoja.g]
        cx, cy = _centro(t)
        # vidrio con aumento x2
        for y in range(cy - RADIO, cy + RADIO + 1):
            for x in range(cx - RADIO, cx + RADIO + 1):
                d2 = (x - cx) ** 2 + (y - cy) ** 2
                if d2 < (RADIO - 0.5) ** 2:
                    sx = cx + math.floor((x - cx) / 2)
                    sy = cy + math.floor((y - cy) / 2)
                    ink = hoja.mira(sx, sy)
                    if ink in ('B', '.', 'L'):
                        ink = 'C'
                    elif ink == 'M':
                        ink = 'G'
                    r.pon(x, y, ink)
        # brillo del vidrio (arriba a la izquierda)
        for dx, dy in ((-4, -2), (-3, -3), (-2, -4), (-4, -1)):
            r.pon(cx + dx, cy + dy, 'B')
        r.circulo(cx, cy, RADIO - 1, aro_in)
        r.circulo(cx, cy, RADIO, aro)
        # mango a 45 grados hacia abajo a la derecha, 2 de grueso
        ini = RADIO * math.cos(math.pi / 4)
        x0, y0 = cx + entero(ini) + 1, cy + entero(ini) + 1
        for k in range(MANGO):
            r.pon(x0 + k, y0 + k, mango)
            r.pon(x0 + k + 1, y0 + k, mango)
            r.pon(x0 + k, y0 + k + 1, mango_luz if k < 2 else mango)
        r.pon(x0 + MANGO, y0 + MANGO, mango)
        _destello(r, cx + RADIO + 3, cy - RADIO, t)
        if r.fuera:
            raise ValueError(f'se sale del lienzo en t={t}: {r.fuera} celdas')
        return r.pose()

    anim = por_tiempo(cuadro, CICLO, LIENZO, prefijo='l', tiempo_ms=TIEMPO_MS)
    if normaliza(cuadro(CICLO - 1)) != normaliza(cuadro(0)):
        raise AssertionError('el bucle no cierra: el ultimo cuadro no es el reposo')
    return anim, fusionar_paletas(PALETA_BASE, PALETA_LUPA)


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
