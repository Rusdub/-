"""Нарядные плоские игрушки, версия 2 («вышивка гладью»): красная и золотая гладь — нити вплотную, в каждом лепестке своё направление, отчего он играет на свету;
сверху выпуклый золотой шнур, в середине бусина-капля. Кусок = (цвет, слой от, слой до, [линии]); бусина = ('kap', цвет, x, y, радиус, слой)."""
import math, numpy as np
from shapely.geometry import LineString, Polygon, Point, box
from shapely.ops import unary_union
from shapely import affinity as af
PI = math.pi; W = .46; K, Z = 'krasn', 'zoloto'; NB = 4                       # NB — слоёв в основе
def u(a, r, c=(0, 0)): a = math.radians(a); return np.array((c[0] + r * math.cos(a), c[1] + r * math.sin(a)))
def chasti(g): return [p for p in getattr(g, 'geoms', [g]) if p.geom_type == 'Polygon' and p.area > .05]
def glad(g, a):
    """Гладь: нити вплотную под углом a внутри области g."""
    g = g.buffer(-.2); o = []
    if g.is_empty: return o
    c = g.centroid; q = af.rotate(g, -a, origin=c); x0, y0, x1, y1 = q.bounds; n = max(1, round((y1 - y0) / W)); t = math.radians(a); M = np.array(((math.cos(t), math.sin(t)), (-math.sin(t), math.cos(t)))); C = np.array((c.x, c.y))
    for i in range(n):
        y = y0 + (i + .5) * (y1 - y0) / n; s = LineString([(x0 - 1, y), (x1 + 1, y)]).intersection(q)
        for p in getattr(s, 'geoms', [s]):
            if p.geom_type == 'LineString' and p.length > .3: o.append((np.array(p.coords) - C) @ M + C)
    return o
def shnur(L, w=1.0, z0=NB, h=4, c=Z):
    """Выпуклый шнур вдоль линий: низ в две-три нити, верх в одну — круглый на вид."""
    g = unary_union([LineString(l).buffer(w, cap_style=1) for l in L]); r = []; o = []
    for i in range(int(w / W + .5)):
        for p in chasti(g.buffer(-W * (i + .5))): r += [np.array(p.exterior.coords)] + [np.array(t.coords) for t in p.interiors]
    return [(c, z0, z0 + h - 1, r), (c, z0 + h - 1, z0 + h, [np.asarray(l, float) for l in L])]
def kraj(g, w=.8, **k): g = g.buffer(-w); return [np.array(p.exterior.coords) for p in chasti(g)]
def krug(r, c=(0, 0), a0=0, a1=360, n=90): return np.array([u(a, r, c) for a in np.linspace(a0, a1, n)])
def zav(c, r0, r1, ob=1.35, a0=180., s=-1, n=60): t = np.linspace(0, 1, n); return np.array([u(a0 + s * 360 * ob * q, r0 + (r1 - r0) * q, c) for q in t])
def rog(x=0., y=0., m=1., verh=1, niz=6.):
    """Қошқар мүйіз: стебель и два завитка."""
    o = []
    for sx in (1, -1): q = np.vstack([[(.0, -niz)], zav((5.2, 0.), 5.2, 1.3, 1.3)]); o.append(q * (sx * m, verh * m) + (x, y))
    return o
def pol(g, side): return g.intersection(box(-99, -99, 0, 99) if side < 0 else box(0, -99, 99, 99))
def ushko(y): return [(Z, 0, NB, [krug(r, (0, y + 1.9)) for r in (2.9, 2.45, 2.)]), (Z, NB, NB + 2, [krug(2.45, (0, y + 1.9))])]
def shar():
    R = 25.; g = Point(0, 0).buffer(R, 64); o = []; po = g.intersection(box(-99, -8.2, 99, 8.2))
    for v in (1, -1):
        ch = g.intersection(box(-99, 8.2, 99, 99) if v > 0 else box(-99, -99, 99, -8.2)); n = 7; ed = np.linspace(-34, 34, n + 1)
        for i in range(n):
            q = Polygon([(ed[i] * .92, 8.2 * v), (ed[i + 1] * .92, 8.2 * v), (ed[i + 1] * .05, 25.4 * v), (ed[i] * .05, 25.4 * v)]).intersection(ch); o.append((K if i % 2 == 0 else Z, 0, NB, [l for p in chasti(q) for l in glad(p, 90 + (32 if i % 2 else -32) * v)]))
    o.append((K, 0, NB, glad(po, 90))); L = [krug(R - .9)] + [np.array([(-23.2, 8.2 * v), (23.2, 8.2 * v)]) for v in (1, -1)]; o += shnur(L, 1.)
    for x in (-12.6, 0, 12.6): o += shnur(rog(x, 1.6, .6, 1, 9.), .75, h=3)
    kp = Polygon([(-4.6, 24.), (4.6, 24.), (4., 28.6), (-4., 28.6)]); o.append((Z, 0, NB + 2, glad(kp, 90))); return o + ushko(28.4)
def zvezda():
    o = []; n = 8; T = []
    for i in range(n):
        a = 90 + i * 45; R = 28. if i % 2 == 0 else 21.; tip, l, r = u(a, R), u(a + 22.5, 11.), u(a - 22.5, 11.)
        for sg, q in ((1, l), (-1, r)): o.append((K if sg > 0 else Z, 0, NB, glad(Polygon([(0, 0), tip, q]), a + sg * 38)))
        T += [tip * .97, l]
        o += shnur([np.array([u(a, 4.), tip * .9])], .5, h=2)
    o.append((Z, 0, NB, [krug(q) for q in (.3, .75, 1.2, 1.65, 2.1, 2.55)]))
    P = np.array(T + [T[0]]); o += shnur([P], .75, h=3); o += [(Z, NB, NB + 3, [krug(q) for q in (3.4, 2.95)]), ('kap', K, 0, 0, 2.5, NB)]; return o + ushko(27.6)
def snezhinka():
    o = []; H = []
    for i in range(6):
        a = 90 + i * 60
        for sg in (1, -1):
            o.append((Z, 0, NB, glad(Polygon([u(a, 3.), u(a, 20.), u(a + sg * 21, 11.5)]), a + sg * 42)))
            o.append((K, 0, NB, glad(Polygon([u(a, 18.6), u(a, 28.), u(a + sg * 9.5, 22.6)]), a + sg * 42)))
            o.append((K, 0, NB, glad(Polygon([u(a + sg * 30, 5.), u(a + sg * 30, 19.), u(a + sg * 17., 12.4)]), a + sg * 72)))
            H.append(np.array([u(a, 27.4), u(a + sg * 9.3, 22.6), u(a, 18.8), u(a + sg * 21, 11.8), u(a, 3.4)]))
        H.append(np.array([u(a, 4.), u(a, 27.)])); H.append(np.array([u(a + 22, 12.), u(a + 30, 18.6), u(a + 38, 12.)]))
    o += shnur(H, .6, h=3); o += [(K, 0, NB, [krug(r) for r in (.3, .8, 1.3, 1.8, 2.3, 2.8, 3.3)]), (Z, NB, NB + 3, [krug(q) for q in (3.4, 2.95)]), ('kap', K, 0, 0, 2.5, NB)]; return o + ushko(27.6)
def kolokol():
    y = np.linspace(-15, 25, 60); t = (25 - y) / 40; w = 3. + 11. * np.minimum(1, t / .32) ** .55 * 1. + 9.5 * np.maximum(0, t - .45) ** 1.7 / .55 ** 1.7; w[0] = w[1]; P = [(a, b) for a, b in zip(w, y)] + [(-a, b) for a, b in zip(w[::-1], y[::-1])]; g = Polygon(P).buffer(0); o = []; X = float(w.max())
    for sg in (1, -1): o.append((K, 0, NB, glad(pol(g.intersection(box(-99, -7.6, 99, 99)), sg), 90 - sg * 30)))
    n = 10; ed = np.linspace(-X, X, n + 1); bt = g.intersection(box(-99, -99, 99, -7.6))
    for i in range(n): m = (ed[i] + ed[i + 1]) / 2; q = Polygon([(ed[i], -15.2), (ed[i + 1], -15.2), (m, -7.4)]); o.append((Z, 0, NB, [l for p in chasti(q.intersection(bt)) for l in glad(p, 60)])); o.append((K, 0, NB, [l for p in chasti(Polygon([(m, -7.4), (ed[i + 1], -15.2), (m + ed[1] - ed[0], -7.4)]).intersection(bt)) for l in glad(p, 120)]))
    ex = lambda q: float(np.interp(q, y, w)) - .8
    o.append((K, 0, NB, [l for p in chasti(bt.difference(box(ed[0] + (ed[1] - ed[0]) / 2, -99, ed[-1] - (ed[1] - ed[0]) / 2, 99))) for l in []]))
    o += [(Z, 0, NB, [krug(r, (0, -17.6)) for r in (.3, .75, 1.2, 1.65, 2.1, 2.55, 3., 3.4)]), (Z, NB, NB + 3, [krug(q, (0, -17.6)) for q in (3.4, 2.95)]), ('kap', K, 0, -17.6, 2.5, NB)]
    o += shnur(kraj(g, .9) + [np.array([(-ex(-7.6), -7.6), (ex(-7.6), -7.6)]), np.array([(-ex(17.5), 17.5), (ex(17.5), 17.5)])], .95); o += shnur(rog(0, 7.6, 1.02, 1, 13.), .85, h=3); o += shnur([krug(1.5, (sx * 9.4, -2.7)) for sx in (1, -1)], .6, h=3); return o + ushko(25.)
def shanyrak():
    o = []; R = 25.; r = 15.; n = 16
    for i in range(n):
        a = i * 360 / n; b = a + 180 / n; c = a - 180 / n; o.append((Z, 0, NB, glad(Polygon([u(c, r), u(b, r), u(a, R - .3)]), a + 40))); o.append((K, 0, NB, glad(Polygon([u(b, r), u(a, R - .3), u(b, R), u(a + 360 / n, R - .3)]), b + 90)))
    g = Point(0, 0).buffer(r, 64)
    for i in range(4): a = 45 + 90 * i; q = Polygon([(0, 0)] + [tuple(u(b, r)) for b in np.linspace(a - 45, a + 45, 20)]); o.append((K, 0, NB, glad(q, a + 90)))
    H = [krug(R - .9), krug(r)]; V = []
    for d in (1.7, 4.2):
        x = np.linspace(-r, r, 40)
        for s in (1, -1): y = s * (d * (.35 + .65 * (1 - (x / r) ** 2)) + .0); V += [np.c_[x, y]]; H2 = np.c_[y, x]; V += [H2]
    o += shnur(H, 1.); o += shnur(V, .55, h=3); o += shnur([krug(1.5, tuple(u(45 + 90 * i, 9.6))) for i in range(4)], .7, h=3); return o + ushko(24.8)
def serdce():
    t = np.linspace(0, 2 * PI, 160); P = np.c_[16 * np.sin(t) ** 3, 13 * np.cos(t) - 5 * np.cos(2 * t) - 2 * np.cos(3 * t) - np.cos(4 * t)] * 1.62 + (0, 2.); g = Polygon(P).buffer(0); v = g.buffer(-5.); o = []
    for sg in (1, -1): o.append((K, 0, NB, [l for p in chasti(pol(v, sg)) for l in glad(p, 90 - sg * 40)]))
    k = g.difference(v); c = np.array((0, 2.)); m = 36
    for i in range(m):
        a = i * 360 / m; q = Polygon([tuple(c), tuple(u(a, 60, c)), tuple(u(a + 360 / m, 60, c))]).intersection(k); o.append((Z if i % 2 else K, 0, NB, [l for p in chasti(q) for l in glad(p, a + 180 / m)]))
    o += shnur(kraj(g, .9) + kraj(g, 5.), .9); o += shnur(rog(0, 1.6, .95, 1, 14.) + rog(0, -8.4, .46, 1, 4.), .85, h=3); yv = float(max(q[1] for q in g.exterior.coords if abs(q[0]) < .7)); return o + ushko(yv + 1.6) + shnur([np.array([(0, yv - 2.), (0, yv + 1.6)])], 1.4, z0=0, h=NB)
def tumar():
    A, B, C = np.array((0, 27.)), np.array((25., -9.)), np.array((-25., -9.)); g = Polygon([A, B, C]).buffer(.8, join_style=1); m = (A + B + C) / 3 + (0, -1.); v = Polygon([m + (q - m) * .56 for q in (A, B, C)]); o = []
    for p, q in ((A, B), (B, C), (C, A)):
        p2, q2 = m + (p - m) * .56, m + (q - m) * .56; n = 7
        for i in range(n):
            e = lambda s: p + (q - p) * s; f = lambda s: p2 + (q2 - p2) * s; ar = math.degrees(math.atan2(*(q - p)[::-1])); o.append((Z, 0, NB, glad(Polygon([e(i / n), e((i + 1) / n), f((i + .5) / n)]), ar + 60))); o.append((K, 0, NB, glad(Polygon([f((i - .5) / n) if i else p2, e(i / n), f((i + .5) / n) if i < n else q2]), ar + 120)))
        o.append((K, 0, NB, glad(Polygon([f((n - .5) / n), q, q2]), ar + 120)))
    for sg in (1, -1): o.append((K, 0, NB, glad(pol(v, sg), 90 - sg * 35)))
    o += shnur(kraj(g, .7) + [np.array(v.exterior.coords)], .9); o += shnur(rog(0, 3.4, .8, 1, 6.), .7, h=3)
    for i, x in enumerate((-18., -9., 0., 9., 18.)):
        h = 13. + 4.5 * (1 - abs(x) / 18.); o.append((Z, 0, NB, [np.array([(x + d, -9.), (x + d, -8. - h)]) for d in (-.46, 0, .46)])); e = Polygon([(x, -7. - h), (x + 3.4, -12.5 - h), (x, -19. - h), (x - 3.4, -12.5 - h)])
        for sg in (1, -1): o.append((K if i % 2 == 0 else Z, 0, NB, glad(e.intersection(box(x, -99, x + 9, 99) if sg > 0 else box(x - 9, -99, x, 99)), 90 - sg * 40)))
        o += shnur(kraj(e, .5), .5, h=3)
    return o + ushko(27.2)
def baran():
    """Барашек: 2027 — год Овцы (Козы) по восточному календарю."""
    o = []; f = Polygon([(0, 13.), (7.4, 11.), (8.4, 3.), (5.8, -9.), (3.2, -15.), (0, -16.4), (-3.2, -15.), (-5.8, -9.), (-8.4, 3.), (-7.4, 11.)]).buffer(1.2).buffer(-.2)
    for sg in (1, -1):
        c = (15.6 * sg, 5.); O = []; I = []; n = 61
        for t in np.linspace(0, 1, n): a = 142 - 560 * t; q = u(a, 12.6 - 10.4 * t ** .9, (0, 0)); w = 4.7 * (1 - .74 * t); d = u(a, 1.); O.append((q + d * w) * (sg, 1) + c); I.append((q - d * w * .85) * (sg, 1) + c)
        for i in range(n - 1):
            q = Polygon([O[i], O[i + 1], I[i + 1], I[i]]).buffer(.05)
            if q.is_valid: d = O[i] - I[i]; o.append((Z if (i // 3) % 2 == 0 else K, 0, NB + 2, [l for p in chasti(q) for l in glad(p.buffer(.2), math.degrees(math.atan2(d[1], d[0])))]))
        o += shnur([np.array(O), np.array(I)], .55, z0=NB + 2, h=2)
        o += [(Z, 0, NB + 2, [krug(q, (c[0], c[1])) for q in (.3, .75, 1.2, 1.65, 2.1)]), (Z, NB + 2, NB + 4, [krug(q, c) for q in (.5, 1.)])]
        e = af.rotate(af.scale(Point(12. * sg, -8.4).buffer(1.), 6.4, 3.), -42 * sg, origin=(12. * sg, -8.4)); o.append((K, 0, NB, glad(e, 90 + sg * 45))); o += shnur(kraj(e, .5), .5, h=2)
        o.append((K, NB, NB + 3, glad(pol(f, sg), 90 - sg * 34))); o += shnur([krug(3., (4.2 * sg, 0.), 200, 340, 20)], .55, z0=NB + 3, h=2)
    o.append((K, 0, NB, glad(f, 0))); o += shnur(kraj(f, .7), .8, z0=NB + 3, h=2); o += shnur([krug(1.5, (x, y)) for x, y in ((-5.4, 11.), (0, 12.4), (5.4, 11.), (-2.8, 7.8), (2.8, 7.8))], .75, z0=NB + 3, h=3); o += shnur([np.array([(-2.2, -10.4), (0, -12.), (2.2, -10.4)]), np.array([(0, -12.), (0, -14.)])], .5, z0=NB + 3, h=2)
    o.append((Z, 0, NB, glad(Polygon([(-5, 12.), (5, 12.), (2.6, 18.6), (-2.6, 18.6)]), 90))); return o + ushko(18.4)
def osnova(D):
    """Под гладью — сплошная красная подложка в два слоя крест-накрест: ни просветов, ни отдельных лепестков."""
    g = unary_union([LineString(l).buffer(.3) for q in D if q[0] != 'kap' and q[1] == 0 for l in q[3]]).buffer(.7, join_style=2).buffer(-.72, join_style=2); g = unary_union([p if p.area > 6 else p for p in chasti(g)]); o = [(K, 0, 1, [l for p in chasti(g) for l in glad(p, 45)]), (K, 1, 2, [l for p in chasti(g) for l in glad(p, 135)])]
    for q in D: o.append(q if q[0] == 'kap' or q[1] else (q[0], 2, q[2], q[3]))
    return o
def igrushka(i): return osnova(VSE[i][1]())
VSE = [('Шар', shar), ('Звезда', zvezda), ('Снежинка', snezhinka), ('Колокольчик', kolokol), ('Шанырақ', shanyrak), ('Сердце', serdce), ('Тұмар', tumar), ('Барашек 2027', baran)]
