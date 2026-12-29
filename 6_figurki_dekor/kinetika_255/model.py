"""Кинетическая скульптура Ø255 по видео владельца (29.12.2026): два веера крутятся навстречу. Детали = контуры с высотами, мм.
Привод: моторчик N20 (3 В, около 15 об/мин) и две батарейки AA внутри коробки; шестерни 12:36 вперёд, через паразитную 14 назад. Без подшипников."""
import math, numpy as np
from shapely.geometry import Point, Polygon, LineString, box
from shapely.ops import unary_union
from shapely import affinity as af
R = 127.3; RH = 40.; PI2 = 2 * math.pi
def pol(r, a): return np.array((r * math.cos(a), r * math.sin(a)))
def luch(a):
    """Луч: дуга радиуса .49R, центр в .52R от оси (снято с кадра видео), к концу тоньше."""
    c = pol(.515 * R, a); ro = .485 * R; t = np.linspace(-math.radians(150), math.radians(-14), 90) + a; P = np.c_[c[0] + ro * np.cos(t), c[1] + ro * np.sin(t)]; r = np.hypot(*P.T); P = P[(r > 27) | (np.arange(90) > 45)]
    T = np.gradient(P, axis=0); N = np.c_[-T[:, 1], T[:, 0]] / np.hypot(*T.T)[:, None]; s = np.linspace(0, 1, len(P)); w = (2.35 - .7 * s) * np.clip((1 - s) / .12, .38, 1) ** .6
    return Polygon(np.vstack([P + N * w[:, None], (P - N * w[:, None])[::-1]])).buffer(0)
def veer(): return unary_union([luch(math.radians(g * 120 + j * 13.5)) for g in range(3) for j in range(5)])
def shest(z, zaz=.12, m=1.):
    """Эвольвентная шестерня, модуль 1, 20°, боковой зазор zaz на сторону."""
    r = m * z / 2; rb = r * math.cos(math.radians(20)); ra = r + m * .95; rf = r - 1.2 * m; inv = lambda q: math.tan(q) - q; h = PI2 / z / 4 - zaz / r + inv(math.radians(20)); o = []
    for i in range(z):
        c = i * PI2 / z; L = [(max(rf, .1), h if rb > rf else h)]; q = np.linspace(max(rb, rf), ra, 9); f = [(x, h - inv(math.acos(min(1, rb / x)))) for x in q]
        o += [pol(rf, c - f[0][1])] + [pol(x, c - y) for x, y in f] + [pol(x, c + y) for x, y in f[::-1]] + [pol(rf, c + f[0][1])]
    return Polygon(o).buffer(0)
def koltso_s():
    """Светлый обод с тремя изогнутыми спицами."""
    o = [Point(0, 0).buffer(RH, 90).difference(Point(0, 0).buffer(31.5, 90)), Point(0, 0).buffer(11.5, 60)]
    for g in range(3):
        s = np.linspace(0, 1, 40); r = 8 + 26 * s; a = g * PI2 / 3 + 1.15 * s ** 1.3; P = np.c_[r * np.cos(a), r * np.sin(a)]; o.append(unary_union([Point(p).buffer(2.6 + 2.2 * abs(2 * q - 1) ** 2.5) for p, q in zip(P, s)]))
    return unary_union(o).buffer(5).buffer(-6.2).buffer(1.2)
def zvezda():
    p = [];
    for i in range(8):
        a = i * PI2 / 8; p.append(pol(29.5, a + .06)); p += [pol(29.5 - 8.2 * math.sin(math.pi * q) ** .75, a + .06 + PI2 / 8 * q) for q in np.linspace(.06, .94, 12)]
    g = Polygon(p).buffer(-.6).buffer(.6)
    for i in range(3): g = g.difference(af.rotate(af.scale(Point(14.2, 0).buffer(6.2, 40), .8, 1.15, origin=(14.2, 0)), i * 120 + 20, origin=(0, 0)))
    return g
V = veer(); OBOD = Point(0, 0).buffer(RH - .5, 90); KR = lambda r: Point(0, 0).buffer(r, 60)
A = 24.; AI = 13.; AO = 25.                                                       # оси: мотор — середина, мотор — паразитная, паразитная — середина
MOT = np.array((A, 0.)); q_ = (A * A + AO * AO - AI * AI) / (2 * A); PAR = np.array((q_, math.sqrt(AO * AO - q_ * q_)))
stupica = KR(38.5).difference(KR(32.2)); spicy = koltso_s().intersection(KR(34)).buffer(-.3); spicz = zvezda().buffer(-.3).union(unary_union([af.rotate(box(24, -2, 34, 2), i * 45 + 1.5, origin=(0, 0)) for i in range(8)]))
Z0 = 40.5                                                                       # низ заднего веера от стены
DET = {  # имя: [(контур, z0, z1, цвет)]
 'zadnii': [(unary_union([af.scale(V, -1, 1, origin=(0, 0)), stupica, spicz, KR(9)]).difference(KR(5.25)), Z0, Z0 + 3, 'k'), (zvezda().difference(KR(5.25)), Z0 + 3, Z0 + 5.4, 's')],
 'perednii': [(unary_union([V, stupica, spicy, KR(9)]).difference(KR(2.6)), Z0 + 8, Z0 + 11, 'k'), (koltso_s().difference(KR(2.6)), Z0 + 11, Z0 + 14.5, 's')],
 'krishka': [(KR(10.5), Z0 + 14.5, Z0 + 18.5, 'k')]}
if __name__ == '__main__':
    g36, g12, g14 = shest(36), shest(12), shest(14); bad = 0; mx = 0
    def sceplenie(a, b, za, zb, d, u):   # b стоит на расстоянии d под углом u; фаза зуб во впадину
        m = 0; best = None
        for f in np.linspace(0, 360 / zb, 60, endpoint=False):
            s = a.intersection(af.translate(af.rotate(b, f, origin=(0, 0)), d, 0)).area; best = min(best or (9e9, 0), (s, f))
        f0 = best[1]
        for t in np.linspace(0, 360 / za, 40): m = max(m, af.rotate(a, t, origin=(0, 0)).intersection(af.translate(af.rotate(b, f0 - t * za / zb, origin=(0, 0)), d, 0)).area)
        return m, af.translate(af.rotate(b, f0, origin=(0, 0)), d, 0).distance(a)
    print('зацепление 36–12, 14–12, 36–14: наложение мм², зазор мм', [tuple(round(x, 3) for x in sceplenie(*q)) for q in ((g36, g12, 36, 12, A, 0), (g14, g12, 14, 12, AI, 0), (g36, g14, 36, 14, AO, 0))])
    from itertools import combinations; ll = [luch(math.radians(j * 13.5)).difference(KR(55)) for j in range(5)]; print('просвет между соседними лучами дальше 55 мм от оси: %.1f мм' % min(a.distance(b) for a, b in combinations(ll, 2)))
    vol = {n: sum(p.area * (b - a) for p, a, b, c in L) / 1000 for n, L in DET.items()}; print('объём см³', {k: round(v, 1) for k, v in vol.items()}, 'граммы веера', {k: round(v * 1.27) for k, v in vol.items()})
    print('размер вееров', [tuple(round(x, 1) for x in L[0][0].bounds) for L in DET.values()], 'кусков', [getattr(L[0][0], 'geoms', [0]).__len__() for L in DET.values()])
    bat = box(-19, -28.5, 12, 28.5); mot = box(A - 6, -5, A + 6, 5); print('батарейки и мотор: до края коробки', round(36 - max(np.hypot(*p) for p in list(bat.exterior.coords) + list(mot.exterior.coords)), 1), 'между собой', round(bat.distance(mot), 1), 'паразитная до края', round(36 - (np.hypot(*PAR) + 8), 1))
    P = 2 * .045 * 9.8 * .35 * .0055; print('трение двух вееров %.2f мН·м, после шестерён на моторе с запасом на потери 50 %% — %.2f мН·м' % (P * 1e3, P / 3 / .5 * 1e3))
