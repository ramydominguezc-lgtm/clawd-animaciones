#!/usr/bin/env python3
"""Pedido: "Engranes girando para una lamina sobre automatizacion".

Ejemplo de como la skill convierte un pedido en animacion: no hay un dibujo de
engrane guardado, el engrane sale de su geometria.

Lectura del pedido
------------------
objeto   tres engranes que encajan (12, 6 y 8 dientes)
accion   giran en sentidos opuestos, cada uno a la velocidad que le toca por
         su numero de dientes
tono     maquinaria que trabaja sola, precisa, con un "tic" de mecanismo: el
         engrane grande avanza diente por diente, se pasa apenas y asienta
destino  lamina (post 4:5 o slide): bucle corto que no distrae, sin texto

Guion (tiempos de 80 ms, ciclo de 24 = 1.92 s)
---------------------------------------------
 0- 5  el engrane grande avanza un diente (30 grados) con `sobrepaso`
 5- 8  quieto: el mecanismo asienta
 8-13  segundo diente
13-16  quieto
16-21  tercer diente
21-24  quieto; en t = 24 el grande giro 90 grados y por su simetria de 4
       agujeros es identico al cuadro 0

Los otros dos van atados al grande por la relacion de dientes:
  chico (6 dientes)   gira -90 * 12/6 = -180 grados = 3 dientes (sin agujeros)
  medio (8 dientes)   gira -90 * 12/8 = -135 grados = 3 dientes (sin agujeros)
Como cada uno gira un multiplo exacto de su simetria, el bucle cierra sin salto.

Decisiones de diseno
--------------------
- Dientes como rectangulos rotados rasterizados: cada celda se pasa a las
  coordenadas locales de cada diente (radial, tangencial) y entra si cae en el
  rectangulo. Asi un engrane de N dientes sale de cambiar N; nada a mano.
- Modulo 2: el radio de paso es N celdas (12, 6, 8) y la distancia entre
  centros es la suma de radios. Los centros son enteros (|(15,-10)| = 18.03 y
  |(12,16)| = 20), por eso encajan sin traslaparse.
- Fase de engrane: cuando el grande tiene un diente apuntando al vecino, el
  vecino tiene un hueco apuntando de regreso (`_fase`).
- El contorno se calcula despues (celda llena con vecino vacio), asi tambien
  delinea los agujeros sin dibujarlos dos veces.
- Colores: grande gris, chico terracota (el acento: el que mas se mueve),
  medio azul. Sobre oscuro los grises se aclaran.
- El "tic" con `sobrepaso` evita que se vea como un motor de video juego:
  avanza, se pasa 2-3 grados y regresa, como un escape de reloj.

Uso:  python3 pedido_engrane.py DESTINO [--fondo claro|oscuro] [--escala N]
                                       [--instagram 4:5|9:16]
"""
import argparse
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

from primitivas import (PALETA_BASE, Rejilla, hoja_contactos, normaliza,  # noqa: E402
                        por_tiempo, sobrepaso, tramo)

NOMBRE = 'pedido-engrane'
LIENZO = (42, 52)
CICLO = 24
TIEMPO_MS = 80
ESCALA = 12                     # 504 x 624 px
FONDOS = {'claro': (250, 249, 245), 'oscuro': (20, 20, 19)}

MODULO = 2                      # radio de paso = MODULO * dientes / 2
ADENDO = 1.6                    # el diente sale esto del radio de paso
DEDENDO = 1.6                   # y la raiz queda esto por dentro
ANCHO_DIENTE = 3.0              # celdas, ~ medio paso circular (pi * m / 2)

# (nombre, centro, dientes, agujeros, radio de agujeros, radio del agujero)
GRANDE = ('grande', (16, 24), 12, 4, 6.5, 1.6)
CHICO = ('chico', (31, 14), 6, 0, 0, 0)
MEDIO = ('medio', (28, 40), 8, 0, 0, 0)

PASOS = 3                       # dientes que avanza el grande por ciclo
T_PASO = CICLO // PASOS         # 8 tiempos por diente
T_MUEVE = 5                     # de esos, 5 se mueve y 3 asienta


def _radio(dientes):
    return MODULO * dientes / 2


def _fase(centro_a, dientes_a, centro_b, dientes_b):
    """Angulo inicial de B para que su hueco mire al diente de A (con A en 0)."""
    psi = math.atan2(centro_b[1] - centro_a[1], centro_b[0] - centro_a[0])
    return lambda th_a: (psi + math.pi + math.pi / dientes_b
                         - (th_a - psi) * dientes_a / dientes_b)


def _engrane(centro, dientes, theta, agujeros, r_ag, tam_ag):
    """Conjunto de celdas del engrane girado `theta` radianes."""
    cx, cy = centro
    rp = _radio(dientes)
    r_ext, r_raiz = rp + ADENDO, rp - DEDENDO
    angulos = [theta + 2 * math.pi * k / dientes for k in range(dientes)]
    huecos = [(cx + r_ag * math.cos(theta + 2 * math.pi * k / agujeros + math.pi / agujeros),
               cy + r_ag * math.sin(theta + 2 * math.pi * k / agujeros + math.pi / agujeros))
              for k in range(agujeros)]
    celdas = set()
    lim = math.ceil(r_ext) + 1
    for y in range(cy - lim, cy + lim + 1):
        for x in range(cx - lim, cx + lim + 1):
            dx, dy = x - cx, y - cy
            rho = math.hypot(dx, dy)
            if rho > r_ext + 1e-6:
                continue
            dentro = rho <= r_raiz + 0.5
            if not dentro:
                for a in angulos:      # rectangulo rotado: (u radial, v tangencial)
                    u = dx * math.cos(a) + dy * math.sin(a)
                    v = -dx * math.sin(a) + dy * math.cos(a)
                    if r_raiz - 1 <= u <= r_ext + 1e-6 and abs(v) <= ANCHO_DIENTE / 2 + 1e-6:
                        dentro = True
                        break
            if not dentro:
                continue
            if rho < 1.2:              # eje
                continue
            if any(math.hypot(x - hx, y - hy) < tam_ag + 0.5 for hx, hy in huecos):
                continue
            celdas.add((x, y))
    return celdas


def _pinta(r, celdas, relleno, borde, eje):
    for x, y in celdas:
        lleno = all(v in celdas for v in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)))
        r.pon(x, y, relleno if lleno else borde)
    # anillo del cubo: marca el eje sin romper la simetria
    cx = sum(x for x, _ in celdas) / len(celdas)
    cy = sum(y for _, y in celdas) / len(celdas)
    for x, y in celdas:
        if 1.2 <= math.hypot(x - round(cx), y - round(cy)) < 2.3:
            r.pon(x, y, eje)


def crear(sobre='claro'):
    """Devuelve (anim, paleta). `sobre` = 'claro' u 'oscuro' (fondo 20,20,19)."""
    if sobre == 'oscuro':
        # sobre oscuro un borde oscuro se pierde: el gris lleva luz de canto
        # y los de color van planos; el cubo hundido marca el eje
        tintas = {'grande': ('M', 'L', 'G'), 'chico': ('T', 'T', 'U'),
                  'medio': ('A', 'A', 'K')}
    else:
        tintas = {'grande': ('M', 'G', 'N'), 'chico': ('T', 'U', 'U'),
                  'medio': ('A', 'K', 'K')}
    fase_chico = _fase(GRANDE[1], GRANDE[2], CHICO[1], CHICO[2])
    fase_medio = _fase(GRANDE[1], GRANDE[2], MEDIO[1], MEDIO[2])
    paso = 2 * math.pi / GRANDE[2]

    def angulo(t):
        k, local = divmod(t % CICLO, T_PASO)
        return paso * (k + sobrepaso(tramo(local, 0, T_MUEVE), fuerza=1.1))

    def dibuja(th):
        r = Rejilla(*LIENZO)
        for datos, theta in ((MEDIO, fase_medio(th)), (CHICO, fase_chico(th)), (GRANDE, th)):
            nombre, centro, n, ag, r_ag, tam = datos
            _pinta(r, _engrane(centro, n, theta, ag, r_ag, tam), *tintas[nombre])
        if r.fuera:
            raise ValueError(f'se sale del lienzo: {r.fuera} celdas')
        return r.pose()

    def cuadro(t):
        return dibuja(angulo(t))

    anim = por_tiempo(cuadro, CICLO, LIENZO, prefijo='e', tiempo_ms=TIEMPO_MS)
    # bucle exacto: girar PASOS dientes (90 grados) debe dar el mismo dibujo
    if normaliza(dibuja(0)) != normaliza(dibuja(paso * PASOS)):
        raise AssertionError('el bucle no cierra: girar 90 grados cambia el dibujo')
    paleta = dict(PALETA_BASE)
    return anim, paleta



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
    hoja_contactos(anim, paleta, destino / f'{NOMBRE}-contactos.png', escala=6,
                   columnas=6, fondo=FONDOS[a.fondo])
    print(f'{NOMBRE}: {len(poses)} cuadros unicos, ciclo {CICLO} tiempos '
          f'({CICLO * TIEMPO_MS / 1000:.2f} s), {lienzo[0] * a.escala}x{lienzo[1] * a.escala} px')


if __name__ == '__main__':
    main()
