#!/usr/bin/env python3
"""Pruebas simples de efectos.py: bucle exacto, bordes y superponer().

    cd scripts && python3 prueba_efectos.py
"""
import math
import warnings

import efectos as ef
from animar_pixel import componer, filas


def texto(pose):
    return '\n'.join(filas(pose)[1])


def celdas(pose):
    return sum(ch != '.' for f in filas(pose)[1] for ch in f)


def prueba_bucle_por_formula():
    """cuadro(ciclo) debe ser identico a cuadro(0): las formulas cierran."""
    for nombre, (fn, _) in ef.EFECTOS.items():
        a = fn()
        assert a.cuadro is not None, nombre
        assert texto(a.cuadro(a.duracion)) == texto(a.cuadro(0)), nombre
        assert texto(a.cuadro(a.duracion + 1)) == texto(a.cuadro(1)), nombre


def prueba_nieve_periodo_real():
    """Con el doble de ciclo y el doble de vueltas, la nieve se repite dos
    veces igual: el bucle no depende de un modulo escondido."""
    a = ef.nieve(lienzo=(24, 24), ciclo=24, vueltas=(1, 2, 3), vaiven=(0, 0, 0))
    b = ef.nieve(lienzo=(24, 24), ciclo=48, vueltas=(2, 4, 6), vaiven=(0, 0, 0))
    for t in range(48):
        assert texto(b.cuadro(t)) == texto(a.cuadro(t % 24))
    # cada capa avanza: el cuadro 1 no es igual al 0
    assert texto(a.cuadro(1)) != texto(a.cuadro(0))


def prueba_secuencias_validas():
    for nombre, (fn, _) in ef.EFECTOS.items():
        poses, secuencia, lienzo = fn()
        assert all(isinstance(t, int) and t > 0 for _, t in secuencia), nombre
        assert all(k in poses for k, _ in secuencia), nombre
        # ningun par de tramos seguidos con la misma pose
        assert all(a[0] != b[0] for a, b in zip(secuencia, secuencia[1:])), nombre
        # cada pose cabe en el lienzo
        for k, p in poses.items():
            ini, fs = filas(p)
            assert ini == 0 and len(fs) == lienzo[1], (nombre, k)
            assert all(len(f) == lienzo[0] for f in fs), (nombre, k)
        # 96 tiempos es multiplo de todos los ciclos por defecto
        assert 96 % sum(t for _, t in secuencia) == 0, nombre


def prueba_reposo():
    """El regalo y la barra empiezan y terminan en el mismo cuadro."""
    for fn in (ef.regalo, ef.barra_progreso):
        a = fn()
        assert texto(a.cuadro(0)) == texto(a.cuadro(a.duracion - 1)), fn.__name__


def prueba_sin_corte():
    """Los efectos sin mosaico no tocan el borde (nada sale cortado)."""
    for fn in (ef.regalo, ef.chispas, ef.copo_grande, ef.barra_progreso):
        poses, _, (w, h) = fn()
        for p in poses.values():
            fs = filas(p)[1]
            assert set(fs[0]) == {'.'} and set(fs[-1]) == {'.'}, fn.__name__
            assert all(f[0] == '.' and f[-1] == '.' for f in fs), fn.__name__


def prueba_superponer():
    base = ef.nieve(lienzo=(30, 40), ciclo=48)
    efecto = ef.regalo()
    s = ef.superponer(base, efecto, dx=1, dy=40 - efecto.lienzo[1])
    poses, sec, lienzo = s
    assert lienzo == (30, 40)
    assert s.duracion == math.lcm(base.duracion, efecto.duracion) == 48
    assert all(a[0] != b[0] for a, b in zip(sec, sec[1:]))
    assert len(set(map(texto, poses.values()))) == len(poses)   # sin duplicados
    # en cada tiempo el cuadro es exactamente la composicion de las dos capas
    for t in range(0, 48, 5):
        esperado = componer(lienzo, [(base.poses[ef.muestrear(base, t)], 0, 0),
                                     (efecto.poses[ef.muestrear(efecto, t)], 1,
                                      40 - efecto.lienzo[1])])
        assert texto(poses[ef.muestrear(s, t)]) == texto(esperado), t
    # detras: la base tapa al efecto
    d = ef.superponer(base, efecto, dx=1, dy=40 - efecto.lienzo[1], detras=True)
    assert d.duracion == 48


def prueba_superponer_crece_y_dedup():
    uno = ef.Animacion({'a': (0, '\nX\n')}, [('a', 3)], (1, 1), 80)
    otro = ef.Animacion({'p': (0, '\nY\n'), 'q': (0, '\nY\n')},
                        [('p', 2), ('q', 2)], (1, 1), 80)
    s = ef.superponer(uno, otro, dx=2, dy=-1)
    assert s.lienzo == (3, 2)
    assert s.duracion == 12
    assert len(s.poses) == 1 and s.secuencia == [(next(iter(s.poses)), 12)]


def prueba_tiempo_ms():
    a = ef.nieve(tiempo_ms=80)
    b = ef.luces(tiempo_ms=40)
    try:
        ef.superponer(a, b)
    except ValueError:
        pass
    else:
        raise AssertionError('debio fallar por tiempo base distinto')
    b40 = ef.cambiar_tiempo(ef.luces(), 40)
    assert b40.duracion == 24 and b40.tiempo_ms == 40
    assert ef.superponer(ef.cambiar_tiempo(a, 40), b40).duracion == 192


def prueba_tope():
    a = ef.Animacion({'a': (0, '\nB\n')}, [('a', 97)], (1, 1), 80)
    b = ef.Animacion({'b': (0, '\nR\n')}, [('b', 89)], (1, 1), 80)
    try:
        ef.superponer(a, b)
    except ValueError:
        pass
    else:
        raise AssertionError('debio pasar el tope')
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter('always')
        ef.superponer(a, b, tope=10 ** 5)
        assert any('ciclo comun largo' in str(x.message) for x in w)


def prueba_paleta():
    tintas = set(ef.PALETA_NAVIDAD)
    for nombre, (fn, _) in ef.EFECTOS.items():
        for p in fn()[0].values():
            assert set(filas(p)[1][0]) | set(''.join(filas(p)[1])) <= tintas | {'.'}, nombre
    assert all(ch.isupper() for ch in tintas)
    assert (217, 119, 87) not in ef.PALETA_NAVIDAD.values()
    try:
        ef.fusionar_paletas({'R': (1, 2, 3)}, {'R': (3, 2, 1)})
    except ValueError:
        pass
    else:
        raise AssertionError


def prueba_determinista():
    assert texto(ef.nieve().cuadro(5)) == texto(ef.nieve().cuadro(5))
    assert texto(ef.nieve(semilla=1).cuadro(5)) != texto(ef.nieve(semilla=2).cuadro(5))


if __name__ == '__main__':
    pruebas = [v for k, v in sorted(globals().items()) if k.startswith('prueba_')]
    for p in pruebas:
        p()
        print('ok', p.__name__)
    print(f'{len(pruebas)} pruebas pasaron')
