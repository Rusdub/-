"""№10: гранёная сумка, как на фото: шесть граней-ромбов, красный кант по рёбрам, синие «қошқар мүйіз» вверх и вниз от середины, чёрная гладкая основа."""
import math, numpy as np
from shapely.geometry import Polygon
import uzor as uy, vidrem as vr
from uzor_k import _sp, _krivaya
NAME = '10 faceted'; HD = (0, 1, 2, 3); IM = 'slot 1 black TPU 95A (bag), slot 2 blue TPU (horns), slot 3 red TPU 85A (edges)'
SH = False; H = 151.5; BX, BY = 106., 100.; DW, DH = 30., 0.; KARM = 1; N = 128; KN = 40; KZ = 5.; KA = .15; NZ = 32; ARK = (); RB = 3.3; K = 6; ZS = 68.
KOL = ((0., 72., 46., 1), (ZS, 115., 64., 0), (150., 62., 38., 1)); SKL = 9.; VITR = (4.2, 133., 1)
def _v(q, i): z, a, b, o = q; t = -math.pi / 2 + (i * 2 + o) * math.pi / K; k = 1. if not o else 1.05; return np.array([a * k * math.cos(t), b * k * math.sin(t), z])
def _e(lo, hi):
    r = []
    for i in range(K): (o, p) = (lo, hi) if lo[3] else (hi, lo); r += [(_v(p, i), _v(o, i)), (_v(p, i + 1), _v(o, i))]
    return r
EB, ET = _e(*KOL[:2]), _e(*KOL[1:]); REB = EB + ET
def pts(z):
    """Острые рёбра; чёрные клинья сверху сложены внутрь, как складка на фото."""
    r = []; E_ = EB if z < ZS else ET
    for n, (a, b) in enumerate(E_):
        p = (a + (b - a) * min(1., max(0., (z - a[2]) / (b[2] - a[2]))))[:2] if b[2] > a[2] else (b + (a - b) * min(1., max(0., (z - b[2]) / (a[2] - b[2]))))[:2]
        if z > ZS and n % 2 == 0: o = r[-1] if r else None; r.append(None); r.append(p)
        else: r.append(p)
    if z > ZS:
        k = (z - ZS) / (150. - ZS)
        for n in range(len(r)):
            if r[n] is None: m = (r[n - 1] + r[(n + 1) % len(r)]) / 2; r[n] = m * (1 - SKL * k / np.hypot(*m))
    q = Polygon(np.array(r)).buffer(0); e = .7; q = np.array(q.buffer(-e).buffer(2 * e, 12).buffer(-e, 12).exterior.segmentize(.3).coords)[:-1]
    if np.sum(q[:, 0] * np.roll(q[:, 1], -1) - q[:, 1] * np.roll(q[:, 0], -1)) < 0: q = q[::-1]
    i = int(np.argmin(np.abs(q[:, 0]) + 1e3 * (q[:, 1] > 0))); q = np.roll(q, -i, 0); return np.vstack([q, q[:1]])
def d(C, z): return np.full(len(C), 150. - z)
DYR = [(x, s, 141., 3.8) for x in (-35, 35) for s in (-1, 1)]
G_ = []
for i in range(K):
    a, b = _v(KOL[1], i), _v(KOL[1], i + 1); G_ += [(a, b, _v(KOL[2], i), 1), (a, b, _v(KOL[0], i), 1)]; G_.append((_v(KOL[0], i), _v(KOL[0], i + 1), _v(KOL[1], i + 1), 0))
S1 = np.vstack([_krivaya((0., 6.), (4.5, 6.6), (9., 6.6))[:-1], _sp((12.4, 16.), 10., 5.6, -110, 220)]); S2 = np.vstack([_krivaya((0., 29.6), (2.6, 30.), (5., 30.5))[:-1], _sp((7., 35.), 4.9, 4., -115, 165)]); ST = np.array([[0., 6.], [0., 50.]])
S3 = np.vstack([_krivaya((0., 6.), (3.6, 6.6), (7.2, 6.8))[:-1], _sp((9.6, 13.2), 6.8, 4.8, -110, 150)]); ST3 = np.array([[0., 6.], [0., 30.]])
def motiv(x, y, bol):
    if bol: return np.maximum(2.2 - np.minimum(np.minimum(uy._do(S1, x, y), uy._do(ST, x, y) + .2), uy._do(S2, x, y) + .2), uy.romb(x, y - 49, 5., 8.5))
    return np.maximum(2.1 - np.minimum(uy._do(S3, x, y), uy._do(ST3, x, y) + .1), uy.romb(x, y - 31, 4.4, 7.5))
KANT = []
for a, b, c, bol in G_:
    if bol: m = (a + b) / 2; q = m + (c - m) * (.79 if c[2] > ZS else .92); KANT += [(a, q), (b, q)]
def uzor(z, C, n, P, U):
    L = np.zeros(len(U), int); Q = np.c_[C, np.full(len(C), z)]; best = np.full(len(U), 1.8)
    for a, b, c, bol in G_:
        x = b - a; l = np.linalg.norm(x); x = x / l; w = c - (a + b) / 2; w = w - x * (w @ x); hh = np.linalg.norm(w); w = w / hh; nn = np.cross(x, w); q = Q - (a + b) / 2; e = np.abs(q @ nn); X, Y = q @ x, q @ w; m = (e < best) & (Y > 0) & (Y < hh) & (np.abs(X) < l / 2 * (1 - Y / hh))
        if m.any(): best[m] = e[m]; L[m] = np.where(motiv(np.abs(X[m]) / 1.2, Y[m] / 1.07, bol) > 0, 1, 0)
    for a, b in KANT: t = np.clip((Q - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1); L[np.linalg.norm(Q - a - t[:, None] * (b - a), axis=1) < 2.8] = 2
    if z < 5.7 or z > 131.5: L[:] = 0
    return L
RUCH = [vr.polosa([(-34, s * 48, 141), (-36, s * 51, 158), (-30, s * 46, 196), (0, s * 40, 222), (30, s * 46, 196), (36, s * 51, 158), (34, s * 48, 141)], (0., 1, 0) if 0 else (1., 0, .01), 5.2, 1, 8.) for s in (-1, 1)]
VID = {'g': (-62, 11, 1000, 3900, 0, 0, 108)}
