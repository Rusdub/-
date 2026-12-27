"""Винтовая стяжка верха и низа ёлки (защёлки-кольца болтались: лента ёлки в одну нить отгибается): python3 gen_styazhka.py выход.gcode [слот=1]. PETG 240/80, без опор.
Корона: вставляется в верх снизу, шесть крюков щёлкают над сплошным поясом верха. Опора: входит снизу в низ ёлки и упирается в ступеньку, шесть распорок не дают крюкам уйти внутрь.
Винт М34×5, полый: стягивает корону с опорой. Высота h — от стыка; углы — как в файлах ёлки. prof.pkl — внутренний край ёлки, снятый с G-code (prof.py)."""
import sys, os, math, pickle, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE + '/..')
import gen_elka as G
from shapely.geometry import Polygon, LineString, Point, box
from shapely.ops import unary_union
from shapely import affinity
LH, W = .3, .45; PI2 = 2 * math.pi; PR = pickle.load(open(HERE + '/prof.pkl', 'rb'))
AP, AT = 22., 52.                                                   # крюки (пояс верха шире всего прикрыт) и язычки низа, градусы, шаг 60
HA, HB = -26., -40.5                                                # низ короны и опоры
RV, DV, SH, ZV = 15.4, 1.5, 5., .3                                  # винт: по впадинам, глубина, шаг, зазор
TH = np.radians(np.arange(721) / 2.)
def kr(r): return Point(0, 0).buffer(r, 64)
def rot(g, a): return affinity.rotate(g, a, origin=(0, 0))
def sek(a, da, r0, r1, n=13):
    t = np.radians(np.linspace(a - da, a + da, n)); f = lambda r: np.array([r(q) for q in t]) if callable(r) else np.full(n, float(r)); A, B = f(r0), f(r1); return Polygon(np.r_[np.c_[B * np.cos(t), B * np.sin(t)], np.c_[A * np.cos(t), A * np.sin(t)][::-1]])
def six(g): return [rot(g, 60 * j) for j in range(6)]
def krai(k, h):
    """Внутренний край ёлки на высоте h: функция угла, наименьшее на ±1°."""
    q = min((x for x in PR if x[0] == k), key=lambda x: abs(x[1] - h)); r = PR[q].copy(); m = r > 900; r[m] = np.nan; r = np.nanmin([np.roll(r, s) for s in range(-2, 3)], 0); return lambda t: float(r[int(round(math.degrees(t) * 2)) % 720])
def rezba(z, d):
    f = (z / SH - TH / PI2) % 1 * SH; u = np.clip(np.minimum(f, SH - f) - .5, 0, DV); r = RV + DV - u + d; return Polygon(np.c_[r * np.cos(TH), r * np.sin(TH)][:-1])
def kryuk(h):
    """Лепесток с крюком: (внутренний, наружный край)."""
    n = 56.7 - .7 * min(1., max(0., (h + 21) / 13.)); t = n + 1.5
    if h > 3.: t = min(57.5 + (h - 3.) * 1.05, 60.1) if h < 5.8 else 60.1 - (h - 5.8) * 1.15
    return n, t
def korona(z):
    h = z + HA; U = []
    if z < 8: U += six(rot(box(18, -3.5, 53.5, 3.5), AT))
    if z < 14: U.append(kr(22))
    if z < 5: U.append(kr(59.2).difference(kr(51.5)).difference(unary_union(six(sek(AT, 9., 55.2, 70)) + six(sek(AP, 6.8, 40, 56.7)))))
    if 5 <= z and h < 8.3:
        n, t = kryuk(h); f = 5.2 + max(0., 1.6 - (z - 5) * .5); o = (lambda q: min(t, krai('ver', h)(q) - .3)) if h > 3. else t; U += six(sek(AP, f, n, o))
    return unary_union(U).difference(rezba(z, ZV)) if z < 14 else unary_union(U)
_k = krai('niz', -33.15); OB = Polygon([((_k(q) - .45) * math.cos(q), (_k(q) - .45) * math.sin(q)) for q in np.radians(np.arange(360))]).buffer(0)
def rasp(h): return 56.4 if -4 < h < 2 else 56.4 - (h - 2) * .55 if h >= 2 else max(55.4, 56.4 + (h + 4) * .12)
def opora(z):
    h = z + HB; U = []
    if h < -33: U += [OB.difference(OB.buffer(-4.)), kr(26)] + six(rot(box(20, -4, 65, 4), AP))
    if h < 5: U += six(sek(AP, 4., max(50.2, rasp(h) - 5.5) if h > -30 else 49. + max(0, h + 33) * .4, rasp(h)))
    g = unary_union(U); return g.difference(kr(RV + DV + .5)) if h < -33 else g
def vint(z):
    if z < 8: return unary_union([kr(27)] + [Point(28 * math.cos(a), 28 * math.sin(a)).buffer(6) for a in np.arange(6) * PI2 / 6]).difference(kr(12))
    d = -max(0., (z - 37.5)) if z > 37.5 else 0.; return rezba(z, d).difference(kr(12))
D = [(korona, (64, 64), 34.2), (opora, (183, 183), 45.6), (vint, (203, 58), 39.3)]
def chasti(g): return [p for p in getattr(g, 'geoms', [g]) if p.geom_type == 'Polygon' and p.area > .12]
def sloi(f, H): return [f((i + .5) * LH) for i in range(int(round(H / LH)))]
def putj(o, P, v): o.go([tuple(P[0])]); [o.ext(x, y, 1., v, W) for x, y in P[1:]]
def main(fn, slot):
    o = G.Out(); o.w = W; S = [[affinity.translate(g, *c) for g in sloi(f, H)] for f, c, H in D]
    for i in range(max(map(len, S))):
        o.layer((i + 1) * LH); o.blow(0 if i == 0 else 60 if i < 3 else 95)
        for s in S:
            if i >= len(s): continue
            P = chasti(s[i]); v = 20. if i == 0 else 60.
            while P:
                q = P.pop(min(range(len(P)), key=lambda t: P[t].distance(Point(o.x, o.y)))); vv = v if q.area > 90 or i == 0 else 28.; uz = q.area < 60
                for k in (range(30) if uz else (2, 1, 0)):          # узкое — кольцами до середины, широкое — три стенки и сплошная заливка
                    for p in chasti(q.buffer(-(k + .5) * W, join_style=2)):
                        for e in [p.exterior, *p.interiors]:
                            e = np.array(e.simplify(.01).coords); m = int(np.hypot(e[:, 0] - o.x, e[:, 1] - o.y).argmin()); putj(o, np.vstack([e[m:], e[1:m + 1]]), min(vv, 38.) if k == 0 and i else vv)
                if uz: continue
                n = q.buffer(-2.85 * W); a = math.radians(45 if i % 2 else 135); u = np.array((math.cos(a), math.sin(a))); w = np.array((-u[1], u[0])); L = []; c = np.array(q.centroid.coords[0])
                for reg in (n,):
                    for d in range(-410, 411):
                        g = LineString([w * d * W + 128 - u * 190, w * d * W + 128 + u * 190]).intersection(reg); L += [np.array(x.coords) for x in getattr(g, 'geoms', [g]) if x.geom_type == 'LineString' and x.length > .8]
                while L:
                    e = np.array([(l[0], l[-1]) for l in L]); m, t = divmod(int(np.hypot(e[..., 0] - o.x, e[..., 1] - o.y).argmin()), 2); l = L.pop(m); putj(o, l[::-1] if t else l, vv)
    g, sec = G.write(o, fn, slot, o.zl); print('стяжка: высота %.1f, %.0f г, %d ч %d мин' % (o.zl, g, sec // 3600, sec % 3600 // 60))
if __name__ == '__main__': main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 1)
