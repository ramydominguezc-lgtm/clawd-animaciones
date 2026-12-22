#!/usr/bin/env python3
"""Pruebas rapidas del motor (sin personajes): python3 prueba_motor.py

Comprueban lo que se rompe sin avisar: SVG fieles (con o sin cairosvg),
formatos parciales, MP4 con lados impares, tiempos que cierran y el MP4 de
Instagram con su tamano exacto.
"""
import pathlib
import subprocess
import tempfile

from PIL import Image, ImageSequence

import animar_pixel as A

PALETA = {'R': (191, 77, 67), 'D': (229, 183, 72), 'B': (250, 249, 245)}
POSES = {
    'a': (1, '''
.RRR.
RDDDR
.RRR.
'''),
    'b': (2, '''
.DDD.
DBBBD
.DDD.
'''),
}
SECUENCIA = [('a', 2), ('b', 1), ('a', 1), ('b', 3)]


def duracion_mp4(ruta):
    r = subprocess.run([A.buscar_ffmpeg(), '-i', str(ruta), '-f', 'null', '-'],
                       capture_output=True, text=True)
    return r.stderr


def main():
    with tempfile.TemporaryDirectory() as tmp:
        d = pathlib.Path(tmp)
        orden, (w, h), lienzo = A.construir(d / 'todo', POSES, SECUENCIA, PALETA,
                                            nombre='prueba', lienzo=(7, 6), escala=3,
                                            tiempo_ms=80, fps_video=25)
        assert orden == ['a', 'b'] and (w, h) == (21, 18), (orden, w, h)
        assert A.verificar(d / 'todo', 'prueba', orden, 3) == [], 'SVG infieles'
        # GIF y WebP duran lo mismo que la secuencia
        total = sum(t for _, t in SECUENCIA) * 80
        for f in ['prueba.gif', 'prueba-transparente.gif']:
            im = Image.open(d / 'todo' / f)
            dur = sum(fr.info['duration'] for fr in ImageSequence.Iterator(im))
            assert dur == total, (f, dur, total)
        # Pillow no expone la duracion por cuadro del WebP: se cuentan los cuadros
        assert Image.open(d / 'todo' / 'prueba.webp').n_frames == len(SECUENCIA)
        # lados impares (21x18): el MP4 sale igual, relleno a par
        assert (d / 'todo' / 'prueba.mp4').stat().st_size > 0
        # solo algunos formatos
        A.construir(d / 'parcial', POSES, SECUENCIA, PALETA, nombre='p',
                    lienzo=(7, 6), escala=3, formatos='gif,webp')
        hechos = sorted(p.name for p in (d / 'parcial').iterdir())
        assert hechos == ['p-transparente.gif', 'p.gif', 'p.webp'], hechos
        # un SVG alterado se detecta
        svg = d / 'todo' / 'svg' / 'prueba-a.svg'
        svg.write_text(svg.read_text().replace('M1 1', 'M2 1', 1))
        assert A.verificar(d / 'todo', 'prueba', ['a'], 3), 'no detecto el SVG roto'
        # Instagram
        for formato, tam in A.INSTAGRAM.items():
            ruta = d / f'ig-{formato.replace(":", "x")}.mp4'
            A.exportar_instagram(ruta, POSES, SECUENCIA, PALETA, lienzo=(7, 6),
                                 formato=formato, segundos_min=2)
            info = subprocess.run([A.buscar_ffmpeg(), '-i', str(ruta)],
                                  capture_output=True, text=True).stderr
            assert f'{tam[0]}x{tam[1]}' in info, (formato, info[-300:])
        # poses que faltan: error claro
        try:
            A.construir(d / 'x', POSES, [('z', 1)], PALETA, formatos='gif')
        except KeyError as e:
            assert 'z' in str(e)
        else:
            raise AssertionError('no fallo con una pose inexistente')
    print('motor: todas las pruebas pasan')


if __name__ == '__main__':
    main()
