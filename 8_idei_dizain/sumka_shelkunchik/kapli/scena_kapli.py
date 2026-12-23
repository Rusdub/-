"""Та же сумка каплями: лицо — капля на бусину, бока — 6 поясов капель на полочках."""
import sys, math, numpy as np, trimesh
sys.path.insert(0, '/home/user/-/8_idei_dizain/sumka_shelkunchik')
from obsh import *
GOLD = int(sys.argv[1]); rng = np.random.default_rng(5); S = []
def ell(x, y, zc, rx, rz, cut, c): S.append((0, c, x, y, zc, rx, rx, rz, cut, 0, 0))
def poly(g, z0, h, c):
    for p in parts(g):
        m = trimesh.creation.extrude_polygon(p, h); v = m.vertices + (0, 0, z0)
        for f in m.faces: S.append((1, c, *v[f[0]], *v[f[1]], *v[f[2]]))
mat = lambda c: GOLD if c == G_ else c
Z1 = 32.4; Z2 = Z1 + 1.2; ZC = Z2 + DC; FRONT = pattern('pered'); YE = XY(0, 1.52)[1]
# бока: пояса
def side_col(c, r, d):
    if r < 4.4 and abs(c) > 13.9 and 2 <= d <= 5: return G_
    return W_ if r < 13.2 else G_ if r < 16.5 else R_ if r < 25.5 else G_ if r < 28.6 else W_ if r < 32.6 else K_
NBL = 6; HS = .6; HP_ = 4.8; D = 5.4; PC = np.array(A0.exterior.coords); npe = 0; Vs = 0.
AX = A0.exterior; seg = [(PC[i], PC[i + 1]) for i in range(len(PC) - 1)]
for b in range(NBL):
    z0 = b * (HS + HP_) + HS; sh = .5 if b % 2 else 0.
    for a, q in seg:
        L = math.hypot(*(q - a)); n = max(1, round(L / 5.75))
        for k in range(n + (1 if sh else 0)):
            t = (k + sh) / n if not sh else (k + .5) / n
            if t >= 1: continue
            x, y = a + (q - a) * t; c_, r_ = (x - X0) / U, (YT - y) / U - 10
            if r_ < 1.4: continue
            d = (ZC - (z0 + 2.4)) / U; c = side_col(c_, r_, d); s = rng.normal(1, .012); ell(x, y, z0 + 2.3, D / 2 * s, 2.5 * s, z0, mat(c)); npe += 1
    poly(A0.buffer(2., join_style=1).difference(A0.buffer(-3.7)).intersection(box(0, 0, 256, YE + 1)), z0 - HS, HS, K_)
poly(A0.buffer(-3.2).difference(A0.buffer(-3.7)), 0, Z1, K_)
# полотно и капли лица
edge = unary_union([A0.buffer(.6, join_style=1)] + [Point(*XY(c, r)).buffer(2.7) for c, r in FRONT if A0.exterior.distance(Point(*XY(c, r))) < .1]); poly(edge, Z1, 1.2, K_)
for (c, r), q in FRONT.items():
    x, y = XY(c, r); s = rng.normal(1, .012); dx, dy = rng.normal(0, .08, 2); ell(x + dx, y + dy, Z2 + 2.1, 3.27 * s, 2.75 * s, Z2, mat(q)); ell(x + dx * 2, y + dy * 2, Z2 + 2.1 + 2.75 * s - .12, .55, .26, Z2, mat(q))
# ушки ремешка
for s in (1, -1):
    cx, cy = X0 + s * (14 * U + 6.2), XY(0, 1.52 + 1.61 * QL)[1]; poly(Point(cx, cy).buffer(4.9).union(box(min(cx, cx - s * 5), cy - 4, max(cx, cx - s * 5), cy + 4)).difference(Point(cx, cy).buffer(2.6)), 9, 9, 6 if GOLD == 3 else GOLD)
np.array(S, np.float32).tofile('kapli_%d.bin' % GOLD); print('капель: лицо', len(FRONT), 'бока', npe, 'элементов', len(S))
