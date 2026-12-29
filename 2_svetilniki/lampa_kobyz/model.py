"""Лампа «Кобыз» 38 см по картинке владельца (лист №2): размеры сняты с пикселей листа × M. python3 model.py — вес частей.
korpus — восьмёрка, печатается ЛИЦОМ ВНИЗ: окна, струны и нижняя пластина без опор; концы — винты со срезанными боками (RS 23, полутолщина 19).
osnova — подставка, печатается верхом вниз, снизу крышка на резьбе; abazhur — звёздное плетение со спицами и втулкой на резьбе."""
import math, sys, os, numpy as np
from scipy.interpolate import PchipInterpolator as PI
from shapely.geometry import Polygon, Point, LineString, box
from shapely.ops import unary_union
M, YB, YV = 1.795, 218., 88.; PI2 = 2 * math.pi; W = .45; LH = .3       # мм в пикселе; строки листа: верх подставки, плечико под абажуром
D = 38.4; PD = D / 2; RS, VR = 23., 11.7; HK = (YB - YV) * M              # толщина корпуса, резьба, высота корпуса между плечиками
_y = [88, 89.2, 90.5, 93, 96, 99, 102, 105, 108, 111, 114, 117, 120, 123, 126, 129, 132, 135, 138, 141, 144, 147, 150, 153, 156, 159, 162, 165, 168, 171, 174, 177, 180, 183, 186, 189, 192, 195, 198, 201, 204, 207, 210, 213, 216, 218]
_w = [13.7, 13.5, 11.8, 10.2, 10.4, 12.4, 15.8, 20.2, 24.2, 27, 29, 30.6, 31.5, 32, 32, 31.6, 30.7, 29.4, 28, 26.4, 25, 24.3, 24.2, 24.7, 25.9, 27.7, 30, 32.4, 34.7, 36.7, 38.3, 39.6, 40.5, 41, 41.2, 41.1, 40.7, 40.1, 39.1, 37.7, 35.9, 33.6, 30.9, 28, 25.4, 24.4]
SH = PI((YB - np.array(_y[::-1], float)) * M, np.array(_w[::-1]) * M)      # полуширина снаружи по высоте a (0 — подставка)
def px(P_): P_ = np.array(P_, float); return PI((YB - P_[::-1, 0]) * M, P_[::-1, 1] * M)
VST = px([(88, 13.7), (92, 10.2), (99, 12.), (104, 11.5), (108, 9), (112, 7.6), (126, 7), (135, 7.5), (147, 8.3), (160, 8.6), (183, 9.7), (200, 9.6), (212, 10), (218, 10)])      # отступ передней кромки от силуэта
def mnog(P_, c=554.): P_ = np.array(P_, float); t = np.r_[0, np.cumsum(np.hypot(*np.diff(P_, axis=0).T))]; f = PI(t, P_); q = f(np.linspace(0, t[-1], 160)); x, a = (c - q[:, 0]) / 12 * M, (YB - 86 - q[:, 1] / 12) * M; return Polygon(np.vstack([np.c_[x, a], np.c_[-x[::-1], a[::-1]]])).buffer(0)
KR = mnog([(554, 213), (480, 219), (420, 240), (340, 300), (280, 370), (252, 450), (262, 530), (292, 610), (335, 690), (356, 760), (346, 830), (310, 900), (230, 1010), (190, 1120), (184, 1220), (218, 1340), (290, 1440), (400, 1518), (480, 1540), (554, 1546)])      # кромка (снято с картинки, увеличение 12)
OK1 = mnog([(554, 268), (512, 272), (470, 285), (390, 335), (335, 405), (318, 480), (335, 570), (385, 645), (460, 705), (554, 726)]); OK2 = mnog([(554, 850), (515, 854), (480, 868), (390, 950), (310, 1060), (270, 1180), (290, 1280), (350, 1360), (440, 1408), (554, 1420)])
OKNA = unary_union([OK1, OK2]); A_ = np.linspace(0, HK, 420)
from scipy.ndimage import distance_transform_edt as edt, gaussian_filter
import contourpy, shapely
def ryad(P_): P_ = np.array(P_, float); return PI((YB - 86 - P_[::-1, 0] / 12) * M, P_[::-1, 1])      # строка увеличенной картинки -> высота
# рама меняется плавно: толщина (высота кромки над столом) — шея полная, верхняя восьмёрка тоньше, талия самая тонкая, живот самый полный
ZR = ryad([(24, 38.4), (150, 38.4), (235, 38.2), (330, 35.5), (480, 33), (640, 30), (790, 28.5), (930, 31), (1080, 37), (1240, 42), (1360, 42), (1470, 40.6), (1550, 39), (1584, 38.4)]); DM = 42.
# ширина ленты плетения спереди: у плечика сходит на остриё, на талии узкая, на животе широкая
_kx, _ky = np.array(KR.exterior.coords).T; _r = [y for y in (330, 400, 480, 560, 640, 720, 800, 880, 960, 1040, 1120, 1200, 1280, 1360, 1430)]
def _polu(y): a = (YB - 86 - y / 12) * M; return KR.intersection(box(0, a - .3, 99, a + .3)).bounds[2]
BL = ryad([(24, 3.5), (150, 3.5), (200, 4.), (250, 8.)] + [(y, float(SH((YB - 86 - y / 12) * M)) - _polu(y)) for y in _r] + [(1510, 19.), (1555, 14.), (1584, 10.)]); PLET = ryad([(24, 0), (190, 0), (270, 1), (1500, 1), (1575, 0), (1584, 0)])
_a = np.linspace(0, HK, 900); _w = SH(_a); _b = BL(_a); _h = ZR(_a) - PD; LAM = math.pi / 2 * np.sqrt((_b ** 2 + _h ** 2) / 2); NC = 2.2; FI = np.r_[0, np.cumsum(np.hypot(np.diff(_a), np.diff(_w)) / (1.15 * (LAM[1:] + LAM[:-1]) / 2 / NC))]; FI *= round(FI[-1]) / FI[-1]
GX, GA = np.arange(-70, 70.1, .5), np.arange(-2, HK + 2, .5); _X, _Y = np.meshgrid(GX, GA); _k = shapely.contains_xy(KR, _X, _Y); _o = shapely.contains_xy(OKNA, _X, _Y); _dk = (edt(_k) - edt(~_k)) * .5; _do = (edt(~_o) - edt(_o)) * .5; ZO = 11.
_t = np.where(_o, -.2, np.where(_k, np.clip(_do, 0, 99) / np.maximum(_do + _dk, .1), 1. - _dk * .12)); _zr = ZR(np.clip(_Y, 0, HK))
HF = gaussian_filter(np.where(_t < 0, ZO + _t * 30, ZO + (_zr - ZO) * np.maximum(_t, 0) ** 1.25), 1.2); _cg = contourpy.contour_generator(GX, GA, HF, fill_type='OuterOffset')
def voronka(z):
    """что вырезано в слое z: внизу сами окна, выше плавная воронка до кромки."""
    if z <= ZO: return OKNA
    g = []
    for q, of in zip(*_cg.filled(-1e9, z)):
        g.append(Polygon(q[of[0]:of[1]], [q[of[j]:of[j + 1]] for j in range(1, len(of) - 1)]).buffer(0))
    return unary_union(g + [OKNA]).buffer(.3).buffer(-.3)
def siluet(z):
    if z <= PD: u = 1 - z / PD; w = np.maximum(_w - np.minimum(9., _b * .6) * u ** 1.4, .6); ok = np.ones(len(_a), bool)
    else: q = (z - PD) / _h; ok = q < 1; w = _w - _b * (1 - np.sqrt(np.clip(1 - q * q, 0, 1)))
    i = np.flatnonzero(ok); return unary_union([Polygon(np.vstack([np.c_[w[g], _a[g]], np.c_[-w[g][::-1], _a[g][::-1]]])).buffer(0) for g in np.split(i, np.flatnonzero(np.diff(i) > 1) + 1) if len(g) > 3])
def setka(ring, z):
    """косое плетение по боку: пряди крест-накрест, клетка растёт и сужается вместе с лентой, впадины до 5 мм."""
    L = ring.length; n = int(L / .5); u = (np.arange(n) + .5) / n * L; P = shapely.get_coordinates(shapely.line_interpolate_point(ring, u)); e = np.roll(P, -2, 0) - np.roll(P, 2, 0); e /= np.hypot(*e.T)[:, None] + 1e-9; nr = np.c_[-e[:, 1], e[:, 0]]
    a = np.clip(P[:, 1], 0, HK); I_ = lambda y: np.interp(a, _a, y); fi = I_(FI); b, w, h, lam = I_(_b), I_(_w), I_(_h), I_(LAM); kl = lam / NC
    ps = (NC * np.arcsin(np.clip((z - PD) / h, 0, 1)) / (math.pi / 2)) if z > PD else (z - PD) / kl
    g = lambda q: abs(q - np.round(q)); d = np.minimum(g(fi + ps), g(fi - ps)) * kl * .76; pr = np.clip(kl * .1, .75, 1.2); v = np.clip((d - pr) / .8, 0, 1); v = v * v * (3 - 2 * v); vyp = .9 * np.clip(1 - d / pr, 0, 1) ** .5
    kr_ = np.clip((1 - (z - PD) / h) / .07, 0, 1) if z > PD else min(1., max(0., (z - 2.4) / 3.)); bok = np.clip((np.abs(P[:, 0]) - (w - b) + .6) / 1.2, 0, 1); k = PLET(a) * kr_ * bok; gl = np.minimum(4.6, b * .34)
    P = P + nr * (1.0 * k + .25 * (1 - k) + (gl * v - vyp) * k)[:, None]; return np.vstack([P, P[:1]])
def vint(z, vniz):
    """контур винта со срезанными боками в слое z: снаружи волна резьбы, высота a от плечика."""
    h = z - PD; a = np.arange(0, VR + .01, .15); X = []
    for zn in (1, -1):
        x = np.full(len(a), math.sqrt(max(RS * RS - h * h, 1.)))
        for _ in range(8): fi = np.arctan2(h * (1 if vniz else -1), x * zn); r = RS + .6 * np.sin(PI2 * a / 4. - 3 * fi) - .75 * np.maximum(0, a - VR + 1.6); x = np.sqrt(np.maximum(r * r - h * h, .5))
        X.append(x * zn)
    p = Polygon(np.vstack([np.c_[X[0], a], np.c_[X[1][::-1], a[::-1]]])).buffer(0); from shapely import affinity as af
    return af.translate(af.scale(p, 1, -1, origin=(0, 0)), 0, .02) if vniz else af.translate(p, 0, HK - .02)
RP = 15.6; GP = 42.                                                        # гнездо патрона E14 и его глубина от верха
def gnezdo(z):
    """полуширина каплевидного гнезда в слое z: крыша 38 град., срез наверху — мостик 6 мм."""
    h = z - PD; b = math.radians(38)
    if h < -RP or h > 17.: return 0.
    return math.sqrt(max(0, RP * RP - h * h)) if h < RP * math.cos(b) else max(0., (RP / math.cos(b) - h) / math.tan(b))
STR = [(-3.7 * M, -4.8 * M), (-1.1 * M, -1.6 * M), (1.4 * M, 1.7 * M), (3.7 * M, 4.8 * M)]; S0, S1 = (YB - 192.) * M, (YB - 89.5) * M; STRUNY = [LineString([(b, S0), (a, S1)]) for a, b in STR]
YAZ = Polygon([(-3.6 * M, (YB - 216.2) * M), (3.6 * M, (YB - 216.2) * M), (6. * M, (YB - 212.5) * M), (7.8 * M, (YB - 197) * M), (9.5 * M, (YB - 180) * M), (9.4 * M, (YB - 177.6) * M), (7 * M, (YB - 176.) * M), (-7 * M, (YB - 176.) * M), (-9.4 * M, (YB - 177.6) * M), (-9.5 * M, (YB - 180) * M), (-7.8 * M, (YB - 197) * M), (-6. * M, (YB - 212.5) * M)]).buffer(2).buffer(-2)
def geoms(g): return [q for q in getattr(g, 'geoms', [g]) if q.geom_type == 'Polygon' and q.area > .3]
def kolca(g, w=W): return [(np.array(r.coords), w) for q in geoms(g) for r in (q.exterior, *q.interiors) if r.length > 1.5]
def shtrih(g, a, w=W, sh=None):
    c, s = math.cos(a), math.sin(a); O = []
    for i, d in enumerate(np.arange(-300, 300, sh or w)):
        l = LineString([(-s * d - c * 400, c * d - s * 400), (-s * d + c * 400, c * d + s * 400)][::1 if i % 2 else -1]).intersection(g)
        O += [(np.array(q.coords), w) for q in getattr(l, 'geoms', [l]) if q.geom_type == 'LineString' and q.length > .4]
    return O
def zub(ring, z, GL, sh=5.):
    """стенка плетением: зубцы от наружного края внутрь, полосы 1,8 мм со сдвигом на ползубца."""
    L = ring.length; n = max(4, int(round(L / sh))); f = np.arange(8 * n + 1) / 8; q = np.array([ring.interpolate(min(u / n, .99999) * L).coords[0] for u in f]); q[-1] = q[0]
    e = np.array([ring.interpolate((u / n * L + .4) % L).coords[0] for u in f]) - np.array([ring.interpolate((u / n * L - .4) % L).coords[0] for u in f]); e /= np.hypot(*e.T)[:, None] + 1e-9; nrm = np.c_[-e[:, 1], e[:, 0]]
    if ring.is_ccw is False: nrm = -nrm
    v = .5 + .5 * np.clip(1.35 * np.cos(PI2 * (f + .5 * (int(z / 1.8) % 2))), -1, 1); return q + nrm * (.25 + (GL - .25) * v)[:, None]
_i = np.flatnonzero(PLET(_a) > .15); LENTA = unary_union([Polygon(np.vstack([np.c_[g * (_w - _b + .9)[_i], _a[_i]], np.c_[g * 99 * np.ones(len(_i)), _a[_i]][::-1]])).buffer(0) for g in (1, -1)])      # полоса плетения: гладких колец под ней нет
def lin(g, minus, w=W): L = unary_union([LineString(q) for q, _ in kolca(g)]).difference(minus); return [(np.array(q.coords), w) for q in getattr(L, 'geoms', [L]) if q.geom_type == 'LineString' and q.length > 1.] if not L.is_empty else []
def korpus():
    """спиной на стол, лицом вверх, опор нет. До 24 мм слой 0,3, выше 0,15: там пологие плавные места."""
    zs = np.r_[np.arange(1, 81) * LH, 24 + np.arange(1, int(round((DM - 24) / .15)) + 1) * .15]; O = []; Rn = None; V = []
    for k, zt in enumerate(zs): lh = LH if zt < 24.01 else .15; z = zt - lh / 2; V.append((zt, lh, z, siluet(z).simplify(.02), voronka(z).simplify(.02)))
    T_z = np.array([q[2] for q in V])
    for k, (zt, lh, z, s, ok) in enumerate(V):
        n_ = z < D; v1, v0 = (vint(z, False), vint(z, True)) if n_ else (Polygon(), Polygon()); Q = []; g = gnezdo(z); hv = HK + VR + 5
        G = box(-g, HK - (GP - VR), g, hv) if g > .4 else Polygon(); prov = box(-6, HK - (GP - VR) - 5, 6, HK - (GP - VR) + 3) if abs(z - PD) < 6 else Polygon(); dno = box(-15, -hv, 15, 9) if abs(z - PD) < 11 else Polygon(); R = s.difference(ok)
        if k < 4: X = unary_union([s, v1, v0]).difference(ok).difference(G); Q += kolca(X.buffer(-W / 2)) + kolca(X.buffer(-1.5 * W)) + shtrih(X.buffer(-1.9 * W), math.radians(45 + 90 * (k % 2))); O.append((zt, lh, Q, 0)); continue
        for p in geoms(R):
            r = p.exterior
            if not r.is_ccw: r = type(r)(list(r.coords)[::-1])
            Q.append((setka(r, z), W)); r1 = p.buffer(-W / 2); Q += [(np.array(q.coords), W) for pp in geoms(r1) for q in pp.interiors] if z > ZO else []
        if z > ZO: Q += [q for j in range(2) for q in lin(R.buffer(-(j + 1.5) * W), LENTA)]
        else: Q += [q for j in range(2) for q in kolca(ok.buffer((j + .5) * W).intersection(s.buffer(-.2)))]
        j = min(len(V) - 1, int(np.searchsorted(T_z, z + .9))); up = V[j][3].difference(V[j][4]) if T_z[-1] > z + .9 else Polygon(); kry = R.buffer(-2.4 * W).difference(up.buffer(-.3)).difference(G.buffer(3 * W) if not G.is_empty else G)      # что сверху открыто — сплошное
        kry = kry.difference(LENTA)
        if not kry.is_empty: Q += shtrih(kry, math.radians(45 + 90 * (k % 2)))
        if z > 16 and k % 2: Q += shtrih(R.buffer(-6.2).difference(kry).difference(LENTA).difference(G.buffer(2)), math.radians(45 if k % 4 == 1 else 135), W, 7.)      # редкие рёбрышки под крышей
        for v in (v1, v0): t = v.difference(G).difference(dno); Q += [q for j in range(3) for q in kolca(t.buffer(-(j + .5) * W))]
        if n_ and z > D - .9: Q += shtrih(unary_union([v1, v0]).difference(G).buffer(-3 * W), math.radians(45 + 90 * (k % 2)))
        if not G.is_empty: gg = G.intersection(box(-99, 0, 99, HK)); Q += [q for j in range(3) for q in kolca(gg.buffer((j + .5) * W, join_style=2).difference(prov).intersection(s.buffer(-.2)))]
        O.append((zt, lh, Q, 0))
    return O
def struny():
    """отдельная деталь лицом вниз: четыре струны вторым цветом, язычок с порожком цветом лампы. z от лица."""
    O = []; por = box(-5.2 * M, (YB - 193) * M, 5.2 * M, (YB - 191) * M)
    for k in range(20):
        z = (k + .5) * LH; L = unary_union([l.buffer(.8, cap_style=2) for l in STRUNY] + [por]) if z < 1.8 else Polygon(); fas = 3.4 * max(0., 1 - z / 4.2) ** 1.8; Y = YAZ.buffer(-fas - .2) if z < 4.4 else YAZ.buffer(-(z - 4.4) * 1.5); q = []
        if not L.is_empty: q = [x for j in range(3) for x in kolca(L.buffer(-(j + .5) * W))]; O.append((z + LH / 2, LH, q, 1)); Y = Y.difference(L.buffer(.12))
        O.append((z + LH / 2, LH, [x for j in range(2) for x in kolca(Y.buffer(-(j + .5) * W))] + shtrih(Y.buffer(-1.9 * W), math.radians(45 + 90 * (k % 2))), 0))
    return O
def ugol(P):
    """плетение без гладкой стенки: гладкая нить только у шеи и у плечиков."""
    m = (P[:, 1] > 205) | (P[:, 1] < 5); O = []
    for c in np.split(np.arange(len(P)), np.flatnonzero(np.diff(m.astype(int))) + 1):
        if m[c[0]] and len(c) > 2: O.append(LineString(P[c]))
    return O
RO, HO, RD = 37.4 * M, 14.1, 58.; T_ = np.linspace(0, PI2, 361)
def kr(r, w=W): return (np.c_[r * np.cos(T_), r * np.sin(T_)], w)
def osnova():
    """верхом вниз: круг 1,2 мм с отверстием под винт корпуса, внутри гнездо резьбы и рёбрышки, у края резьба крышки."""
    O = []
    for k in range(int(round(HO / LH))):
        z = (k + .5) * LH; R = RO - .9 * max(0., 1 - z / .9) ; a = z; r = RS + .4 + .6 * np.sin(PI2 * (VR - a) / 4. - 3 * -T_) + .6 * max(0., a - VR + 1.2) if a < VR else None; Q = [kr(R - W * (j + .5)) for j in range(3)]
        if z < 1.2:
            g = Point(0, 0).buffer(R - 3 * W, 180).difference(Polygon(np.c_[(r + 2 * W) * np.cos(T_), (r + 2 * W) * np.sin(T_)])); Q += shtrih(g, math.radians(45 + 90 * (k % 2)))
        if r is not None: Q += [(np.c_[(r + (j + .5) * W) * np.cos(T_), (r + (j + .5) * W) * np.sin(T_)], W) for j in range(3)]
        O.append(((k + 1) * LH, LH, Q, 0))
    return O
HA = 121.; RA = PI(np.array([0, 3, 6, 9, 13, 19, 25, 31, 38, 47, 58, 67.4]) * M, np.array([64.6, 64, 62, 59.2, 55.6, 51.6, 48.4, 46, 44.2, 43, 42.6, 43.2]) * M)
T2 = np.linspace(0, PI2, 1441); NK, RP_ = 42, 8.7
def zhgut(z, r, h, z0, n=44):
    """кромка — витой жгут, как на картинке."""
    u = (z - z0) / h; b = 3.6 * math.sqrt(max(0., 1 - (2 * u - 1) ** 2)); return [(np.c_[q * np.cos(T2), q * np.sin(T2)], W) for j in range(3) for q in [r + b * (.4 + .6 * np.abs(np.sin(n / 2 * T2 + 3.4 * u)) ** .8) - .42 * j]]
def abazhur():
    """крупная корзинка: 42 столбца, пряди подушками со сдвигом на полряда, между ними сквозные просветы до 6,6 мм."""
    O = []; t = np.linspace(0, PI2, 42 * 30 + 1); x = t / PI2 * NK; c = np.round(x); dx = x - c
    for zt in np.arange(LH, HA + .01, LH):
        z = zt - LH / 2; r = float(RA(z)); Q = []; sh = PI2 * r / NK; zz = z - dx * sh * .22; f = np.cos(PI2 * zz / RP_) * np.cos(math.pi * x); kk = min(1., max(0., (z - 6) / 4), max(0., (HA - 5 - z) / 4)); q = r - 1.6 - 2.1 * kk * f * sh / 13.5
        zc = (zz / RP_ + .5 * (c % 2)) % 1; zc = np.minimum(zc, 1 - zc) * RP_; ok = (np.abs(dx * sh) / min(3.5, .27 * sh)) ** 2 + (zc / min(1.7, .105 * sh)) ** 2 < 1 if 9 < z < HA - 8 else np.zeros(len(t), bool)
        P = np.c_[q * np.cos(t), q * np.sin(t)]; i = np.flatnonzero(~ok); Q += [(P[g], .5) for g in np.split(i, np.flatnonzero(np.diff(i) > 1) + 1) if len(g) > 1]
        if z < 7.5: Q += zhgut(z, r - 1., 7.5, 0)
        if z > HA - 7.: Q += zhgut(z, r - 1., 7., HA - 7.)
        if z < 11.7:
            g = RS + .4 + .6 * np.sin(PI2 * z / 4. - 3 * T_) + .6 * max(0., 1.2 - z); Q += [(np.c_[(g + (j + .5) * W) * np.cos(T_), (g + (j + .5) * W) * np.sin(T_)], W) for j in range(3)]
            if z < 9.: Q += [(np.array([(25. * C - d * S, 25. * S + d * C), ((r - 1.6) * C - d * S, (r - 1.6) * S + d * C)]), W) for i in range(6) for a in [i * math.pi / 3 + .3] for C, S in [(math.cos(a), math.sin(a))] for d in (-.9, -.45, 0, .45, .9)]
        O.append((zt, LH, Q, 0))
    return O
def ves(L): return sum(np.hypot(*np.diff(p, axis=0).T).sum() * w * h for _, h, Q, _ in L for p, w in Q) * 1.24e-3
def vse(): return dict(korpus=korpus(), struny=struny(), osnova=osnova(), abazhur=abazhur())
if __name__ == '__main__':
    for n, L in vse().items(): print(n, 'слоёв', len(L), 'вес %.0f г (цвет 1: %.0f)' % (ves(L), ves([q for q in L if q[3]])), 'высота печати %.1f' % L[-1][0])
    print('лампа %.0f мм, корпус по диагонали %.0f мм, ширина %.0f, абажур Ø%.0f' % (HO + HK + HA, HK + 2 * VR, 2 * SH(A_).max(), 2 * (RA(0) + 2)))
