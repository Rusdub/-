"""Ремешки к сумке «Земля», TPU, лёжа: длинный через плечо 110 см и ручка. Зелёная плоская коса ёлочкой, как на картинке.
Конец ремешка: продеть за перекладину петли, завернуть наружу и застегнуть на две кнопки-заклёпки. Заклёпка белая насквозь, с широкой шляпкой снизу, сверху синяя.
python3 remni_zemlya.py выход.gcode   Слоты: 1 белый, 2 синий, 4 зелёный."""
import sys, os, math, numpy as np, contourpy
Z_ = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [Z_, Z_ + '/../sumka_yurta']
from shapely import transform, affinity
from shapely.geometry import Polygon, Point, LineString, box
from shapely.ops import unary_union
from scipy.spatial import cKDTree
import puti, golova, vremya
from puti import Out, Tower, change, first_lines, finish, length, roll, parts
from gen_zemlya import solid
from multiprocessing import get_context
BE, SI, ZE = 0, 1, 3; HL, DS = .3, .4
WB, NIZ, VER, SHAG, NAK, ZAX = 6., .75, 1.8, 7.6, 1.05, 1.6      # коса: полширины, толщина в ложбинах, выпуклость прядей, шаг ёлочки, наклон, заход прядей за середину
DYR, KNP, RD, RN, RG = (9.5, 21.5), (59.5, 71.5), 3.3, 3.2, 5.   # от конца хвостика: отверстия, кнопки; радиусы: отверстие, ножка, головка
TH, TP, KON = 2.4, 2.7, 80.                                   # толщина хвостика, площадки под кнопками, где начинается коса
ZN, ZG = 5.4, 7.2; NL = 27; NK = 9                              # где начинается головка, где только синее; всего слоёв, слоёв в косе
def kosa(s, y):
    """Ёлочка: пряди с двух краёв сходятся к середине и заходят друг за друга."""
    H = np.full(np.broadcast(s, y).shape, -9.); kr = np.sqrt(np.clip(1 - (np.clip(np.abs(y) - WB + 2., 0, 2.) / 2.) ** 2, 0, 1))
    for g, fz in ((1, 0.), (-1, .5)):
        t = 2 * (((s + NAK * g * y) / SHAG + fz) % 1) - 1; vn = np.clip((g * y + ZAX) / 1.6, 0, 1) ** .5; H = np.maximum(H, np.where(g * y > -ZAX, NIZ + VER * np.sqrt(np.clip(1 - t * t, 0, 1)) * vn * (.25 + .75 * kr), -9))
    return np.where(np.abs(y) > WB, -9, np.maximum(H, NIZ))
def konec(e, y):
    hw = np.interp(e, [29, 34, 46, 51], [7.2, 5.7, 5.7, WB]); hw = np.where(e < 7.2, np.sqrt(np.clip(7.2 ** 2 - (7.2 - e) ** 2, 0, None)), hw); top = np.where(e < 48, TH, TP); H = top - 8 * np.maximum(0, np.abs(y) - hw) - .3 * (np.abs(y) > hw - .5)
    for c in DYR: H = np.minimum(H, top + 8 * (np.hypot(e - c, y) - RD)); H = np.minimum(H, top + 8 * np.maximum(np.maximum(np.abs(y) - .45, c + 2.8 - e), e - c - 6.6))      # прорезь у отверстия — чтобы головка легче прошла
    return np.where((e < 0) | (e > KON + 2.5), -9, H)
def vys(s, y, L): e = np.minimum(s, L - s); return np.maximum(np.where(e < KON, -9, kosa(s - KON, y)), konec(e, y))
def kuski(k, L):
    s = np.arange(-.6, L + .61, .25); y = np.arange(-8.4, 8.41, .2); G = contourpy.contour_generator(s, y, vys(s[None], y[:, None], L) - HL * (k + .5), fill_type='OuterOffset').filled(0, 1e9)
    return [p for p in parts(unary_union([Polygon(P[O[0]:O[1]], [P[a:b] for a, b in zip(O[1:-1], O[2:])]).buffer(0) for P, O in zip(*G)]).buffer(-.12).buffer(.12)) if p.area > .5]
def liniya(k, L):
    s = np.arange(0, L + DS / 2, DS); a = np.cumsum(k(s)) * DS; P = np.cumsum(np.c_[np.cos(a), np.sin(a)], 0) * DS; return s, P, np.c_[np.sin(a), -np.cos(a)]
def spiral(L, R0=57., RT=19., UG=112., PIT=15.7):
    t1 = KON + 4; t2 = t1 + math.radians(UG) * RT; return liniya(lambda s: np.where(s < t1, 0, np.where(s < t2, 1 / RT, np.where(s > L - KON - 2, 0, 1 / np.sqrt(R0 ** 2 + np.clip(s - t2, 0, None) * PIT / math.pi)))), L)
def shpilka(L, R=14.8): a = (L - math.pi * R) / 2; return liniya(lambda s: np.where((s > a) & (s < L - a), 1 / R, 0), L)
def sloy(a):
    """Один слой одного ремешка на столе."""
    k, L, s, P, N = a; kp = lambda Q: np.c_[np.interp(Q[:, 0], s, P[:, 0]) + np.interp(Q[:, 0], s, N[:, 0]) * Q[:, 1], np.interp(Q[:, 0], s, P[:, 1]) + np.interp(Q[:, 0], s, N[:, 1]) * Q[:, 1]]
    return [transform(p.segmentize(.8), kp).simplify(.012).buffer(0) for p in kuski(k, L)]
def niti_(p): return solid(p)
DL = (1100. + 82, 380. + 82)                                  # длина по столу: плечевой и ручка (82 — на загибы и кнопки)
def raskladka(DL=DL):
    """Середина каждого ремешка на столе: [(длина, s, точки, нормали)]."""
    R = []; x = 5.
    for n, (L, o_, u) in enumerate(((DL[0], spiral(DL[0]), None), (DL[1], shpilka(DL[1]), math.pi / 2))):
        s, P, N = o_
        if u is None: u = min((np.ptp((P @ np.array([[math.cos(a), math.sin(a)], [-math.sin(a), math.cos(a)]])) @ np.array([1., 0.])) + .3 * np.ptp((P @ np.array([[math.cos(a), math.sin(a)], [-math.sin(a), math.cos(a)]])) @ np.array([0., 1.])), a) for a in map(math.radians, range(0, 360, 3)))[1]
        M_ = np.array([[math.cos(u), math.sin(u)], [-math.sin(u), math.cos(u)]]); P, N = P @ M_, N @ M_; b = unary_union(sloy((0, L, s, P, N))).bounds; sd = np.array([x - b[0], (249. - b[3]) if n == 0 else 16.5 - b[1]]); R.append((L, s, P + sd, N)); print('на столе X %.0f…%.0f Y %.0f…%.0f' % (x, b[2] + sd[0], b[1] + sd[1], b[3] + sd[1])); x += b[2] - b[0] + 5.
    return R
def main(fn):
    puti.TEMP = 235; pool = get_context('fork').Pool(4); LN = raskladka(); D = []; KN = []
    for L, s, P, N in LN: D.append([pool.map(sloy, [(k, L, s, P, N) for k in range(NK)], chunksize=1)]); KN += [np.array([np.interp(q, s, P[:, 0]), np.interp(q, s, P[:, 1])]) for q in [c if j == 0 else L - c for j in (0, 1) for c in KNP]]
    pol = [p for d in D for p in d[0][0]]; print('кусков в первом слое', len(parts(unary_union(pol))))
    U = unary_union(pol); vse = [(px, py) for px in np.arange(6, 232, 3.) for py in np.arange(8, 232, 3.) if box(px - 7, py - 7, px + 23, py + 24).distance(U) > 0]; lin = [(px, py) for px in (6., 60., 110., 150.) for py in (6., 10., 236., 240.) if box(px - 2, py - 2, px + 47, py + 11).distance(U) > 0]; print('место башне', vse[:3], len(vse), 'линиям', lin[:4])
    T0 = max((q for q in vse), key=lambda q: -abs(q[0] - 20) - abs(q[1] - 20)); l0 = [q for q in lin if box(q[0] - 2, q[1] - 2, q[0] + 47, q[1] + 11).distance(box(T0[0] - 6, T0[1] - 6, T0[0] + 22, T0[1] + 23)) > 0][0]
    golova.HEAD = golova.HEAD.replace('woven yurt bag', 'braided straps for bag Earth'); o = Out(ZE); tw = type('B', (Tower,), {'shire': lambda *a: None})(*T0); o.layer(HL, HL); o.blow(0); first_lines(o, [SI, BE, ZE], *l0); tw.pad(o); gor = [unary_union([Point(*c).buffer(RG if k < 2 else RN, 24) for c in KN]) for k in range(NK)]
    ZEL = [[q for d in D for p in d[0][k] for q in parts(p.difference(gor[k].buffer(.01)) if p.distance(gor[k]) < .1 else p)] for k in range(NK)]; pl = [(k, p) for k in range(NK) for p in sorted(ZEL[k], key=lambda p: -p.area)]; ZN_ = pool.map(niti_, [p for _, p in pl], chunksize=1); pool.close()
    for k in range(NL):
        z = HL * (k + .5)
        if k: o.layer(HL * (k + 1), HL)
        o.blow(0 if k == 0 else 50 if k < 3 else 80); W = {}
        if k < NK: W[ZE] = ZEL[k]
        r = RG if k < 2 else RN if z < ZN else min(RG, RN + z - ZN + .15) - (0 if z < 7.5 else .25 if z < 7.8 else .8); bel = r - .98 if ZN < z < ZG else 0 if z > ZG else r; bel = max(bel, 2.2) if bel else 0
        if bel: W[BE] = [Point(*c).buffer(bel, 24) for c in KN]
        if z > ZN: W[SI] = [Point(*c).buffer(r, 24).difference(Point(*c).buffer(bel + .01, 24) if bel else Point()) for c in KN]
        od = ([o.T] if o.T in W else []) + [t for t in (ZE, BE, SI) if t in W and t != o.T]; n = sum(a != b for a, b in zip([o.T] + od, od)); Q = {t: [q for p in W[t] for q in solid(p)] if t != ZE else [q for (k_, _), v in zip(pl, ZN_) if k_ == k for q in v] for t in od}; tl = sum(length(q[1]) * q[2] * HL / puti.QMAX for t in od for q in Q[t]) + 10 * n; o.slow = .72 if k == 0 else 1. if tl > 16 else max(.3, tl / 16); i = 0
        if n == 0: tw.part(o, 0, 1)
        for t in od:
            if t != o.T: change(o, tw, t, i, n); i += 1
            zh = Q[t]
            while zh:
                j = min(range(len(zh)), key=lambda j: ((zh[j][1] if zh[j][0] == 'ring' else zh[j][1][[0, -1]]) - (o.x, o.y)).__pow__(2).sum(1).min()); v, P, w = zh.pop(j)
                if v == 'ring': i0 = int(((P - (o.x, o.y)) ** 2).sum(1).argmin()); P = np.vstack([roll(P, i0), P[i0:i0 + 1]])
                elif ((P[-1] - (o.x, o.y)) ** 2).sum() < ((P[0] - (o.x, o.y)) ** 2).sum(): P = P[::-1]
                o.ext(P, w, 32, wipe=min(3., length(P) / 4))
    o.retract(); IM = 'slot 1 white, slot 2 blue, slot 4 green (all TPU)'; finish(o, fn, IM, int(o.t)); T_, tc = vremya.est(fn); q = sum(T_.values()) + 9. * tc + 60; gr = finish(o, fn, IM, int(q)); print('высота %.1f, смен %d, время %d ч %02d мин, г %s' % (NL * HL, len(o.chg), q // 3600, q % 3600 // 60, [round(a, 1) for a in gr]))
if __name__ == '__main__': main(sys.argv[1])
