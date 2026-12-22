#!/usr/bin/env python3
"""Pedido: terminal que teclea un comando y termina bien.

Pedido textual
--------------
"Quiero una terminal donde se escriba un comando letra por letra con el cursor
parpadeando, y que al final salga que termino bien".

Lectura del pedido
------------------
objeto   ventana de terminal (barra con 3 puntos, cuerpo oscuro, prompt `$`)
accion   teclear `npm run build`, Enter, compilar, check verde + LISTO
tono     tecnico y tranquilo: ritmo de persona que escribe, no de maquina
destino  lamina o reel de "como se hace": tiene que leerse a 480 px, asi que
         la letra es la de 3x5 (solo mayusculas: el comando sale NPM RUN BUILD)

Guion (tiempos de 80 ms; ciclo de 98 tiempos = 7.84 s)
--------------------------------------------------------
  0-11   reposo: `$` y cursor de bloque parpadeando (6 encendido, 6 apagado)
 12-32   se teclea NPM RUN BUILD con pausas irregulares pero fijas: mas largas
         despues de cada palabra (la mano "piensa" la siguiente). Mientras se
         escribe el cursor no parpadea, como en una terminal real
 33-40   pausa con el comando completo; el cursor vuelve a parpadear
 41      Enter: el cursor desaparece (el proceso tiene la terminal)
 42-55   salida `> COMPILANDO` y los puntos .. ... corren en ciclo
 56-59   se traza el check verde (trazo de 2 celdas, curva `sale`)
 60-64   LISTO aparece letra por letra, un tiempo cada una
 65-88   prompt nuevo abajo con el cursor parpadeando: el respiro final
 89-94   se teclea CLEAR (rapido: es un comando de memoria)
 95-97   pausa corta
 98=0    Enter de CLEAR: la pantalla se limpia y queda el `$` arriba con el
         cursor encendido, que es exactamente el cuadro 0. Bucle sin salto.

Decisiones de diseno
--------------------
- El bucle se cierra con la propia historia (`clear`) en vez de un corte: el
  espectador no ve "reinicio", ve a alguien limpiando su terminal.
- Las pausas de tecleo estan escritas a mano en RITMO. Aleatorio con semilla
  tambien seria determinista, pero a mano se controla donde caen las pausas
  (entre palabras), que es lo que hace que se sienta humano.
- El check se dibuja (trazo) en vez de aparecer: es el momento de la pieza.
- Sobre fondo oscuro el cuerpo de la terminal no puede ser casi negro (se
  perderia contra el fondo): se usa 'H', un carbon un poco mas claro, y la
  sombra paralela se quita.
"""
import argparse
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

from animar_pixel import construir                               # noqa: E402
from primitivas import (PALETA_BASE, Rejilla, fusionar_paletas,  # noqa: E402
                        hoja_contactos, parpadea, por_tiempo, sale, tramo,
                        trazo_parcial)

NOMBRE = 'pedido-cursor'
LIENZO = (72, 40)
CICLO = 98
FONDOS = {'claro': (250, 249, 245), 'oscuro': (20, 20, 19)}
EXTRA = {'H': (40, 40, 38)}      # cuerpo de la terminal sobre fondo oscuro

COMANDO = 'NPM RUN BUILD'
# tiempos entre una tecla y la siguiente: pausas largas tras cada palabra
RITMO = [2, 1, 2, 3, 1, 1, 2, 3, 1, 1, 2, 1]
INICIO_TECLEO = 12
ENTER = 41
SALIDA = 42
CHECK = (56, 60)
LISTO = 60
PROMPT2 = 65
CLEAR = 'CLEAR'
RITMO_CLEAR = [1, 1, 2, 1]
INICIO_CLEAR = 89
PERIODO_CURSOR = 12


def _teclas(inicio, ritmo):
    """Tiempo en que aparece cada letra."""
    ts = [inicio]
    for d in ritmo:
        ts.append(ts[-1] + d)
    return ts


T_COMANDO = _teclas(INICIO_TECLEO, RITMO)          # ultima letra en 32
T_CLEAR = _teclas(INICIO_CLEAR, RITMO_CLEAR)       # ultima letra en 94


def _escritas(t, tiempos):
    return sum(1 for x in tiempos if t >= x)


def crear(sobre='claro'):
    oscuro = sobre == 'oscuro'
    paleta = fusionar_paletas(PALETA_BASE, EXTRA)
    cuerpo = 'H' if oscuro else 'N'
    borde = 'G'
    barra = 'L'
    letra, prompt, gris, ok = 'B', 'V', 'M', 'V'

    x0, y0, W, H = 2, 2, 68, 36             # ventana
    tx = x0 + 3                             # margen del texto
    filas = [y0 + 9, y0 + 16, y0 + 23, y0 + 30]

    def cursor(r, x, y, t, fase0, fijo=False):
        if fijo or parpadea(t - fase0, PERIODO_CURSOR):
            r.rect(x, y, 3, 5, letra)

    def linea_prompt(r, y, escrito, t, fase0, fijo=False, con_cursor=True):
        r.texto(tx, y, '$', prompt)
        x = tx + 6                           # "$" + un espacio corto
        if escrito:
            x += r.texto(x, y, escrito, letra) + 1
        if con_cursor:
            cursor(r, x, y, t, fase0, fijo)

    def cuadro(t):
        t %= CICLO
        r = Rejilla(*LIENZO)
        # ventana: sombra (solo sobre claro), cuerpo, barra de titulo, borde
        if not oscuro:
            r.rect(x0 + 1, y0 + 1, W, H, 'L')
        r.rect(x0, y0, W, H, cuerpo)
        r.rect(x0 + 1, y0 + 1, W - 2, 5, barra)
        r.rect(x0 + 1, y0 + 6, W - 2, 1, borde)
        for i, c in enumerate('TDV'):
            r.rect(x0 + 3 + 4 * i, y0 + 3, 2, 2, c)
        r.marco(x0, y0, W, H, borde)

        # linea 1: el comando
        n = _escritas(t, T_COMANDO)
        tecleando = INICIO_TECLEO <= t <= T_COMANDO[-1]
        if t < ENTER:
            fase = 0 if t < INICIO_TECLEO else T_COMANDO[-1] + 1
            linea_prompt(r, filas[0], COMANDO[:n], t, fase, fijo=tecleando)
            return _fin(r, t)
        linea_prompt(r, filas[0], COMANDO, t, 0, con_cursor=False)

        # linea 2: salida con puntos que corren
        if t >= SALIDA:
            if t < CHECK[0]:
                puntos = ((t - SALIDA) // 2) % 4
            else:
                puntos = 3
            r.texto(tx, filas[1], '> COMPILANDO' + '.' * puntos, gris)

        # linea 3: check trazado y LISTO letra por letra
        if t >= CHECK[0]:
            p = sale(tramo(t + 1, *CHECK))
            y = filas[2]
            trazo_parcial(r, [(tx, y + 1), (tx + 2, y + 3), (tx + 6, y - 1)],
                          p, ok, grueso=2)
            k = max(0, min(5, t - LISTO + 1))
            if k:
                r.texto(tx + 10, filas[2], 'LISTO'[:k], ok)

        # linea 4: prompt nuevo y CLEAR
        if t >= PROMPT2:
            m = _escritas(t, T_CLEAR)
            tecleando = INICIO_CLEAR <= t <= T_CLEAR[-1]
            fase = PROMPT2 if t < INICIO_CLEAR else T_CLEAR[-1] + 1
            linea_prompt(r, filas[3], CLEAR[:m], t, fase, fijo=tecleando)
        return _fin(r, t)

    def _fin(r, t):
        if r.fuera:
            raise ValueError(f'{NOMBRE}: {r.fuera} celdas fuera en t={t}')
        return r.pose()

    anim = por_tiempo(cuadro, CICLO, LIENZO, prefijo='c', tiempo_ms=80)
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
    construir(destino, poses, secuencia, paleta, nombre=NOMBRE, lienzo=anim.lienzo,
              escala=escala, fondo=FONDOS[a.fondo], tiempo_ms=80, fps_video=25,
              instagram=a.instagram)
    hoja_contactos(anim, paleta, destino / f'{NOMBRE}-contactos.png',
                   fondo=FONDOS[a.fondo], escala=4, columnas=6)
    w, h = anim.lienzo
    print(f'{NOMBRE}: {len(anim.poses)} cuadros unicos, ciclo {CICLO} tiempos '
          f'({CICLO * 0.08:.2f} s), {w * escala}x{h * escala} px -> {destino}')


if __name__ == '__main__':
    main()
