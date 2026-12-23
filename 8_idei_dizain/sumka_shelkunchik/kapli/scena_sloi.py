"""Файл, который печатается сейчас (Sumka255_1_korpus.gcode) → сцена из его собственных нитей."""
import sys, math, numpy as np
sys.path.insert(0, '/home/user/-/8_idei_dizain/sumka_shelkunchik')
from obsh import *
from shapely.prepared import prep
import shapely
F = HERE + '/razmer_255/Sumka255_1_korpus.gcode'
P = []; x = y = z = 0.; T = 3; lay = -1; zp = 0.; h = .3; FA = math.pi * .875 ** 2
for l in open(F, errors='ignore'):
    if l[0] == 'T' and l[1:2].isdigit(): T = int(l[1]); continue
    if l.startswith(';LAYER:'): lay = int(l[7:]); continue
    if l[:2] not in ('G0', 'G1'): continue
    nx, ny, e = x, y, 0.
    for w in l.split(';')[0].split()[1:]:
        c = w[0]
        if c == 'X': nx = float(w[1:])
        elif c == 'Y': ny = float(w[1:])
        elif c == 'Z': z = float(w[1:])
        elif c == 'E': e = float(w[1:])
    if lay >= 0 and e > 0:
        d = math.hypot(nx - x, ny - y)
        if d > .02: P.append((x, y, nx, ny, z, e * FA / d, T))
    x, y = nx, ny
P = np.array(P); print(len(P))
m = shapely.points((P[:, 0] + P[:, 2]) / 2, (P[:, 1] + P[:, 3]) / 2); BG = unary_union([A0] + [Point(X0 + s * (14 * U + 6.2), XY(0, 1.52 + 1.61 * QL)[1]).buffer(6) for s in (1, -1)]).buffer(6.)
IN = A0.buffer(-3.2); ok = shapely.contains(BG, m); deep = shapely.contains(IN, m) & (P[:, 4] < 33.2); P = P[ok & ~deep]; print('видимых нитей', len(P))
zs = np.unique(np.round(P[:, 4], 3)); hz = np.where(P[:, 4] < 35.5, .3, .2); hz = np.where(P[:, 4] > 36.6, .14, hz)
w = np.clip(P[:, 5] / hz + .08, .3, .75)
S = np.zeros((len(P), 11), np.float32); S[:, 0] = 2; col = P[:, 6].astype(int); S[:, 1] = np.where(col == 3, 6, col)
S[:, 2:6] = P[:, :4]; S[:, 6] = P[:, 4] - hz / 2; S[:, 7] = w / 2; S[:, 8] = hz * .56
S.tofile('sloi.bin'); print(S[:, 6].max())
