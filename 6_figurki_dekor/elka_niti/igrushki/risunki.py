"""Плоские ёлочные игрушки из нитей: рисунки. Игрушка = рамка (во всех слоях) + семейства нитей, которые чередуются по слоям (внахлёст, как кружево).
Каждый рисунок: (рамка [линии], семейства [[линии], …]). Мм, центр рисунка в (0, 0), верх — крючок."""
import math, numpy as np
from shapely.geometry import LineString, Polygon, Point, MultiLineString
from shapely.ops import unary_union
W = .5; PI = math.pi
def duga(r, a0=0., a1=360., c=(0, 0), n=90): a = np.radians(np.linspace(a0, a1, n)); return np.c_[c[0] + r * np.cos(a), c[1] + r * np.sin(a)]
def L(*p): return np.array(p, float)
def rez(P, g):
    """Линия внутри области g."""
    q = LineString(P).intersection(g); return [np.array(s.coords) for s in getattr(q, 'geoms', [q]) if s.geom_type == 'LineString' and s.length > 1.]
def kont(g, n=2, w=W * .95):
    """n колец внутрь от края области."""
    r = []
    for i in range(n):
        q = g.buffer(-w * (i + .5), join_style=1)
        for p in getattr(q, 'geoms', [q]):
            if p.is_empty: continue
            r += [np.array(p.exterior.coords)] + [np.array(t.coords) for t in p.interiors]
    return r
def lin(g): return unary_union([LineString(p) for p in g])
def hordy(P, k, sh):
    """Нити от точки i к точке i + sh; k семейств, внутри семейства нити не пересекаются."""
    n = len(P); return [[L(P[i], P[(i + sh) % n]) for i in range(f, n, k)] for f in range(k)]
def tochki(g, n, sd=0.): e = g.exterior; return np.array([e.interpolate(((i + sd) / n) % 1, normalized=True).coords[0] for i in range(n)])
def shanyrak():
    R = 23.; r = 14.5; fr = kont(Point(0, 0).buffer(R, 64), 3) + [duga(r + d) for d in (0, .48, .96)]; luch = [L((r + .8) * np.array([math.cos(a), math.sin(a)]), (R - .7) * np.array([math.cos(a), math.sin(a)])) for a in np.arange(24) * PI / 12]
    A, B = [], []
    for s in (-1, 1):
        for d in (2.2, 3.6, 5.):
            x = np.linspace(-r, r, 40); y = s * (d + 2.4 * (1 - (x / r) ** 2) - 2.); g = Point(0, 0).buffer(r + .2); A += rez(np.c_[x, y], g); B += rez(np.c_[y, x], g)
    return fr + luch, [A, B]
def snezhinka():
    """Шесть лучей с веточками, между лучами паутинка из шестиугольников."""
    fr = []; R = 23.; u = lambda a, q: np.array((q * math.cos(a), q * math.sin(a)))
    ar = []
    for i in range(6):
        a = PI / 2 + i * PI / 3; ar.append(LineString([u(a, 0.), u(a, R)]).buffer(.72, cap_style=1))
        for q, l in ((8.5, 4.4), (13.4, 6.2), (18.4, 4.2)):
            for sg in (1, -1): ar.append(LineString([u(a, q), u(a, q) + u(a + sg * PI / 3.4, l)]).buffer(.5, cap_style=1))
    fr = kont(unary_union(ar + [Point(0, 0).buffer(2.6)]), 2); g = unary_union(ar).buffer(-.3); A, B = [], []
    for n, q in enumerate((5.2, 8., 11.2)):
        for i in range(6): (A if (i + n) % 2 else B).append(L(u(PI / 2 + i * PI / 3, q), u(PI / 2 + (i + 1) * PI / 3, q)))
    return fr, [A + B]
def spiral(a0, r0, r1, ob, c, s=1, n=70): t = np.linspace(0, 1, n); a = a0 + s * ob * 2 * PI * t; r = r0 + (r1 - r0) * t; return np.c_[c[0] + r * np.cos(a), c[1] + r * np.sin(a)]
def koshkar():
    g = Polygon([(0, 25), (21, 0), (0, -25), (-21, 0)]).buffer(1.5); fr = kont(g, 2); m = []
    for s in (1, -1):
        for up in (1, -1):
            q = spiral(PI, 7.6, 1.6, 1.35, (7.4, 7.2), -1); ste = np.array([(-.2, -1.), (-.2, 4.)]); 
            for d in (0,): z = np.vstack([ste, q[2:]]) * (s, up); m.append(z)
    tol = []
    for z in m:
        b = LineString(z).buffer(.95, cap_style=1); tol += kont(b, 2)
    u = unary_union([LineString(z).buffer(1.15) for z in m]); c = g.buffer(-.9).difference(u); A = [q for d in np.arange(-44, 45, 3.4) for q in rez(L((-40, -40 + d), (40, 40 + d)), c)]; B = [q * (-1, 1) for q in A]; return fr + tol, [A, B]
def tumar():
    g = Polygon([(0, 24), (22, -8), (-22, -8)]).buffer(1.2); fr = kont(g, 3); P0, P1, P2 = np.array((0, 23.)), np.array((21., -7.6)), np.array((-21., -7.6)); F = []
    for a, b, c in ((P0, P1, P2), (P1, P2, P0), (P2, P0, P1)): F.append([L(a + (b - a) * t, b + (c - b) * t) for t in np.arange(1, 13) / 13.])
    in_ = g.buffer(-1.2); F = [[q for l in f for q in rez(l, in_)] for f in F]
    for x in (-15., -7.5, 0., 7.5, 15.):
        h = 9. + 3.5 * (1 - abs(x) / 15.); fr += [L((x - .25, -8.6), (x - .25, -9 - h)), L((x + .25, -8.6), (x + .25, -9 - h))] + kont(Polygon([(x, -8 - h), (x + 2.6, -11.5 - h), (x, -17 - h), (x - 2.6, -11.5 - h)]), 3)
    return fr, F
def cvetok():
    fr = kont(Point(0, 0).buffer(23., 64), 2) + kont(Point(0, 0).buffer(3., 24), 5); n = 12; F = [[] for _ in range(4)]; g = Point(0, 0).buffer(22.2).difference(Point(0, 0).buffer(2.8))
    for i in range(n):
        a = i * 2 * PI / n; c = (12.4 * math.cos(a), 12.4 * math.sin(a)); F[i % 4] += [q for l in (duga(9.9, c=c),) for q in rez(l, g)]
    return fr, F
def mesyac():
    m = Point(0, 0).buffer(23., 64).difference(Point(8.2, 3.).buffer(18., 64)); fr = kont(m, 2); s = Polygon([((10.4 if i % 2 == 0 else 4.4) * math.cos(PI / 2 + i * PI / 5) + 7.6, (10.4 if i % 2 == 0 else 4.4) * math.sin(PI / 2 + i * PI / 5) + 1.4) for i in range(10)]); fr += kont(s, 2)
    c = m.buffer(-.8); A = [q for a in np.arange(100, 330, 7.) for q in rez(L((0, 0), (30 * math.cos(math.radians(a)), 30 * math.sin(math.radians(a)))), c)]; A2 = []; B2 = []
    for a in np.arange(90, 345, 7.): t = math.radians(a); d = math.radians(58); p = np.array((23 * math.cos(t), 23 * math.sin(t))); A2 += rez(L(p, p + 26 * np.array((math.cos(t + PI - d), math.sin(t + PI - d)))), c); B2 += rez(L(p, p + 26 * np.array((math.cos(t + PI + d), math.sin(t + PI + d)))), c)
    P = np.array(s.exterior.coords)[:10]; i5 = [L(P[i], P[(i + 5) % 10]) for i in range(5)]; e = [q for l in i5 for q in rez(l, s.buffer(-.6))]
    sv = [L((7.35, 10.5), (7.35, 21.4)), L((7.85, 10.5), (7.85, 21.2)), L((-.6, 4.), (-10., 6.3)), L((-.6, 3.5), (-10., 5.8)), L((3., -4.6), (-1.4, -13.2)), L((3.45, -4.8), (-.95, -13.4))]; return fr + sv, [A2 + e[:1], B2 + e[1:2], A2 + e[2:3], B2 + e[3:]]
def serdce():
    t = np.linspace(0, 2 * PI, 120); P = np.c_[16 * np.sin(t) ** 3, 13 * np.cos(t) - 5 * np.cos(2 * t) - 2 * np.cos(3 * t) - np.cos(4 * t)] * 1.38 + (0, 2.); g = Polygon(P).buffer(0); fr = kont(g, 3); T = tochki(g, 60, .5); c = g.buffer(-1.); F = hordy(T, 6, 18); return fr, [[q for l in f for q in rez(l, c)] for f in F]
def pero():
    """Капли одна в другой, срослись внизу; между ними сетка."""
    def kap(q): t = np.linspace(0, 2 * PI, 100); return np.c_[19. * q * np.sin(t) * np.sin(t / 2) ** 1.5, 25. * q * np.cos(t) - 25. * (1 - q)]
    K = [Polygon(kap(q)).buffer(.01) for q in (1., .7, .42)]; fr = [l for k, n in zip(K, (3, 2, 2)) for l in kont(k, n)]; fr += kont(Point(0, -21.6).buffer(2.6), 4)
    F = []
    for sg in (1, -1): F.append([q for c in (K[0].buffer(-1.).difference(K[1].buffer(-.3)), K[1].buffer(-.6).difference(K[2].buffer(-.3))) for d in np.arange(-60, 61, 3.1) for q in rez(L((-40, d - sg * 40 * 1.5), (40, d + sg * 40 * 1.5)), c)])
    return fr, F
VSE = [('Шанырақ', shanyrak), ('Снежинка', snezhinka), ('Қошқар мүйіз', koshkar), ('Тұмар', tumar), ('Цветок', cvetok), ('Месяц и звезда', mesyac), ('Сердце', serdce), ('Капля', pero)]
VERH = [23., 23., 26.4, 25.1, 23., 22.9, 15.6, 24.9]           # верхний край рисунка у крючка
KX = [0., 0., 0., 0., 0., 0., 0., 0.]
