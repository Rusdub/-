"""Кольцо-замок в стык ёлки (низ и верх уже напечатаны, их не переделывать): python3 gen_kolco.py выход.gcode [слот=1] [pla], без pla — PETG 240/80, обдув слабее, чтобы слои сварились
Прячется внутри. 6 нижних зубов защёлкиваются под последнюю ступеньку низа, 6 верхних — над первым поясом верха; наклон зубов стягивает обе части. Полочки лежат на 6 язычках низа.
Стенка — одна нить, поэтому кольцо мягкое и щёлкает от нажатия рукой. Печатается вверх ногами: полочки на столе. Высота h — от стыка, углы — от середины нити c0."""
import sys, os, math, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE + '/..')
import gen_elka as G
from shapely.geometry import Polygon, LineString
from shapely.ops import unary_union, linemerge
from shapely import affinity
W, LH, C0 = .45, .3, 128.; HD, HU = -5.7, 6.0; NL = int(round((HU - HD) / LH))      # нить, слой, середина стола; низ и верх кольца от стыка
c0 = G.step(81)[1] + math.radians(30); grad = math.radians
AT, AU, AD = math.degrees(G.az(0) - c0), 25., 42.5                  # середины: язычок, верхний зуб, нижний зуб
RA = 57.9                                                           # внутренний край дуг в первом поясе верха
NV, NN = .55, .47                                                    # натяг верхних и нижних зубов: кольцо распирает ёлку, иначе болтается (владелец, 27.12.2026)
OU = {0: -.75, 1: -.45, 2: -.15, 3: .16, 4: .45, 5: .7, 6: .8, 7: .62, 8: .42, 9: .22, 10: .02, 11: -.18, 12: -.38}      # верхний зуб: выступ за край дуг; ключ — слой от h = 2,1, пояс верха кончается на h = 3
OD = {0: -.5, 1: -.25, 2: .05, 3: .35, 4: .65, 5: .95, 6: .95, 7: .8, 8: .2 + NN}      # нижний зуб: выступ под последнюю ступеньку (она кончается на h = -3); ключ — слой от низа
def rk(a): return 55.45 + .95 * np.cos(6 * (a - grad(24.35)))       # наружный край стенки: у язычков утоплен, чтобы было куда пружинить
def sektor(a0, a1, r0, r1, n=33, skos=0.):
    """Кусок кольца от угла a0 до a1 (градусы от c0); r1 — число или функция угла; skos — на сколько срезать наружные углы."""
    a = c0 + np.radians(np.linspace(a0, a1, n)); R = np.array([r1(q) for q in a]) if callable(r1) else np.full(n, float(r1)); e = np.minimum(np.arange(n), np.arange(n)[::-1]) / (n - 1.) * (a1 - a0) * R.mean() * math.pi / 180; r = rk(a - c0) - W + .02 if r0 is None else np.full(n, r0); R = np.maximum(R - np.maximum(0, skos - e), r + .1)
    return Polygon(np.r_[np.c_[R * np.cos(a), R * np.sin(a)], np.c_[r * np.cos(a), r * np.sin(a)][::-1]])
def figura(h):
    """Сечение на высоте h от стыка (середина слоя): стенка и зубы."""
    A = np.linspace(0, 2 * math.pi, 721)[:-1]; R = rk(A - c0); L = []; i = int(round((h - .15 - HD) / LH)); k = int(round((h - .15 - 2.1) / LH))
    niz = lambda a: float(G.poly(82, a)) - .21 + (OD[i] if i in OD else -.12 + NN - .33 * (i - 9)) if i in OD else min(57.5 + .32 * max(0, 19 - i), float(G.poly(82, a)) - .21 - .12 + NN - .33 * (i - 9))
    lim = lambda a: min(niz(a), float(G.poly(81, a)) - .21 - .3, 57.5 + .32 * (19 - i)) if i in OD else min(niz(a), rk(a - c0) + .32 * (30.3 - i))      # зуб растёт из стенки под 45°, по всей ширине сразу
    if i < 30: L.append(sektor(AD - 4.2, AD + 3.9, None, lim, skos=1.))
    ou = OU.get(k) if k >= 0 else -.75 + .33 * k; ou = None if ou is None else ou + NV
    if ou is not None and RA + ou > rk(0.) + .3 and RA + ou > 56.55: L.append(sektor(AU - 4.6, AU + 4.6, None, RA + ou, skos=1.2))
    if h > 4.5: L.append(sektor(AT - 3.6, AT + 3.6, None, 57.4, skos=.8))
    q = [Polygon(np.c_[R * np.cos(A), R * np.sin(A)], [np.c_[(R - W - .02) * np.cos(A), (R - W - .02) * np.sin(A)]])]
    for j in range(6): q += [affinity.rotate(p, 60 * j, origin=(0, 0)) for p in L]
    return unary_union(q).buffer(.004).buffer(-.004)
def niti(h, i):
    """Нити слоя: сплошная обводка, хорды под зубами, потом заливка зубов."""
    P = figura(h); T = c0 + grad(AT + 60 * (i * 5 % 6)); g = P.buffer(-W / 2, join_style=2); g = max(getattr(g, 'geoms', [g]), key=lambda q: q.length); c = np.array(g.exterior.simplify(.008).coords)[:-1]
    s = int(np.hypot(c[:, 0] - 55 * math.cos(T), c[:, 1] - 55 * math.sin(T)).argmin()); c = np.roll(c, -s, 0); e = LineString(np.r_[c, c[:1]]); L = [(np.array(e.coords), 1)]
    for q in g.interiors:
        d = LineString(q.coords).difference(e.buffer(.33)); d = linemerge(d) if d.geom_type == 'MultiLineString' else d; L += [(np.array(k.coords), 0) for k in getattr(d, 'geoms', [d]) if k.length > 1.]
    for m in range(1, 9):
        g = P.buffer(-(m + .5) * W, join_style=1)
        if g.is_empty: break
        L += [(np.array(k.exterior.simplify(.01).coords), 0) for k in getattr(g, 'geoms', [g]) if k.length > 1.6]
    return L
def main(fn, slot):
    o = G.Out(); o.w = W
    for i in range(NL):
        o.layer((i + 1) * LH); o.blow((0 if i == 0 else 120 if i < 3 else 255) if G.MAT == 'PLA' else 0 if i == 0 else 60 if i < 3 else 180 if 11 <= i <= 20 else 100); h = HU - (i + .5) * LH
        for c, m in niti(h, i):
            c = c * [1, -1] + C0; o.go([tuple(c[0])])               # печать вверх ногами: переворот вокруг оси X
            for x, y in c[1:]: o.ext(x, y, 1.12 if i == 0 else 1., 18. if i == 0 else 40. if m else 34., W)
    g, sec = G.write(o, fn, slot, o.zl); return o, g, sec
if __name__ == '__main__':
    fn = sys.argv[1]; slot = int(sys.argv[2]) if len(sys.argv) > 2 and sys.argv[2].isdigit() else 1; o, g, sec = main(fn, slot); print('кольцо: высота %.1f мм, наружу до Ø%.1f мм, %.1f г, %.0f мин' % (o.zl, 2 * max(np.hypot(*np.array(figura(HU - (i + .5) * LH).exterior.coords).T).max() for i in range(NL)), g, sec / 60))
