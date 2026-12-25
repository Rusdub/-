"""Узор сумки «Земля»: карта (настоящие берега, world-atlas / Natural Earth), плетёный океан, шнур вдоль берегов.
На картинке владельца карта лежит ровной сеткой: перёд x = 57,6 + 1,10·долгота, зад x = 1,13·(долгота − 104), высота = 64 + 1,17·широта."""
import os, json, math, numpy as np, shapely
from shapely.geometry import Polygon, MultiPolygon, box
from shapely.ops import unary_union
from shapely import affinity
from scipy.ndimage import distance_transform_edt as edt
import forma as f
TUT = os.path.dirname(os.path.abspath(__file__)); HL = f.HL
NET, GOL, SVE, ZOK, BER, ZEM, BEL, SHN, ZAM, TEA, SER, SNE, CHE = range(13)      # метки: пусто, синяя клетка, светлая, зелёная, берег/кант, зелёная суша, белая суша, шнур сбоку, замок, бирюзовая (зелёная нить поверх синей), серая, белая клетка, тень под крышкой сбоку
NM = 13
CV = {NET: (40, 40, 45), GOL: (45, 135, 228), SVE: (125, 200, 246), ZOK: (120, 175, 75), BER: (140, 208, 246), ZEM: (136, 192, 82), BEL: (238, 236, 230), SHN: (112, 165, 70), ZAM: (40, 80, 190), TEA: (70, 150, 140), SER: (110, 118, 124), SNE: (225, 235, 240), CHE: (22, 22, 26)}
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
DR = .2; RX, RZ = np.arange(-100, 100 + DR / 2, DR), np.arange(0, 160, DR)
def rastr(P):
    from PIL import Image, ImageDraw
    k = 4; im = Image.new('L', (len(RX) * k, len(RZ) * k), 0); d = ImageDraw.Draw(im); tp = lambda q: [((x + 100) / DR * k + k / 2, z / DR * k + k / 2) for x, z in q]
    for p in list_(P):
        d.polygon(tp(p.exterior.coords), fill=255)
        for h in p.interiors: d.polygon(tp(h.coords), fill=0)
    return np.asarray(im.resize((len(RX), len(RZ)), 4)) > 127
def smotr(A, X, Z): return A[np.clip(np.rint(Z / DR).astype(int), 0, len(RZ) - 1), np.clip(np.rint((X + 100) / DR).astype(int), 0, len(RX) - 1)]
PL, AL, YA = 13.86, 10.5, 1.75                                 # плетение: шаг, ширина ленты, шаг жгутиков (6 в ленте)
def pletenie(X, Z, x0=5.4, z0=5.3, m=1., kr=1.2):
    """Косая корзинка, ленты выгнуты вверх, как на картинке; -> (номер клетки a, b), вдоль −1…1, поперёк мм, дырка ли"""
    p, a = PL * m, AL * m; l0 = p - a / 2 + .9 * m; u = (X - x0 + Z - z0) / math.sqrt(2) / p; v = (Z - z0 - X + x0) / math.sqrt(2) / p; i, j = np.rint(u).astype(int), np.rint(v).astype(int)
    H = np.full(np.shape(u), -1.); I, J, T, Q = i.copy(), j.copy(), np.zeros(np.shape(u)), np.zeros(np.shape(u))
    for di, dj in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
        ci, cj = i + di, j + dj; ch = (ci + cj) % 2 == 0; du, dv = (u - ci) * p, (v - cj) * p; L, P = np.where(ch, du, dv), np.where(ch, dv, du); t = L / l0; q = P - kr * m * (.5 - t * t); vn = (np.abs(t) < 1) & (np.abs(q) < a / 2)
        h = np.where(vn, np.cos(np.pi / 2 * np.clip(t, -1, 1)) ** .8 * (1 - .14 * (2 * q / a) ** 2), -1.); w = h > H; H = np.where(w, h, H); I, J, T, Q = np.where(w, ci, I), np.where(w, cj, J), np.where(w, t, T), np.where(w, q, Q)
    return (I, J), T, Q, H < 0
def zhgut(d, sh): return np.sqrt(np.clip(1 - (2 * ((d / sh) % 1) - 1) ** 2, 0, 1))      # полукруглые жгутики шагом sh: 0 в бороздке, 1 на гребне
def vys(t, q, dy, A, a, reb=.6, m=1., ya=None):
    """Выпуклость ленты: горб вдоль, чуть горб поперёк, жгутики вдоль."""
    h = A * np.cos(np.pi / 2 * np.clip(t, -1, 1)) ** .8 * (1 - .14 * (2 * q / a) ** 2); return np.where(dy, 0., np.maximum(0, h + (reb * (zhgut(q, ya or YA * m) - 1) if reb else 0.)))
def _shum(X, Z, s, seed):
    r = np.random.RandomState(seed); q = 0
    for _ in range(9): a = r.uniform(0, 2 * math.pi); l = r.uniform(.6, 1.7) * s; q = q + np.sin((X * math.cos(a) + Z * math.sin(a)) * 2 * math.pi / l + r.uniform(0, 6.3))
    return q / 3
# цвета клеток океана взяты с картинки по месту (x, z середины клетки)
FAZ = {'f': (5.4, 5.3), 'b': (4.2, 1.), 's': (0., 3.)}
def nomer(x, z, gde): x0, z0 = FAZ[gde]; h = PL / math.sqrt(2); d, s = (x - x0) / h, (z - z0) / h; a, b = round((s + d) / 2), round((s - d) / 2); return a, b
KLET = {'f': {ZOK: [(3, 6), (0, 8), (0, 7), (-1, 6), (-2, 6), (-1, 5), (-1, 4), (-2, 3), (-3, 6), (5, 1), (5, 0), (4, 0), (3, -1), (2, 0), (1, 0)], SVE: [(6, 5), (5, 5), (8, 4), (8, 5), (5, 3), (-1, 8), (-3, 4), (2, -2)], TEA: [(-3, 5), (4, 2), (5, 2), (0, 9), (3, 4)], SER: [(4, 4), (4, -1)]},
        'b': {ZOK: [(-1, 3), (0, 3), (0, 4), (1, 0), (1, 1), (1, 2), (1, 4), (2, -1), (2, 0), (2, 3), (-2, 4), (3, 4)], SVE: [(-1, 6), (7, 4), (9, 4), (10, 3), (3, 5), (5, 0), (0, 1), (-3, 5)], TEA: [(-3, 4), (4, -2), (-1, 4), (6, 1)], SER: [(0, 6), (7, 1)]}}
KLET = {g: {ab: c for c, q in d.items() for ab in q} for g, d in KLET.items()}      # номера клеток и цвета сняты с картинки
_r = np.random.RandomState(8)
KLET['s'] = {(a, b): c for a in range(-12, 16) for b in range(-12, 16) for c in [{0: ZOK, 1: ZOK, 4: SVE, 6: TEA}.get((a * 2 + b * 3 + (a * b) % 3) % 7)] if c}
KLET['p'] = {(a, b): c for a in range(-14, 18) for b in range(-14, 18) for c in [{0: ZOK, 1: ZOK, 2: ZOK, 3: SVE, 5: TEA}.get((a * 3 + b * 5 + (a * a + b) % 4) % 9)] if c}   # стенка под крышкой: просто плетение
def cvet_kletok(ab, X, Z, gde):
    k = (ab[0] + 40) * 100 + ab[1] + 40; q = np.full(np.shape(k), GOL, np.int8)
    for (a, b), c in KLET[gde].items(): q[k == (a + 40) * 100 + b + 40] = c
    return q
