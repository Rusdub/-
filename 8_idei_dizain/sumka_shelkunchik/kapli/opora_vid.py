# что внутри сумки сейчас: опора (чёрная, внутри контура, ниже полотна) отдельно от стенок
import sys, math, numpy as np, shapely
sys.path.insert(0, '/home/user/-/8_idei_dizain/sumka_shelkunchik')
from obsh import *
FA = math.pi * .875 ** 2; P = []; x = y = z = 0.; T = 3; lay = -1; t = 0.
for l in open(HERE + '/razmer_255/Sumka255_1_korpus.gcode', errors='ignore'):
    c0 = l[0]
    if c0 == 'T' and l[1:2].isdigit(): T = int(l[1]); continue
    if c0 == ';':
        if l.startswith(';LAYER:'): lay = int(l[7:])
        elif l.startswith(';TIME_ELAPSED'): t = float(l.split(':')[1])
        if lay > 54: break
        continue
    if l[:2] not in ('G0', 'G1'): continue
    nx, ny, e = x, y, 0.
    for w in l.split()[1:]:
        c = w[0]
        if c == 'X': nx = float(w[1:])
        elif c == 'Y': ny = float(w[1:])
        elif c == 'Z': z = float(w[1:])
        elif c == 'E': e = float(w[1:])
    if lay >= 0 and e > 0 and (nx, ny) != (x, y): P.append((x, y, nx, ny, z, e * FA / math.hypot(nx - x, ny - y), T, t, e))
    x, y = nx, ny
P = np.array(P); m = shapely.points((P[:, 0] + P[:, 2]) / 2, (P[:, 1] + P[:, 3]) / 2)
box_ = shapely.contains(A0.buffer(9), m); ins = shapely.contains(A0.buffer(-T - .55 if False else -1.6), m); sup = ins & (P[:, 6] == 0) & (P[:, 4] < 32.2)
print('опора г %.0f' % (P[sup, 8].sum() * FA * 1.27 / 1000), 'стенка с бусинами г %.0f' % (P[box_ & ~sup & (P[:, 4] < 32.5), 8].sum() * FA * 1.27 / 1000))
for z0 in (5.1, 9.9, 12., 15., 21., 27., 32.1):
    q = P[sup & (np.abs(P[:, 4] - z0) < .16)]; a = np.hypot(q[:, 2] - q[:, 0], q[:, 3] - q[:, 1]).sum() * .44; print('z %.1f: опора занимает %.0f%% площади внутри, время %.1f ч' % (z0, 100 * a / A0.area / max(1, len(np.unique(np.round(q[:, 4], 2)))), q[:, 7].max() / 3600 if len(q) else 0))
np.save('op.npy', np.c_[P[box_], sup[box_]])
