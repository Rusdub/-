"""Ажурный колпачок-рассеиватель на гнездо переходника: python3 gen_kolpak.py выход.gcode [слот=1] pla. Медный PLA шёлк, без опор.
Две встречные спирали полос, на перекрёстках срастаются: внизу окошки мелкие, кверху крупнее, верх открыт. Горлышко пропускает лампу Ø50 и щёлкает на шесть бугорков."""
import sys, os, math, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, HERE + '/..']
import gen_elka as G
from shapely.geometry import Polygon, Point
from shapely.ops import unary_union
C0, LH, W, HK, N = 128., .3, .45, 150., 18; PI2 = 2 * math.pi; RN = 26.35; YU = 8.
def ss(x): x = min(1., max(0., x)); return x * x * (3 - 2 * x)
def rv(h):
    """Внутренний край стенки."""
    return RN + (44. - RN) * ss((h - 7) / 40) - 14. * ss((h - 55) / 90.) + .5 * max(0., 1 - abs(h - 3.6) / 1.1) + .5 * max(0., 1 - h / .9)
def shir(h): return 3.4 - 2.2 * ss((h - 45) / 75.) + 4.6 * ss((h - HK + 14) / 11.6)                    # полширины полосы
def krugi(x):
    """Контуры куска; у щели между двумя стенками кольца (ширина почти ноль) внутренний повторяет наружный, он не нужен."""
    if x.area >= .06 * x.length: return [x.exterior, *x.interiors]
    O = [x.exterior]
    for i in x.interiors:
        if max(min(o.distance(Point(p)) for o in O) for p in i.coords[::3]) > .2: O.append(i)
    return O
def odna(e):
    """Узкая петля туда и обратно -> одна нитка."""
    m = int(np.hypot(*(e - e.mean(0)).T).argmax()); e = np.vstack([e[m:-1], e[:m]]); return e[:int(np.hypot(*(e - e[0]).T).argmax()) + 1]
def main(fn, slot):
    o = G.Out(); o.w = W; tw = 0.; FIG = {}
    for i in range(int(round(HK / LH))):
        z = (i + 1) * LH; h = z - LH / 2; r = rv(h); o.layer(z); o.blow(0 if i == 0 else 255); tw += LH * .72 / r; polno = h < YU or h > HK - 2.4; th = 4 * W if h < YU + 4 or h > HK - 2.4 else 3 * W; ring = Point(0, 0).buffer(r + th, 90).difference(Point(0, 0).buffer(r, 90))
        if not polno:
            w = shir(h) / r; U = []
            for j in range(N):
                for s in (1, -1): c = j * PI2 / N + s * tw; a = np.linspace(c - w, c + w, 6); U.append(Polygon([(0, 0)] + [(70 * math.cos(t), 70 * math.sin(t)) for t in a]))
            ring = ring.intersection(unary_union(U))
        FIG[i] = ring; P = [p for p in getattr(ring, 'geoms', [ring]) if p.geom_type == 'Polygon' and p.area > .2]; v = 20. if i == 0 else 40.
        P.sort(key=lambda p: math.atan2(p.representative_point().y, p.representative_point().x) % PI2)
        if len(P) > 1: a0 = math.atan2(o.y - C0, o.x - C0) % PI2; k = min(range(len(P)), key=lambda t: P[t].distance(Point(o.x - C0, o.y - C0))); P = P[k:] + P[:k]
        for p in P:
            for k in range(4):
                q = p.buffer(-(k + .5) * W + .01, join_style=2)
                if q.is_empty: break
                for x in getattr(q, 'geoms', [q]):
                    for e in krugi(x):
                        e = np.array(e.coords) + C0
                        if np.hypot(*np.diff(e, axis=0).T).sum() < 1.2: continue
                        if x.area < .06 * x.length and not x.interiors:
                            e = odna(e); e = e[::-1] if np.hypot(*(e[-1] - (o.x, o.y))) < np.hypot(*(e[0] - (o.x, o.y))) else e; o.go([tuple(e[0])]); [o.ext(X, Y, 1., v, W) for X, Y in e[1:]]; continue
                        m = int(np.hypot(e[:, 0] - o.x, e[:, 1] - o.y).argmin()); e = np.vstack([e[m:], e[1:m + 1]]); o.go([tuple(e[0])]); [o.ext(X, Y, 1., v, W) for X, Y in e[1:]]
    g, sec = G.write(o, fn, slot, o.zl); print('колпачок: высота %.1f, %.0f г, %.2f ч' % (o.zl, g, sec / 3600)); return FIG
if __name__ == '__main__': main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 and sys.argv[2].isdigit() else 1)
