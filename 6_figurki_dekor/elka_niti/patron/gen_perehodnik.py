"""Переходник для первой подставки ёлки (без замка): python3 gen_perehodnik.py выход.gcode [слот=1]. PETG 240/80, без опор.
Вставляется в подставку снизу. Обод ложится под сужение подставки, шесть лапок проходят вдоль стенки и щёлкают над нижней ступенькой ёлки: ёлка, подставка и патрон стянуты вместе.
В середине гнездо под мини-патрон E14 (Ø26–30, гибкие усики), полка в 9 мм от стола, под ней канавка для провода к вырезу подставки."""
import sys, os, math, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, HERE + '/..']
import gen_elka as G, gen_paz as gp
from shapely.geometry import Polygon, LineString, Point, box
from shapely.ops import unary_union
from shapely import affinity
C0, LH, W = 128., .3, .45; PI2 = 2 * math.pi
Z0 = .6                                                             # обод приподнят над столом: в подставку входит до упора
ZR, ZP, ZT, RT, RIB, RH = 9., 9., 27., 15.5, 12.8, 5.25             # верх обода и спиц, полка, верх трубки, внутри трубки, рёбра, дырка под провод
GAP, HV = .42, 2.6                                                  # зазор обода до зубцов подставки (её обручи выступают внутрь ещё на 0,3), глубина зубцов
UL = [math.radians(60 * j) for j in range(6)]; TC, TB = -15., 5.     # нормаль к нити ёлки у лапки; середина лапки вбок и полширины
XL, TH = 102.6, 4.05                                                # лицо лапки от середины; толщина
ZH = 57. + .15 - Z0                                                 # низ зуба: верх нижней ступеньки ёлки
RK = 25.95                                                           # направляющие колпачка: наружный край
def bugor(h):
    """Бугорок направляющей: колпачок защёлкивается за него своей канавкой."""
    return .45 * max(0., 1 - abs(h - 3.6) / 1.) - (.7 * max(0., h - 5.) if h > 5 else 0.)
def rot(g, a): return affinity.rotate(g, a, origin=(0, 0), use_radians=True)
def nos(z):
    """Наружный край лапки на высоте z (от низа детали)."""
    d = z - ZH
    if d < 0: return XL + (0. if d < -1.05 else .25 if d < -.75 else .45 if d < -.45 else .6 if d < -.15 else .7)
    if d < 2.4: return XL + min(2.3, 1. + .3 * int(d / LH + .01))
    return XL + 2.3 - (d - 2.4) * .95
ZV = ZH + 6.3
def lapka(z, j):
    x1 = nos(z); x0 = min(XL - TH, x1 - 1.4); P = [(x0, TC - TB), (x1, TC - TB), (x1, TC + TB), (x0, TC + TB)]
    if z > ZH: P = [(x0, TC - TB), (x1 + (.0 if x1 < XL else .0), TC - TB), (x1 - (.35 if z < ZH + 2 else 0.), TC + TB), (x0, TC + TB)]    # вторая ступенька ёлки повёрнута: у этого края она ближе
    return rot(Polygon(P), UL[j])
def rob(z): return lambda t: gp.kont(t, z + Z0) - gp.T + gp.WK - .1 - GAP
def oblast(z, i, n):
    """Сплошная фигура слоя и отдельные нити-зубцы."""
    U = []; N = []; low = z < ZR
    if low:
        th = np.arange(1441) / 1440 * PI2; r = rob(z)(th); k = Polygon(np.c_[r * np.cos(th), r * np.sin(th)]); bk = z < .6 or z > ZR - 1.; a = k.buffer(-HV + .05) if not bk else k; U.append(a.difference(k.buffer(-HV - 2 * W)))
        if not bk: m = 180; t = (np.arange(2 * m + 1) + (i // 10 % 2)) * math.pi / m; q = rob(z)(t) - np.where(np.arange(2 * m + 1) % 2, HV - .1, W / 2); N.append(np.c_[q * np.cos(t), q * np.sin(t)])
        for j in range(6): f = UL[j] + math.atan2(TC, XL); U.append(rot(box(RT - 1, -4., 108, 4.), f).intersection(k.buffer(-HV)))
        U.append(Point(0, 0).buffer(RT + .5, 48))
    if ZR <= z < ZR + 6:                                                # шесть направляющих под колпачок
        for j in range(6): f = UL[j] + math.atan2(TC, XL); q = RK + bugor(z - ZR); U.append(rot(box(q - 2.7, -4., q, 4.), f))
    if z < ZV:
        for j in range(6): U.append(lapka(z, j))
    if z < ZT:
        kr = z < .6 or z > ZT - 1.2; r1 = 18.6 if kr else 16.5
        if z >= ZP + .9 or z < .0: U.append(Point(0, 0).buffer(r1, 48).difference(Point(0, 0).buffer(RT, 48)))
        else: U.append(Point(0, 0).buffer(r1, 48))
        if not kr: m = 26; t = (np.arange(2 * m + 1) + (i // 10 % 2)) * math.pi / m; q = np.where(np.arange(2 * m + 1) % 2, 16.45, 18.4); N.append(np.c_[q * np.cos(t), q * np.sin(t)])
        if z >= ZP + .9:
            e = 12.6 + 2.35 * max(0., 1 - (z - ZP - .9) / 5.) + max(0., z - ZT + 2.6) * .85; h = np.linspace(0, 1, 14); q = RT + .1 + (e - RT - .1) * np.sin(h * math.pi / 2)      # гибкие усики в одну нить вместо жёстких рёбер
            for j in range(6): t = j * PI2 / 6 + .3 + np.radians(38) * h; N.append(np.c_[q * np.cos(t), q * np.sin(t)])
    g = unary_union(U)
    if z < ZP + .9: g = g.difference(Point(0, 0).buffer(RH, 32))
    if z < 7.6:
        h = 3.6 - max(0., z - 4.2); g = g.difference(rot(box(-3.6, -h, 130, h), gp.VYR)); N = [np.array(s.coords) for l in N for s in getattr(LineString(l).difference(rot(box(0, -h - 1., 130, h + 1.), gp.VYR)), 'geoms', [LineString(l).difference(rot(box(0, -h - 1., 130, h + 1.), gp.VYR))]) if s.length > 1]
    return g, N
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
def chasti(g): return [p for p in getattr(g, 'geoms', [g]) if p.geom_type == 'Polygon' and p.area > .15]
def putj(o, P, v, w=W): P = np.asarray(P) + C0; o.go([tuple(P[0])]); [o.ext(x, y, 1., v, w) for x, y in P[1:]]
def main(fn, slot):
    o = G.Out(); o.w = W; n = int(round(ZV / LH)); FIG = {}
    for i in range(n):
        z = (i + 1) * LH; zc = z - LH / 2; o.layer(z); o.blow(0 if i == 0 else 60 if i < 3 else 200 if ZH - .3 < zc < ZH + 1.2 else 90); g, N = oblast(zc, i, n); FIG[i] = g; tv = i < 3 or ZR - 1. < zc < ZR or ZP - .3 < zc < ZP + .9 or zc > ZT - .9; v = 20. if i == 0 else 60. if zc < ZR else 32.
        P = chasti(g)
        while P:
            c = np.array((o.x, o.y)) - C0; q = P.pop(min(range(len(P)), key=lambda t: P[t].distance(Point(*c)))); plotno = tv or q.area < 70
            for k in range(99 if plotno else 2):
                r = q.buffer(-(k + .5) * W, join_style=2)
                if r.is_empty: break
                for p in chasti(r) or [x for x in getattr(r, 'geoms', [r]) if x.geom_type == 'Polygon']:
                    for e in krugi(p):
                        e = np.array(e.coords); c = np.array((o.x, o.y)) - C0
                        if p.area < .06 * p.length and not p.interiors: e = odna(e); e = e[::-1] if np.hypot(*(e[-1] - c)) < np.hypot(*(e[0] - c)) else e
                        else: m = int(np.hypot(*(e - c).T).argmin()); e = np.vstack([e[m:], e[1:m + 1]])
                        putj(o, e, v)
            if not plotno:                                             # внутри редкая сетка
                r = q.buffer(-1.95 * W); a = math.radians(45 if i % 2 else 135); x0 = 130; L = []
                for d in np.arange(-126, 127, 4.):
                    u = np.array((math.cos(a), math.sin(a))); w = np.array((-u[1], u[0])); s = LineString([w * d - u * x0, w * d + u * x0]).intersection(r); L += [np.array(h.coords) for h in getattr(s, 'geoms', [s]) if h.geom_type == 'LineString' and h.length > 1.]
                while L: e = np.array([(l[0], l[-1]) for l in L]) + C0; d = np.hypot(e[..., 0] - o.x, e[..., 1] - o.y); m, t = divmod(int(d.argmin()), 2); l = L.pop(m); putj(o, l[::-1] if t else l, v)
        for l in N: putj(o, l, 20. if i == 0 else 45.)
    gg, sec = G.write(o, fn, slot, o.zl); print('переходник: высота %.1f, %.0f г, %.2f ч' % (o.zl, gg, sec / 3600)); return FIG
if __name__ == '__main__': main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 1)
