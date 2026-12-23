"""Сборка по двум G-code (объёмные сетки имитации): проверка посадки спинки, крышки и банта и общая картинка.
python3 -I sborka.py k.bin v.bin выход.bin"""
import sys, numpy as np
from scipy import ndimage as nd
s = .2; NX, NY, NZ, Z0 = 680, 1060, 250, -4.
k = np.fromfile(sys.argv[1], np.uint8).reshape(200, 1000, 680); v = np.fromfile(sys.argv[2], np.uint8).reshape(142, 980, 1190)
lab, n = nd.label(k > 0); c = np.bincount(lab.ravel()); c[0] = 0; body = np.where(lab == c.argmax(), k, 0).astype(np.uint8); del lab
A = np.zeros((NZ, NY, NX), np.uint8); A[20:220, :1000] = body
X = 60 + (np.arange(NX) + .5) * s; Y = 28 + (np.arange(NY) + .5) * s; Z = Z0 + (np.arange(NZ) + .5) * s
def put(fx, fy, fz, x0, x1, y0, y1):
    """Деталь со стола: для клетки сумки (X, Y, Z) — где она была на столе."""
    ix = np.floor((fx(X) - 18) / s).astype(int); iy = np.floor((fy(Y) - 28) / s).astype(int); iz = np.floor(fz(Z) / s + 1e-6).astype(int)
    ox = (ix >= 0) & (ix < 1190) & (fx(X) > x0) & (fx(X) < x1); oy = (iy >= 0) & (iy < 980) & (fy(Y) > y0) & (fy(Y) < y1); oz = (iz >= 0) & (iz < 142); P = np.zeros_like(A); zz, yy, xx = np.where(oz)[0], np.where(oy)[0], np.where(ox)[0]
    P[np.ix_(zz, yy, xx)] = v[np.ix_(iz[zz], iy[yy], ix[xx])]; return P
LX = 140. + 2.65 - (128 - 52.5); BX, BY = 176., 104.; ZBOW = 33.05 + 2.65
PARTS = {'спинка': put(lambda x: 203.5 - x, lambda y: y, lambda z: 2.8 - z, 18, 134, 30, 226), 'крышка': put(lambda x: x + LX, lambda y: y, lambda z: z - 3.2, 136, 256, 150, 226), 'бант': put(lambda x: x - 107.375 + BX, lambda y: y - 203. + BY, lambda z: z - ZBOW, 136, 214, 66, 150)}
tot = A.copy()
for nm, P in PARTS.items():
    m = P > 0; ov = m & (tot > 0); print('%s: %.2f см³, пересечений с остальным: %d клеток (%.3f см³)' % (nm, m.sum() * .008 / 1000, ov.sum(), ov.sum() * .008 / 1000))
    if ov.sum():
        l, q = nd.label(ov, np.ones((3, 3, 3))); cc = np.bincount(l.ravel()); sl = nd.find_objects(l)
        for i in np.argsort(-cc[1:])[:10] + 1: t = sl[i - 1]; print('   %5d клеток  x %.1f–%.1f  y %.1f–%.1f  z %.1f–%.1f' % (cc[i], X[t[2].start], X[t[2].stop - 1], Y[t[1].start], Y[t[1].stop - 1], Z[t[0].start], Z[t[0].stop - 1]))
    tot = np.where(tot > 0, tot, P)
tot.tofile(sys.argv[3]); A.tofile(sys.argv[3] + '.body')
for nm, P in PARTS.items(): P.tofile(sys.argv[3] + '.' + {'спинка': 'sp', 'крышка': 'kr', 'бант': 'ba'}[nm])
