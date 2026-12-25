"""Шлёпанцы с орнаментом по картинке владельца 25.12.2026 (1 к 1), стопа 25,5 см. Настоящие мм: x вбок, y к носку, z вверх.
python3 forma.py папка шаг -> F.npy (внутри +), C.npy (1 чёрный, 2 синий, 3 красный, 4 белый), os.npy"""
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
    m = rast(P, X, Y); return ((nd.distance_transform_edt(m) - nd.distance_transform_edt(~m)) * st).astype(np.float32)
# --- профили по длине (из бокового вида) ---
lenta = PC(YB([20, 80, 300, 500, 640, 800, 1000, 1200, 1350, 1445]), [52.5, 52.5, 58., 65., 67.5, 61., 47.5, 38., 42., 47.5])        # середина белой ленты
LW = 4.7                                                                                                                       # половина её высоты
srez = PC(np.r_[YB([20, 100, 200, 300, 400, 500, 600, 700, 800]), 60, 88, 92, 97, 104, 118, 134, 150], [63, 63.5, 65, 68, 73, 81, 91, 104, 119.5, 125, 118, 75, 54, 48.5, 52, 58, 59])   # верхний край синего
verh = PC([-150, 0, YB(800), 30, 60, YB(1180), 105, 150], [121, 121, 119, 112, 97, 83, 77, 70])                              # высота по середине
pol = PC([-150, -100, -40, 20, 70, 105, 135, 150], [45, 43.5, 44, 41, 36, 36.5, 41, 43])                                     # стелька
def F_(st):
    C, LC = kontur(); x = np.arange(-72, 72 + st, st); y = np.arange(-HL - 4, HL + 4 + st, st); z = np.arange(-2 * st, 122, st); X, Y = np.meshgrid(x, y, indexing='ij'); P = Polygon(C); d_, iu = cKDTree(C).query(np.c_[X.ravel(), Y.ravel()]); D = (np.where(rast(P, X, Y).ravel(), d_, -d_)).reshape(X.shape).astype(np.float32); u = (iu * LC / len(C)).reshape(X.shape); yc = Y
    hw = np.array([max((D[:, j]).max(), 1) for j in range(len(y))]); hw = nd.gaussian_filter1d(np.maximum(hw, 50), 6 / st); R = np.broadcast_to(hw, X.shape)
    t = np.clip(D / R, 0, 1); zr = verh(np.clip(yc, -150, 150)); z0 = lenta(np.clip(yc, -HL, HL)) - 6
    # ---- низ ----
    konec = ss((np.abs(yc) - 70) / 60.); A = 10 + 15 * konec; H = 24 + 16 * konec; zb = np.where(D < A, H * (1 - np.clip(D / A, 0, 1) ** .67), 0.)
    rec = np.zeros_like(D); bc = np.zeros(D.shape, np.uint8)
    def vyr(P_, h, sk=1.): nonlocal rec; rec = np.maximum(rec, np.clip(dist(P_, X, Y, st) / sk, 0, h))
    zer = lambda P_: [P_, shapely.affinity.scale(P_, -1, 1, origin=(0, 0))]
    kan = Polygon(NV([(300, 330), (380, 372), (700, 372), (1190, 372), (1330, 345), (1420, 355), (1455, 395), (1420, 435), (1330, 445), (1190, 418), (700, 418), (380, 418), (300, 460), (322, 395)])).buffer(2).buffer(-2); vyr(kan, 3.2)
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
    for pan, orn in ((sred, osr), (nos_, ono), (pya_, opy)):
        for q, o in zip(zer(pan), zer(orn)): vyr(q.difference(o), 1.2) if pan is sred else vyr(q.difference(unary_union([o, shapely.affinity.scale(o, -1, 1, origin=(0, 0))])), 1.2)
    # ---- узор верха ----
    tri = [([(1620, 350), (1800, 345), (1690, 497)], 0), ([(1815, 350), (1720, 500), (1915, 500)], 1), ([(1843, 350), (2012, 345), (1945, 497)], 0), ([(1715, 512), (1918, 512), (1815, 642)], 2), ([(1700, 527), (1630, 700), (1785, 655)], 0), ([(1937, 527), (1855, 655), (2010, 710)], 0)]
    td = np.full(D.shape, -99., np.float32); tc = np.zeros(D.shape, np.uint8)
    for p, v in tri:
        d = dist(shapely.affinity.scale(Polygon(TV(p)), 1.07, 1.05, origin=(0, 50)).buffer(-.8, join_style=2).buffer(.8), X, Y, st); s = d > -.01; td = np.maximum(td, d)
        c = {0: np.where(d < 3.4, WHT, np.where(d < 5.4, RED, np.where(d < 8.9, WHT, RED))), 1: np.where(d < 3.2, RED, np.where(d < 4.9, BLU, WHT)), 2: np.where(d < 3.1, WHT, np.where(d < 5., RED, np.where(d < 6.3, BLU, WHT)))}[v]; tc = np.where(s, c, tc)
    td = np.where((yc > 5) & (yc < 95), td, -99.)
    BV = lambda q: [(float(YB(a)), float(ZB(b))) for a, b in q]
    zav = unary_union([shtrih(BV([(752, 243), (757, 222), (732, 206), (706, 222), (704, 250), (735, 269), (790, 262), (845, 243), (900, 236), (945, 252), (965, 272)])), shtrih(BV([(828, 274), (850, 294), (890, 296), (918, 276), (908, 253), (884, 255), (880, 276)]), 1.6, 1.6),
        shtrih(BV([(935, 262), (965, 266), (1005, 270), (1035, 305), (1085, 372), (1122, 402), (1157, 395), (1165, 370), (1145, 356), (1130, 372)])), shtrih(BV([(985, 268), (938, 290), (922, 322), (945, 350), (985, 348), (996, 322), (975, 308), (958, 322)]), 1.6, 1.6), shtrih(BV([(975, 350), (1005, 358), (1030, 362), (1050, 352)]), 1.5, 1.5), Polygon(BV([(940, 268), (950, 240), (962, 236), (972, 246), (990, 268), (965, 282)]))])
    sy, sz = np.meshgrid(y, z, indexing='ij'); zd = dist(zav, sy, sz, st); lin = Polygon(BV([(500, 465), (560, 455), (650, 457), (760, 478), (860, 512), (930, 540), (925, 548), (800, 547), (680, 533), (580, 510), (520, 487)])).buffer(1.); ld = dist(lin, sy, sz, st)
    obv = Polygon(BV([(335, 500), (400, 445), (520, 405), (650, 400), (800, 425), (930, 475), (1045, 545), (1000, 590), (850, 600), (650, 585), (470, 550)])).buffer(6).buffer(-3); od = dist(obv, sy, sz, st)
    bor = unary_union([LineString(BV([(0, 455), (150, 478), (330, 482)])), LineString(BV([(1040, 540), (1200, 540), (1330, 505), (1460, 440)]))]); bd = dist(bor.buffer(1.1), sy, sz, st)
    # лента: красная волна с листочками
    per = LC / round(LC / 15.5); ph = u / per * 2 * np.pi; lz = lenta(np.clip(yc, -HL, HL))
    S = (len(x), len(y), len(z)); F = np.empty(S, np.float32); Cc = np.empty(S, np.uint8); pl = pol(np.clip(yc, -150, 150)); sr = srez(np.clip(yc, -150, 150))
    polin = D - 12.                                                                    # полость: сколько до стенки
    pf = pl + 7 * (1 - np.sqrt(np.clip(1 - (1 - np.clip(polin / 9., 0, 1)) ** 2, 0, 1)))                # чаша
    # линии на стельке
    gr = np.zeros_like(D); 
    for q in (5., 8.5, 12.): gr = np.maximum(gr, np.clip(.75 - np.abs(polin - q), 0, .6) * (yc < (-35 + q * 6)))
    for a in (0, 6, 12): c_ = np.interp(yc, [-60, -20, 20, 60], [22 - a, 6 - a, -4 - a, -14 - a * 1.6]); gr = np.maximum(gr, np.clip(.75 - np.abs(X - c_), 0, .6) * (yc > -62) * (yc < 45 + a))
    for cx, cy, rx, ry in ((-19, 105, 15, 21), (15, 107, 17, 22)): e = np.sqrt(((X - cx) / rx) ** 2 + ((yc - cy) / ry) ** 2); gr = np.maximum(gr, np.clip(.75 - np.abs(e - 1) * (rx + ry) / 2, 0, .6))
    for q in range(5): gr = np.maximum(gr, np.clip(.75 - np.abs(yc - 62 - q * 4.5), 0, .6) * (np.abs(X + 2) < 10 - q))
    pf = pf - gr; gub = np.interp(yc, [-150, -90, -45, -15, 92, 100, 118, 150], [68, 68.5, 66, 52, 45, 46, 49, 52])                                # верх чёрной губы
    for i, zz in enumerate(z):
        w = np.clip((zz - z0) / (zr - z0), 0, 3); p = 1.95; q = ((1 - t) ** p + w ** p) ** (1 / p); g = np.sqrt(((1 - t) ** (p - 1) / R) ** 2 + (w ** (p - 1) / (zr - z0)) ** 2) / np.maximum(q, 1e-3) ** (p - 1); g = np.maximum(g, 1 / 130.); fo = np.where(zz > z0, (1 - q) / g, D)
        fo = np.minimum(fo, D)
        side = 4. ; zdi = zd[:, i][None]; ldi = ld[:, i][None]; odi = od[:, i][None]
        rz = np.where(zz < sr - 2.5, np.clip(np.maximum(td, np.where((np.abs(X) > 18) & (td < -1.2), zdi, -9.)), 0, 1.3), 0)     # выпуклый узор
        rl = np.clip(LW + .3 - np.abs(zz - lz), 0, .9)
        ro = 3.2 * ss(odi / 8.) ; rb = -1. * np.clip(bd[:, i][None], 0, 1)
        fs = fo + np.maximum(rz, rl) + ro + rb                                          # снаружи внутрь +
        fb = (zz - zb - rec) * np.where(D < A, .72, 1.)
        strp = np.minimum(fs, fb)
        # щель сбоку: карман, потолок поднимается наружу под 45°
        gl = np.maximum(D, 0); kar = np.minimum(ld[:, i][None] - 0, 13. - gl); up = ld[:, min(len(z) - 1, i + 0)][None]
        zt_ = np.interp(y, *map(np.array, zip(*[(yy, zz_) for yy, zz_ in zip(YB([500, 560, 650, 760, 860, 930]), ZB([465, 455, 457, 478, 512, 540]))])))[None]
        kar = np.minimum(kar, (zt_ + 1.2 - zz - gl * .85) * .76); kar = np.where(np.abs(X) > 20, kar, -9.)
        # полость ноги
        cav = np.minimum(np.minimum(np.minimum(polin + np.clip((zz - pl) * .1, 0, 3), fo - 4.8), (zz - pf) * .96), 60.)
        top = (sr - zz) * np.where((yc > 86) & (yc < 100), .3, .8)
        shr = np.clip((zz - pl) * .1, 0, 3); guba = np.minimum(np.minimum(polin + shr + 3., (gub - zz) * .8), np.minimum(zz - pl, fo - 1.)); guba = np.where((yc < -8) | (yc > 99), guba, -9.); f = np.minimum(np.maximum(np.minimum(strp, top), guba), np.minimum(-cav, -kar)); F[:, :, i] = f
        c = np.full(D.shape, BLU, np.uint8)
        c[(kar > -1.6)] = BLK
        c[(cav > -2.6) & (zz < gub) & (D > 9)] = BLK; c[(guba > -.6) & (zz > pl)] = BLK; c[(zz > pf - 2.6) & (D > 11) & (cav < 1) & (zz < pf + 1)] = BLK
        n = np.abs(zz - lz) < LW; a_ = (zz - lz); vol = np.abs(a_ - 2.1 * np.sin(ph)) < .95; f2 = (ph / np.pi) % 1; lst = ((np.abs((f2 - .5) * per / 2) + .6 * np.abs(a_ + 1.7 * np.sign(np.sin(ph)))) < 1.7); m = n & (fs < 3.4); c[m] = WHT; c[n & (fs < 1.25) & (vol | lst)] = RED
        mt = (td > 0) & (fs < 3.) & (zz > z0) & (zz < sr); c = np.where(mt, np.where((tc == RED) & (fs > 1.3), WHT, tc), c); c[(td <= -1.2) & (zdi > 0) & (np.abs(X) > 18) & (fs < 3.) & (zz < sr - 1)] = WHT
        b = zz - zb; c = np.where((bc > 0) & (b < 2.4), np.where((bc == RED) & (b > 1.4), WHT, bc), c); Cc[:, :, i] = c
    return F, Cc, (x, y, z)
if __name__ == '__main__':
    F, C, o = F_(float(sys.argv[2])); import os; os.makedirs(sys.argv[1], exist_ok=True); np.save(sys.argv[1] + '/F.npy', F); np.save(sys.argv[1] + '/C.npy', C); np.savez(sys.argv[1] + '/os.npz', x=o[0], y=o[1], z=o[2]); m = F > 0; l, n = nd.label(m); s = nd.sum(m, l, range(1, n + 1)); print('кусков', n, 'объём %.0f см³' % (m.sum() * float(sys.argv[2]) ** 3 / 1000), sorted(s)[-3:]); q = np.argwhere(m); print([(o[i][q[:, i].min()].round(1), o[i][q[:, i].max()].round(1)) for i in range(3)])
