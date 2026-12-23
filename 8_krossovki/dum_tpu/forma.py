"""Шлёпанец «Доктор Дум» целиком из TPU: форма. X поперёк, Y к носку, Z вверх; всё в мм взрослой стопы 25,5 см, деталь = форма × K.
Низ — чёрная чешуя-броня, капюшон — зелёная вязка, маска — белая гладкая (лицо), глаза красные, рот и щёки — чёрная сетка.
Печать подошвой вниз без опор: потолок над ногой нигде не положе TH от вертикали, по коньку полоска 2·FL мм.
Стопа: STOPA=200 перед командой — детский 20 см."""
import math, os, numpy as np, shapely
from scipy.spatial import cKDTree
from scipy.interpolate import PchipInterpolator as PC
from scipy.ndimage import distance_transform_edt as EDT, gaussian_filter1d as G1, gaussian_filter as GF, map_coordinates
from shapely.geometry import Polygon, LineString, Point
from shapely.ops import unary_union
from shapely import affinity
STOPA = float(os.environ.get('STOPA', 255)); K = STOPA / 255.
TH = math.radians(50.); CT = 1 / math.tan(TH); ST_, CS_ = math.sin(TH), math.cos(TH)
FL = 2.4 / K                                                # половина полоски под коньком
E0 = 3.8 / K                                                # насколько низ шире полости
TK, TM, TO = 1.7 / K, 1.9 / K, 2.8 / K                      # толщина: капюшон, маска, верх у входа (чтобы край не гулял при печати)
LIN, LAP = .85 / K, 6.                                      # белое заходит под зелёный край изнутри: толщина и ширина нахлёста
BLK, RED, WHT, GRN = 1, 2, 3, 4
def ss(t): t = np.clip(t, 0, 1); return t * t * (3 - 2 * t)
def closed(half, sig=5.0, n=2400):
    """Половина контура от пятки (0, y) к носку (0, y) -> замкнутая гладкая кривая."""
    P = np.array(half, float); Q = np.r_[P, (P * (-1, 1))[::-1][1:-1]]; Q = np.r_[Q, Q[:1]]; L = np.r_[0, np.cumsum(np.hypot(*np.diff(Q, axis=0).T))]; u = np.linspace(0, L[-1], n, endpoint=False)
    C = np.c_[np.interp(u, L, Q[:, 0]), np.interp(u, L, Q[:, 1])]; C = np.c_[G1(C[:, 0], sig / (L[-1] / n), mode='wrap'), G1(C[:, 1], sig / (L[-1] / n), mode='wrap')]
    L = np.r_[0, np.cumsum(np.hypot(*np.diff(np.r_[C, C[:1]], axis=0).T))]; u = np.linspace(0, L[-1], n, endpoint=False); C = np.r_[C, C[:1]]; return np.c_[np.interp(u, L, C[:, 0]), np.interp(u, L, C[:, 1])], L[-1]
class SD:
    """Расстояние до контура (внутри +) и длина вдоль контура от пятки."""
    def __init__(s, C, L): s.C, s.L, s.n, s.t, s.P = C, L, len(C), cKDTree(C), Polygon(C)
    def __call__(s, x, y):
        q = np.c_[np.ravel(x), np.ravel(y)]; _, i = s.t.query(q); best = np.full(len(q), 1e9); u = np.zeros(len(q))
        for a in (-1, 0):
            A = s.C[(i + a) % s.n]; B = s.C[(i + a + 1) % s.n]; v = B - A; w = np.clip(((q - A) * v).sum(1) / (v * v).sum(1), 0, 1); d = np.hypot(*(q - A - v * w[:, None]).T); m = d < best; best = np.where(m, d, best); u = np.where(m, ((i + a) % s.n + w) * s.L / s.n, u)
        ins = shapely.contains_xy(s.P, q[:, 0], q[:, 1]); return np.where(ins, best, -best).reshape(np.shape(x)), u.reshape(np.shape(x))
# ---------- контуры и высоты ----------
CAV = [(0, -131), (14, -129.5), (26, -123), (34, -111.5), (37.5, -95), (39, -70), (42, -40), (48, -5), (53, 28), (55.5, 54), (55.5, 76), (53, 95), (47, 111), (36.5, 124.5), (21, 134.5), (0, 139.5)]
UC, LC = closed(CAV); SDC = SD(UC, LC)
_y = np.array([-160, -135, -80, -30, 40, 90, 136, 160.]); zin = PC(_y, [12.6, 12.4, 12.1, 10.6, 8.3, 8.2, 9.3, 9.6])                   # стелька
zsh = PC([-160, -50, 0, 15, 27.5, 40, 52.5, 67.5, 87.5, 105, 136, 160], [63, 61, 57.8, 54.5, 50.0, 45.3, 40.6, 35.3, 30.2, 27.2, 22.8, 22.2])   # где стенка переходит в скат
zst = PC([-160, -138, -100, -50, 0, 50, 100, 143, 160], [25, 25, 24.4, 22.2, 19.3, 16.4, 14.6, 14.0, 14.0])                          # верх чёрного низа
yop = PC([0, 22, 30, 43, 58, 76, 98, 123], [-77, -62, -46, -26, -9, 7, 20, 27])                                                        # край входа: y от высоты
PHI = math.radians(48.); SP, CP = math.sin(PHI), math.cos(PHI)                                                                          # куда смотрит лицо
fb = lambda y, z: z * CP - y * SP
def roof(D, r=12.):                                         # высота свода над плечом на глубине D
    t = r * (1 - math.cos(TH)); return np.where(D < t, -r * math.tan(TH / 2) + np.sqrt(np.clip(r * r - (r - np.clip(D, 0, r)) ** 2, 0, None)), D * CT)
_cy = np.arange(-170., 170., .25); _cd = SDC(np.zeros_like(_cy), _cy)[0]; _cc = zsh(_cy.clip(-160, 160)) + roof(np.maximum(_cd, 0)) + .6 - (FL * CT + .6) * ss((_cd - 4.) / 30.); _cn = 1 / np.sqrt(1 + np.gradient(_cc, .25) ** 2); _ci = np.where(_cd > 1.5, 0., 1.)
def capd(y, z):
    """Расстояние по нормали до полоски под коньком (она срезает острый угол свода); за носком её нет."""
    return np.where(np.interp(y, _cy, _ci) > 0, -99., (z - np.interp(y, _cy, _cc)) * np.interp(y, _cy, _cn))
class Grid:
    """Половина (x >= 0) сетки в мм взрослой формы и всё, что не зависит от высоты."""
    def __init__(s, st, y0=-147., y1=155., x1=70.):
        s.st = st; s.x = np.arange(0, x1, st); s.y = np.arange(y0, y1, st); s.X, s.Y = np.meshgrid(s.x, s.y); X, Y = s.X, s.Y
        s.D, s.u = SDC(X, Y); s.D = s.D.astype(np.float32); s.u = s.u.astype(np.float32)
        s.zi = (zin(Y) + 2.4 * (1 - np.sqrt(np.clip(1 - (1 - np.clip(s.D / 5., 0, 1)) ** 2, 0, 1)))).astype(np.float32); s.zs = zsh(Y).astype(np.float32); s.zt = zst(Y).astype(np.float32)
# ---------- лицо: рельеф и цвет на плоскости взгляда (a — вбок, b — вверх по лицу) ----------
R_ = .2; A0, A1, B0, B1 = -62., 62., -112., 74.
_a = np.arange(A0, A1, R_); _b = np.arange(B0, B1, R_); AA, BB = np.meshgrid(_a, _b); aa = np.abs(AA)
def rnd(P, r): return P.buffer(-r).buffer(2 * r).buffer(-r) if r else P
def poly(half, r=0.): return rnd(Polygon([(max(a, 0.), b) for a, b in half] + [(-a, b) for a, b in half[::-1]]).buffer(0), r)   # половина a >= 0 -> симметричная фигура
def pair(pts, r=0.): P = rnd(Polygon(pts).buffer(0), r); return unary_union([P, affinity.scale(P, -1, 1, origin=(0, 0))])
def sd(P): m = shapely.contains_xy(P, AA, BB); return (EDT(m) - EDT(~m)) * R_          # расстояние: внутри +
bev = lambda d, h, w=None: h * np.clip(d / (w or abs(h)), 0, 1)          # площадка высотой h со скосом
def crop(M): return M[:, len(_a) // 2:]
MASK = poly([(0, 11.5), (17, 11), (31, 7.5), (40.5, 0), (45.5, -11), (47, -24), (46.6, -40), (46.6, -60), (45, -74), (41, -88), (34, -100), (0, -108)], 3.)
BROW = pair([(4.8, -19.5), (4.8, -9), (12, -5.5), (24, 1.5), (34, 5.2), (43.5, -4.5), (44.5, -11), (37.5, -11), (22, -14.6), (10.5, -20.6)], .9)
EYE = pair([(9.4, -23.4), (22, -17.4), (38.6, -13.4), (38.6, -26.2), (30, -28.6), (12.2, -29.2)], .9)
LENS = pair([(13.4, -23.8), (23, -19.4), (36.2, -16.2), (36.2, -24.4), (29.4, -26.3), (14.8, -26.9)], .8)
FRAME = pair([(7.2, -23.6), (9.4, -23.4), (12.2, -29.2), (30, -28.6), (38.6, -26.2), (38.6, -13), (41.4, -13), (41.4, -28), (31, -31.6), (10.4, -32.4)], .6)
MOUTH = poly([(0, -59.5), (18.5, -59.5), (32.5, -73.5), (27.5, -77.4), (17, -70.5), (0, -70.5)], .6)
POST = pair([(12.6, -57), (16.4, -57), (16.4, -73), (12.6, -73)])
LIPU = poly([(0, -52.5), (20, -53), (37.5, -72), (33.8, -75.8), (32.5, -73.5), (18.5, -59.5), (0, -59.5)], .6)
LIPD = poly([(0, -70.5), (17, -70.5), (27.5, -77.4), (32.5, -74.6), (34.6, -77.6), (28, -83.4), (17, -78.4), (0, -78.4)], .6)
VENT = pair([(39.2, -38), (45, -34), (52, -34), (52, -64), (44.6, -64), (41.2, -57), (37.6, -47)], .8)
CHEEK = pair([(8.5, -34), (41, -33.5), (39.2, -38), (37.6, -47), (39.4, -52.5), (21, -43.4), (9.5, -36.5)], .5)             # пластина под глазом
SEAM = unary_union([LineString(p).buffer(1.0) for q in (1, -1) for p in ([(7 * q, -33.5), (20.4 * q, -42.6), (40 * q, -53.6)],)])
CHIN = poly([(0, -81.6), (16, -81.8), (28, -86.6), (30, -93), (26, -104), (0, -108)], 2.)
RIV = [(9, -14.6), (17.6, -10.4), (26.8, -5.6), (36.4, -2.6), (40.2, -7.8), (15, -36.9), (25.5, -36.4), (35.5, -36.8), (31.5, -44.4), (6, -56), (17, -56.2), (25.4, -63.2), (33.8, -72.2), (8, -74.6), (20.5, -76.6), (29.4, -79.2), (16, 5.6), (42.8, -20.6), (42.4, -69), (40, -79)]
def polog(M, k=.6):
    """Бугорки: сторона, что вверх по лицу, не круче k — иначе верхушка печатается отдельным островком."""
    M = M.copy()
    for i in range(1, len(M)): M[i] = np.maximum(M[i], M[i - 1] - k * R_)
    return M
def relief():
    dM = sd(MASK); d = .4 * np.clip(dM / 5, 0, 1); b = sd(BROW); d = np.maximum(d, bev(b, 2.0) + bev(b - 2.3, 1.1)); d = np.maximum(d, bev(sd(FRAME), 1.7)); d = np.maximum(d, bev(sd(CHEEK), 1.1)); l = sd(LIPD); d = np.maximum(d, bev(sd(LIPU), 1.9)); d = np.maximum(d, bev(l, 2.6))
    d = np.maximum(d, 3.2 * np.sin(np.pi / 2 * np.clip(sd(CHIN) / 8., 0, 1))); d = d - 1.2 * np.clip(sd(SEAM) / .7, 0, 1)
    # нос: гранёный клин с острым гребнем, снизу срезан
    t = np.clip((-18.5 - BB) / 29.5, 0, 1); w = 2.9 + 10.4 * t; hr = 3.6 + 8.0 * t; he = 1.7 + 1.3 * t; wc = .7 + 1.0 * t; k = np.clip((aa - wc) / (w - wc), 0, 1); nose = hr + (he - hr) * k; low = -48.5 - 2.4 * (1 - aa / 13.3)
    nose = np.minimum(nose, np.minimum(np.minimum((w - aa) * 2.2, (BB - low) * 1.6), (-16.5 - BB) * 1.5)); d = np.maximum(d, nose)
    clip = poly([(0, -13.2), (3.4, -13.2), (4.2, -20), (0, -20)], .4); d = np.maximum(d, bev(sd(clip), 4.4, 2.)) - .8 * (np.abs(aa - 1.5) < .5) * (sd(clip) > .6)
    rv = np.zeros_like(d)
    for a, c in RIV:
        for q in (1, -1): r = np.hypot(AA - q * a, BB - c); rv = np.maximum(rv, 1.35 * np.sqrt(np.clip(1 - (r / 2.1) ** 2, 0, 1)))
    d = d + polog(rv)
    e = sd(EYE); m = sd(MOUTH.difference(POST)); v = np.minimum(sd(VENT), dM + 2.6); L = sd(LENS)
    q = np.minimum.reduce([np.abs((AA * c + BB * s) / 4.4 % 1 - .5) for c, s in ((1, 0), (.5, .866), (-.5, .866))]); mesh = polog(GF(np.where(q > .19, .8, 0.), 1.2))   # сетка
    d = np.where(e > 0, -.3 * np.clip(e, 0, 1), d); d = np.where(L > 0, -.3 + 1.0 * np.clip(L / .9, 0, 1), d)
    for f in (m, v): d = np.where(f > 0, -.4 * np.clip(f, 0, 1) + mesh * np.clip(f / 1.2 - .3, 0, 1), d)
    p = sd(MOUTH.intersection(POST)); d = np.where(p > 0, .9 * np.clip(p / .5, 0, 1), d)
    dv = np.maximum(dM, v); d = np.where(dv > -.6, d, 0); g = lambda M, s=0: crop((GF(M, s) if s else M).astype(np.float32))
    return g(d, .7), g(dv, 1.6), g(np.maximum.reduce([e, m, np.where(v > 0, np.maximum(v, .9), v + .5)]), 1.2), g(L, 1.2)
REL, DMS, DKK, DRR = relief()                               # рельеф, край маски, чёрные места (глазницы, рот, щёки), красные глаза
def look(M, a, b): return map_coordinates(M, [(b - B0) / R_, a / R_], order=1, mode='nearest', prefilter=False)
# ---------- вязка, чешуя, коса ----------
NW = 2 * round(LC / 7.4 / 2); PW = LC / NW; HR = 6.2        # петля: ширина и высота
def knit(u, v):
    p = ((u / PW) % 1.) - .5; r = 2 * np.abs(p); B = np.sqrt(np.clip(1 - (2 * r - 1) ** 2, 0, 1)); f = (v / HR + 1.15 * np.abs(p)) % 1.; E = 1 - np.abs(2 * f - 1) ** 3; return 1.35 * B * (.35 + .65 * E)
NP_ = 2 * round(LC / 31. / 2); PP = LC / NP_
def plates(u, zt, z):
    """чешуя-броня по борту: внизу крупные ступенчатые пластины от самого стола, сверху между ними второй ряд внахлёст; заклёпки"""
    kz = np.maximum(zt, 1) / 20.; s = z / kz; d = np.zeros_like(u); x = lambda sh: ((u / PP + sh) % 1. - .5) * PP
    def tr(x, w0, w1, lo, hi): return np.minimum(np.minimum((w0 + (w1 - w0) * (s - lo) / (hi - lo)) - np.abs(x), hi - s), (s - lo) * np.minimum(kz, 1.) + (9 if lo <= 0 else 0))          # трапеция: расстояние до края
    X2 = x(.5); e = tr(X2, 9.5, 12.5, 9.6, 18.2); d = np.maximum(d, bev(e, 1.5, 1.4) + bev(e - 2.4, .8, .8)); X1 = x(0.); e = tr(X1, 13.6, 10.2, 0, 12.2); d = np.maximum(d, bev(e, 2.3, 1.7) + bev(e - 2.7, 1.1, .9))
    for X, xs, zc in ((X1, 5.6, 6.), (X2, 6.2, 14.8)):
        r = np.hypot(np.abs(X) - xs, (s - zc) * kz); d = d + np.where(r < 1.7, 1.1 * np.sqrt(np.clip(1 - (r / 2.) ** 2, 0, 1)), np.clip(.58 - 1.1 * (r - 1.7), 0, None))    # заклёпка с пологим краем: снизу не положе 48°
    return d
def braid(x, y):                                            # коса по коньку: пряди «ёлочкой»
    p = (-y / 6.4 + np.abs(x) / 5.2) % 1.; return 2.1 * np.sqrt(np.clip(1 - (x / 4.4) ** 2, 0, 1)) * (.55 + .45 * np.sqrt(np.clip(1 - (2 * p - 1) ** 2, 0, 1)))
def prof(D, h, r=12.):                                      # расстояние до внутренней поверхности верха (внутри ноги −): стенка, скругление, скат TH
    a = -D; b = h * ST_ - D * CS_; cD, ch = r, -r * math.tan(TH / 2); vx, vh = D - cD, h - ch
    arc = (vh > 0) & (vx < 0) & (vh * CS_ < -vx * ST_); return np.where(arc, np.hypot(vx, vh) - r, np.where(vh <= 0, a, b))
def border(ff=1.4):
    """Край маски в пространстве: от каждой точки края на плоскости лица идём вдоль взгляда до середины стенки."""
    from skimage.measure import find_contours
    M = np.concatenate([DMS[:, :0:-1], DMS], 1); L = max(find_contours(M, 0.), key=len); a = (L[:, 1] - DMS.shape[1] + 1) * R_; b = B0 + L[:, 0] * R_; m = a >= -.3; a, b = np.abs(a[m]), b[m]
    c = np.arange(175., -40., -.5); A = np.repeat(a[:, None], len(c), 1); B = np.repeat(b[:, None], len(c), 1); Y = -B * SP + c * CP; Z = B * CP + c * SP
    f = np.maximum(prof(SDC(A, Y)[0], Z - zsh(Y.clip(-160, 160))), capd(Y, Z)); hit = f < ff; i = hit.argmax(1); ok = hit.any(1) & (i > 0); j = np.arange(len(a)); t = (f[j, i - 1] - ff) / (f[j, i - 1] - f[j, i] + 1e-9)
    cc = c[i - 1] - .5 * t; P = np.c_[a, -b * SP + cc * CP, b * CP + cc * SP][ok]; P = P[P[:, 2] > 12]; return cKDTree(np.r_[P, P * (-1, 1, 1)])
KRAI = border()
def fields(g, z):
    """Слой на высоте z (половина x >= 0), поля > 0 внутри: S — чёрный низ, U — верх, W — белое, K — чёрное в маске, R — красное; None — нет."""
    D, u, Y, X = g.D, g.u, g.Y, g.X; r = dict(S=None, U=None, W=None, K=None, R=None)
    if (z < g.zt + .5).any():
        De = D + E0; Ds = De + np.minimum.reduce([plates(u, g.zt, z - .3 * j) + .33 * j for j in range(9) if z > .3 * j]); q = 2.2; hl = ss((-63 - Y) / 12.); tp = g.zt - np.where(De < q, q - np.sqrt(np.clip(q * q - (q - np.clip(De, 0, q)) ** 2, 0, None)), 0) * hl - np.where(D > -q, (q - np.sqrt(np.clip(q * q - (q + np.clip(D, -q, 0)) ** 2, 0, None))) * hl, 0)    # пластины и заклёпки снизу не положе 48°
        r['S'] = np.minimum(np.minimum(Ds, tp - z), -np.minimum(D, z - g.zi))
    q = (Y - yop(z)) / math.sqrt(1 + float(yop.derivative()(z)) ** 2)
    if (q > 0).any() and z > 12.5:
        h = z - g.zs; f = np.maximum(prof(D, h), capd(g.y, z)[:, None].astype(np.float32)); b = fb(Y, z); front = ss((Y - 38) / 12.); dM = np.where(front > .02, look(DMS, X, b), -30.); rel = look(REL, X, b); m = ss(dM / 3. + .5); out = np.full(X.shape, 30., np.float32); n = (dM <= 0) & (f > -1) & (f < 9) & (q > 0) & (dM > -29); out[n] = KRAI.query(np.c_[X[n], Y[n], np.full(n.sum(), z)], distance_upper_bound=30.)[0].clip(0, 30); hem = 3.6 * np.sqrt(np.clip(1 - ((out - 3.9) / 3.9) ** 2, 0, 1))
        T = TK + (TM - TK) * m + (TO - TK) * ss((22 - q) / 14.) * ss(h / 8.) * (1 - m); v = np.where(h > 0, h / CS_, h) + 60; edge = np.clip((out - 7.4) / 1.4, 0, 1) * np.clip((q - 7.2) / 1.2, 0, 1); dz = np.clip(z - g.zt, 0, None); T = T + 1.0 * np.clip(1 - dz / 5., 0, 1) ** 2; kn = knit(u, v)
        br = np.where(h > 6, braid(X, Y), 0); kn = np.where(X < 4.4, np.maximum(br, kn * np.clip(X - 3.4, 0, 1)), kn); kn = kn * ss(dz / 3. + .1); rim = np.where(q < 7.2, 2.3 * np.sqrt(np.clip(1 - ((q - 3.6) / 3.6) ** 2, 0, 1)), 0)
        dl = np.where(dM > 0, rel, np.maximum(np.maximum(kn * edge, hem), rim * np.clip((out - 2) / 3., 0, 1))); TT = T + dl; TT = np.where(h < 0, np.minimum(TT, E0 - .1 + .85 * dz), TT); dl = TT - T; r['U'] = np.minimum(np.minimum(np.minimum(f, TT - f), q), z - g.zt + .02)
        if (dM > -LAP).any():
            r['W'] = np.maximum(dM, np.minimum(dM + LAP, LIN - f)); k = look(DKK, X, b); l = look(DRR, X, b); on = front > .02; r['K'] = np.where(on, np.minimum(k, f - LIN), -9.); r['R'] = np.where(on, np.minimum(l, f - (T + dl - 1.25 / K)), -9.)
    return r
def layer(g, z):
    """Для вида: поле тела и цвет."""
    r = fields(g, z); F = np.full(g.D.shape, -9., np.float32); C = np.zeros(g.D.shape, np.uint8)
    if r['U'] is not None:
        F = r['U'].copy(); C[F > 0] = GRN
        if r['W'] is not None: C[(F > 0) & (r['W'] > 0)] = WHT; C[(F > 0) & (r['K'] > 0)] = BLK; C[(F > 0) & (r['R'] > 0)] = RED
    if r['S'] is not None: m = r['S'] > 0; C[m] = BLK; F = np.maximum(F, r['S'])
    return F, C
def depth(x, y, z):                                         # расстояние от внутренней поверхности верха наружу
    return np.maximum(prof(SDC(x, y)[0], z - zsh(y)), capd(y, z))
