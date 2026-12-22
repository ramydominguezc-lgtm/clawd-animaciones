#!/usr/bin/env python3
"""Pedido: un cohete que despega para anunciar un lanzamiento.

Pedido textual
--------------
"Un cohete que despegue para anunciar un lanzamiento".

Lectura del pedido
------------------
objeto   cohete de caricatura (punta y aletas terracota, ventanilla azul) en
         una plataforma
accion   cuenta 3-2-1, vibra, despega acelerando entre humo y fuego, sale por
         arriba; despues regresa y aterriza en la plataforma para el bucle
tono     expectativa -> euforia -> calma. La cuenta regresiva da tiempo a la
         expectativa; el despegue es lo unico rapido de la pieza
destino  reel o lamina vertical de "ya salio": formato alto (48 x 60 celdas)
         para que el vuelo tenga recorrido

Guion (tiempos de 80 ms; ciclo de 78 tiempos = 6.24 s)
--------------------------------------------------------
  0-5    reposo en la plataforma
  6-13   "3": el numero entra a escala 3 un tiempo (golpe) y se asienta a 2
 14-21   "2", igual
 22-29   "1", igual. En 22 se enciende una flama chica (ignicion); desde 24
         el cohete vibra 1 celda a cada lado y nace el humo de la base, que
         se abre hacia los lados
 30-45   despegue: sube con `entra` (arranca lento y acelera) 58 celdas, hasta
         salir completo por arriba. Flama grande que alterna dos formas cada
         tiempo. La vibracion sigue hasta 33. Cada tiempo deja una bocanada de
         humo bajo la flama que se encoge y se abre en 10 tiempos (la estela
         se disipa); como el cohete acelera, las bocanadas se separan solas
 44-53   el humo de la base se encoge hasta desaparecer
 46-55   cielo vacio: solo la plataforma y lo que queda de humo
 56-69   regreso: baja desde arriba con `sale` (llega rapido y frena), flama
         chica encendida, como un propulsor que aterriza
 70-73   toca la plataforma: dos bocanadas chicas de polvo
 74-77   reposo; el cuadro 78 es el 0. Bucle sin salto.

Salidas intencionales del lienzo
--------------------------------
Del tiempo 44 al 57 el cohete esta parcial o totalmente fuera del lienzo por
arriba (sale y vuelve a entrar). Es lo unico que se permite cortar: la
comprobacion de `Rejilla.fuera` se salta solo en VUELO; en todos los demas
cuadros nada se sale.

Decisiones de diseno
--------------------
- El bucle se cierra con el aterrizaje en vez de un corte: el cohete en la
  base del cuadro 0 es el mismo que acaba de aterrizar.
- El numero de la cuenta usa la letra de 3x5 al doble (cada bit = 2x2 celdas)
  para leerse en el celular; el golpe a x3 en su primer tiempo es la
  anticipacion de cada segundo.
- El humo es un disco con borde gris medio y relleno claro (en oscuro: borde
  gris medio y relleno carbon): se lee como nube sin colores intermedios.
"""
import argparse
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

from animar_pixel import construir                               # noqa: E402
from primitivas import (LETRA_3x5, PALETA_BASE, Rejilla, entero,  # noqa: E402
                        entra, hoja_contactos, por_tiempo, sale, tramo)

NOMBRE = 'pedido-cohete'
LIENZO = (48, 60)
CICLO = 78
FONDOS = {'claro': (250, 249, 245), 'oscuro': (20, 20, 19)}

COHETE = '''
.....G.....
....GTG....
....GTG....
...GTTUG...
...GTTUG...
..GTTTTUG..
..GBBBBLG..
..GBKKKLG..
..GBKAKLG..
..GBKKKLG..
..GBBBBLG..
..GBBBBLG..
..GTTTTUG..
.GGBBBBLGG.
GTGBBBBLGTG
GTGBBBBLGTG
GTGGGGGGGTG
GUG.GMG.GUG
....GGG....
'''
ALTO_COHETE = 19
FLAMAS_CHICAS = ['''
....DYD....
.....D.....
''', '''
....TDT....
....DYD....
.....T.....
''']
FLAMAS_GRANDES = ['''
...TDYDT...
...TDYDT...
....DYD....
....TDT....
.....T.....
''', '''
...TDYDT...
....DYD....
....TDT....
.....D.....
.....T.....
.....T.....
''']

X_COHETE = 19                   # columna izquierda del cohete (centro en 24)
Y_PLATAFORMA = 52
Y_REPOSO = Y_PLATAFORMA - ALTO_COHETE
SUBIDA = Y_REPOSO + ALTO_COHETE + 6     # 58: sale completo, flama incluida

CUENTA = [(6, '3'), (14, '2'), (22, '1')]
IGNICION = 22
VIBRA = (24, 34)
DESPEGUE = (30, 46)
HUMO_BASE = 24
HUMO_FUERA = (44, 54)
REGRESO = (56, 70)
POLVO = 70
ESTELA = [3, 3, 2, 2, 2, 2, 1, 1, 1, 1]     # radio por edad
VUELO = range(DESPEGUE[0], REGRESO[1])


def texto_grande(r, cx, cy, cadena, ch, k):
    """Letra de 3x5 con cada bit de k x k celdas, centrada en (cx, cy)."""
    glifos = [LETRA_3x5[c] for c in cadena]
    ancho = sum(len(g[0]) for g in glifos) * k + (len(glifos) - 1) * k
    x = entero(cx - ancho / 2)
    y = entero(cy - 5 * k / 2)
    for g in glifos:
        for j, fila in enumerate(g):
            for i, bit in enumerate(fila):
                if bit == '#':
                    r.rect(x + i * k, y + j * k, k, k, ch)
        x += (len(g[0]) + 1) * k


def crear(sobre='claro'):
    paleta = dict(PALETA_BASE)
    oscuro = sobre == 'oscuro'
    humo_borde, humo_relleno = 'M', ('G' if oscuro else 'L')
    suelo = 'G' if oscuro else 'L'
    numero = 'B' if oscuro else 'N'

    def bocanada(r, x, y, radio):
        radio = entero(radio)
        if radio <= 0:
            return
        if radio == 1:                       # cruz: se lee redonda, no cuadro
            for i, j in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
                r.pon(x + i, y + j, humo_borde)
            return
        r.disco(x, y, radio, humo_borde)
        r.disco(x, y, radio - 1, humo_relleno)

    def y_cohete(t):
        if DESPEGUE[0] <= t < REGRESO[0]:
            return Y_REPOSO - entero(SUBIDA * entra(tramo(t, *DESPEGUE)))
        if REGRESO[0] <= t < REGRESO[1]:
            return Y_REPOSO - entero(SUBIDA * (1 - sale(tramo(t + 1, *REGRESO))))
        return Y_REPOSO

    def cuadro(t):
        t %= CICLO
        r = Rejilla(*LIENZO)
        # suelo y plataforma
        r.rect(4, Y_PLATAFORMA + 6, 40, 1, suelo)
        r.rect(14, Y_PLATAFORMA, 20, 1, 'G')
        r.rect(14, Y_PLATAFORMA + 1, 20, 1, 'M')
        for x in (16, 31):
            r.rect(x, Y_PLATAFORMA + 2, 1, 4, 'G')
            r.rect(x - 1, Y_PLATAFORMA + 5, 3, 1, 'G')     # patas con pie

        # humo de la base: 3 bocanadas por lado que se abren y luego se van
        if HUMO_BASE <= t < HUMO_FUERA[1]:
            queda = 1 - tramo(t, *HUMO_FUERA)
            for lado in (-1, 1):
                for k in range(3):
                    a = t - (HUMO_BASE + 2 * k)
                    if a < 0:
                        continue
                    radio = 3 * sale(min(1, (a + 1) / 6)) * queda
                    x = 24 + lado * (7 + 5 * k + min(2, a // 4))
                    bocanada(r, x, Y_PLATAFORMA - 1 - (k % 2), radio)

        # estela: una bocanada por tiempo bajo la flama; cada una se encoge y
        # se abre a un lado. Como el cohete acelera, se separan solas
        for nace in range(DESPEGUE[0] + 2, DESPEGUE[1]):
            a = t - nace
            if 0 <= a < len(ESTELA):
                y = y_cohete(nace) + ALTO_COHETE + 5
                if y < Y_PLATAFORMA - 4:
                    lado = 1 if nace % 2 else -1
                    bocanada(r, 24 + lado * (a // 2), y + a // 3, ESTELA[a])

        # polvo del aterrizaje
        if POLVO <= t < POLVO + 4:
            radio = [1, 2, 2, 1][t - POLVO]
            for lado in (-1, 1):
                bocanada(r, 24 + lado * (8 + (t - POLVO)), Y_PLATAFORMA - 1, radio)

        # cohete con vibracion
        dx = 0
        if VIBRA[0] <= t < VIBRA[1]:
            dx = 1 if t % 2 == 0 else -1
        y = y_cohete(t)
        r.plantilla(X_COHETE + dx, y, COHETE)
        # flama
        base = y + ALTO_COHETE
        if DESPEGUE[0] <= t < DESPEGUE[1]:
            r.plantilla(X_COHETE + dx, base, FLAMAS_GRANDES[t % 2])
        elif IGNICION <= t < DESPEGUE[0] or REGRESO[0] <= t < REGRESO[1]:
            r.plantilla(X_COHETE + dx, base, FLAMAS_CHICAS[t % 2])

        # cuenta regresiva
        for inicio, cifra in CUENTA:
            if inicio <= t < inicio + 8:
                k = 3 if t == inicio else 2
                texto_grande(r, 24, 17, cifra, numero, k)

        if r.fuera and t not in VUELO:
            raise ValueError(f'{NOMBRE}: {r.fuera} celdas fuera en t={t}')
        return r.pose()

    anim = por_tiempo(cuadro, CICLO, LIENZO, prefijo='r', tiempo_ms=80)
    if cuadro(CICLO) != cuadro(0) or cuadro(CICLO - 1) != cuadro(0):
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
                   fondo=FONDOS[a.fondo], escala=4, columnas=10, maximo=40)
    w, h = lienzo
    print(f'{NOMBRE}: {len(poses)} cuadros unicos, ciclo {CICLO} tiempos '
          f'({CICLO * 0.08:.2f} s), {w * escala}x{h * escala} px -> {destino}')


if __name__ == '__main__':
    main()
