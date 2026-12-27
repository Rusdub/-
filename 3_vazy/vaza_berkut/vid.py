"""Вид вазы по нитям из файла: python3 vid.py файл.gcode выход.png поворот° [x,z,масштаб|-] [путей]"""
import sys, os, math, numpy as np
A = sys.argv; sys.argv = ['x', 'y']; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) + '/../../2_svetilniki/lampy_4')
import vid_g as V; p = V.p
Q = V.niti(A[1], {k: 'l4_f' for k in range(4)}, 128., 128.); a = math.radians(float(A[3])); spp = int(A[5]) if len(A) > 5 else 16
for k in (0, 3): x, y = Q[:, k].copy(), Q[:, k + 1].copy(); Q[:, k] = x * math.cos(a) - y * math.sin(a); Q[:, k + 1] = x * math.sin(a) + y * math.cos(a)
e, l, f = ((0, -1100, 330), (0, 0, 116), 3.7) if len(A) < 5 or A[4] == '-' else (lambda x, z, k: ((x - 150, -900, z + 160), (x, 0, z), k))(*map(float, A[4].split(',')))
p.snimok(Q, e, l, f * 900, 640, 900, spp, (), .85, 5.0, (.66, .60, .52), (.62, .57, .50)).save(A[2])
