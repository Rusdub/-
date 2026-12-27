"""Вся лампа из трёх файлов: python3 vid_sbor.py N корпус.gcode основание.gcode абажур.gcode выход.png [путей]"""
import sys, os, numpy as np
A = sys.argv; H = os.path.dirname(os.path.abspath(__file__)); sys.argv = ['x', 'y']; sys.path[:0] = [H, H + '/../lampy_4']
import vid_g as V; p = V.p
M = dict(w=(.40, .41, .43), b=(.03, .22, .08), g=(.52, .32, .07), r=(.66, .17, .29))
for k in M: p.MAT['x_' + k] = (*M[k], .0, .28, .45)
p.IDX.update({k: i for i, k in enumerate(p.MAT)}); T = {0: 'x_w', 1: 'x_b', 2: 'x_g', 3: 'x_r'}
Q = V.niti(A[2], T, 106., 100.); O = V.niti(A[3], T, 128., 128.); B = V.niti(A[4], T, 128., 128.)
for k in (1, 4): O[:, k] *= -1
for k in (2, 5): O[:, k] = 24.9 - O[:, k]; Q[:, k] += 24.9; B[:, k] += 24.9 + 213.3
R = np.vstack([Q, O, B]); print(R[:, 2].min(), R[:, 2].max(), len(R))
p.snimok(R, (-150, -1500, 420), (0, 0, 205), 2.9 * 900, 800, 1100, int(A[6]) if len(A) > 6 else 10, (), .95, 5.0, (.80, .79, .76), (.74, .73, .70)).save(A[5])
