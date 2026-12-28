"""Абажур Ø200×140 (на листе он шириной с корпус; Ø250 уходило 183 г) звёздным плетением, одна нить без внутреннего круга: python3 gen_abazhur_zvezda.py telo|kryshka выход.gcode слот [230]
Полосы по 2,4 мм со сдвигом на ползубца, зубцы вырастают за три слоя, чтобы кончики не висели: свет идёт наискось через просветы. Низ и защёлка к корпусу — из gen_abazhur.py.
kryshka — отдельный тонкий круг 0,6 мм с рисунком-звездой (рисунок внутрь), держится шестью лепестками за буртик в 7 мм ниже верха."""
import sys, os, math, numpy as np
A_ = sys.argv; sys.argv = ['x', 'y']; import gen_abazhur as ga; gf = ga.gf
from gen_figura import golova, Out, finish, Point, LineString, unary_union, affinity, box, lin
D230 = '230' in A_                                                     # Ø230×161 под корпуса 255 мм (владелец, 28.12.2026: «абажуру пока всем делай 23»)
LH, HA, C = .3, 160.8 if D230 else 139.8, 128.; RO, SH, GL, PO, WN = 114.5 if D230 else 99.5, 6., 3., 2.4, .5; N = round(2 * math.pi * RO / SH); T = np.linspace(0, 2 * math.pi, 1440, endpoint=False)
krug = lambda q, w=.5: ('ring', np.c_[q * np.cos(T), q * np.sin(T)], w)
def zvezda(z):
    b = int(z / PO); d = min(GL, 1. + max(0., z - 3.3) * .65, 1. + max(0., HA - 10.5 - z) * .65); s = np.arange(4 * N) / (4 * N) * 2 * math.pi; f = (np.arange(4 * N) / 4 + .5 * (b % 2)) % 1
    j = int((z - b * PO) / LH); am = (.4, .7, 1.)[min(j, 2)] if z > 5. else 1.; q = RO - d / 2 + d * am * (abs(2 * f - 1) - .5); return ('ring', np.c_[q * np.cos(s), q * np.sin(s)], WN)
def telo(k):
    z = (k + .5) * LH; O = []
    if z < 11.6:                                                       # спицы, втулка, лепестки — как раньше, без старых стенок
        r0 = ga.R0; ga.R0 = RO - .9; O = [q for q in ga.plan(k) if np.hypot(*q[1].T).min() < RO - 2.2]; ga.R0 = r0
    if z < 3.3: return O + [krug(RO - .48 * j) for j in range(5)]
    if z > HA - 1.2: return O + [krug(RO - .42 * j) for j in range(3 if z < HA - .9 else 4)]
    h = HA - z; O.append(zvezda(z))
    if 7.2 < h < 8.1: O.append(krug(RO - 1.44 + (.24 if h > 7.8 else 0.)))      # буртик под лепестки крышки
    return O
RK = RO; RU = RO - 6.4; US = unary_union([LineString([(RU * math.cos(a), RU * math.sin(a)), (RU * math.cos(b), RU * math.sin(b))]) for i in range(12) for m in (5, 3) for a, b in [(i * math.pi / 6, (i + m) * math.pi / 6)]]).buffer(.5).union(Point(0, 0).buffer(RU + .5, 180).difference(Point(0, 0).buffer(RU - .5, 180)))
def kryshka(k):
    z = (k + .5) * LH; h = z - .6
    if k == 0: t = np.arange(0, 2 * math.pi * RK / .58, .5 / 40); r = RK - .58 * t / 2 / math.pi; r = r[r > .2]; a = np.cumsum(np.r_[0, np.minimum(.8 / r[1:], .3)]); r = RK - .58 - .58 * a / 2 / math.pi; m = r > .22; return [krug(RK, .6), ('l', np.c_[r * np.cos(a), r * np.sin(a)][m], .6)]
    if k == 1:
        g = Point(0, 0).buffer(RK - .7, 360); o = [krug(RK - .15, .6)]
        for j, y in enumerate(np.arange(-RK + .7, RK - .6, .58)): x = math.sqrt(max(0., (RK - .7) ** 2 - y * y)); o.append(('l', np.array([(-x, y), (x, y)][::1 if j % 2 else -1]), .6))
        return o
    O = []
    if k < 5:
        g = US.buffer(-.25)
        for p in getattr(g, 'geoms', [g]): O += [('ring', np.array(r.coords)[:-1], .5) for r in (p.exterior, *p.interiors) if r.length > 6]
    v = float(np.interp(h, [7.7, 8.15, 8.7, 9., 11.], [0., .3, .65, .65, -.2]))
    for j in range(6):
        for m in (0, 1): r = RO - 2. + v - .23 - .45 * m; a = np.linspace(-7 / RO, 7 / RO, 9)[::1 if m else -1] + j * math.pi / 3 + .26; O.append(('l', np.c_[r * np.cos(a), r * np.sin(a)], .46))
    return O
def main(chto, fn, slot):
    golova.HEAD = golova.HEAD.replace('table lamp body', 'star weave lampshade' if chto == 'telo' else 'lampshade star lid'); o = Out(slot - 1); n = int(round(HA / LH)) if chto == 'telo' else int(round(11.4 / LH)); pl = telo if chto == 'telo' else kryshka
    for k in range(n):
        z = (k + .5) * LH; most = chto == 'telo' and z > 3.3 and (int(z / PO) != int((z - LH) / PO) or z > HA - 1.2 and z - LH < HA - 1.2); o.layer((k + 1) * LH, LH)
        o.blow(0 if k < 1 else 100 if k < 3 else 170 if most else 90); Q = pl(k); live = list(range(len(Q)))
        while live:
            c = np.array([o.x, o.y]) - C; j = live[0] if chto != 'telo' and k == 1 else min(live, key=lambda j: min(np.hypot(*(Q[j][1][i] - c)) for i in ((0, -1) if Q[j][0] == 'l' else (0, len(Q[j][1]) // 3, 2 * len(Q[j][1]) // 3)))); live.remove(j); t, P, w = Q[j]
            if t == 'ring': i0 = int(((P - c) ** 2).sum(1).argmin()); P = np.vstack([P[i0:], P[:i0 + 1]]); P[-1] += (P[-2] - P[-1]) * .3
            elif np.hypot(*(P[-1] - c)) < np.hypot(*(P[0] - c)) and len(P) < 50: P = P[::-1]
            v = (25. if k == 0 else 18. if most else 55.) if chto == 'telo' else (40. if k == 0 else 55. if k == 1 else 40. if t == 'ring' else 15.)
            o.ext(np.array(LineString(P).simplify(.008).coords) + C, w, v, wipe=2.)
    o.retract(); finish(o, fn, str(slot), int(o.t)); sys.argv = ['x']; import vremya; e, tc = vremya.est(fn); q = sum(e.values()) + 60; g = finish(o, fn, str(slot), int(q))
    print('%s: слоёв %d, время %d ч %02d мин, %.0f г, МБ %.1f' % (chto, n, q // 3600, q % 3600 // 60, sum(g) * 1.27 / 1.22, os.path.getsize(fn) / 1e6))
if __name__ == '__main__': main(A_[1], A_[2], int(A_[3]))
