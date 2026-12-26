"""Звезда на макушку ёлки, та же техника: натянутые нити ступеньками. python3 gen_zvezda.py выход.gcode [слот=1] [pla], без pla — PETG 240/80
Печатается лёжа, лицом вверх. Каждая ступенька — контур звезды из двух нитей, натянутых от ребра к ребру по воздуху, следующая меньше.
Снизу штырь из двух пружинящих лапок: входит в гнездо в макушке ёлки. Одна лапка продолжается крючком под гирлянду: он проходит сквозь гнездо и висит внутри."""
import sys, os, math, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE + '/..')
import gen_elka as G
from shapely.geometry import Polygon, LineString, box, Point
from shapely.ops import unary_union
from shapely import affinity
RZ, RV, LH, W, CX, CY = 55., 23., .3, .42, 128., 124.               # луч, впадина, слой, нить, место на столе
NB, NP, NS, SK, KRUT = 18, 4, 4, 8, 0.  # слоёв: край звезды, сплошная спинка, ступенька; ступенек; поворот ступеньки, градусов
YF, SHT, SHX, LAP, NAT = -(RV + 7.4), 20., 4.3, 2.6, .2             # плечо, длина штыря, полширины у плеча, ширина лапки, натяг лапки на сторону
def zv(s, f=0.):
    a = np.radians(90 + f) + np.arange(10) * math.pi / 5; r = np.where(np.arange(10) % 2 == 0, RZ, RV) * s; return Polygon(np.c_[r * np.cos(a), r * np.sin(a)])
def krug(P, d):
    """Нити вдоль края P на расстоянии d внутрь, острые углы сохранены; начало — в углу ближе всего к ножке, а не на кончике луча."""
    q = P.buffer(-d, join_style=2, mitre_limit=20); C = []
    for g in getattr(q, 'geoms', [q]):
        if g.is_empty or g.length <= 1.2: continue
        c = np.array(g.exterior.coords)[:-1]; i = int(np.hypot(c[:, 0], c[:, 1] + RV * .9).argmin()); c = np.roll(c, -i, 0); C.append(np.r_[c, c[:1]])
    return C
KX, KD, KS, KN = 2.8, 31.5, 1.27, (6, 12)                            # крючок: полширины по середине нити, глубина дуги, полтолщины, слои дуги (сверху и снизу место под петлю)
def kryuk(i):
    """Крючок буквой J под гнездом. Дуга тоньше боков: петля ложится на неё и вместе с крючком проходит сквозь гнездо."""
    a = np.linspace(math.pi, 2 * math.pi, 25); g = LineString([(-2.5, YF - 18.), (-KX, YF - 21.5)] + [(KX * math.cos(t), YF - KD + KX * math.sin(t)) for t in a] + [(KX, YF - 26.5)]).buffer(KS)
    return g if KN[0] <= i <= KN[1] else g.difference(box(-1.9, YF - KD - 9, 1.9, YF - KD))
PV, PL0, PL1, PB = (13, 14, 15), 3., 16.5, {18: 5.4, 19: 3.6, 20: 1.8}      # плоская пружинка на каждой лапке: слои пустоты под ней, от и до (мм в глубину), бугорок: слой — длина
def pruzh(i):
    """Бугорок посередине пружинки: прижимает штырь к задней стенке гнезда, звезда не качается."""
    m = YF - (PL0 + PL1) / 2; return [box(min(sg * 2.05, sg * 3.95), m - PB[i] / 2, max(sg * 2.05, sg * 3.95), m + PB[i] / 2) for sg in (1, -1)]
def noga(i):
    """Нога: треугольник между нижними лучами до плеча, штырь из двух лапок и корень внутри звезды."""
    e = LineString([(0, -RV), (RZ * math.cos(math.radians(-54)), RZ * math.sin(math.radians(-54)))]); x = e.intersection(LineString([(0, YF), (60, YF)])).x
    y = np.linspace(0, SHT, 41); b = SHX + (NAT + .2) * np.sin(np.pi / 2 * np.clip(y / 13., 0, 1)) - .9 * np.clip((y - 15.) / 5., 0, 1) ** 1.5; L = [Polygon(np.r_[np.c_[sg * b, YF - y], np.c_[sg * (b - LAP), YF - y][::-1]]) for sg in (1, -1)]
    F = unary_union([Polygon([(0, -RV + 1.), (x + .6, YF), (-x - .6, YF)])] + [q.buffer(.01) for q in L] + [kryuk(i), box(-SHX, YF - 1.2, SHX, YF + .5)]); return F.difference(box(-6, YF - PL1, 6, YF - PL0)) if i in PV else F      # под пружинкой пусто на три слоя
def liniya(o, P, v, ug=0):
    """Нить по точкам; ug — постоять на каждом углу, мс."""
    P = np.asarray(P) + [CX, CY]; o.go([tuple(P[0])])
    for x, y in P[1:]:
        o.ext(x, y, 1., v)
        if ug: o.raw('G4 P%d' % ug, ug / 1000)
def zalivka(o, P, v, n=99, back=False):
    """Кольцами от края внутрь."""
    k = 0
    while k < n:
        C = krug(P, (k + .5) * W)
        if not C: break
        for c in C: liniya(o, c, v)
        k += 1
def strochki(o, P, v):
    """Прямыми строчками поперёк: закрывает щёлочки между кольцами соседних слоёв."""
    x0, y0, x1, y1 = P.bounds; n = int((y1 - y0) / W)
    for i in range(n + 1):
        g = LineString([(x0 - 1, y0 + (i + .5) * W), (x1 + 1, y0 + (i + .5) * W)]).intersection(P); L = [np.array(h.coords) for h in getattr(g, 'geoms', [g]) if h.length > .5]
        for h in (L if i % 2 == 0 else [q[::-1] for q in L[::-1]]): liniya(o, h, v)
def rebra(o, P, f, v):
    """10 рёбер от середины к лучам и впадинам, туда и обратно двумя нитями."""
    q = P.buffer(-2 * W + .1, join_style=2, mitre_limit=20); pts = []
    for i in range(10):
        a = math.radians(90 + f + 36 * i); u, n = np.array([math.cos(a), math.sin(a)]), np.array([-math.sin(a), math.cos(a)]); g = LineString([u * 1.6, u * 70]).intersection(q)
        if g.is_empty: continue
        r = max(math.hypot(*c) for c in g.coords) - W / 2
        if r > 2.4: pts += [u * 1.6 + n * W / 2, u * r + n * W / 2, u * r - n * W / 2, u * 1.6 - n * W / 2]
    if pts: liniya(o, pts, v)
def main(fn, slot):
    o = G.Out(); o.w = W; NZ = NB + SK * NS
    for i in range(NZ):
        z = (i + 1) * LH; o.layer(z); m = (i - NB) % NS
        if G.MAT == 'PLA': o.blow(0 if i == 0 else 120 if i < 3 else 255)
        else: o.blow(0 if i == 0 else 60 if i < 3 else 255 if i in (NP, KN[0], KN[0] + 1, PV[-1] + 1, *PB) or (i >= NB and m < 2) else 160 if i >= NB else 100)      # PETG: сильный обдув только там, где нить идёт по воздуху, иначе слои слабо сварятся
        if i < NB:
            F = noga(i); P = zv(1.); P = P.buffer(-.15 * (2 - i), join_style=2, mitre_limit=20) if i < 2 else P; Q = F.buffer(-.15 * max(0, 2 - i, i - NB + 3)); v = 18. if i == 0 else 40.
            if i % 2:                                               # через слой край звезды и нога — одна нить: нога не оторвётся
                U = P.union(Q); zalivka(o, U, min(v, 30.), 3); K = U.buffer(-3 * W, join_style=2); X = K if 1 < i < NP else K.intersection(Q).difference(P)
                if i == 1: strochki(o, K.buffer(.04), v); X = Polygon()
                for g in getattr(X, 'geoms', [X]):
                    if g.area > .4: zalivka(o, g.buffer(.02), v if i < NP else 30.)
            else:
                for g in getattr(Q.difference(P), 'geoms', [Q.difference(P)]):
                    if g.area > .5: zalivka(o, g.buffer(.06), 16. if i == PV[-1] + 1 else min(v, 30.))
                zalivka(o, P, v, 99 if i < NP else 3)
            if i >= NP:
                rebra(o, P, 0., 30.); X = Point(0, -RV).buffer(5.5).intersection(P.buffer(-3 * W, join_style=2)).difference(box(-W, -RV, W, 0))      # у ноги внутри звезды сплошной узел: край, ребро и нога связаны
                for g in getattr(X, 'geoms', [X]): zalivka(o, g.buffer(.03), 26.)
        else:
            if i in PB:
                for g in pruzh(i): zalivka(o, g, 16.)
            k, n = divmod(i - NB, NS); s = 1. - (k + 1.) / (SK + .55); f = KRUT * (k + 1 + (n + 1) / NS - 1); P = zv(s, f)
            C = krug(P, W / 2) + krug(P, 1.5 * W)
            for c in C: liniya(o, c, (11., 18., 34., 34.)[n], (150, 60, 0, 0)[n])
            if k == SK - 1: zalivka(o, P.buffer(-2 * W, join_style=2), 14.)
            else:
                rebra(o, P, f, (14., 18., 26., 26.)[n])
                if k == SK - 2 and n > 1:                           # под последней ступенькой закрыть середину
                    for r in (1.18, .76, .34)[:3 if n == 3 else 1]: a = np.linspace(0, 2 * math.pi, 13); liniya(o, np.c_[r * np.cos(a), r * np.sin(a)], 12.)
    g, sec = G.write(o, fn, slot, o.zl); return o, g, sec
if __name__ == '__main__':
    fn = sys.argv[1]; slot = int(sys.argv[2]) if len(sys.argv) > 2 and sys.argv[2].isdigit() else 1; o, g, sec = main(fn, slot); print('звезда %.0f мм от луча до луча, толщина %.1f мм, %.0f г, %.2f ч' % (2 * RZ * math.cos(math.radians(18)), o.zl, g, sec / 3600))
