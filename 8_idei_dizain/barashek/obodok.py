"""ВНИМАНИЕ: замки в forma.py с 23.12 короче (рог 13,2 мм вместо 20) — файл с шерстью перед печатью сделать и проверить заново, старый к новым рогам не подходит.
Файл 1: белый PETG + розовый PETG (2 слоя внутри ушек) — ободок и два ушка, техника «барашек»: нить на каждом слое идёт петлями наружу.
Дуга внутри: две нити + зигзаг + две нити, гладкая к голове. python3 obodok.py → Barashek_1_obodok_ushki_belyi_rozovyi_PETG.gcode"""
import math, sys, numpy as np
from shapely.geometry import Polygon, LineString, Point, box
from shapely.ops import unary_union
from shapely import affinity
from puti import *; from forma import *; from roga import Rog
mat('PETG'); TB, TR = 2, 1                                  # белый — головка 3, розовый — головка 2
H = .3; PW = 3.7; WL = .45                                  # слой, шаг петель, ширина нити петли
_a = np.array([(-.5, 0), (-.31, .04), (-.18, .2), (-.25, .47), (-.40, .73), (-.31, .93), (0, 1.0)]); _a = np.vstack([_a, (_a[:-1] * (-1, 1))[::-1]])
PET = spl(_a * (3.4, 5.5), .75) / (3.4, 5.5)                # одна петля «омега»: вдоль (доля шага), наружу (доля длины)
rs = np.random.RandomState(7); _G = rs.rand(6, 64, 64) * 2 - 1
def shum(u, v, c=0):
    """Гладкий шум −1..1: пряди шерсти."""
    u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float)); i, j = np.floor(u).astype(int), np.floor(v).astype(int); a, b = u - i, v - j; a = a * a * (3 - 2 * a); b = b * b * (3 - 2 * b); g = lambda x, y: _G[c, x % 64, y % 64]
    return (g(i, j) * (1 - a) + g(i + 1, j) * a) * (1 - b) + (g(i, j + 1) * (1 - a) + g(i + 1, j + 1) * a) * b
def petli(K, q0, q1, b, l, k, z, closed=False, seed=0, pw=PW):
    """Ряд петель вдоль кривой K от q0 до q1: b(q) — откуда растёт петля, l(q) — длина."""
    n = max(1, int(round((q1 - q0) / pw))); p = (q1 - q0) / n; c = q0 + (np.arange(n + (0 if closed else 1)) + (.5 if k % 2 == 0 or closed else 0.)) * p + (p * .5 * (k % 2) if closed else 0.)
    if n == 1 and not closed: c = np.array([(q0 + q1) / 2])
    elif not closed: c = c[(c > q0 + .45 * p) & (c < q1 - .45 * p)] if k % 2 == 0 else np.r_[q0 + .38 * p, c[(c > q0 + .7 * p) & (c < q1 - .7 * p)], q1 - .38 * p]          # крайние петли — в каждом слое друг на друге
    if len(c) == 0: return None
    ln = 1.25 * np.sin(2 * math.pi * (z / 11. + 1.1 * shum(c / 13., z / 40., 2 + seed)))          # пряди волной
    A = (c[:, None] + PET[None, :, 0] * p + ln[:, None] * PET[None, :, 1] ** 1.5); r = PET[:, 1][None] * l(c)[:, None] + b(c)[:, None]
    A, r = A.ravel(), r.ravel()
    if closed: A = np.mod(A, K.L)
    else: A = np.clip(A, 0, K.L)
    P = K(A, r); return np.vstack([P, P[:1]]) if closed else P
def komki(W_, H_, c, seed, r=(5.6, 7.2), A=(2.5, 3.8), wrap=False):
    """Комки шерсти: случайные бугры-параболы на развёртке W_×H_. -> функция высоты (u, v)"""
    from scipy.spatial import cKDTree
    g = np.random.RandomState(seed); P = []; nv = max(1, int(round(H_ / (c * .87))))
    for j in range(-1, nv + 2):
        for i in range(-1, int(W_ / c) + 2): P.append(((i + .5 * (j % 2)) * c + g.uniform(-.28, .28) * c, j * H_ / nv + g.uniform(-.25, .25) * c, g.uniform(*r), g.uniform(*A)))
    P = np.array(P); t = cKDTree(P[:, :2])
    def f(u, v):
        d, i = t.query(np.c_[np.ravel(u), np.ravel(v)], k=6); return np.max(P[i, 3] * (1 - (d / P[i, 2]) ** 2), axis=1).clip(0).reshape(np.shape(u))
    return f
# ---------- ободок ----------
ROGA = [Rog(sd, (0, 0)) for sd in (-1, 1)]
def siluet(R): return unary_union([p for z in np.arange(1., 34., 3.) for p in R.sech(z)]).buffer(.05).buffer(-.05)
class Uho:
    """Ушко: местные точки сняты с картинки (левое, зрителю), корень режется по лицу площадки; спина на столе."""
    KU = .12
    KON = [(700, 62), (560, 42), (400, 60), (250, 108), (100, 150), (45, 185), (28, 222), (45, 290), (115, 375), (250, 448), (400, 470), (530, 430), (625, 345), (700, 262)]
    MIN = [(92, 250), (180, 232), (280, 256), (380, 296), (470, 324), (612, 318), (565, 368), (480, 407), (400, 424), (300, 421), (200, 384), (130, 326)]
    def __init__(s, side, sdv=(0, 0)):
        s.f = f = Rama(UGU * side); s.side = side; s.sdv = np.array(sdv, float); m = -1 if side > 0 else 1
        g = lambda L: np.array([((x - 690) * s.KU * USHI * m, -(y - 158) * s.KU * USHI) for x, y in L]) + f.c          # левое ушко: кончик влево
        K_ = g(s.KON)
        if USHI < 1: K_[[0, -1], 1] = f.c[1] + (K_[[0, -1], 1] - f.c[1]) / USHI; K_[[0, -1], 0] = f.c[0] + 3.2 * m; K_[1, 1] = f.c[1] + (K_[1, 1] - f.c[1]) / USHI * .85          # у маленького ушка корень остаётся во всю площадку замка
        ko = spl(K_, 1.); s.cut = f.poly([(-60, 0), (60, 0), (60, 120), (-60, 120)]); s.kon = Polygon(ko).buffer(0).intersection(s.cut); s.pink = Polygon(spl(g(s.MIN), 1., True)).buffer(0).intersection(s.kon.buffer(-5.2))
        if USHI < 1: s.pink = max(parts(s.pink.intersection(f.poly([(-60, 8.5), (60, 8.5), (60, 120), (-60, 120)])).buffer(-1.5).buffer(1.5)), key=lambda a: a.area)          # розовое не ближе 8,5 мм к замку
        x0 = f.c[0]; up = Polygon(np.vstack([spl(g(s.MIN[:6] + [(760, 320)]), 1.), g([(760, -200), (-200, -200), (-200, 262)])])).buffer(0); s.flap0 = s.kon.intersection(up); s.rim0 = s.kon.difference(up).difference(s.pink)
        w = 9.5 if USHI >= 1 else 7.6; s.root = f.poly([(-w, 0), (w, 0), (w, 7), (-w, 7)]).intersection(s.kon); t = g([(515, 470)])[0]; s.tab = LineString([t + (0, 5), t + (0, -1.6)]).buffer(3.9); s.hol = Point(*(t + (0, -1.4))).buffer(2.2); s.bell = t + (0, -1.4)
        if not SERGI: s.tab = s.hol = Polygon()
        s._pole()
    def _pole(s):
        """Высота шерсти ушка на сетке: клапан и нижний валик, комками."""
        from scipy.ndimage import distance_transform_edt as E; import shapely
        s.F1 = s.flap0.buffer(3.4).intersection(s.kon); s.R1 = s.kon.difference(s.F1.buffer(.2)).difference(s.pink); x0, y0, x1, y1 = s.kon.buffer(3).bounds; s.gx = np.arange(x0, x1, .4); s.gy = np.arange(y0, y1, .4); X, Y = np.meshgrid(s.gx, s.gy); hk = komki(x1 - x0, y1 - y0, 8.8, 11, (5., 6.6), (2.4, 3.6)); h = hk(X - x0, Y - y0); s.V = np.full(X.shape, -9.)
        ext = unary_union([s.F1, s.f.poly([(-13, -20), (13, -20), (13, 1), (-13, 1)])])          # у корня не скругляем
        for g, z0, a, b, hh in ((ext, 4.6, 5.4, 9.5, .8), (s.R1, 1.2, 2.9, 3.4, .45)): m = shapely.contains_xy(g, X, Y); d = E(m) * .4; t = np.clip(d / b, 0, 1); s.V = np.where(m, np.maximum(s.V, z0 + a * np.sqrt(1 - (1 - t) ** 2) + hh * h * np.clip(d / 4., .25, 1)), s.V)
        d = E(~shapely.contains_xy(s.root.buffer(.5), X, Y)) * .4; s.V = np.where(s.V > 0, np.maximum(s.V, 11.5 + .45 * h - np.clip(d - 1., 0, None) ** 1.2), s.V)          # корень с язычком под шерстью
        s.ZT = s.top = round(math.floor(s.V.max() / H) * H, 3)
    def kont(s, z):
        from skimage.measure import find_contours
        V = np.pad(s.V, 1, constant_values=-9.); P = [Polygon(np.c_[np.interp(c[:, 1] - 1, np.arange(len(s.gx)), s.gx), np.interp(c[:, 0] - 1, np.arange(len(s.gy)), s.gy)]).buffer(0) for c in find_contours(V, z) if len(c) > 8]; g = Polygon()
        for p in sorted(P, key=lambda p: -p.area): g = g.symmetric_difference(p)
        return g.buffer(-.15).buffer(.15).simplify(.05).intersection(s.kon)
    def sech(s, z):
        ko = s.kon.buffer(-max(0., 1.8 - z)) if z < 1.8 else s.kon
        if z < 1.21: return parts(ko.difference(s.pink.buffer(1.5)) if z > .61 else ko)
        g = s.kont(z); e = min(.95 * (z - 1.2), 3.4); fl = g.intersection(s.F1).intersection(s.flap0.buffer(e)) if e < 3.4 else g.intersection(s.F1); gr = max(0., 1. - .7 * (z - 1.2))
        return [p for p in parts(fl) + parts(g.intersection(s.R1 if gr <= 0 else s.R1.difference(s.pink.buffer(gr)))) if p.area > 1.6]
SIL_U = {sd: Uho(sd).kon for sd in (-1, 1)}
ZAPR = unary_union([siluet(r) for r in ROGA] + list(SIL_U.values())).buffer(.6)
qq = np.arange(0, OUT.L + .3, .3)
def _luch():
    p, n = OUT.at(qq); R = np.full(len(qq), 30.)
    for i in range(len(qq)):
        g = LineString([p[i] + n[i] * .2, p[i] + n[i] * 26]).intersection(ZAPR)
        if not g.is_empty: R[i] = max(.2, Point(*p[i]).distance(g) - .25)
    from scipy.ndimage import minimum_filter1d, gaussian_filter1d as G; return np.minimum(G(minimum_filter1d(R, 21), 2.), minimum_filter1d(R, 17))
RMAX = _luch(); rmax = lambda q: np.interp(q, qq, RMAX)
ZAM = [(Rama(sd * 34.), 0., HRO, ZBR) for sd in (-1, 1)] + [(Rama(sd * UGU), E0, HUA, ZBU) for sd in (-1, 1)]
ZC_ = 22.8                                                  # высота самой дуги; спереди её накрывает шерсть
class Sherst:
    """Шерсть вдоль дуги: докуда достают петли (R) и откуда растут (B) — по местам q и слоям."""
    RO, ZF, Q = 12.6, 22.4, .5
    def __init__(s):
        s.q = q = np.arange(0, OUT.L + s.Q, s.Q); d = np.minimum(q, OUT.L - q); tf = np.clip((d - 2.) / 22., 0, 1); tf = tf * tf * (3 - 2 * tf); tl = np.clip(.1 + d / 9., 0, 1); ro = 1.2 + (s.RO - 1.2) * tf; hk = komki(OUT.L, 46., 9.4, 5)
        w = np.arange(0, 46., .5); n = round((s.ZF + 4.2) / H); s.n = n; s.R = np.full((n, len(q)), -9.)
        for i in range(len(q)):                              # сечение: перёд → скругление → бок → скос к столу
            r0 = ro[i]; c = min(8.5, r0 + 1.); P = [(-2.6, s.ZF)] + [(r0 - c + c * math.sin(a), s.ZF - c + c * math.cos(a)) for a in np.linspace(0, math.pi / 2, 10)] + [(r0, min(s.ZF - c, r0 * .95 + .5)), (.6, .3), (.6, -.6)]
            P = np.array(P); L = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; m = w[w <= L[-1]]; X = np.c_[np.interp(m, L, P[:, 0]), np.interp(m, L, P[:, 1])]; T = np.gradient(X, axis=0); T /= np.hypot(*T.T)[:, None] + 1e-9; N = np.c_[-T[:, 1], T[:, 0]]
            Y = X + N * ((hk(np.full(len(m), q[i]), m) - .4) * (.35 + .65 * tl[i]))[:, None]
            for a, b in zip(Y[:-1], Y[1:]):
                z0, z1 = sorted((a[1], b[1])); k0, k1 = max(0, math.ceil(z0 / H - 1 - 1e-6)), min(n - 1, math.floor(z1 / H - 1 + 1e-6))
                for k in range(k0, k1 + 1): t = ((k + 1) * H - a[1]) / (b[1] - a[1]) if abs(b[1] - a[1]) > 1e-9 else 1.; s.R[k, i] = max(s.R[k, i], a[0] + t * (b[0] - a[0]))
        from scipy.ndimage import maximum_filter1d as MX, gaussian_filter1d as G
        m = rmax(q); s.R = np.minimum(s.R, m[None]); s.R[0] = np.maximum(s.R[0], np.minimum(4.6 * tl, m))
        for i in range(1, len(q)): s.R[:, i] = np.minimum(s.R[:, i], np.maximum(s.R[:, i - 1], 1.) + 1.6 * s.Q)          # у рогов и ушек шерсть поднимается скатом, без ступеньки
        for i in range(len(q) - 2, -1, -1): s.R[:, i] = np.minimum(s.R[:, i], np.maximum(s.R[:, i + 1], 1.) + 1.6 * s.Q)
        for k in range(1, n): s.R[k] = np.minimum(s.R[k], MX(s.R[k - 1], 3) + .31)          # нависание не круче 46°
        lo = np.where((np.arange(n)[:, None] + 1) * H > ZC_ + .05, -3.1 + 0 * q, .3 + 0 * q); s.B = np.maximum(s.R - 4.4 * (.45 + .55 * tl), lo); s.est = s.R > lo + .9
        for k in range(n): s.B[k] = np.minimum(s.B[k], np.maximum(lo[k], np.where(s.est[min(n - 1, k + 3)], s.R[min(n - 1, k + 3)], -9.) - 1.3)) if k + 3 < n else np.minimum(s.B[k], lo[k] + 0 * q)
        for k in range(n - 2, -1, -1): s.B[k] = np.maximum(np.minimum(s.B[k], np.where(s.est[k + 1], s.B[k + 1] + .4, 99.)), lo[k])
        s.B = np.minimum(s.B, s.R - .5)
    def slo(s, k): return lambda q: np.interp(q, s.q, s.B[k]), lambda q: np.interp(q, s.q, s.R[k] - s.B[k])
    def kuski(s, k, a, b):
        """Непрерывные участки шерсти слоя k между a и b."""
        m = (s.q > a) & (s.q < b) & s.est[k]; i = np.where(m)[0]
        return [(s.q[r[0]], s.q[r[-1]]) for r in np.split(i, np.where(np.diff(i) > 1)[0] + 1) if len(r) > 5] if len(i) else []
SH = Sherst(); SH.n = max(k for k in range(SH.n) if SH.kuski(k, 0., OUT.L)) + 1          # без пустых слоёв сверху
class Obodok:
    top = SH.n * H
    def __init__(s, sdv): s.sdv = np.array(sdv, float)
    def sloi(s, o, z, k):
        D = s.sdv; V = lambda v: 24 if k == 0 else v; solid = k < 4 or z > ZC_ - 1.25; ex = lambda P, w, v, wipe=0.: o.ext(P + D, w, V(v), wipe=wipe)
        sh = HB / 8 if solid else .5
        for g_ in ([sh * (i + .5) for i in (3, 2, 1, 0)] if solid else (.75, .25)) if z <= ZC_ + .05 else ():
            for P, e in rings(DUGA, g_): i = nach_(P, IN.P[0]); ex(np.vstack([roll(P, i), P[i:i + 1]]), sh, 75 if g_ > .3 else 50, 2. if g_ < .3 else 0.)
        if not solid and z <= ZC_: n = int(IN.L / 2.6); a = np.linspace(1.2, IN.L - 1.2, n); ex(IN(a, HB / 2 + (HB / 2 - .98) * np.where(np.arange(n) % 2, 1, -1)), .45, 70)
        cut = []                                            # площадки замков
        for f, z0, Hz, zb in ZAM:
            zt = z0 + Hz + .3
            if z > zt + 1.2: continue
            pl = f.poly([(-PLW, -PLH - 3), (PLW, -PLH - 3), (PLW, -.15), (-PLW, -.15)]).difference(DUGA.buffer(-.03)); pl = max(parts(pl), key=lambda a: f.c @ f.n * 0 + a.area); pz = paz(z, z0, Hz, zb) if z <= zt else None; g = pl.difference(Polygon(f.xy(np.array(pz.exterior.coords)))) if pz is not None else pl
            cut.append((f.q - PLW - .35, f.q + PLW + .35))
            for p in parts(g):
                for P, e in rings(p, .25): i = nach_(P, f.c - f.n * 9); ex(np.vstack([roll(P, i), P[i:i + 1]]), .5, 45)
                for q, w in core(p.buffer(-.48), math.degrees(math.atan2(f.t[1], f.t[0])) + (45 if k % 2 else -45)): ex(q, w, 60)
        cut.sort(); E = [0.] + [x for c in cut for x in c] + [OUT.L]; seg = [(E[i], E[i + 1]) for i in range(0, len(E), 2)]; seg = seg[::-1] if k % 2 else seg
        seg = [x for a, b in seg for x in (SH.kuski(k, a, b)[::-1] if k % 2 else SH.kuski(k, a, b))]
        for a, b in seg:
            bz, lz = SH.slo(k); n0 = 5.4; m = np.arange(math.ceil((a + 1) / n0), math.floor((b - 1) / n0) + 1); t = m * n0; bb = bz(t); ok = (bb > 1.3) & (z < ZC_); runs = np.split(np.arange(len(t)), np.where(np.diff(ok.astype(int)) != 0)[0] + 1) if len(t) else []
            for r in runs:                                  # распорки от дуги к петлям
                if len(r) > 1 and ok[r[0]]: q = OUT(t[r], np.where(m[r] % 2 == 0, -.05, bb[r] + .35)); ex(q[::-1] if k % 2 else q, .45, 75)
            P = petli(OUT, a, b, bz, lz, k, z)
            if P is not None: ex(P[::-1] if k % 2 == 0 else P, WL, 60, 2.)
            q = np.arange(a + .6, b - .5, .6)               # длинные петли прошиты поперёк ниткой: верхним есть на что лечь; снаружи не видно
            for fr in (.36, .7):
                r = bz(q) + lz(q) * fr; ok = (lz(q) > 4.7) & (np.interp(q, SH.q, SH.R[min(k + 1, SH.n - 1)]) > r + 1.) & (k + 2 < SH.n); i = np.where(ok)[0]
                for g in np.split(i, np.where(np.diff(i) > 1)[0] + 1) if len(i) else []:
                    if len(g) > 4: ex(OUT(q[g], r[g]), .42, 70, 1.)
def nach_(P, c): return int(((P - c) ** 2).sum(1).argmin())
def uho_sloi(s, o, z, k, tool):
    """Слой ушка нужной головкой."""
    D = s.sdv; V = lambda v: 24 if k == 0 else v; ex = lambda P, w, v, wipe=0.: o.ext(P + D, w, V(v), wipe=wipe); PZ = 1 < k < 4
    if tool == TR:
        if PZ:
            g = s.pink.buffer(1.45).intersection(s.kon.buffer(-1.6)).difference(s.tab.buffer(.05))
            for p in parts(g):
                for P, e in rings(p, .25): ex(np.vstack([P, P[:1]]), .5, 35)
                for q, w in core(p.buffer(-.48), -14 * s.side if k == 3 else 60): ex(q, w, 45)
        return
    y, sl = yazyk(z, HUA, ZBU); f = s.f; sol = s.root if z < HUA + .3 else Polygon()
    if y is not None: sol = unary_union([sol, Polygon(f.xy(np.array(y.exterior.coords))).buffer(.01)])
    if y is not None and sl is not None: sol = sol.difference(Polygon(f.xy(np.array(sl.exterior.coords))))
    if z < 2.11: sol = unary_union([sol, s.tab.difference(s.hol)])
    for p in parts(sol):                                    # гладкое: язычок с корнем, петелька для бубенчика
        for P, e in rings(p, .25): i = nach_(P, s.kon.centroid.coords[0]); ex(np.vstack([roll(P, i), P[i:i + 1]]), .45 if y is not None else .5, 40)
        for q, w in core(p.buffer(-.46), math.degrees(math.atan2(f.n[1], f.n[0])) if y is not None and p.area > 60 else 45): ex(q, w, 55)
    for p in [a for q in s.sech(z) for a in parts(q.difference(sol.buffer(.12))) if a.area > 1.2 and not a.buffer(-.2).is_empty]: kusok(s, p, sol, z, k, ex)
def kusok(s, p, sol, z, k, ex):
    """Кусок шерсти ушка p: кольцо-основа и петли наружу; где узко — петли короче, совсем узко — завиток кольцами. Пустых мест не остаётся, следующему слою есть на что лечь."""
    f = s.f; rest = p; ns = sol.buffer(1.) if not sol.is_empty else None; busy = Polygon(); nad = unary_union(s.sech(z + 3 * H)).buffer(-1.6) if z > 1.2 and z + 3 * H <= s.ZT else Polygon(); gz = unary_union([p.buffer(1.1), p]).intersection(s.cut).difference(sol.buffer(.2)) if z > .5 else p
    for w0 in (2.9 if z > 1.5 else 2.2, 2.2, 1.6, 1.15):
        if rest.area < 1.5: break
        inn = rest.buffer(-w0)
        if not sol.is_empty: inn = unary_union([inn, unary_union([rest, sol.buffer(.3)]).buffer(-w0).intersection(rest.buffer(-.22))]).buffer(-.05).buffer(.05)
        A = [a for a in parts(inn) if a.length > 7. and a.area > .25]
        if not A: continue
        own = unary_union(A).buffer(w0 + .15)
        for a in A:
            gr = max(parts(gz.intersection(a.buffer(w0 + 1.)).difference(busy)) or [p], key=lambda q: q.intersection(a).area)
            for j, rg in enumerate([a.exterior] + list(a.interiors)):
                if rg.length < 6: continue
                P = np.array(rg.coords)[:-1]; P = P[::-1] if Polygon(P).exterior.is_ccw else P; P = P[::-1] if j else P                     # нормаль наружу куска
                i = nach_(P, f.c); P = roll(P, i); K = Kriv(dense(np.vstack([P, P[:1]]), .5)); fr = lambda q: np.clip(np.abs((K(q, 0.) - f.c) @ f.n) / 9. - .25, .12, 1.)
                ln = lambda q: (1. if ns is None else np.array([0. if ns.contains(Point(*x)) else 1. for x in K(q, 0.)])) * np.clip((w0 - .22) * (1 + (.22 * shum(q / 7., z / 6., 3) + .06) * fr(q) * (z > .5)), .5, 9); Q = petli(K, 0., K.L, lambda q: np.zeros(len(q)), ln, k, z, closed=True, seed=1)
                if not gr.buffer(.05).covers(LineString(Q)): Q = np.array([q if gr.contains(Point(*q)) else np.array(gr.exterior.interpolate(gr.exterior.project(Point(*q))).coords[0]) for q in Q])
                ex(Q, WL, 50, 2.); ex(np.vstack([P, P[:1]]), .45, 60)
            zz = a.buffer(-.25)
            if zz.is_empty: continue
            if k < 2:
                for q, w in core(zz, -14 * s.side if k % 2 else 76): ex(q, w, 60)
            else:                                           # под открытыми местами — сплошной слой поперёк распорок, внутри — редкие распорки
                kr = zz.difference(nad).buffer(-.2).buffer(.2)
                for q, w in core(kr, (60 if k % 2 else -30) * s.side) if kr.area > .8 else []: ex(q, w, 55)
                for g in parts(zz.difference(kr.buffer(-.4))):
                    if g.area > 6:
                        for q in infill(g, 3.6, (60 if k % 2 else -30) * s.side, 1., .5): ex(q, .45, 70)
        busy = unary_union([busy, unary_union(A).buffer(w0 - .25)]); rest = rest.difference(own).buffer(-.12).buffer(.12)
    for a in parts(rest.buffer(-.02)):                      # остатки уже 2,3 мм: завиток
        if a.area < .5: continue
        R_ = rings(a, .24)
        for g_ in (.24, .7, 1.16):
            for P, e in rings(a, g_): ex(np.vstack([P, P[:1]]), .45, 35)
        if not R_:
            for q in thin(a, .45): ex(q, .45, 35)
MESTO = [(128 + 41., 128 + 27.), (128 - 41., 128 - 32.)]                # где на столе стоит ушко (середина его замка): внутри дуги
def main(fn='Barashek_1_obodok_ushki_belyi_rozovyi_PETG.gcode'):
    ob = Obodok((128., 128.)); uh = [Uho(-1), Uho(1)]
    uh[0].sdv = np.array(MESTO[0]) - uh[0].f.c; uh[1].sdv = np.array(MESTO[1]) - uh[1].f.c
    o = Out(TB); n = SH.n
    for k in range(n):
        z = round((k + 1) * H, 4); o.layer(z, H); o.blow(0 if k < 3 else 60)
        if k == 3: [uho_sloi(u, o, z, k, TR) for u in uh]
        if k == 3: smena(o, TB, 1)
        for u in uh:
            if z <= u.ZT + .01: uho_sloi(u, o, z, k, TB)
        ob.sloi(o, z, k)
        if k == 2: smena(o, TR, 0); [uho_sloi(u, o, z, k, TR) for u in uh]
    import vremya; what = 'sheep costume: headband and ears, looped wool'; slot = 'slot2 pink PETG, slot3 white PETG'
    finish(o, fn, slot, 0, what); T, tc = vremya.est(fn); sec = int(sum(T.values()) + tc * 10); g = finish(o, fn, slot, sec, what); print(fn, 'слоёв', n, 'время %d ч %02d мин' % (sec // 3600, sec % 3600 // 60), 'вес', [round(x, 1) for x in g], 'смен', tc)
def smena(o, t, j):
    """Смена головки с прочисткой линией на столе справа."""
    import puti as Q; o.retract(1.4); o.kept[o.T] = o.ret; o.off[o.T] = o.t; o.zto(o.top + 2.)
    o.w('M104 S%d T%d' % (Q.IDLE, o.T)); i0 = len(o.ev) - 1; o.w('T%d' % t, 6.); o.w('M109 S%d T%d' % (Q.TEMP, t), 1.); o.chg.append((i0, len(o.ev) - 2, o.T, t)); o.T = t; o.f = 0; o.ret = o.kept.get(t, 0.); o.blow(o.fan, True)
    if t not in o.used: o.used.add(t); o.w('SET_PRESSURE_ADVANCE ADVANCE=%.4f' % Q.PA)
    zl, h = o.zl, o.h; x = 236. + 3.2 * j; o.zl, o.h = .28, .28; o.go(x, 190., True); o.w('G1 E%.1f F250' % (6. if j == 0 else 3.), 1.5); o.vol[t] += 14; o.f = 0; o.ext([(x, 190), (x, 120), (x + 1.1, 120), (x + 1.1, 180)], .5, 20, wipe=6.); o.retract(); o.zto(zl + 1.); o.zl, o.h = zl, h
if __name__ == '__main__': main()
