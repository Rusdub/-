"""Клог (сабо) из TPU сеткой по картинке владельца 25.12.2026: STOPA=175 NOSOK=70 python3 klog.py выход.png — форма, цвета, вид.
Полость для стопы — из ../slipon/forma.py; мм формы × K = настоящие. Цвета: 1 зелёный, 2 белый, 3 синий, 4 красный. Правый; левый — зеркало."""
import os, sys, math, numpy as np, shapely
os.environ.setdefault('STOPA', '175'); os.environ.setdefault('NOSOK', '70'); sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'slipon'))
import forma as f
from scipy.spatial import cKDTree
from scipy.interpolate import PchipInterpolator as PC, RegularGridInterpolator as RGI
from scipy.ndimage import distance_transform_edt as EDT, gaussian_filter as GF
from shapely.geometry import Polygon, LineString, Point, box
from shapely.ops import unary_union, voronoi_diagram
K, SH = f.K, f.SH; GR, WH, BL, RD = 1, 2, 3, 4; T = 3.5; WEB = 3.3
# край входа: ниже и свободнее, чем у слипона
f.zt = PC([-160, -131, -110, -88, -60, -35, -15, 0, 9, 16, 20], [70, 70, 67.5, 64, 61, 61.5, 66, 73.5, 81, 89.5, 97]); f._ez = f.zt(f._ey); f._et = cKDTree(np.c_[f._ey, f._ez])
KR = f.Kriv(f.luchi((0., -58.), lambda y: f.zt(np.clip(y, -160, 20)), T * .6))
# честное расстояние от полости
def _pov(st=1.5):
    from skimage.measure import marching_cubes
    x, y, zz = np.arange(-68 * f.SHM, 68 * f.SHM + .1, st), np.arange(-142, 146.1, st), np.arange(22, 108.1, st); X, Y = np.meshgrid(x, y); D = f.SDC(X, Y)[0]; V = np.array([f.inner(X, Y, float(a), D) for a in zz], np.float32); v = marching_cubes(V, 0.)[0] * st + (22, -142, -68 * f.SHM); P = v[:, ::-1].copy(); e = .3
    for _ in range(3): q = f.inner(P[:, 0], P[:, 1], P[:, 2]); G = np.stack([(f.inner(P[:, 0] + a, P[:, 1] + b, P[:, 2] + c) - f.inner(P[:, 0] - a, P[:, 1] - b, P[:, 2] - c)) / (2 * e) for a, b, c in ((e, 0, 0), (0, e, 0), (0, 0, e))], 1); P -= G * (q / np.maximum((G ** 2).sum(1), .1))[:, None]
    return P, G / np.linalg.norm(G, axis=1)[:, None]
_PV, _PN = _pov(); _PT = cKDTree(_PV)
def chest(P): d, i = _PT.query(P, k=4, workers=1); q = 1 / np.maximum(d, .1) ** 2; return (((P[:, None] - _PV[i]) * _PN[i]).sum(2) * q).sum(1) / q.sum(1)
# ---------- развёртка: g вбок от гребня, r вдоль ----------
sm = lambda P, c=0: LineString(P)
SIN = [LineString([(-47, -9), (-42, 1), (-25, 24), (-13, 47), (13, 47), (25, 24), (42, 1), (47, -9)])] 
RAMA = [Polygon([(50, 18), (63, 17), (69, 40), (69, 62), (58, 64), (49, 40)])]
NIZ = [LineString([(60, 63), (62, 78), (50, 86), (46, 100), (56, 112), (64, 112)])]
KRV = [LineString([(22, 31), (24, 50), (32, 60), (50, 50)]), LineString([(24, 50), (17, 68), (18, 97)])]
zerk = lambda L: [shapely.transform(q, lambda c: c * (-1, 1)) for q in L]
RAMA += zerk(RAMA); NIZ += zerk(NIZ); KRV += zerk(KRV)
# пальцы: середина x, полуширина, где кончается сзади (y); большой — внутри (x < 0)
PAL = [(-33, 13.6, 93), (-8.5, 9.8, 99), (10.5, 8.7, 95), (27.5, 8.1, 84), (42.8, 7.2, 68)]
def tip(x): g = LineString([(x, 0), (x, 170)]).intersection(f.SDC.P); return g.bounds[3]
TIP = [tip(a) for a, _, _ in PAL]
def palec(x, y):
    """высота валика пальца, поле «внутри пальца» (+), дырки (+ внутри дырки)."""
    h = np.zeros(len(x)); q = np.full(len(x), -99.); d = np.full(len(x), -99.)
    for (a, w, yb), t in zip(PAL, TIP):
        a_ = a + (y - 90) * (-.05 * a / 40); dx = (x - a_) / w; back = np.clip((y - yb) / (w * 1.1), -1, 1); rr = 1 - np.sqrt(dx ** 2 + np.clip(1 - back, 0, 2) ** 2); q = np.maximum(q, rr * w); kos = .74 + .26 * np.clip(np.cos((t - 11 - y) / max(t - yb, 1) * 1.5 * np.pi), -1, 1) * (y < t - 2) + .26 * (y >= t - 2); h = np.maximum(h, 9.4 * kos * np.sqrt(np.clip(1 - np.clip(1 - rr, 0, 1) ** 2, 0, 1)) * (w / 11) ** .4)
        l = t - yb
        for yy, rx, ry in ((t - 13, .40 * w, 4.4), (yb + .27 * l + 1.5, .34 * w, 3.6)): d = np.maximum(d, (1 - np.hypot((x - a_) / rx, (y - yy) / ry)) * min(rx, ry))
    return h, q, d
HG = .4; gx = np.arange(-100, 100.01, HG); rx = np.arange(-175, 160.01, HG); GG, RR = np.meshgrid(gx, rx)
def sd(P): m = shapely.contains_xy(P, GG, RR); return ((EDT(m) - EDT(~m)) * HG).astype(np.float32) if m.any() else np.full(GG.shape, -99., np.float32)
def yach(Z, sp, web, seed, big=None, rnd=2.6):
    """Дырки-ячейки (Вороной, выровненный) в области Z: шаг sp(g, r) или число."""
    rg = np.random.default_rng(seed); b = Z.bounds; P = []; s = sp if callable(sp) else (lambda g, r: sp)
    for _ in range(9000):
        p = rg.uniform(b[:2], b[2:])
        if Z.contains(Point(p)) and all(math.hypot(p[0] - q[0], p[1] - q[1]) > .82 * s(*p) for q in P): P.append(tuple(p))
    for _ in range(3): C = [c.intersection(Z) for c in voronoi_diagram(shapely.MultiPoint(P), envelope=Z.buffer(20)).geoms]; P = [(.6 * c.centroid.x + .4 * p[0], .6 * c.centroid.y + .4 * p[1]) for c in C if not c.is_empty for p in [min(P, key=lambda q: math.hypot(q[0] - c.centroid.x, q[1] - c.centroid.y))]]
    C = [c.intersection(Z) for c in voronoi_diagram(shapely.MultiPoint(P), envelope=Z.buffer(20)).geoms]; return [q for q in (c.buffer(-web / 2 - rnd).buffer(rnd) for c in C) if q.area > 9]
def karta():
    cv = np.full(GG.shape, GR, np.uint8); cord = unary_union([q.buffer(3.) for q in SIN + NIZ] + [r.exterior.buffer(3.) for r in RAMA]); kr = unary_union([q.buffer(1.9) for q in KRV])
    belo = Polygon([(-27, 23), (-13, 47), (13, 47), (27, 23), (42, 1), (50, 6), (50, 40), (58, 64), (62, 78), (50, 86), (46, 100), (54, 118), (-54, 118), (-46, 100), (-50, 86), (-62, 78), (-58, 64), (-50, 40), (-50, 6), (-42, 1)])
    H = []; por = unary_union([cord, kr]).buffer(1.2)
    vor = Polygon([(-44, -4), (-27, 23), (-13, 47), (13, 47), (27, 23), (44, -4), (30, -14), (-30, -14)]); H += yach(vor, 18.5, WEB, 3)
    gek = [Polygon([(24, 31), (43, 8), (48, 10), (47, 46), (33, 58), (26, 48)]), Polygon([(33, 62), (47, 54), (56, 66), (58, 77), (47, 84), (41, 99), (30, 97), (21, 84), (20, 70)])]; sr = belo.difference(unary_union([q.buffer(.5) for g in gek for q in (g, shapely.transform(g, lambda c: c * (-1, 1)))]))
    for i, g in enumerate(gek):
        a = yach(g.buffer(-.6), 14.5, 2.9, 11 + i, rnd=2.4); H += a + zerk(a)
    H += yach(Polygon([(-24, 48), (24, 48), (18, 66), (21, 100), (-21, 100), (-18, 66)]).buffer(-.3), lambda g, r: 9.5 if r < 64 else 14.5, 3., 5, rnd=1.7)
    a = [r.buffer(-4.2).buffer(-1.5).buffer(1.5) for r in RAMA]; H += a
    bok = Polygon([(66, 14), (74, 40), (73, 62), (66, 78), (90, 78), (95, 0), (90, -170), (30, -170), (30, -25), (48, -12), (50, 14)]); a = yach(bok, 21., 3.4, 21, rnd=3.4); H += a + zerk(a)
    a = [Polygon([(52, 90), (62, 84), (68, 96), (64, 108), (56, 107), (51, 98)]).buffer(-2.5).buffer(1.5)]; H += a + zerk(a)
    d = sd(unary_union(H)); C = sd(cord); R = sd(kr); d = np.minimum(d, -np.maximum(C, R) - .8); cv[sd(belo) > 0] = WH
    return d, C, R, cv
_d, _C, _R, _cv = karta(); LK = lambda A, **k: RGI((rx, gx), A, bounds_error=False, fill_value=-99, **k); LD, LC, LR, LV = LK(_d), LK(_C), LK(_R), RGI((rx, gx), _cv, method='nearest', bounds_error=False, fill_value=GR)
# ---------- подошва ----------
class Grid:
    def __init__(s, st, x0=-74., x1=74., y0=-150., y1=158.):
        s.st = st; s.x = np.arange(x0, x1, st); s.y = np.arange(y0, y1, st); s.X, s.Y = np.meshgrid(s.x, s.y); D, u = f.SDC(s.X, s.Y); s.D, s.u = D.astype(np.float32), u.astype(np.float32); s.zi = f.zin(s.Y).astype(np.float32); s.zt = f.zst(s.X, s.Y).astype(np.float32)
        s.w = np.where(s.X > 0, 1, -1); s.lug = np.sin(2 * np.pi * (s.u + 0) / 13.); s.st_ = _stel(s)
        yy = s.Y; s.cl = np.full(D.shape, GR, np.uint8); s.cl[((yy > 8) & (yy < 82) & (np.abs(s.X) > 30)) | ((yy > -76) & (yy < -48))] = WH; s.cl[yy < -92] = RD
def _stel(s):
    P = yach(Polygon(f.C0[::12]).buffer(-3), 9.5, 2.8, 8, rnd=1.6); T_ = shapely.STRtree(P); q = shapely.points(s.X.ravel(), s.Y.ravel()); o = np.zeros(q.shape, bool); a = T_.query(q, predicate='within')[0]; o[a] = True; return GF(o.reshape(s.X.shape).astype(np.float32), .8)
NR = 27; PR = f.LC / NR
def podoshva(g, z):
    D = g.D; zt = g.zt - 2; t = np.clip(z / zt, 0, 1); E = 5.0 + 2.6 * np.sin(np.pi * t); De = D + E - np.maximum(0, 3 - .9 * z); q = 2.6; tp = zt - np.where(De < q, q - np.sqrt(np.clip(q * q - (q - np.clip(De, 0, q)) ** 2, 0, None)), 0)
    fv = -D.copy(); 
    if z > 12: m = (D > -.5) & (D < 26); fv[m] = f.inner(g.X[m], g.Y[m], z, D[m])
    S = np.minimum(np.minimum(De, tp - z), np.maximum(fv, g.zi - 1.4 * g.st_ - z)); C = np.full(D.shape, GR, np.uint8)
    zc = 14 + .5 * (zt - 14) + .5; hh = .33 * (zt - 13); ph = ((g.u + PR * .5) % PR) - PR / 2; row = np.floor((g.u + PR * .5) / PR); dy = 1.2 * np.sin(row * 2.4); h = (1 - ((np.abs(ph) / (PR * .37)) ** 2.4 + (np.abs(z - zc - dy) / hh) ** 2.4) ** (1 / 2.4)) * np.minimum(hh, PR * .37); S = np.where(D < 0, np.minimum(S, np.maximum(-h, D + 1.9)), S)
    lz = 15.5 + 2.4 * np.sin(g.u / 9.); la = np.minimum(np.minimum(D + E + 2.6 - np.maximum(0, 2.5 - .8 * z), lz - z), 9 - D); la = np.minimum(la, (np.abs(((g.u) % 15.) - 7.5) - .8)) if z < 8 else la; la = np.minimum(la, np.where(D > -1, g.zi - 2.5 - z, 9)); ok = g.cl != GR; la = np.where(ok, la, -9.); C[ok & (la > -.4) & (D < 9)] = g.cl[ok & (la > -.4) & (D < 9)]; S = np.maximum(S, la)
    if z < 4.5: pr = np.abs(((g.Y + .55 * np.abs(g.X) + 300) % 13.) - 6.5) - 1.3; S = np.where(D > 3, np.minimum(S, np.maximum(pr, z - 4.5)), S)
    return S, C
def layer(g, z):
    F, C = (podoshva(g, z) if z < 46 else (np.full(g.D.shape, -9., np.float32), np.zeros(g.D.shape, np.uint8))); F = F.astype(np.float32).copy()
    if z > 27:
        D = g.D; m = (D > -15) & (z > g.zt - 4)
        fv = f.inner(g.X[m], g.Y[m], z, D[m]); mm = np.zeros(D.shape, bool); mm[m] = (fv > -3) & (fv < 24); m = mm
        if m.any():
            x, y, u = g.X[m], g.Y[m], g.u[m]; P = np.c_[x, y, np.full(len(x), z)]; n = chest(P); qe = f.qedge(y, z); dE = KR(P, 60.)[0]; dE = np.where(np.isfinite(dE), dE, 60.); q = np.where(qe > 0, 1, -1) * np.sqrt(np.maximum(dE ** 2 - (n - .6 * T) ** 2, 0)); G_, R_ = f.razv(x, y, z, u); A = np.c_[R_, G_ / SH]
            h, ip, dp = palec(x, y); toe = (ip > -1.7) & (y > 55); fr = f.ss((q - 2) / 2.)
            hol, co, kr, cv = LD(A), LC(A), LR(A), LV(A).astype(np.uint8)
            hol = np.where(toe | ((y > 96) & (cv == GR)), dp, hol)                                   # у пальцев свои дырки
            zad = (R_ < -34); e = KR(P, 60.)[1]; Pp = KR.L / round(KR.L / 22.); ov = (1 - (np.abs(((e % Pp) - Pp / 2) / 7.8) ** 2.3 + np.abs((q - 11) / 5.) ** 2.3) ** (1 / 2.3)) * 5.; hol = np.where(zad, np.where(q < 19.5, ov, np.minimum(hol, q - 19.5)), np.minimum(hol, q - 6.5))
            kn = np.where(toe, -99., co); ry = np.where(toe | (y < 40), -99., -np.abs(ip + 1.7) + 1.9); mzh = np.where((y > 72) & (n > -1) & (z > g.zt[m] - 1) & (z < 62), 1.5 - np.abs(x - (18.9 + (y - 90) * -.024)), -99.); krr = np.maximum(np.maximum(np.where(toe & (ip > -1.7), -99., kr), mzh), np.where(z > g.zt[m] - 1, ry, -99.))
            dl = np.where(ip > 0, h, 0.); dl = np.maximum(dl, 1.7 * np.clip(kn / .9, 0, 1) ** .5); dl = np.maximum(dl, 1.6 * np.clip(krr / .7, 0, 1) ** .5); dl = np.maximum(dl, 1.5 * (1 - f.ss((q - 4.6) / 1.6)))
            TT = T + dl; w = np.minimum(np.minimum(n, TT - n), q); rr = 1.6; ed = q < 3; w = np.where(ed & (q > -.5), np.minimum(w, rr + .2 - np.hypot(np.maximum(rr + .2 - q, 0), np.maximum(rr - np.minimum(n, TT - n), 0))), w)
            s2 = -np.hypot(np.maximum(hol + 1.1, 0), np.maximum(1.1 - np.minimum(n, TT - n), 0)) + 1.1; w = np.where(hol > -1.1, np.minimum(np.minimum(w, -hol), s2), w); w = np.minimum(w, z - g.zt[m] + 5)
            c = np.full(len(x), GR, np.uint8); c[(cv == WH) & ~toe & (y > 0)] = WH; c[toe] = GR; c[(kn > 0) & (n > .9)] = BL; c[(krr > 0) & (n > .9)] = RD
            old = F[m]; b = w > old; F[m] = np.where(b, w, old); cc = C[m]; cc[b] = c[b]; C[m] = cc
    return F, C
# ---------- ремешок (в надетом виде — для картинки; печатается отдельно, плоско) ----------
PIV = (57.5, -20., 55.); NAK = math.radians(33); BB = 98.
def _rem():
    t = np.linspace(0, math.pi, 1200); a = PIV[0] * np.sign(np.cos(t)) * np.abs(np.cos(t)) ** .8; b = BB * np.sin(t) ** .85; P = np.c_[a, b]; L = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; return P, L, cKDTree(P)
RP, RL, RT = _rem(); RW = 9.2; LEN = RL[-1]
_rm = yach(box(0, -RW + 2.8, LEN - 140, RW - 2.8), 13., 2.8, 4, rnd=1.8); _rs = shapely.union_all(_rm)
def remen(X, Y, z):
    d = (0, -math.sin(NAK), math.cos(NAK)); m = (0, math.cos(NAK), math.sin(NAK)); y, zz = Y - PIV[1], z - PIV[2]; b = y * d[1] + zz * d[2]; w = y * m[1] + zz * m[2]; ok = (np.abs(w) < 14) & (b > -13); F = np.full(X.shape, -9., np.float32); C = np.zeros(X.shape, np.uint8)
    if not ok.any(): return F, C
    x, b, w = X[ok], b[ok], w[ok]; q, i = RT.query(np.c_[x, b]); l = np.minimum(RL[i], LEN - RL[i]); out = np.where(np.hypot(x, np.maximum(b, 0) * .6) > np.hypot(RP[i, 0], RP[i, 1] * .6), q, -q); hw = np.where(l < 27, 10.5 - .1 * l, np.where(l < 66, 8.8, RW - 1.2)); th = np.where(l < 27, 2.6, np.where(l < 66, 2.5, 1.9)); v = np.minimum(th - q, hw - np.abs(w))
    s = np.hypot(np.minimum(b, 0), w); v = np.where(b < 0, np.minimum(3. - np.abs(np.abs(x) - PIV[0]), 11. - s), v)                                               # круглый конец с кнопкой
    c = np.where(l < 27, RD, np.where(l < 66, BL, GR)).astype(np.uint8); k = np.hypot(b, w); ax = np.abs(x) - PIV[0]; kn = np.minimum(7. - k, 4.4 - np.abs(ax - .4)); v = np.maximum(np.where((k > 7) & (k < 8.2) & (ax > 1.4), np.minimum(v, 1.4 - ax), v), kn); c[kn > -.3] = RD
    dy = np.minimum(3.2 - np.abs(np.abs(l - 44) - 9.) * .9, 3.6 - np.abs(w)); v = np.where((l > 30) & (l < 62), np.minimum(v, -dy), v); tr = np.minimum(2.6 - np.abs(l - 17.5), np.minimum(np.abs(w) - 1.2, 5.2 - np.abs(w))); v = np.where(l < 27, np.minimum(v, -tr), v)
    gz = l > 70; 
    if gz.any(): Q = shapely.points(RL[i][gz] - 70, w[gz]); dd = shapely.distance(_rs, Q); v[gz] = np.minimum(v[gz], np.where(dd > 0, dd, -.8))
    F[ok] = v; C[ok] = c; return F, C
def sloi(g, z, rem=True):
    F, C = layer(g, z) if z < 108 else (np.full(g.D.shape, -9., np.float32), np.zeros(g.D.shape, np.uint8))
    if rem and z > 40: a, c = remen(g.X, g.Y, z); b = a > F; F = np.where(b, a, F); C = np.where(b & (a > -1.2), c, C)
    return F, C
