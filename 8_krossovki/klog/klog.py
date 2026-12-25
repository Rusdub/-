"""Клог (сабо) из TPU сеткой по картинке владельца 25.12.2026: STOPA=175 NOSOK=70 python3 klog.py выход.png — форма, цвета, вид.
Полость для стопы — из ../slipon/forma.py; мм формы × K = настоящие. Цвета: 1 зелёный, 2 белый, 3 синий, 4 красный. Правый; левый — зеркало."""
import os, sys, math, numpy as np, shapely
os.environ.setdefault('STOPA', '175'); os.environ.setdefault('NOSOK', '70'); sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'slipon'))
import forma as f, shapely.affinity
from scipy.spatial import cKDTree
from scipy.interpolate import PchipInterpolator as PC, RegularGridInterpolator as RGI
from scipy.ndimage import distance_transform_edt as EDT, gaussian_filter as GF
from shapely.geometry import Polygon, LineString, Point, box
from shapely.ops import unary_union, voronoi_diagram
K, SH = f.K, f.SH; GR, WH, BL, RD = 1, 4, 3, 4;     # белое по просьбе владельца 25.12.2026 стало красным
T = 3.5; WEB = 3.3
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
def _gladko(st=2.5):
    """Развёртка f.razv, сглаженная по объёму около верха: без рывков, иначе края рамок рваные."""
    x, y, z = np.arange(-70, 70.1, st), np.arange(-60, 150.1, st), np.arange(24, 112.1, st); Z, Y, X = np.meshgrid(z, y, x, indexing='ij'); q = [a.ravel() for a in (X, Y, Z)]; D, u = f.SDC(q[0], q[1]); n = f.inner(q[0], q[1], q[2], D); m = (n > -4) & (n < 13); G, R = f.razv(q[0][m], q[1][m], q[2][m], u[m]); w = np.zeros(len(n)); w[m] = 1.; o = []
    W_ = GF(w.reshape(X.shape), 1.1) + 1e-9
    for A in (G, R): a = np.zeros(len(n)); a[m] = A; b = GF(a.reshape(X.shape), 1.1) / W_; i = EDT(W_ < 1e-3, return_distances=False, return_indices=True); o.append(RGI((z, y, x), b[tuple(i)], bounds_error=False, fill_value=-99.))
    return o
_GL = _gladko()
def razv(x, y, z, u):
    P = np.c_[x, y, np.broadcast_to(z, np.shape(x))]; G, R = f.razv(x, y, P[:, 2], u); t = f.ss((np.asarray(y) + 50) / 12.); m = t > 0
    if m.any(): q = P[m][:, ::-1]; G[m] = G[m] * (1 - t[m]) + _GL[0](q) * t[m]; R[m] = R[m] * (1 - t[m]) + _GL[1](q) * t[m]
    return G, R
sm = lambda P, c=0: LineString(P)
SIN = [LineString([(-47, -9), (-43, 4), (-23, 27), (-13, 50), (13, 50), (23, 27), (43, 4), (47, -9)])] 
RAMA = [Polygon([(50, 18), (63, 17), (69, 40), (69, 62), (58, 64), (49, 40)])]
NIZ = [LineString([(60, 63), (62, 78), (50, 86), (46, 100), (56, 112), (64, 112)])]
KRV = [LineString([(22, 31), (24, 50), (32, 60), (50, 50)]), LineString([(24, 50), (17, 68), (18, 97)])]
zerk = lambda L: [shapely.transform(q, lambda c: c * (-1, 1)) for q in L]
RAMA += zerk(RAMA); NIZ += zerk(NIZ); KRV += zerk(KRV)
# пальцы: середина x, полуширина, где кончается сзади (y); большой — внутри (x < 0)
PAL = [(-34.5, 15.2, 78, 137), (-6., 14.3, 86, 147), (19., 11.8, 81, 142), (44., 11., 65, 121)]; VERH = [50.5, 51.5, 49.5, 43.]            # x, полуширина, зад, кончик
def plan_(a, w, yb, yt):
    """след пальца сверху: подушечка и гранёный щиток за ней."""
    t = np.linspace(0, 2 * np.pi, 120); c, q = np.cos(t), np.sin(t); L = 1.0 * w; e = 2 / 3.4; B = Polygon(np.c_[a + w * np.sign(c) * np.abs(c) ** e, yt - L + L * np.sign(q) * np.abs(q) ** e]); m = yt - 1.35 * L
    return B, Polygon([(a - .70 * w, m), (a + .70 * w, m), (a + .85 * w, m - .50 * (m - yb)), (a + .80 * w, yb + .24 * (m - yb)), (a + .40 * w, yb), (a - .40 * w, yb), (a - .80 * w, yb + .24 * (m - yb)), (a - .85 * w, m - .50 * (m - yb))]).buffer(-3).buffer(3)
_px, _py = np.arange(-72, 72, .3), np.arange(45, 165, .3); _PX, _PY = np.meshgrid(_px, _py)
def _sd2(P): m = shapely.contains_xy(P, _PX, _PY); return RGI((_py, _px), ((EDT(m) - EDT(~m)) * .3).astype(np.float32), bounds_error=False, fill_value=-60.)
def chesh(s_, h, w=8.4, p=4.7, r=1.5):
    """Чешуя: s_ вбок, h вверх. Кончики смотрят вверх и отходят наружу, каждая нижняя лежит поверх верхней: печатается без опор."""
    s_, h = np.asarray(s_, float), np.asarray(h, float); o = np.zeros(np.broadcast(s_, h).shape); j0 = np.floor(h / p)
    for k_ in (0, 1): j = j0 - k_; t = (h - j * p) / (1.85 * p); ds = ((s_ / w + .5 * (j % 2)) % 1 - .5) * 2; m = (ds ** 2 + np.maximum(0, (t - .3) / .7) ** 2 < 1) & (t <= 1); o = np.maximum(o, np.where(m, r * (.15 + .85 * t) * (1 - .35 * ds ** 2), 0))
    return o
PLN = [plan_(*p) for p in PAL]; PB, PS = [_sd2(b) for b, _ in PLN], [_sd2(q) for _, q in PLN]; PU = _sd2(unary_union([q for p in PLN for q in p]).buffer(.9).buffer(-.9)); PZ = _sd2(unary_union([q for p in PLN for q in p]).buffer(4).buffer(-2.2))
def _dyr():
    L = []
    for a, w, yb, yt in PAL:
        m = yt - 1.5 * w; l = m - yb; el = lambda x, y, r1, r2: shapely.affinity.scale(Point(a + x * w, y).buffer(1, 24), r1 * w, r2 * w)
        L += [el(0, yt - .98 * w, .40, .35), Polygon([(a - .24 * w, yb + 6), (a + .24 * w, yb + 6), (a + .44 * w, yb + .34 * l), (a + .32 * w, yb + .46 * l), (a - .32 * w, yb + .46 * l), (a - .44 * w, yb + .34 * l)]).buffer(-1.8).buffer(1.8), el(-.36, yb + .76 * l, .29, .27), el(.38, yb + .72 * l, .25, .28)]
    return unary_union(L)
PD = _sd2(_dyr())
def palec(x, y, z, n):
    """тело пальца (+ внутри), дырки (+ внутри дырки), поле красной линии вокруг пальцев (+ на линии)."""
    q = np.c_[y, x]; o = np.full(len(x), -99.)
    for (a, w, yb, yt), b, s_, top in zip(PAL, PB, PS, VERH):
        near = np.abs(x - a) < w + 6
        if not near.any(): continue
        X, Y, N, Q = x[near], y[near], n[near], q[near]; L = 1.0 * w; yc = yt - L; z0 = 24.; dz = np.maximum(z - z0 + .22 * (Y - yc), 0) / (top - z0)
        B = (1 - (np.abs((X - a) / w) ** 2.9 + np.abs((Y - yc) / L) ** 2.9 + dz ** 2.9) ** (1 / 2.9)) * w                                   # подушечка: отвесная спереди, круглая сверху
        P_ = s_(Q); S_ = np.minimum(P_, (T + 6. - np.maximum(0, 2.2 - P_) - N) * .85)                                      # щиток: ровный верх, гранёный скос по краю
        v = 1.4 * np.logaddexp(np.clip(B, -40, 40) / 1.4, np.clip(S_, -40, 40) / 1.4); o[near] = np.maximum(o[near], v + chesh(X - a, z - Y + 300, 2 * w / 3.5, 6.4, 1.35) * f.ss((z - 31) / 4.) - .35)
    a, w, yb, yt = PAL[3]; L = w + 1.; yc = yt + 9 - L; top = 42.; dz = np.maximum(z - 24. + .22 * (y - yc), 0) / (top - 24.); o = np.maximum(o, np.minimum(1.25 - np.abs(x - 31.8 + .02 * (y - 120)), (1 - (np.abs(y - yc) / L) ** 3.4 - dz ** 3.4) * 6))      # красное ребро перед мизинцем
    u = PU(q); ln = 1.3 - np.abs(x - (31.8 - .02 * (y - 120)) ); return o, PD(q), np.maximum(np.where(y < np.where(x > 45, 100, 118), np.minimum(PZ(q), .9 - u), -9.), np.where((y > 100) & (y < 150), ln, -9.))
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
    import srisovka as q                                          # рисунок, снятый с картинки владельца
    cv = np.full(GG.shape, GR, np.uint8); cord = unary_union([p.buffer(2.7) for p in q.VOR + q.RAM + q.NIZ]); kr = unary_union([p.buffer(1.9) for p in q.KRA]); ob = unary_union([cord, kr])
    H = [p.buffer(-.9).buffer(1.5) for p in q.YAC]; 
    d = sd(unary_union(H)); C = sd(cord); R = sd(kr); d = np.minimum(d, -np.maximum(C, R) - .5); cv[sd(q.BEL) > 0] = WH
    for z in q.ZEL: cv[sd(z) > 0] = GR
    return d, C, R, cv
_d, _C, _R, _cv = karta(); LK = lambda A, **k: RGI((rx, gx), A, bounds_error=False, fill_value=-99, **k); LD, LC, LR, LV = LK(_d), LK(_C), LK(_R), RGI((rx, gx), _cv, method='nearest', bounds_error=False, fill_value=GR)
# ---------- подошва ----------
def _sled():
    q = unary_union([f.SDC.P.buffer(5.5)] + [shapely.affinity.scale(Point(a, yt - 18.5).buffer(1, 32), w + 4., 22.5) for a, w, _, yt in PAL] + [shapely.affinity.scale(Point(a, yb + 14).buffer(1, 32), w + 6., 22) for a, w, yb, _ in PAL]); return q.buffer(70, 64).buffer(-70, 64).simplify(.05)
SLED = Polygon(f.closed([tuple(p) for p in shapely.get_coordinates(_sled().exterior.segmentize(2.))[:-1]], 9.)[0]); _sr = shapely.get_coordinates(SLED.exterior.segmentize(.4))[:-1]; _st = cKDTree(_sr)
class Grid:
    def __init__(s, st, x0=-78., x1=78., y0=-152., y1=162.):
        s.st = st; s.x = np.arange(x0, x1, st); s.y = np.arange(y0, y1, st); s.X, s.Y = np.meshgrid(s.x, s.y); D, u = f.SDC(s.X, s.Y); s.D, s.u = D.astype(np.float32), u.astype(np.float32); s.zi = f.zin(s.Y).astype(np.float32); s.zt = f.zst(s.X, s.Y).astype(np.float32)
        q = np.c_[s.X.ravel(), s.Y.ravel()]; s.DO = np.where(shapely.contains_xy(SLED, q[:, 0], q[:, 1]), 1, -1).reshape(s.X.shape) * _st.query(q)[0].reshape(s.X.shape).astype(np.float32); s.lug = np.sin(2 * np.pi * (s.u + 0) / 13.); s.st_ = _stel(s)
        yy = s.Y; s.cl = np.full(D.shape, GR, np.uint8); s.cl[((yy > 8) & (yy < 82) & (np.abs(s.X) > 30)) | ((yy > -76) & (yy < -48))] = WH; s.cl[yy < -92] = RD
def _stel(s):
    P = yach(Polygon(f.C0[::12]).buffer(-3), 9.5, 2.8, 8, rnd=1.6); T_ = shapely.STRtree(P); q = shapely.points(s.X.ravel(), s.Y.ravel()); o = np.zeros(q.shape, bool); a = T_.query(q, predicate='within')[0]; o[a] = True; return GF(o.reshape(s.X.shape).astype(np.float32), .8)
NR = 26; PR = f.LC / NR; ZH = 5.                       # дырок по борту; высота зубьев снизу
def podoshva(g, z):
    """Как на картинке: гладкий борт с овальными дырками, ровная кромка, снизу отдельные зубья, под сводом стопы приподнято."""
    D, Y = g.D, g.Y; zt = g.zt + .5; t = np.clip(z / zt, 0, 1); zad = f.ss((-Y - 92) / 14.); svod = f.ss((Y + 46) / 12.) * f.ss((4 - Y) / 12.); niz = ZH * (1 - svod)
    De = g.DO + 1.6 * np.sin(np.pi * t ** .8) - .055 * np.maximum(0, ZH + 9 - z) ** 1.7 - svod * .75 * np.maximum(0, 12 - z); q = 3.; tp = zt - np.where(De < q, q - np.sqrt(np.clip(q * q - (q - np.clip(De, 0, q)) ** 2, 0, None)), 0)
    fv = -D.copy()
    if z > 12: m = (D > -.5) & (D < 26); fv[m] = f.inner(g.X[m], Y[m], z, D[m])
    S = np.minimum(np.minimum(De, tp - z), np.maximum(fv, g.zi - z)); S = np.minimum(S, z - niz); C = np.full(D.shape, GR, np.uint8)
    ph = ((g.u + PR * .5) % PR) - PR / 2; row = np.floor((g.u + PR * .5) / PR); a, b = ZH + 3.6 + 3 * svod, zt - 3.4; zc = (a + b) / 2 + 1.0 * np.sin(row * 2.4); hh = (b - a) / 2 * (.93 + .07 * np.sin(row * 1.7))
    h = (1 - ((np.abs(ph) / (PR * .355)) ** 2.3 + (np.abs(z - zc) / hh) ** 2.3) ** (1 / 2.3)) * np.minimum(hh, PR * .37); gl = np.maximum(D + 2.6, g.DO - 8.5); lip = 1.2 - np.hypot(np.maximum(h + 1.2, 0), np.maximum(1.2 - De, 0)); S = np.minimum(S, np.maximum(np.where(h > -1.2, np.minimum(-h, lip), 9.), gl))
    # зубья: толстые бруски через всю подошву, у края выступают наружу и заходят на борт
    if z < 19:
        P = 15.5; v = (Y + .5 * np.abs(g.X) + 310.) / P; gap = np.abs(((Y + .5 * np.abs(g.X) + 310.) % P) - P / 2); gap = P / 2 - np.abs(gap - P / 2) if 0 else gap; w = P / 2 - 1.55 - gap                                    # + в теле зуба
        nom = np.floor(v); top = 12.2 + 1.5 * np.sin(nom * 2.1) + 2.5 * zad; nos = f.ss((Y - 104) / 10.); wb = w + 20 * (nos > 0) * nos; top = top * (1 - nos) + 11. * nos; bok = np.minimum(np.minimum(g.DO + 2.6 - 1.2 * nos - .5 * np.maximum(0, 2.4 - z), wb - .10 * z), top - z - .45 * np.maximum(0, 2.2 - wb) - .5 * np.maximum(0, 2.5 - g.DO) * 0); vyr = np.minimum(1.3 - np.abs(((Y + .5 * np.abs(g.X) + 310.) % P) - P / 2 - 1.), np.minimum(6. - z, 1.4 - g.DO)); bok = np.where(nos > 0, bok, np.minimum(bok, -vyr)); bok = np.minimum(bok, 7. - g.DO)
        dno = np.minimum(np.minimum(g.DO - .5 - .5 * np.maximum(0, 2 - z), w), ZH + .8 - z); lug = np.maximum(bok, dno); lug = np.minimum(lug, np.where(svod > .25, -9., 9.)); m = lug > S; S = np.where(m, lug, S); C[(lug > -.4) & (Y < 104)] = RD
    return S, C
def layer(g, z):
    F, C = (podoshva(g, z) if z < 46 else (np.full(g.D.shape, -9., np.float32), np.zeros(g.D.shape, np.uint8))); F = F.astype(np.float32).copy()
    if z > 27:
        D = g.D; m = ((D > -22) | ((D > -45) & (g.Y > 55))) & (z > g.zt - 4)
        fv = f.inner(g.X[m], g.Y[m], z, D[m]); mm = np.zeros(D.shape, bool); mm[m] = (fv > -3) & ((fv < 34) | (g.Y[m] > 55)); m = mm
        if m.any():
            x, y, u = g.X[m], g.Y[m], g.u[m]; P = np.c_[x, y, np.full(len(x), z)]; n = chest(P); qe = f.qedge(y, z); dE = KR(P, 60.)[0]; dE = np.where(np.isfinite(dE), dE, 60.); q = np.where(qe > 0, 1, -1) * np.sqrt(np.maximum(dE ** 2 - (n - .6 * T) ** 2, 0)); G_, R_ = razv(x, y, z, u); A = np.c_[R_, G_ / SH]
            ip, dp, kl = palec(x, y, z, n); toe = (PU(np.c_[y, x]) > -.4) & (y > 52) & (kl < 0); fr = f.ss((q - 2) / 2.)
            hol, co, kr, cv = LD(A), LC(A), LR(A), LV(A).astype(np.uint8)
            hol = np.where(toe | ((y > 96) & (cv == GR)), dp, hol)                                   # у пальцев свои дырки
            zad = (R_ < -34); e = KR(P, 60.)[1]; Pp = KR.L / round(KR.L / 16.5); ph = (e % Pp) - Pp / 2; ph2 = ((e + Pp / 2) % Pp) - Pp / 2          # у пятки два ряда капель острым концом вверх: печатаются без опор
            kap = lambda p, c, hw, hh: np.minimum(hw * (1 - np.abs((q - c) / hh) ** 3) - np.abs(p), .72 * (hw + 1.6 - np.abs(p) - .9 * np.maximum(0, c + .5 - q)))
            ov = np.maximum(kap(ph, 11.6, 5.6, 5.6), np.where(z > g.zt[m] + 1.5, kap(ph2, 22., 5.2, 5.6), -9.)); ov = np.minimum(ov, q - 5.5)
            hol = np.where(zad, np.where(cv >= 0, np.where((y < -12), ov, np.maximum(np.minimum(hol, q - 6.5), -9.)), ov), np.minimum(hol, q - 6.5))
            kn = np.where(toe, -99., co); kl = np.where(y > 58, kl, -99.); krr = np.maximum(np.where(toe | (kl > -1.5), -99., kr), kl)
            dl = np.zeros(len(x)); dl = np.maximum(dl, 1.7 * np.clip(kn / .9, 0, 1) ** .5); dl = np.maximum(dl, 1.6 * np.clip(krr / .7, 0, 1) ** .5); dl = np.maximum(dl, 1.5 * (1 - f.ss((q - 4.6) / 1.6)))
            dl = np.where((dl < .01) & (y > 8), chesh(G_, 300 - R_, 7.6, 5., 1.2) * f.ss((-hol - 2.2) / 1.5) * f.ss((q - 7) / 2.), dl); TT = T + dl; w = np.minimum(np.minimum(n, TT - n), q); rr = 1.6; ed = q < 3; w = np.where(ed & (q > -.5), np.minimum(w, rr + .2 - np.hypot(np.maximum(rr + .2 - q, 0), np.maximum(rr - np.minimum(n, TT - n), 0))), w)
            s2 = -np.hypot(np.maximum(hol + 1.1, 0), np.maximum(1.1 - np.minimum(n, TT - n), 0)) + 1.1; w = np.where(hol > -1.1, np.minimum(np.minimum(w, -hol), s2), w); w = np.minimum(w, z - g.zt[m] + 5)
            tl = np.minimum(np.minimum(ip, np.where(n > 5, 9., n)), 9.); tl = np.where(dp > -1.5, np.minimum(tl, -dp), tl); tl = np.minimum(tl, z - g.zt[m] + 6); w = np.where(y > 52, np.maximum(w, tl), w)
            c = np.full(len(x), GR, np.uint8); c[(cv == WH) & ~toe & (y > 0)] = WH; c[toe] = GR; c[(kn > 0) & (n > .9)] = BL; c[(krr > 0) & (n > .9)] = RD; c[(ip > -.1) & (y > 52) & (kl <= 0)] = GR; c[(ip > -.1) & (n > T + 2.6) & (y < 118)] = GR; c[(kl > 0) & (n > .9) & ((n < T + 2.6) | ((y > 100) & (np.abs(x - 31.8) < 1.4)))] = RD
            old = F[m]; b = w > old; F[m] = np.where(b, w, old); cc = C[m]; cc[b] = c[b]; C[m] = cc
    return F, C
# ---------- ремешок (в надетом виде — для картинки; печатается отдельно, плоско) ----------
PIV = (57.5, -20., 55.); NAK = math.radians(27); BB = 90.
def _rem():
    t = np.linspace(0, math.pi, 1200); a = PIV[0] * np.sign(np.cos(t)) * np.abs(np.cos(t)) ** .8; b = BB * np.sin(t) ** .85; P = np.c_[a, b]; L = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; return P, L, cKDTree(P)
RP, RL, RT = _rem(); RW = 14.; LEN = RL[-1]
_rm = yach(box(0, -RW + 3., LEN - 140, RW - 2.8), 16.5, 2.7, 4, rnd=2.2); _rs = shapely.union_all(_rm)
def remen(X, Y, z):
    d = (0, -math.sin(NAK), math.cos(NAK)); m = (0, math.cos(NAK), math.sin(NAK)); y, zz = Y - PIV[1], z - PIV[2]; b = y * d[1] + zz * d[2]; w = y * m[1] + zz * m[2]; ok = (np.abs(w) < 18) & (b > -17); F = np.full(X.shape, -9., np.float32); C = np.zeros(X.shape, np.uint8)
    if not ok.any(): return F, C
    x, b, w = X[ok], b[ok], w[ok]; q, i = RT.query(np.c_[x, b]); l = np.minimum(RL[i], LEN - RL[i]); out = np.where(np.hypot(x, np.maximum(b, 0) * .6) > np.hypot(RP[i, 0], RP[i, 1] * .6), q, -q); hw = np.where(l < 27, 16. - .12 * l, np.where(l < 66, 12., RW - .8)); th = np.where(l < 27, 3.1, np.where(l < 66, 2.9, 2.1)); v = np.minimum(th - q, hw - np.abs(w))
    s = np.hypot(np.minimum(b, 0), w); v = np.where(b < 0, np.minimum(3. - np.abs(np.abs(x) - PIV[0]), 15.5 - s), v)                                               # круглый конец с кнопкой
    c = np.where(l < 27, RD, np.where(l < 66, BL, GR)).astype(np.uint8); k = np.hypot(b, w); ax = np.abs(x) - PIV[0]; kn = np.minimum(9.6 - k, 4.6 - np.abs(ax - .4)); v = np.maximum(np.where((k > 9.6) & (k < 11) & (ax > 1.4), np.minimum(v, 1.4 - ax), v), kn); c[kn > -.3] = RD
    dy = np.minimum(np.where(l < 45, 5 - np.abs(l - 38), 6.5 - np.abs(l - 54)), 6.6 - np.abs(w)); v = np.where((l > 30) & (l < 62), np.minimum(v, -dy), v); tr = np.minimum(3.6 - np.abs(l - 20), np.minimum(np.abs(w) - 1.4, 8.2 - np.abs(w))); v = np.where(l < 27, np.minimum(v, -tr), v)
    gz = l > 70; 
    if gz.any(): Q = shapely.points(RL[i][gz] - 70, w[gz]); dd = shapely.distance(_rs, Q); v[gz] = np.minimum(v[gz], np.where(dd > 0, dd, -.8))
    F[ok] = v; C[ok] = c; return F, C
def sloi(g, z, rem=True):
    F, C = layer(g, z) if z < 108 else (np.full(g.D.shape, -9., np.float32), np.zeros(g.D.shape, np.uint8))
    if rem and z > 40: a, c = remen(g.X, g.Y, z); b = a > F; F = np.where(b, a, F); C = np.where(b & (a > -1.2), c, C)
    return F, C
