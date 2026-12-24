"""Рисунок и цвета слипона: поля слоя на высоте z (python3 vid.py — картинка)."""
from forma import *
RU = .2; UM = LC / 2; _U = np.arange(int(UM / RU) + 2) * RU; _Z = (np.arange(int(50 / RU)) + .5) * RU; UU, ZZ = np.meshgrid(_U, _Z)
bev = lambda d, h, w=None: h * np.clip(d / (w or abs(h)), 0, 1)
def sdr(P, X, Y, h):                                        # расстояние до края фигуры на сетке: внутри +
    m = shapely.contains_xy(P, X, Y)
    if not m.any(): return np.full(X.shape, -99.)
    return (EDT(m) if not m.all() else np.full(X.shape, 99.)) * h - EDT(~m) * h
def lin(P, w): return LineString(P).buffer(w / 2, cap_style=2, join_style=2)
def uni(*L): return unary_union([p for q in L for p in (q if isinstance(q, (list, tuple)) else [q])])
# ---------- борт подошвы: U — вдоль борта от носка назад, z — вверх ----------
_u = np.linspace(0, UT, 1600); _cy = np.interp(_u, np.arange(len(C0)) * LC / len(C0), C0[:, 1]); _cx = np.interp(_u, np.arange(len(C0)) * LC / len(C0), C0[:, 0]); _o = np.argsort(ut_(_u)); ZTU = np.interp(_U, ut_(_u)[_o], zst(_cx, _cy)[_o])
def bort():
    sd = lambda P: sdr(P, UU, ZZ, RU); up = lambda U: float(np.interp(U, _U, ZTU))
    pan = Polygon([(119, 44), (122.5, 34), (127.5, 25), (134, 16.5), (145, 10.4), (160, 7.4), (182, 6.4), (215, 6.2), (246, 6.8), (264, 9.4), (277, 14.6), (284.5, 22.5), (287, 32), (286, 44)]).buffer(-3).buffer(3); sp = np.minimum(sd(pan), ZTU[None] - 3.6 - ZZ)
    d = 1.0 * (1 - np.clip(sp / .8, 0, 1)); O = []; sh = lambda U, z: (U + (27 - z) * .42, z)
    for i in range(3):                                      # квадраты в квадратах
        for j in range(3):
            c = (131.5 + 6.9 * i, 11.6 + 6.5 * j); q = Polygon([sh(c[0] + a * 2.75, c[1] + b * 2.75) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]); O += [q.difference(q.buffer(-1.05, join_style=2)), q.buffer(-2.0, join_style=2)]
    def vera(U0, n, st):                                    # треугольники со штриховкой в разные стороны
        V = [(U0 + i * st, 9.0 if i % 2 else up(U0 + i * st) - 5.6) for i in range(n + 2)]
        for i in range(n):
            t = Polygon(V[i:i + 3]); O.append(t.exterior.buffer(.62, join_style=2)); k = i % 3; a, b = (V[i], V[i + 1]) if k == 0 else (V[i + 1], V[i + 2]) if k == 1 else (V[i], V[i + 2]); v = np.subtract(b, a) / math.dist(a, b); nn = np.array([-v[1], v[0]]); inn = t.buffer(-1.5, join_style=2)
            O.append(uni([lin([np.array(a) + nn * s - v * 60, np.array(a) + nn * s + v * 60], 1.25) for s in np.arange(-40, 40, 2.7)]).intersection(inn))
    vera(156, 5, 11.5); vera(243.5, 3, 11.)
    for s in (0, 3.0): O.append(lin([(226.5 + s, 6), (220.5 + s, 40)], 1.3))
    for i in range(3):                                      # ромбы
        for j in range(5):
            c = (229.6 + 5.6 * i, 10.2 + 5.0 * j - (2.5 if i % 2 else 0)); q = Polygon([(c[0] - 3.0, c[1]), (c[0], c[1] - 2.7), (c[0] + 3.0, c[1]), (c[0], c[1] + 2.7)]); O += [q.difference(q.buffer(-.95, join_style=2))]
    d = np.maximum(d, bev(np.minimum(sd(uni(O)), sp - 1.7), 1.0, .5)); fr = -sp                                      # всё, что вне заднего поля, — гладкая рама и бампер
    slot = uni([Polygon([(a, 0), (b, 0), (b + 2.2, 9), (a + 2.2, 9)]) for a, b in ((-2, 24.5), (29, 55.5), (60, 86.5), (91, 112))]); zz = ZZ - (ZTU[None] - 9.6); m = shapely.contains_xy(slot, UU, np.clip(zz, .01, 8.9)); ss_ = np.minimum((EDT(m) - EDT(~m)) * RU, np.minimum(zz, 4.4 - zz)); teeth = np.abs(((UU + .5 * zz) / 3.1) % 1 - .5) * 3.1; d = d - bev(ss_, 1.05, .5) + bev(np.minimum(ss_ - .55, .75 - teeth), .95, .45)
    T = lambda U: up(abs(U)) - 11.6; zb = 2.2; per = 44.; F = []; Z_ = [(-66 + 22 * i, zb if i % 2 == 0 else T(-66 + 22 * i)) for i in range(9)]; tri_up = uni([Polygon([(c - 22, zb), (c, T(c)), (c + 22, zb)]) for c in (-44, 0, 44, 88)]); F.append(LineString(Z_).buffer(1.15, join_style=2))
    for c in (0, 44, 88):                                   # «глаза» в треугольниках
        ell = lambda a, b: affinity.scale(Point(c, zb + .6).buffer(1, 48), a, b); F += [ell(2.3, 3.6)] + [ell(a, b).difference(ell(a - 1.25, b - 1.35)).intersection(tri_up.buffer(-2.2)) for a, b in ((5.4, 7.6), (8.7, 11.8), (12.0, 16.0))]
    for c in (22, 66, 110):                                 # клинья остриём вниз: плита с канавками и зубчики по краю
        t = T(c); q = Polygon([(c - 10.2, t - .4), (c + 10.2, t - .4), (c, zb + 5.2)]); F.append(q.difference(uni([lin([(c - 10.2 + s, t + 3), (c + s + 3.5, zb)], .95) for s in (5.4, 9.6, 13.8)])))
        for sg in (-1, 1):
            a, b = np.array([c + sg * 17.6, t - .2]), np.array([c + sg * 1.6, zb + 1.2]); n = int(math.dist(a, b) / 3.3); F += [Point(*(a + (b - a) * (i + .4) / n)).buffer(.98, cap_style=3) for i in range(n)]
    fz = uni(F).intersection(box(-1, 0, 118, 60)); d = d + bev(np.minimum(sd(fz), fr - 1.2), .95, .5) * (ZZ < ZTU[None] - 10.6)
    q = Point(UM, 25.); r = np.hypot(UU - UM, ZZ - 25.); B = [q.buffer(6.6, 48).difference(q.buffer(5.3, 48)), lin([(UM, 19), (UM, 31)], 1.1), lin([(UM - 7, 25), (UM, 25)], 1.1), Point(UM - 8.6, 25).buffer(5.9, 48).difference(Point(UM - 8.6, 25).buffer(4.8, 48)).intersection(q.buffer(5.6))]                                    # солнце-мяч на пятке
    for k in range(8):
        a = math.radians(45 * k + 90); v = np.array([math.cos(a), math.sin(a)]); n = np.array([-v[1], v[0]]); L = 7.4 if k % 2 == 0 else 6.2; c = np.array([UM, 25.]); B.append(Polygon([c + v * 8 - n * 1.9, c + v * (8 + L * .55) - n * .2, c + v * (8 + L) + n * 1.1, c + v * (8 + L * .45) + n * 1.7, c + v * 8 + n * 1.9]))
    d = d + bev(sd(uni(B)), 1.0, .5); gr = uni([box(UM - 4.7 * i - .95, -1, UM - 4.7 * i + .95, 8.6 - .28 * max(0, i - 5)) for i in range(0, 14)]); d = d - bev(sd(gr), 1.0, .4)
    for i in range(1, len(d)): d[i] = np.minimum(d[i], d[i - 1] + RU * 1.0)                                                                        # снизу ни один выступ не положе 45°
    return GF(d, .7).astype(np.float32)
BORT = bort()
_bv = PC([-160, -135, -90, 0, 70, 138, 160], [5, 5, 3, 2.5, 4.5, 9, 9])
def protektor():
    """Зимний протектор: широкая «ёлочка» с выходом на край, посередине каждого зуба тонкая прорезь; под пяткой звезда с лучами, между лучами выходы назад.
    -> [(точки канавки, полуширина у земли, до какой высоты стенка прямая)]; выше стенки сходятся сводом 45° — канавка печатается без мостов."""
    c = np.array([.5, -84.]); t = np.linspace(0, 2 * math.pi, 241); ast = lambda a, b, p=3.: np.c_[c[0] + a * np.sign(np.cos(t)) * np.abs(np.cos(t)) ** p, c[1] + b * np.sign(np.sin(t)) * np.abs(np.sin(t)) ** p]; V = lambda y: LineString([(-68, y + 31.9), (0, y), (68, y + 31.9)])
    A = np.radians(np.arange(186, 355.1, 12)); sv = Polygon(ast(24, 32)); r = [c + np.array([math.cos(a), math.sin(a)]) * (np.array([17., 17.]) if i % 2 == 0 else np.array([39., 47.])) for i, a in enumerate(A)]; zv = [LineString(ast(24, 32)), LineString(ast(11, 15)), LineString(r).difference(sv.buffer(1.))] + [LineString([p, c + (p - c) * 1.6]) for p in r[1::2]]
    hole = uni(Polygon(ast(30, 38.5)), Polygon([c + np.array([math.cos(a), math.sin(a)]) * np.array([70., 70.]) for a in np.radians(np.arange(174, 368, 10))] + [tuple(c + (30, 6)), tuple(c + (-30, 6))])); Y = np.arange(-64., 124, SHAG); vn = Polygon(C0).buffer(-3.)
    def tochki(Q): return np.vstack([np.array(g.segmentize(.25).coords) for q in Q for g in getattr(q, 'geoms', [q]) if g.geom_type == 'LineString' and g.length > 6])
    return [(cKDTree(tochki(q)), w, s) for q, w, s in (([V(y).difference(hole) for y in Y], 1.85, 1.45), (zv, 1.15, 1.1), ([V(y + SHAG / 2).intersection(vn).difference(hole.buffer(3)) for y in Y if y < 112], .6, .2))]
SHAG = 11.5; PROT = protektor(); GLUB = max(s + w / .95 for _, w, s in PROT)       # шаг «ёлочки»; глубина протектора
# ---------- верх: фигуры на развёртке (|g|, r) ----------
RV = .25; _g1 = np.arange(0, 90, RV); _r1 = np.arange(-20, 150, RV); GG, RR = np.meshgrid(_g1, _r1)
MOLN = Polygon([(45.5, 15), (31.2, 43.6), (15.5, 76), (32.4, 63.6), (33.6, 46.2), (43.6, 41.6)]); YAZ = Polygon([(-9, -20), (54, -20), (47.4, 13), (29.4, 43.2), (13.4, 75), (0, 86), (-9, 86)])
ZIG = LineString([(52.5, 9), (51.8, 47.0), (40.6, 52.6), (39.4, 69.0), (18.5, 86.5), (0, 98)]); SMOL, SYAZ = sdr(MOLN, GG, RR, RV), sdr(YAZ, GG, RR, RV); _b = shapely.contains_xy(ZIG.buffer(RV * .75), GG, RR); DZIG = EDT(~_b) * RV
def lk(M, g, r): return map_coordinates(M, [(r + 20) / RV, np.abs(g) / RV], order=1, mode='nearest', prefilter=False)
PW, HR = 4.8, 4.1                                           # петля вязки
def knit(g, r): p = ((g / PW) % 1.) - .5; q = 2 * np.abs(p); B = np.sqrt(np.clip(1 - (2 * q - 1) ** 2, 0, 1)); f = (-r / HR + 1.1 * np.abs(p)) % 1.; E = 1 - np.abs(2 * f - 1) ** 3; return 1.0 * B * (.35 + .65 * E)
def twill(u, z): p = np.abs((u / 14.) % 1. - .5) * 14.; q = ((z + p) / 2.3) % 1. - .5; return .5 * np.sqrt(np.clip(1 - (q / .42) ** 2, 0, 1))
def rezinka(e): return .62 * np.sqrt(np.clip(1 - ((((e / 3.1) % 1.) - .5) / .42) ** 2, 0, 1))
def list_(a, q, p, kap, w=2.05, h=1.45):                    # листок косы: a — вдоль, q — поперёк от середины ряда
    x = ((a - kap * q) / p) % 1. - .5; hw = .44 * np.sqrt(np.clip(1 - (q / w) ** 2, 0, 1)); return h * np.sqrt(np.clip(1 - (x / np.maximum(hw, 1e-3)) ** 2, 0, 1)) * (hw > .02)
NE = round(KRAI.L / 5.6); PE = KRAI.L / NE; NP_ = round(POYAS.L / 7.2); PP = POYAS.L / NP_; WK = 10.2             # кант: шаг листков и ширина; пояс: шаг звена
def bok(Q, s):
    """Линия, заданная видом сбоку (y, z), -> точки на поверхности стороны s."""
    Q = np.array(LineString(Q).segmentize(.4).coords); a, b = np.zeros(len(Q)), np.full(len(Q), 75.)
    for _ in range(30): m = (a + b) / 2; o = inner(s * m, Q[:, 0], Q[:, 1]) > T0; b = np.where(o, m, b); a = np.where(o, a, m)
    return np.c_[s * (a + b) / 2, Q]
def duga(p, k, n=24): p = np.array(p, float); t = np.linspace(0, 1, n)[:, None]; return (1 - t) ** 2 * p[0] + 2 * t * (1 - t) * p[1] + t ** 2 * p[2]
_kg = [np.vstack([duga([(a, z0), (a + 14, z1 - 2), (b, z1)], 0), duga([(b, z1), (b - 7, z1 - 7), (c, z2)], 0)]) for a, z0, b, z1, c, z2 in ((-32, 34, 14, 48.2, -4, 30), (4, 30, 50, 46.2, 28, 29), (44, 33, 86, 41.2, 75, 32))]; KOGTI = cKDTree(np.vstack([bok(q, s) for q in _kg for s in (1, -1)]))
class Shnur:
    """Валик по линии (g, r) на поверхности: R — радиус, h — высота середины над верхом."""
    def __init__(s, P, R, h): Q = np.array(LineString(P).segmentize(.3).coords); s.t, s.R, s.h, s.b = cKDTree(Q), R, h, (Q[:, 0].min() - R - 1, Q[:, 0].max() + R + 1, Q[:, 1].min() - R - 1, Q[:, 1].max() + R + 1)
    def __call__(s, g, r, n):
        o = np.full(len(g), -9.); m = (g > s.b[0]) & (g < s.b[1]) & (r > s.b[2]) & (r < s.b[3]) & (n > s.h - s.R - 1.5) & (n < s.h + s.R + 1.5)
        if m.any(): d = s.t.query(np.c_[g[m], r[m]])[0]; o[m] = s.R - np.hypot(d, n[m] - s.h)
        return o
RS, RB = 23., 45.                                           # где звезда и бусина (r от края входа вниз)
SHN = [Shnur(duga([(s * 26.5, 15.5), (s * 14, 15), (s * 2, RS)], 0), 1.8, 1.0) for s in (1, -1)] + [Shnur([(s * 2.1, RS), (s * 2.1, RB), (s * 3.2, 53), (s * 5.2, 58)], 1.7, 1.0) for s in (1, -1)] + [Shnur(np.r_[duga([(-5, 58), (-8, 66), (-11.5, 78)], 0)], 1.5, .9), Shnur(np.r_[duga([(5, 59), (7, 68), (8.5, 80.5)], 0)], 1.5, .9)]
def melochi(g, r, n):
    """Шнур, звезда, бусина, узлы, люверсы -> (поле, цвет)"""
    F = np.full(len(g), -9.); C = np.full(len(g), WHT, np.uint8)
    for q in SHN: F = np.maximum(F, q(g, r, n))
    for x, y in ((-5.4, 58.5), (5.4, 59.5)):                # узлы: два витка
        a, b, h = g - x, r - y, n - 1.6; q = np.sqrt(a * a + b * b + 1.15 * h * h); F = np.maximum(F, 4.1 + .38 * np.cos((a * .8 + b) * 2 * math.pi / 2.9) - q)
    for s in (1, -1): F = np.maximum(F, 1.0 - np.hypot(np.hypot(g - s * 26.5, r - 15.5) - 3.9, n - .55))
    q = 5.6 - np.sqrt(g * g + (r - RB) ** 2 + (n - 1.7) ** 2); m = q > F; F = np.where(m, q, F); C[m & (q > -.6)] = ACC
    p = .66; rho = (np.abs(g / 9.6) ** p + np.abs((r - RS) / 9.6) ** p) ** (1 / p); h = 3.9 + .8 * np.clip((.42 - rho) / .1, 0, 1) - .8 * (np.clip(1 - np.abs(rho - .60) / .13, 0, 1)); q = np.minimum(h - n, (1 - rho) * 3.4); m = q > F; F = np.where(m, q, F); C[m & (q > -.6)] = ACC; return F, C
# ---------- петля на заднике (вид сбоку y, z) ----------
_yp = np.arange(-142, -118, .2); _zp = np.arange(40, 104, .2); YP, ZP = np.meshgrid(_yp, _zp); PET = Polygon([(-125.2, 72), (-125.1, 81), (-125.4, 88), (-126.6, 94), (-130.4, 99.4), (-133.4, 99.2), (-136.6, 95), (-138.0, 88.5), (-137.3, 81.5), (-135.4, 74), (-134.2, 66), (-133.7, 45), (-128.5, 45), (-128, 72)]).buffer(.8).buffer(-.8); DYR = Polygon([(-127.1, 80.6), (-127.2, 88), (-128.0, 92), (-131.3, 95.9), (-134.7, 92.2), (-135.7, 87), (-134.9, 81.6), (-134.2, 80.6)]); SPET = np.minimum(sdr(PET, YP, ZP, .2), -sdr(DYR, YP, ZP, .2)); SVN = sdr(PET, YP, ZP, .2)
lkp = lambda M, y, z: map_coordinates(M, [(z - 40) / .2, (y + 142) / .2], order=1, mode='nearest', prefilter=False)
class Grid:
    def __init__(s, st, x0=-65., x1=65., y0=-143., y1=151.):
        s.st = st; s.x = np.arange(x0, x1, st); s.y = np.arange(y0, y1, st); s.X, s.Y = np.meshgrid(s.x, s.y); X, Y = s.X, s.Y; D, u = SDC(X, Y); s.D, s.u = D.astype(np.float32), u.astype(np.float32); s.U = ut_(u).astype(np.float32); s.zi = (zin(Y) + 2.4 * (1 - np.sqrt(np.clip(1 - (1 - np.clip(D / 5., 0, 1)) ** 2, 0, 1)))).astype(np.float32); s.zt = zst(X, Y).astype(np.float32); s.bv = _bv(Y).astype(np.float32); s.pr = None
def _pov(st=1.5):
    """Точки внутренней поверхности (полость для стопы) и нормали наружу."""
    from skimage.measure import marching_cubes
    x, y, zz = np.arange(-68, 68.1, st), np.arange(-142, 146.1, st), np.arange(22, 108.1, st); X, Y = np.meshgrid(x, y); D = SDC(X, Y)[0]; V = np.array([inner(X, Y, float(a), D) for a in zz], np.float32); v = marching_cubes(V, 0.)[0] * st + (22, -142, -68); P = v[:, ::-1].copy(); e = .3
    for _ in range(3): f = inner(P[:, 0], P[:, 1], P[:, 2]); G = np.stack([(inner(P[:, 0] + a, P[:, 1] + b, P[:, 2] + c) - inner(P[:, 0] - a, P[:, 1] - b, P[:, 2] - c)) / (2 * e) for a, b, c in ((e, 0, 0), (0, e, 0), (0, 0, e))], 1); P -= G * (f / np.maximum((G ** 2).sum(1), .1))[:, None]
    return P, G / np.linalg.norm(G, axis=1)[:, None]
_PV, _PN = _pov(); _PT = cKDTree(_PV)
def chest(g, z):
    """Честное расстояние от полости по нормали. У inner() сбоку шаг неровный: стенка там выходила вдвое тоньше задуманной."""
    X, Y, D = g.X[::3, ::3], g.Y[::3, ::3], g.D[::3, ::3]; v = np.full(D.shape, 99.); w = D > -22; v[w] = inner(X[w], Y[w], z, D[w]); m = (v > -9) & (v < 27); P = np.c_[X[m], Y[m], np.full(int(m.sum()), z)]; d, i = _PT.query(P, k=4); q = 1 / np.maximum(d, .1) ** 2; v[m] = (((P[:, None] - _PV[i]) * _PN[i]).sum(2) * q).sum(1) / q.sum(1)
    n0, n1 = g.D.shape; a, b = np.arange(n0), np.arange(n1); a0, b0 = a // 3, b // 3; a1, b1 = np.minimum(a0 + 1, v.shape[0] - 1), np.minimum(b0 + 1, v.shape[1] - 1); s, t = ((a % 3) / 3.)[:, None], ((b % 3) / 3.)[None]
    return (v[np.ix_(a0, b0)] * (1 - s) + v[np.ix_(a1, b0)] * s) * (1 - t) + (v[np.ix_(a0, b1)] * (1 - s) + v[np.ix_(a1, b1)] * s) * t
def layer(g, z):
    """Поле слоя (внутри +, мм) и цвета."""
    D, X, Y = g.D, g.X, g.Y; F = np.full(D.shape, -9., np.float32); C = np.zeros(D.shape, np.uint8)
    if z < float(g.zt.max()) + .5:
        k = (z / RU) - .5; i = int(np.clip(math.floor(k), 0, len(BORT) - 2)); w = min(max(k - i, 0), 1); row = BORT[i] * (1 - w) + BORT[i + 1] * w; E = 5.0 + .8 * np.sin(math.pi * np.clip(z / g.zt, 0, 1)) - np.maximum(0, g.bv - .9 * (z - DZ)) + np.interp(g.U, _U, row); De = D + E; q = 2.4
        tp = g.zt - np.where(De < q, q - np.sqrt(np.clip(q * q - (q - np.clip(De, 0, q)) ** 2, 0, None)), 0); fv = -D.astype(np.float32)
        if z > 12: m = (D > -.5) & (D < 26); fv[m] = inner(X[m], Y[m], z, D[m])
        S = np.minimum(np.minimum(De, tp - z), np.maximum(fv, g.zi - z))              # внутри борта всё до поверхности верха — подошва: щели у носка нет
        if z - DZ < GLUB:
            if g.pr is None:
                m = D > -8; g.pr = np.full((len(PROT),) + D.shape, 9., np.float32)
                for i, (t, _, _) in enumerate(PROT): g.pr[i][m] = t.query(np.c_[X[m], Y[m]], distance_upper_bound=8.)[0].clip(0, 9)
            for p, (_, w, s) in zip(g.pr, PROT):
                w -= .95 * max(0, z - DZ - s)
                if w > .1: S = np.minimum(S, p - w)
        F = S.astype(np.float32); C[F > -1] = SOLE
    if z > 28:
        f = np.full(D.shape, 99., np.float32); m = (D > -14) & (z > g.zt - .6); f[m] = chest(g, z)[m]; m = m & (f > -1.2) & (f < np.where(Y < -118, 13., 9.)) & (Y > -141)
        if m.any():
            x, y, fi, u = X[m], Y[m], f[m], g.u[m]; P = np.c_[x, y, np.full(len(x), z)]; qe = qedge(y, z); dE, eE = KRAI(P, 120.); dE = np.where(np.isfinite(dE), dE, 120.); q = np.sqrt(np.maximum(dE ** 2 - (fi - .6 * T0) ** 2, 0)); q = np.where(qe > 0, q, -q); dP, sP = POYAS(P, 12.); dP = np.where(np.isfinite(dP), dP, 12.); up = z > zch(np.clip(y, -160, 160)); tl = np.sqrt(np.maximum(dP ** 2 - (fi - T0) ** 2, 0)) * np.where(up, 1, -1); n = fi - T0
            G_, R_ = np.zeros(len(x)), np.full(len(x), -200.); a = up & (fi > -.5)
            if a.any(): G_[a], R_[a] = razv(x[a], y[a], z, u[a])
            sy = np.where(R_ > -19, lk(SYAZ, G_, R_), -99.); wc = 7.5 + 7. * ss((y + 34) / 34.); sc = np.maximum(WK + wc - q, sy); sm = np.where(R_ > -19, lk(SMOL, G_, R_), -99.); dz = np.where(R_ > -19, lk(DZIG, G_, R_), 99.); dk = KOGTI.query(P, distance_upper_bound=6.)[0]
            fade = np.clip((tl - 3.2) / 1.2, 0, 1); dl = np.where(up, np.where(sc > 0, rezinka(eE) * np.clip((sc - 1.2) / .8, 0, 1), knit(G_, R_) * np.clip((-sc - 1.1) / .9, 0, 1) * np.clip((-sm - .7) / .9, 0, 1) * np.clip((dz - 2.5) / .9, 0, 1)) * fade, twill(u, z) * np.clip((-tl - 3.2) / 1., 0, 1) * np.clip((dk - .8) / .7, 0, 1)); c = np.full(len(x), BASE, np.uint8)
            dl = np.maximum(dl, np.where(up, rid(sc, 1.1, 1.15) * fade, rid(np.where(np.isfinite(dk), dk, 9.), .85, .85) * np.clip((-tl - 3) / .6, 0, 1))); dl = np.maximum(dl, np.where(up & (sc < 0), rid(dz - 1.45, .85, .9) * fade, 0))
            dl = np.where(sm > 0, .95 * np.clip(sm / .5, 0, 1) + .22 * np.cos((G_ * np.sign(G_) * .55 + R_ * .85) * 2 * math.pi / 1.9) * np.clip(sm / 1.2 - .4, 0, 1), dl); lm = sm > -.05; dp = np.full(len(x), 1.0)
            be = np.abs(tl) < 3.05; ph = 2 * math.pi * sP / PP; w1, w2 = 1.55 * np.sin(ph), -1.55 * np.sin(ph); co = 1 / np.sqrt(1 + (1.55 * 2 * math.pi / PP * np.cos(ph)) ** 2); kos = np.maximum(rid((tl - w1) * co, .92, 1.0) + .28 * np.cos(ph), rid((tl - w2) * co, .92, 1.0) - .28 * np.cos(ph)); dl = np.where(be, np.maximum(.65 + kos * np.clip((2.9 - np.abs(tl)) / .4, 0, 1), rid(np.abs(tl) - 2.75, .5, 1.15)), dl)
            tr = q < WK; lst = np.maximum(list_(eE, q - 2.3, PE, .62), list_(eE + PE / 2, q - 7.9, PE, -.62)); zv = .95 * np.sqrt(np.clip(1 - ((((eE / PE * 1.5) % 1.) - .5) / .47) ** 2, 0, 1)) * np.sqrt(np.clip(1 - ((q - 5.1) / 1.25) ** 2, 0, 1)); dl = np.where(tr, .62 + np.maximum(lst, zv), dl); dl = np.where((q > WK - .1) & (q < WK + 1.2) & (np.abs(tl) > 3), np.maximum(dl, rid(q - WK - .3, .9, 1.3)), dl)
            TT = T0 + dl; FF = np.minimum(np.minimum(fi, TT - fi), z - g.zt[m] + .02); r1, r2 = 1.7, 1.1; ed = q < 2.; FF = np.where(ed, np.minimum(FF, np.minimum(r1 - np.hypot(np.maximum(r1 - q, 0), np.maximum(r1 - (TT - fi), 0)), r2 - np.hypot(np.maximum(r2 - q, 0), np.maximum(r2 - fi, 0)))), FF); FF = np.where(q < 0, -9., FF)
            su = TT - fi; cv = fi > 1.05 / K; c[(sm > 0) & cv] = ACC; c[be & cv] = WHT; c[tr & (cv | (q < 2.2))] = WHT; c[tr & cv & (np.abs(q - 5.1) < 1.35)] = ACC      # под цветом всегда ровные 1,05 мм основы — две нити
            a = (R_ > 2) & (R_ < 90) & (np.abs(G_) < 34) & (y > -2) & (n > -.6)
            if a.any(): f3, c3 = melochi(G_[a], R_[a], n[a]); f0 = FF[a]; b = f3 > np.minimum(f0, .7); FF[a] = np.maximum(f0, f3); cc = c[a]; b = (f3 > f0) | ((f3 > -.05) & (n[a] > .1)); cc[b] = c3[b]; c[a] = cc
            b = (np.abs(x) < 9.5) & (y < -118)
            if b.any(): v = lkp(SVN, y[b], np.full(b.sum(), z)); t = np.minimum(np.minimum(lkp(SPET, y[b], np.full(b.sum(), z)), 7.6 - np.abs(x[b])), fi[b] if z < 79.5 else 9.); FF[b] = np.maximum(FF[b], np.where(z > g.zt[m][b], t, -9)); tr_ = 1 - np.abs(2 * ((z / 8.6) % 1.) - 1); nar = (v < 1.2) & (y[b] < -129.5) & (t > -.6); cc = c[b]; cc[nar] = WHT; cc[nar & (np.abs(x[b]) > 7.6 - 6.0 * tr_)] = ACC; cc[(t > 0) & ~nar & (z > 79.5)] = WHT; c[b] = cc
            old = F[m]; w = FF > old; F[m] = np.where(w, FF, old); cc = C[m]; cc[w] = c[w]; C[m] = cc
        if z > 78:                                           # петля выше края входа — вне стенки
            b = (np.abs(X) < 9.5) & (Y < -118); t = np.minimum(lkp(SPET, Y[b], np.full(b.sum(), z)), 7.6 - np.abs(X[b])); old = F[b]; w = t > old; F[b] = np.where(w, t, old); cc = C[b]; v = lkp(SVN, Y[b], np.full(b.sum(), z)); tr_ = 1 - np.abs(2 * ((z / 8.6) % 1.) - 1); nar = (v < 1.2) & (Y[b] < -129.5); cc[w] = np.where(nar & (np.abs(X[b]) > 7.6 - 6.0 * tr_), ACC, WHT)[w]; C[b] = cc
    return F, C
