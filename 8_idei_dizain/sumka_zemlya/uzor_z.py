"""Узор сумки «Земля»: карта (настоящие берега, world-atlas / Natural Earth), плетёный океан, шнур вдоль берегов.
На картинке владельца карта лежит ровной сеткой: перёд x = 57,6 + 1,10·долгота, зад x = 1,13·(долгота − 104), высота = 64 + 1,17·широта."""
import os, json, math, numpy as np, shapely
from shapely.geometry import Polygon, MultiPolygon, box
from shapely.ops import unary_union
from shapely import affinity
from scipy.ndimage import distance_transform_edt as edt
import forma as f
TUT = os.path.dirname(os.path.abspath(__file__)); HL = f.HL
NET, GOL, SVE, ZOK, BER, ZEM, BEL, SHN = range(8)              # метки: пусто, синяя клетка, светлая клетка, зелёная клетка, берег/кант, зелёная суша, белая суша, шнур сбоку
CV = {NET: (40, 40, 45), GOL: (45, 135, 228), SVE: (125, 200, 246), ZOK: (120, 175, 75), BER: (140, 208, 246), ZEM: (136, 192, 82), BEL: (238, 236, 230), SHN: (112, 165, 70)}
def sushа_():
    d = json.load(open(TUT + '/karta/land-50m.json')); s, t = d['transform']['scale'], d['transform']['translate']; A = [np.cumsum(np.array(a), 0) * s + t for a in d['arcs']]
    def kol(r):
        q = np.vstack([(A[i] if i >= 0 else A[~i][::-1])[(1 if j else 0):] for j, i in enumerate(r)]); d = np.diff(q[:, 0], prepend=q[0, 0]); q[:, 0] -= 360 * np.cumsum(np.rint(d / 360)); return q      # Чукотка перешагивает 180-й меридиан — не рвать
    out = []
    for g in d['objects']['land']['geometries']:
        for p in (g['arcs'] if g['type'] == 'MultiPolygon' else [g['arcs']]): out.append(Polygon(kol(p[0]), [kol(h) for h in p[1:]]).buffer(0))
    return unary_union([g for p in out for g in getattr(p, 'geoms', [p])])
GORY = [[(-128, 70), (-118, 62), (-114, 55), (-109, 47), (-104, 40), (-102, 32), (-101, 25), (-99, 19), (-104, 19.5), (-109, 26), (-116, 31), (-121, 36), (-125, 42), (-125, 50), (-132, 57), (-140, 62)],
        [(-75, 58), (-75, 85), (-10, 85), (-10, 58)],
        [(-79, 9), (-74, 7), (-74, -3), (-73, -10), (-67, -15), (-65, -20), (-64.5, -27), (-67, -35), (-67.5, -45), (-68, -54), (-76, -54), (-75, -40), (-72, -20), (-77, -13), (-82, -5), (-81, 2)],
        [(-42, -4), (-36, -5), (-37, -11), (-43, -12)],
        [(-18, 28), (-10, 33), (0, 36), (11, 38), (20, 33), (33, 32), (36, 24), (39, 16), (30, 14), (20, 15.5), (0, 16.5), (-18, 17)],
        [(11, -16), (22, -15), (33, -20), (34, -28), (28, -34), (16, -35)], [(-10, 43), (1, 42), (0, 37), (-9, 36.5)]]
PUST = [[(33, 41), (45, 43), (50, 50), (62, 54), (75, 53), (85, 51), (95, 52), (108, 49), (119, 48), (122, 43), (112, 39), (104, 36.5), (103, 30.5), (96, 28), (88, 28), (80, 30.5), (75, 33), (72, 28), (66, 25), (57, 26.5), (50, 29), (46, 34), (40, 36.5), (33, 36.5)],
        [(35, 31), (48, 31), (56, 25), (60, 21.5), (52, 15.5), (43, 12), (38, 22)], [(42, 12), (52, 12), (47, 2.5), (41, -2), (38, 5)], [(19, 32), (34, 32), (38, 20), (36, 15), (19, 15)],
        [(22, -19), (34, -19), (33, -29), (26, -35), (20, -35)], [(117, -20.5), (126, -18), (136, -18.5), (142.5, -23), (143.5, -31), (136, -31.5), (128, -31), (118.5, -30.5), (115.5, -26)], [(126, 68), (140, 69), (153, 64.5), (147, 61.5), (135, 63.5)], [(98, 73.5), (105, 75), (112, 73), (104, 71)]]
def na_pol(P, zad): return shapely.transform(P, lambda q: np.c_[1.13 * (q[:, 0] - 104) if zad else 57.6 + 1.10 * q[:, 0], 64 + 1.17 * q[:, 1]])
def list_(p): return [q for q in getattr(p, 'geoms', [p]) if q.geom_type == 'Polygon' and not q.is_empty]
def karta(zad):
    """Куски суши и её белая часть в мм; мелкое срезано, узкие острова подняты до печатаемой ширины."""
    S = sushа_(); S = unary_union([S, affinity.translate(S, 360), affinity.translate(S, -360)]).intersection(box(-150 if not zad else 8, -62, 48 if not zad else 200, 84)); S = na_pol(S, zad); r = []
    for p in list_(S):
        if p.area < 1.6 and not (zad and p.area > .8): continue
        q = p.buffer(.55).buffer(-.55)
        for d in (0., .25, .5, .75, 1.):                         # узкий остров — чуть толще
            e = q.buffer(d)
            if e.buffer(-1.15).area > .02: break
        r.append(e)
    S = unary_union(r).buffer(.5).buffer(-1.0).buffer(.5); S = unary_union([p for p in list_(S) if p.area > 4.]); S = unary_union([Polygon(p.exterior, [h for h in p.interiors if Polygon(h).buffer(-.9).area > 1.5]) for p in list_(S)])
    B = unary_union([na_pol(Polygon(p).buffer(0), zad) for p in (PUST if zad else GORY)]).buffer(3.).buffer(-6.).buffer(3.); B = shapely.transform(shapely.segmentize(B, .5), lambda q: q + 1.5 * np.c_[_shum(q[:, 0], q[:, 1], 11., 5), _shum(q[:, 0], q[:, 1], 11., 6)]).buffer(0).intersection(S).buffer(-1.).buffer(1.); return S, unary_union([p for p in list_(B) if p.area > 9.])
DR = .2; RX, RZ = np.arange(-100, 100 + DR / 2, DR), np.arange(0, 152, DR)
def rastr(P):
    from PIL import Image, ImageDraw
    k = 4; im = Image.new('L', (len(RX) * k, len(RZ) * k), 0); d = ImageDraw.Draw(im); tp = lambda q: [((x + 100) / DR * k + k / 2, z / DR * k + k / 2) for x, z in q]
    for p in list_(P):
        d.polygon(tp(p.exterior.coords), fill=255)
        for h in p.interiors: d.polygon(tp(h.coords), fill=0)
    return np.asarray(im.resize((len(RX), len(RZ)), 4)) > 127
def smotr(A, X, Z): return A[np.clip(np.rint(Z / DR).astype(int), 0, len(RZ) - 1), np.clip(np.rint((X + 100) / DR).astype(int), 0, len(RX) - 1)]
PL, AL, YA = 13.86, 11.9, 1.6                                   # плетение: шаг, ширина ленты, шаг рёбрышек
def pletenie(X, Z, x0=5.4, z0=5.3, m=1.):
    """Косая корзинка: какая лента сверху, где она; -> (номер клетки a, b), вдоль −1…1, поперёк мм, дырка ли"""
    p, a = PL * m, AL * m; u = (X - x0 + Z - z0) / math.sqrt(2) / p; v = (Z - z0 - X + x0) / math.sqrt(2) / p; i, j = np.rint(u).astype(int), np.rint(v).astype(int); du, dv = (u - i) * p, (v - j) * p; ch = (i + j) % 2 == 0; h = a / 2
    L, P = np.where(ch, du, dv), np.where(ch, dv, du); vne = np.abs(P) > h; s = np.where(P > 0, 1, -1)              # за краем верхней ленты видна соседняя, уходящая под неё
    di, dj = np.where(vne & ~ch, s, 0), np.where(vne & ch, s, 0); L2 = np.where(ch, dv - dj * p, du - di * p); P2 = np.where(ch, du, dv); return (i + di, j + dj), np.where(vne, L2, L) / (p - h), np.where(vne, P2, P), vne & (np.abs(P2) > h)
def vys(t, q, dy, A, a, reb=.32, m=1.):
    """Выпуклость ленты: горб вдоль, чуть горб поперёк, рёбрышки вдоль."""
    h = A * np.cos(np.pi / 2 * np.clip(t, -1, 1)) ** .8 * (1 - .14 * (2 * q / a) ** 2); fr = (q / (YA * m)) % 1; return np.where(dy, 0., np.maximum(0, h + (reb * (np.sqrt(np.clip(1 - (2 * fr - 1) ** 2, 0, 1)) - 1) if reb else 0.)))
def _shum(X, Z, s, seed):
    r = np.random.RandomState(seed); q = 0
    for _ in range(9): a = r.uniform(0, 2 * math.pi); l = r.uniform(.6, 1.7) * s; q = q + np.sin((X * math.cos(a) + Z * math.sin(a)) * 2 * math.pi / l + r.uniform(0, 6.3))
    return q / 3
# цвета клеток океана взяты с картинки по месту (x, z середины клетки)
FAZ = {'f': (5.4, 5.3), 'b': (4.2, 1.), 's': (0., 3.)}
def nomer(x, z, gde): x0, z0 = FAZ[gde]; h = PL / math.sqrt(2); d, s = (x - x0) / h, (z - z0) / h; a, b = round((s + d) / 2), round((s - d) / 2); return a, b
_K = {'f': {ZOK: [(-63, 54.3), (-73, 44.5), (-53, 44.5), (-83, 34.7), (-44, 34.7), (-83, 15.1), (-44, 15.1), (45, 64.1), (54, 54.3), (25, 24.9), (45, 24.9), (15, 15.1), (-24, 93.5), (-63, 73.9)], SVE: [(-73, 24.9), (54, 34.7), (15, 113.1), (25, 103.3), (25, 83.7), (35, 132.7), (-73, 64.1)]},
      'b': {ZOK: [(-55, 59.8), (-35, 40.2), (-6, 50), (-55, 20.6), (-25, 30.4), (-6, 30.4), (-45, 10.8), (-35, 20.6), (4, 20.6), (14, 10.8), (34, 10.8), (-25, 10.8)], SVE: [(63, 79.4), (53, 69.6), (-45, 30.4), (63, 40.2), (34, 89.2)]}}
KLET = {g: {nomer(x, z, g): c for c, q in d.items() for x, z in q} for g, d in _K.items()}
_r = np.random.RandomState(8)
KLET['s'] = {(a, b): ZOK for a in range(-12, 14) for b in range(-12, 14) if (a * 2 + b * 3 + (a * b) % 3) % 5 < 2}
KLET['p'] = {(a, b): ZOK for a in range(-14, 18) for b in range(-14, 18) if (a * 3 + b * 5 + (a * a + b) % 4) % 7 < 3}   # стенка под крышкой: просто плетение
def cvet_kletok(ab, X, Z, gde):
    k = (ab[0] + 40) * 100 + ab[1] + 40; q = np.full(np.shape(k), GOL, np.int8)
    for (a, b), c in KLET[gde].items(): q[k == (a + 40) * 100 + b + 40] = c
    return q
