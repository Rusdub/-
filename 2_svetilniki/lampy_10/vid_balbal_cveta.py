"""«Балбал» в двух цветах по нитям готового файла: python3 vid_balbal_cveta.py файл.gcode выход.png основа контуры поворот°   (цвета: seryi zheltyi zolotoi)"""
import sys, math
A = sys.argv; sys.argv = ['x', 'y']; sys.path[:0] = ['.', '../lampy_4']; import vid_g as V; p = V.p
CV = dict(seryi=(.62, .64, .66), zheltyi=(.88, .78, .03), zolotoi=(.50, .30, .07))
p.MAT['x_o'] = (*CV[A[3]], .0, .28, .45); p.MAT['x_k'] = (*CV[A[4]], .0, .28, .45); p.IDX.update({k: i for i, k in enumerate(p.MAT)})
Q = V.niti(A[1], {2: 'x_o', 3: 'x_k'}, 106., 100.); a = math.radians(float(A[5]))
for k in (0, 3): x, y = Q[:, k].copy(), Q[:, k + 1].copy(); Q[:, k] = x * math.cos(a) - y * math.sin(a); Q[:, k + 1] = x * math.sin(a) + y * math.cos(a)
p.snimok(Q, (-8, -1100, 215), (-8, 0, 112), 3.9 * 900, 720, 900, 40, (), .95, 5.0, (.80, .79, .76), (.74, .73, .70)).save(A[2])
