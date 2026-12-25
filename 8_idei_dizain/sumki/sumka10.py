"""№10: гранёная сумка. Восьмигранник: грани-треугольники, по рёбрам красный кант, в гранях синие «қошқар мүйіз». Проём открытый, ручки в отверстия под краем."""
import math, numpy as np
from shapely.geometry import Polygon
import uzor as uy
NAME = '10 faceted'; HD = (0, 1, 2, 3); IM = 'slot 1 black TPU 95A (bag), slot 2 blue TPU (horns), slot 3 red TPU 85A (edges)'
SH = False; H = 151.5; BX, BY = 108., 100.; DW, DH = 30., 0.; KARM = 1; N = 128; KN = 27; NZ = 32; ARK = ()
KOL = ((0., 66., 40., 1), (66., 90., 54., 0), (150., 82., 43., 1))                     # высота, полуоси, сдвиг вершин на полшага
def _v(q, i): z, a, b, o = q; t = -math.pi / 2 + (i * 2 + o) * math.pi / 8; k = 1. if not o else 1.04; return np.array([a * k * math.cos(t), b * k * math.sin(t), z])
def _e(lo, hi):
    """16 рёбер зигзагом между кольцами."""
    r = []
    for i in range(8): (o, p) = (lo, hi) if lo[3] else (hi, lo); r += [(_v(p, i), _v(o, i)), (_v(p, i + 1), _v(o, i))]
    return r
EB, ET = _e(*KOL[:2]), _e(*KOL[1:])
def pts(z):
    E = EB if z < 66 else ET; r = []
    for a, b in E: t = min(1., max(0., (z - a[2]) / (b[2] - a[2]))); r.append((a + (b - a) * t)[:2])
    q = Polygon(r).buffer(0).convex_hull; e = 5.; q = np.array(q.buffer(-e).buffer(e, 24).exterior.segmentize(.3).coords)[:-1]
    if np.sum(q[:, 0] * np.roll(q[:, 1], -1) - q[:, 1] * np.roll(q[:, 0], -1)) < 0: q = q[::-1]
    i = int(np.argmin(np.abs(q[:, 0]) + 1e3 * (q[:, 1] > 0))); q = np.roll(q, -i, 0); return np.vstack([q, q[:1]])
def d(C, z): return np.full(len(C), 150. - z)
DYR = [(x, s, 131., 3.8) for x in (-33, 33) for s in (-1, 1)]
def _grani():
    r = []
    for lo, hi in (KOL[:2], KOL[1:]):
        for i in range(8):
            for q, h, o in ((lo, hi, 0), (hi, lo, 0)):                                 # основание на кольце q, вершина на h
                a, b = _v(q, i), _v(q, i + 1); c = _v(h, i if q[3] == 0 else i + 1); r.append((a, b, c))
    return r
GR = _grani(); REB = [(a, b) for a, b in EB + ET]
def uzor(z, C, n, P, U):
    L = np.zeros(len(U), int); Q = np.c_[C, np.full(len(C), z)]; best = np.full(len(U), 1.8)
    for a, b, c in GR:
        x = b - a; l = np.linalg.norm(x); x /= l; w = c - (a + b) / 2; w = w - x * (w @ x); hh = np.linalg.norm(w); w /= hh; nn = np.cross(x, w); q = Q - (a + b) / 2; e = np.abs(q @ nn); X, Y = q @ x, q @ w
        k = min(1., l / 60.) * 1.02; m = (e < best) & (Y > 0) & (Y < hh) & (np.abs(X) < l / 2 * (1 - Y / hh))
        if not m.any(): continue
        best[m] = e[m]; ax, y = np.abs(X[m]) / k, (Y[m] - 5.) / k; dd = np.minimum(uy._do(uy.ROG[0], ax, y), uy._do(uy.ROG[1], ax, y)) * k - 2.15; dd = np.minimum(dd, -uy.romb(np.abs(X[m]), Y[m] - 6. - 32 * k, 5., 7.)); L[m] = np.where(dd < 0, 1, 0)
    for a, b in REB: t = np.clip((Q - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1); L[np.linalg.norm(Q - a - t[:, None] * (b - a), axis=1) < 2.2] = 2
    if z < 4 or z > 144: L[:] = 0
    return L
_t = np.linspace(0, math.pi, 120)
RUCH = [(np.c_[-33 * np.cos(_t), s * (45 - 6 * np.sin(_t)), 132 + 72 * np.sin(_t) ** .8], 1) for s in (-1, 1)]
