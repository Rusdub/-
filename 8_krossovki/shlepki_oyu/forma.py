"""Шлёпанцы с орнаментом по картинке владельца 25.12.2026, бок и съёмная подошва по его фото бежевых. Стопа 25,5 см. Настоящие мм: x вбок, y к носку, z вверх.
python3 forma.py папка шаг -> F.npy (корпус, внутри +), S.npy (съёмная чёрная подошва), C.npy (2 синий, 3 красный, 4 белый), os.npz"""
import sys, numpy as np, shapely
from PIL import Image
from scipy import ndimage as nd
from scipy.spatial import cKDTree
from scipy.interpolate import PchipInterpolator as PC, splprep, splev
from shapely.geometry import Polygon, LineString
from shapely.ops import unary_union
FOTO = '/root/.claude/uploads/ad066143-3e20-5ec4-8667-cc54b6dff996/f233e235-image.jpg'
BLK, BLU, RED, WHT = 1, 2, 3, 4
L = 292.; HL = L / 2; k = L / 1405.                    # k: мм в точке бокового вида
ss = lambda t: (lambda t: t * t * (3 - 2 * t))(np.clip(t, 0, 1))
YB = lambda p: (np.asarray(p, float) - 35) * k - HL; ZB = lambda p: (632 - np.asarray(p, float)) * k     # боковой вид
kt = L / 1400.; TV = lambda P: [((a - 1828) * kt, HL - (b - 40) * kt) for a, b in P]                       # вид сверху
kn = L / 1635.; NV = lambda P: [((b - 395) * kn, HL - (a - 35) * kn) for a, b in P]                        # вид снизу
def kontur():
    a = np.asarray(Image.open(FOTO).convert('RGB')).astype(float)[30:490, 640:900]; m = (a.max(2) - a.min(2) > 45); m = nd.binary_fill_holes(nd.binary_closing(m, iterations=3)); l, n = nd.label(m); m = l == 1 + np.argmax(nd.sum(m, l, range(1, n + 1)))
    m = nd.gaussian_filter(np.kron(m, np.ones((4, 4))).astype(float), 5) > .5; from skimage.measure import find_contours
    c = max(find_contours(m.astype(float), .5), key=len)[:-1]; P = np.c_[c[:, 1], -c[:, 0]]; P[:, 1] -= (P[:, 1].max() + P[:, 1].min()) / 2; P *= L / np.ptp(P[:, 1]); P[:, 0] -= (P[:, 0].max() + P[:, 0].min()) / 2
    n = len(P); P = nd.gaussian_filter1d(P, n / 90, axis=0, mode='wrap'); P[:, 1] *= L / np.ptp(P[:, 1]); P[:, 0] *= 1.02; s = np.r_[0, np.cumsum(np.hypot(*np.diff(np.r_[P, P[:1]], axis=0).T))]; u = np.linspace(0, s[-1], 3000, endpoint=False); Q = np.r_[P, P[:1]]; return np.c_[np.interp(u, s, Q[:, 0]), np.interp(u, s, Q[:, 1])], s[-1]
def shtrih(P, w0=1.9, w1=1.9):
    """Плавная линия через точки -> лента с круглыми концами."""
    P = np.array(P, float); t, _ = splprep(P.T, s=0, k=3); q = np.array(splev(np.linspace(0, 1, 160), t)).T; return LineString(q).buffer((w0 + w1) / 2)
def rast(P, X, Y): m = shapely.contains_xy(P, X, Y); return m
def dist(P, X, Y, st):
    """Расстояние до края фигуры, внутри +; точное, без ступенек сетки."""
    G = shapely.get_coordinates(shapely.segmentize(P.boundary, .15)); d, _ = cKDTree(G).query(np.c_[X.ravel(), Y.ravel()], workers=4); m = rast(P, X, Y); return np.where(m, d.reshape(X.shape), -d.reshape(X.shape)).astype(np.float32)
# --- профили по длине; высоты сняты с бокового вида, поправка на наклон камеры 6,5° ---
KB = L / 1666.; YK = lambda p: (np.asarray(p, float) - 197) * KB - HL; ZK = lambda p: (765 - np.asarray(p, float)) * KB
lenta = PC([-150, -139, -121, -102, -75.4, -49, -22.8, -5.2, 12.3, 38.6, 64.9, 82.4, 100, 117.5, 135, 150], [48.6, 48.7, 50.6, 52.8, 59.2, 66, 70.4, 70, 66.4, 57, 46.8, 41.8, 40, 41.2, 46.2, 50])   # середина белой ленты
LW, STEN = 4.8, 4.3; IBf = PC([-150, 0, 40, 100, 125, 150], [5.5, 5.4, 4.3, 4.3, 4.9, 5.5])                                                                                                              # половина высоты ленты; лента утоплена от самого широкого места
srez = PC([-150, -135, -115, -95, -78, -61, -44, -26, -12, 2, 10.5, 16, 60, 88, 91.5, 93, 96.5, 101, 108.7, 117, 126, 137, 150], [55, 55.5, 57.5, 60, 63.5, 69, 76.8, 87, 97.5, 110, 118, 125, 125, 124, 84, 75, 64, 55.5, 49.5, 49.3, 51, 54.3, 55.5])   # верхний край синего
verh = PC([-150, 0, 14, 30, 47, 65, 82, 91, 105, 150], [121, 121, 119, 110.5, 101.5, 92.5, 85, 81.5, 77, 70])                    # высота по середине
gran = PC([-150, -60, 0, 40, 90, 150], [1.5, 1.5, 1.5, 1.68, 2.05, 2.05])                                                        # скруглённость верха
pol = PC([-150, -100, -40, 12, 40, 70, 105, 135, 150], [47.5, 46.5, 45, 41.5, 39.3, 37.2, 38.5, 43.5, 46])                        # стелька
podushka = PC([-150, 14, 40, 60, 82, 93, 150], [0, 0, 3., 4.5, 5., 3.5, 3.5])                                                    # верх толще изнутри
guba_ = PC([-150, -120, -100, -80, -67, -57, -48, -40, -34, 150], [60.2, 61, 62.5, 65.2, 66.4, 63.5, 57.5, 53, 45, 45])   # край чёрной подошвы
SHIR = PC([-150, -130, -101, -85, -50, -8, 30, 60, 69, 82, 100, 117, 135, 150], [36, 37, 40, 43.5, 55.5, 57, 50, 38.5, 34, 31, 29.8, 31.5, 37, 42])  # где бок самый широкий
KAN = [[(-150, 30.5), (-128, 30.8), (-101.6, 33.4), (-80, 38)], [(-150, 25), (-124, 26.2), (-96, 28.3), (-75, 31.5)], [(-150, 19.5), (-124, 20.3), (-96, 22), (-60, 25)], [(-150, 14), (-124, 14.4), (-96, 15.2), (-70, 16.6), (-45, 19)], [(-150, 8.5), (-110, 8.5), (-80, 8.8), (-55, 10), (-25, 12.5)],
       [(58, 29.5), (93, 25.3), (117.5, 28.4), (135, 33.4), (150, 40)], [(52, 23.5), (93, 20), (108.7, 22), (126, 26), (150, 34)], [(44, 18.5), (60, 16), (80, 14.6), (100, 16.6), (117, 20.5), (150, 28)], [(20, 13), (45, 10.6), (75, 9.4), (100, 11.2), (117, 15), (150, 22)]]      # складки бока: пятка, носок
NOS = PC([0, 1.5, 4, 8, 13, 20, 28, 38, 50, 62, 74, 200], [37.5, 35.2, 31.2, 25.6, 20.4, 14.9, 10.4, 6.4, 3.4, 1.6, 0, 0]); PYA = PC([0, 1.5, 4, 8, 13, 19, 26, 35, 46, 56, 200], [31.5, 29.2, 25.4, 20.2, 15.5, 11.3, 7.4, 3.8, 1.4, 0, 0])   # подъём низа к носку и к пятке
ovl = lambda c, a, b, g: shapely.affinity.translate(shapely.affinity.rotate(shapely.affinity.scale(shapely.Point(0, 0).buffer(1, 96), a, b), g, origin=(0, 0)), *c)
GLAZ, OKNO = ovl((-8, 30.5), 77, 23.5, -5), ovl((-5, 30.3), 47, 10.6, -6)                                                         # выемка сбоку и окно в ней
DNO = 10.; dno = lambda y: DNO + np.maximum(0, y - 104) + np.maximum(0, -112 - y)                                              # пол корпуса, к концам поднимается под 45°
def zavitok():
    """Белый завиток сбоку: обводится прямо с картинки владельца."""
    from skimage.measure import find_contours
    im = Image.open(FOTO).convert('RGB').crop((240, 200, 420, 340)); n = 10; a = np.asarray(im.resize((180 * n, 140 * n), Image.BICUBIC)).astype(float).min(2); a = nd.gaussian_filter(a, 3); l, _ = nd.label(a > 138); q = l == l[620, 690]; b = np.where(nd.binary_dilation(q, iterations=6), a, 0)
    P = []
    for c in find_contours(b, 138):
        if len(c) < 60: continue
        c = nd.gaussian_filter1d(c[:-1], 4, axis=0, mode='wrap'); px, py = 240 + (c[:, 1] + .5) / n, 200 + (c[:, 0] + .5) / n; Y_, Z_ = YK(px * 4), ZK((py - 170) * 4); P.append(Polygon(np.c_[Y_, Z_ + .8 - (Z_ - 50) * .045]).buffer(0))
    P.sort(key=lambda p: -p.area); g = P[0]
    for p in P[1:]: g = g.difference(p) if g.contains(p.representative_point()) else g.union(p)
    return g.buffer(.12)
def bok(y, z, st):
    """Насколько бок отступает внутрь от самого широкого места: плечо под лентой, складки с острым краем, выемка вокруг окна."""
    Y, Z = np.meshgrid(y, z, indexing='ij'); yy = np.clip(Y, -150, 150); zn = lenta(yy) - LW; zw = SHIR(yy); ins = IBf(yy) * np.clip((Z - zw) / (zn - zw), 0, 1) ** 2.1; dg = dist(GLAZ, Y, Z, st); do = dist(OKNO, Y, Z, st); a = 1.9; k_ = np.zeros_like(ins)
    for g in KAN:
        g = np.array(g); G = PC(g[:, 0], g[:, 1])(np.clip(Y, g[0, 0], g[-1, 0])); v = Z - G; r = np.where(v > 0, a - v, a * np.clip(1 + v / 4.6, 0, 1) ** 1.5); k_ = np.maximum(k_, np.clip(r, 0, a) * ((Y >= g[0, 0]) & (Y <= g[-1, 0])))
    d2 = np.maximum(-do, 0); s = np.clip(dg / np.maximum(dg + d2, 1e-3), 0, 1); gl = 10.4 * s ** .95 + 1.3 * np.clip(1 - d2 / 1.6, 0, 1) ** 2 * (dg > 0); ins = np.where(dg > 0, np.maximum(gl, 0), ins + k_ * (dg <= 0))
    for i in range(1, len(z)): ins[:, i] = np.maximum(ins[:, i], ins[:, i - 1] - st * .98)
    return ins.astype(np.float32), np.where(dg > 0, gl, 0).astype(np.float32), do
def F_(st):
    C, LC = kontur(); x = np.arange(-72, 72 + st, st); y = np.arange(-HL - 4, HL + 4 + st, st); z = np.arange(-2 * st, 122, st); X, Y = np.meshgrid(x, y, indexing='ij'); P = Polygon(C); d_, iu = cKDTree(C).query(np.c_[X.ravel(), Y.ravel()]); D = (np.where(rast(P, X, Y).ravel(), d_, -d_)).reshape(X.shape).astype(np.float32); u = (iu * LC / len(C)).reshape(X.shape); yc = Y; yq = np.clip(Y, -150, 150)
    hw = np.array([max((D[:, j]).max(), 1) for j in range(len(y))]); hw = nd.gaussian_filter1d(np.maximum(hw, 50), 6 / st); IB = IBf(yq); R = np.broadcast_to(hw, X.shape) - IB
    t = np.clip((D - IB) / R, 0, 1); zr = verh(yq); lz = lenta(yq); z0 = lz - LW; st_ = gran(yq); pad = podushka(yq)
    # ---- низ: скруглённый край и подъём к носку и пятке ----
    kon = ss((np.abs(yc + 5) - 62) / 45.); A = 6.5 + 4.5 * kon; H = 7. + 14 * kon; w_ = np.clip(1 - D / A, 0, 1); zb = H * (1 - np.sqrt(1 - w_ ** 2)); s45 = w_ * H / A / np.sqrt(np.maximum(1 - w_ ** 2, 1e-4)) < 1; u45 = 1 / np.sqrt(1 + (H / A) ** 2); zb = np.where(s45, np.maximum(0, H * (1 - np.sqrt(1 - u45 ** 2)) - (D - A * (1 - u45))), zb); zb = np.where(D < 0, H, zb)
    rok = np.where(yc > 0, NOS(np.clip(HL - yc, 0, 200)), PYA(np.clip(HL + yc, 0, 200))); q = np.maximum(zb - rok, 0) * 0; e_ = np.clip(1 - np.abs(zb - rok) / 5, 0, 1); zb = np.maximum(zb, rok) + e_ ** 2 * 1.2 * (np.minimum(zb, rok) > .8); gz = np.gradient(zb, st); nz = 1 / np.sqrt(1 + np.clip(gz[0] ** 2 + gz[1] ** 2, 0, 30))
    rec = np.zeros_like(D); bc = np.zeros(D.shape, np.uint8)
    def vyr(P_, h, sk=1.): nonlocal rec; rec = np.maximum(rec, np.clip(dist(P_, X, Y, st) / sk, 0, h))
    zer = lambda P_: [P_, shapely.affinity.scale(P_, -1, 1, origin=(0, 0))]
    kan = Polygon(NV([(300, 330), (380, 372), (700, 372), (1190, 372), (1330, 345), (1420, 355), (1455, 395), (1420, 435), (1330, 445), (1190, 418), (700, 418), (380, 418), (300, 460), (322, 395)])).buffer(2).buffer(-2); vyr(kan, 7.)
    for a, b in (((548, 40), (490, 205)), ((805, 90), (690, 330)), ((1095, 130), (1165, 372)), ((1285, 130), (1318, 268)), ((1512, 170), (1462, 300)), ((352, 60), (292, 330))):
        for q in zer(LineString(NV([a, b])).buffer(1.7)): vyr(q, 1.7)
    vst = [(RED, [(388, 122), (490, 108), (398, 338), (356, 300)], (440, 115), (375, 325)), (WHT, [(575, 110), (622, 112), (582, 235), (542, 240), (515, 337), (437, 335), (475, 235), (530, 232)], None, None), (RED, [(655, 122), (742, 134), (625, 332), (560, 330)], (700, 128), (590, 330)),
           (RED, [(1170, 208), (1250, 210), (1292, 340), (1240, 342)], (1210, 210), (1266, 340)), (WHT, [(1345, 215), (1442, 228), (1400, 350), (1378, 350)], (1392, 220), (1390, 350))]
    for c, p, a, b in vst:
        for q in zer(Polygon(NV(p)).buffer(1).buffer(-1).buffer(1.)):
            vyr(q.buffer(1.3).difference(q), .7); bc[rast(q, X, Y)] = c
        rib = [LineString(NV([(a[0] + d, a[1] + 14), (b[0] + d * .55, b[1] - 14)])) for d in (-26, 0, 26)] if a else [LineString(NV([(470 + (330 - yy) * .32, yy), (595 + (330 - yy) * .32 - (40 if yy > 238 else 0), yy)])) for yy in range(135, 330, 24)]
        for r_ in rib:
            for q in zer(r_.buffer(.65)): vyr(q, .6)
    # орнаменты подошвы
    sp = lambda cx, cy, r, a0, n, s=1: [(cx + s * r * (1 - .82 * i / n) * np.cos(a0 + i * .55), cy + r * (1 - .82 * i / n) * np.sin(a0 + i * .55)) for i in range(n)]
    sred = Polygon(NV([(832, 172), (1085, 200), (1128, 343), (724, 343)])).buffer(-1); osr = unary_union([shtrih(NV(sp(868, 280, 44, -2.2, 14)), 1.3, 1.3), shtrih(NV(sp(988, 283, 44, -2.2, 14, -1)), 1.3, 1.3), shtrih(NV([(895, 195), (850, 205), (822, 245), (815, 290), (770, 322)]), 1.4, 1.4), shtrih(NV([(990, 215), (1040, 220), (1060, 262), (1050, 300), (1095, 326)]), 1.4, 1.4), LineString(NV([(930, 198), (930, 330)])).buffer(1.5), LineString(NV([(905, 238), (955, 238)])).buffer(1.4), LineString(NV([(760, 330), (1100, 330)])).buffer(1.2)])
    nos_ = P.buffer(-7).intersection(Polygon(NV([(30, 0), (285, 0), (262, 330), (300, 395), (262, 460), (285, 800), (30, 800)]))); ono = unary_union([shtrih(NV(sp(182, 325, 62, 1.4, 16)), 1.8, 1.8), shtrih(NV([(210, 160), (250, 200), (240, 260), (180, 262)]), 1.8, 1.8), shtrih(NV([(95, 395), (140, 385), (190, 388), (245, 330)]), 1.8, 1.8)] + [LineString(NV([(q, 90), (q, 250)])).buffer(1.) for q in (120, 150, 180)])
    pya_ = P.buffer(-7).intersection(Polygon(NV([(1690, 0), (1505, 0), (1450, 340), (1475, 395), (1450, 450), (1505, 800), (1690, 800)]))); opy = unary_union([shtrih(NV(sp(1545, 330, 55, 1.4, 16, -1)), 1.8, 1.8), shtrih(NV([(1530, 260), (1500, 270), (1515, 225)] + [(1540, 215)]), 1.6, 1.6), shtrih(NV([(1625, 395), (1580, 387), (1540, 388), (1490, 350)]), 1.8, 1.8)] + [LineString(NV([(q, 180), (q, 275)])).buffer(1.) for q in (1590, 1615)])
    hat = unary_union([LineString([(q, -160), (q, 160)]).buffer(.75) for q in np.arange(-61.5, 62, 6.15)])
    for pan, orn in ((sred, osr.buffer(.35)), (nos_, ono), (pya_, opy)):
        for q, o in zip(zer(pan), zer(orn)):
            o = o if pan is sred else unary_union([o, shapely.affinity.scale(o, -1, 1, origin=(0, 0))]); g_ = q.difference(o); wide = g_.buffer(-2.9).buffer(3.4); g_ = g_.difference(hat.intersection(wide)); vyr(g_.buffer(-.1).buffer(.1), 1.2)
    pusto = rec > 1.15; pr = nd.distance_transform_edt(pusto) * st; print('подошва: самый широкий пролёт над углублением %.1f мм' % (2 * pr[rec < 1.25].max()))
    # ---- узор верха ----
    tri = [([(1620, 350), (1800, 345), (1690, 497)], 0), ([(1815, 350), (1720, 500), (1915, 500)], 1), ([(1843, 350), (2012, 345), (1945, 497)], 0), ([(1715, 512), (1918, 512), (1815, 642)], 2), ([(1700, 527), (1630, 700), (1785, 655)], 0), ([(1937, 527), (1855, 655), (2010, 710)], 0)]
    td = np.full(D.shape, -99., np.float32); tc = np.zeros(D.shape, np.uint8)
    for p_, v in tri:
        d = dist(shapely.affinity.scale(Polygon(TV(p_)), 1.07, 1.05, origin=(0, 50)).buffer(-.8, join_style=2).buffer(.8), X, Y, st); s = d > -.01; td = np.maximum(td, d)
        c = {0: np.where(d < 3.4, WHT, np.where(d < 5.4, RED, np.where(d < 8.9, WHT, RED))), 1: np.where(d < 3.2, RED, np.where(d < 4.9, BLU, WHT)), 2: np.where(d < 3.1, WHT, np.where(d < 5., RED, np.where(d < 6.3, BLU, WHT)))}[v]; tc = np.where(s, c, tc)
    td = np.where((yc > 5) & (yc < 95), td, -99.)
    sy, sz = np.meshgrid(y, z, indexing='ij'); zd = dist(zavitok(), sy, sz, st); ins, vyem, do = bok(y, z, st)
    # лента: красная лоза, в каждом изгибе цветок из пяти лепестков
    per = LC / round(LC / 20.3); ph = u / per * 2 * np.pi; hs = np.round((u / per - .25) * 2); sg = np.where(hs % 2 == 0, 1., -1.); ds = u - (hs / 2 + .25) * per       # sg=+1: лоза вверху, цветок под ней
    # стенка корпуса изнутри и подошва в ней
    Dk = np.maximum(12., vyem + 4.6); Dp = np.maximum.accumulate((Dk + .45)[:, ::-1], axis=1)[:, ::-1]; yl, zl = sy, sz; rebr = np.clip(1.1 - np.abs(((zl - 11.5) % 3.6) - 1.1), 0, 1.) * (np.abs(yl + 5) < 56) * (zl < 44)
    S = (len(x), len(y), len(z)); F = np.empty(S, np.float32); G = np.empty(S, np.float32); Cc = np.empty(S, np.uint8); pl = pol(yq); sr = srez(yq); fl = dno(yc)
    lw = 2.7 * ss((-34 - yc) / 14.); po = D - 12.45 - lw; pf = pl + 7 * (1 - np.sqrt(np.clip(1 - (1 - np.clip(po / 9., 0, 1)) ** 2, 0, 1)))                # чаша подошвы
    gr = np.zeros_like(D)
    for q in (5., 8.5, 12.): gr = np.maximum(gr, np.clip(.75 - np.abs(po - q), 0, .6) * (yc < (-35 + q * 6)))
    for a in (0, 6, 12): c_ = np.interp(yc, [-60, -20, 20, 60], [22 - a, 6 - a, -4 - a, -14 - a * 1.6]); gr = np.maximum(gr, np.clip(.75 - np.abs(X - c_), 0, .6) * (yc > -62) * (yc < 45 + a))
    for cx, cy, rx, ry in ((-19, 105, 15, 21), (15, 107, 17, 22)): e = np.sqrt(((X - cx) / rx) ** 2 + ((yc - cy) / ry) ** 2); gr = np.maximum(gr, np.clip(.75 - np.abs(e - 1) * (rx + ry) / 2, 0, .6))
    for q in range(5): gr = np.maximum(gr, np.clip(.75 - np.abs(yc - 62 - q * 4.5), 0, .6) * (np.abs(X + 2) < 10 - q))
    Dq = Dp + rebr
    for i in range(1, len(z)): Dq[:, i] = np.maximum(Dq[:, i], Dq[:, i - 1] - st * .98)
    pf = pf - gr; gub = guba_(yq); verhp = np.where(po < 0, np.maximum(gub - 1.3 * (2 * po / np.maximum(lw, .1) + 1) ** 2, pf), pf); verhp = np.where(yc > -34, pf, verhp)
    ZA = 38.; tun = np.maximum(np.minimum(yc + 51., -(yc + 30) * 99), -99)
    for i, zz in enumerate(z):
        w = np.clip((zz - z0) / (zr - z0), 0, 3); q = ((1 - t) ** st_ + w ** st_) ** (1 / st_); g = np.sqrt(((1 - t) ** (st_ - 1) / R) ** 2 + (w ** (st_ - 1) / (zr - z0)) ** 2) / np.maximum(q, 1e-3) ** (st_ - 1); g = np.maximum(g, 1 / 130.); dv = D - ins[:, i][None]; fo = np.where(zz > z0, np.minimum((1 - q) / g, D - IB), dv)
        zdi = zd[:, i][None]
        rz = np.where(zz < sr - 2.5, np.clip(np.maximum(td, np.where((np.abs(X) > 18) & (td < -1.2), zdi, -9.)), 0, 1.4), 0)     # выпуклый узор
        rl = np.clip(LW + .3 - np.abs(zz - lz), 0, 1.)
        fs = fo + np.maximum(rz, rl); fb = (zz - zb - rec) * nz; strp = np.minimum(fs, fb); top = (sr - zz) * np.where((yc > 86) & (yc < 100), .3, .8)
        cav = np.minimum(np.minimum(D - Dk[:, i][None] + np.clip((zz - pl) * .1, 0, 3), fo - STEN - pad * ss((t - .55) / .4)), (zz - fl) * np.where(fl > DNO + .01, .71, 1.)); okn = np.where(np.abs(X) > 15, do[:, i][None], -9.)
        F[:, :, i] = np.minimum(np.minimum(strp, top), np.minimum(-cav, -okn))
        # съёмная подошва: стоит на полу корпуса, в окне рёбра, по краям окна просвет насквозь под 45°
        h = zz - 17.6; tn = -9. if h < 0 or zz > ZA else 1.; t1 = np.minimum(np.minimum(yc + 51, (-51 + (ZA - zz)) - yc), h) * .71; t2 = np.minimum(np.minimum(41 - yc, yc - (41 - (ZA - zz))), h) * .71; tn = np.maximum(t1, t2)
        G[:, :, i] = np.minimum(np.minimum(np.minimum(D - Dq[:, i][None], (zz - fl - .3) * np.where(fl > DNO + .01, .71, 1.)), (verhp - zz) * .9), -tn)
        c = np.full(D.shape, BLU, np.uint8)
        a_ = zz - lz; n = np.abs(a_) < LW; krs = np.abs(a_ - 2.6 * np.sin(ph)) < .5 * np.sqrt(1 + (2.6 * 2 * np.pi / per * np.cos(ph)) ** 2); va = -sg * a_ + 1.25; krs |= (np.abs(ds) < .4) & (va < .4) & (va > -1.3)                    # от лозы внутрь изгиба
        for an, ln in ((0, 2.9), (52, 2.5), (-52, 2.5), (100, 2.), (-100, 2.)): ca, sa = np.cos(np.radians(an)), np.sin(np.radians(an)); lo = va * ca + ds * sa; pe = -va * sa + ds * ca; krs |= ((lo - ln / 2 - .2) / (ln / 2)) ** 2 + (pe / .5) ** 2 < 1
        c[n & (fs < 1.75)] = WHT; c[n & (fs < .95) & krs] = RED
        mt = (td > 0) & (fs < 2.) & (zz > z0) & (zz < sr); c = np.where(mt, np.where((tc == RED) & (fs > 1.05), WHT, tc), c); c[(td <= -1.2) & (zdi > 0) & (np.abs(X) > 18) & (fs < 2.) & (zz < sr - 1) & (a_ > LW)] = WHT
        b = zz - zb; c = np.where((bc > 0) & (b < 1.5), np.where((bc == RED) & (b > .8), WHT, bc), c); Cc[:, :, i] = c
    return F, G, Cc, (x, y, z), dict(zb=zb, D=D, vyem=vyem, Dk=Dk, do=do)
if __name__ == '__main__':
    import os; F, G, C, o, dop = F_(float(sys.argv[2])); V = sys.argv[1]; os.makedirs(V, exist_ok=True); np.save(V + '/F.npy', F); np.save(V + '/S.npy', G); np.save(V + '/C.npy', C); np.savez(V + '/os.npz', x=o[0], y=o[1], z=o[2], **dop)
    for n_, M in (('корпус', F), ('подошва', G)): m = M > 0; l, n = nd.label(m); s = nd.sum(m, l, range(1, n + 1)); q = np.argwhere(m); print(n_, 'кусков', n, sorted(s)[-3:], 'объём %.0f см³' % (m.sum() * float(sys.argv[2]) ** 3 / 1000), [(o[i][q[:, i].min()].round(1), o[i][q[:, i].max()].round(1)) for i in range(3)])
