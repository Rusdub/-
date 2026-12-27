"""Вид одной лампы: python3 vid.py папка номер [путей] [поворот°] [только=fig]"""
import sys, numpy as np; A = sys.argv
import obem as O; p = O.p; p.IDX.update(O.mat())
D, i = A[1], int(A[2]); spp = int(A[3]) if len(A) > 3 else 16; a = np.radians(float(A[4])) if len(A) > 4 else 0.; blizko = len(A) > 5
F = np.load(D + '/fig%d.npy' % i) ; Q = np.vstack([F, O.osnovanie(O.OS[i]), O.stakan()] + ([] if blizko else [O.abazhur(O.AB[i])]))
for k in (0, 3): x, y = Q[:, k].copy(), Q[:, k + 1].copy(); Q[:, k] = x * np.cos(a) - y * np.sin(a); Q[:, k + 1] = x * np.sin(a) + y * np.cos(a)
W, H = (640, 960) if blizko else (620, 960); e = ((0, -1100, 230), (0, 0, 128), 3.95 * H) if blizko else ((0, -1700, 330), (0, 0, 205), 3.6 * H)
im = p.snimok(Q.astype(np.float32), *e, W, H, spp, (), .85, 5.0, (.66, .60, .52), (.62, .57, .50)); im.save(D + '/v%d%s.png' % (i, A[5] if blizko else ('_%d' % float(A[4]) if len(A) > 4 else '')))
