"""Ремешки к сумке «Земля», TPU, стоя на ребре, без опор: ручка сразу дугой и длинный через плечо, 110 см от сгиба до сгиба.
Толстая зелёная коса ёлочкой, внутри пустая, все нити идут вдоль ремешка. На концах синие карабины одним куском с косой, силуэт с картинки:
полукольцо, шейка, колодка и рамка с окошком. Свободный край рамки продеть в кольцо сумки и вдавить головкой в колодку — держит форма, а не клей.
python3 remni_zemlya.py выход.gcode   Слоты: 2 синий, 4 зелёный; белый не нужен."""
import sys, os, math, numpy as np
Z_ = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [Z_, Z_ + '/../sumka_yurta']
from shapely import transform
from shapely.geometry import Polygon, Point, LineString, box
from shapely.ops import unary_union
from scipy.ndimage import minimum_filter1d as mn, maximum_filter1d as mx
from multiprocessing import get_context
import puti, golova, vremya
from puti import Out, Tower, change, first_lines, finish, length, roll, parts
from gen_zemlya import solid
SI, ZE = 1, 3; HL, DS = .3, .3                                # чёрную нить внутрь не класть: зелёный прозрачный, вся коса станет почти чёрной (проверено видом)
WZ, NL = 18., 60                                              # ширина ремешка (высота печати), слоёв
RUCHKA = dict(hm=4.7, q0=.38, he=2.7, sh=9.); PLECHO = dict(hm=4., q0=.40, he=2.5, sh=8.5)      # полутолщина по прядям, доля ложбин, полутолщина у карабина, шаг ёлочки
XC, XH, YV = 127.5, 87., 236.                                # середина стола, полурасстояние петель сумки, верх ручки на столе
# карабин: полукольцо UK, шейка до UN, колодка до UB; просвет рамки в длину, полупросвет, толщина рамки; головка в пазу кончается на PZ, ось паза VP; рамка вдвое уже ремешка — до ZH
UK, UN, UB, LK, RV, TK, VP, VB, ZH = 13., 16., 25.4, 17., 4., 3.2, 4.2, 8.6, 9.; RC = RV + TK / 2; UR = UB + LK - RV; UP = UB - 8.6; PZ = UP + 3.05
ZKR, ZTB, ZBU, ZBL = 9.3, 8.1, 1.2, 10.8                       # крышка паза, верх язычка, защёлка у входа, верх шейки и колодки: выше только полукольцо, сбоку карабин тонкий, как на картинке
def pryad(s, y, sh, st, zax=1.5):
    """Ёлочка: пряди с двух краёв сходятся к середине и заходят друг за друга; 0 — ложбина, 1 — верх пряди. st=-1 — другая сторона: те же пряди, обогнувшие ребро."""
    H = np.zeros(np.broadcast(s, y).shape)
    for g, fz in ((1, 0.), (-1, .5)): x = ((s + st * g * y + (0 if st > 0 else WZ + OB)) / sh + fz) % 1; t = np.where(x < .78, 1 - x / .78, (x - .78) / .22); c = np.sqrt(np.clip(1 - (2 * ((x * 4) % 1) - 1) ** 2, 0, 1)); H = np.maximum(H, np.sqrt(np.clip(1 - t * t, 0, 1)) * (.84 + .16 * c) * np.clip((g * y + zax) / 1.8, 0, 1) ** .5)      # прядь подныривает под соседнюю: край крутой, по ней четыре жгутика
    return H
OB = 5.                                                       # на столько прядь сдвигается вдоль, пока огибает ребро
ENV = (1 - np.clip(np.abs(HL * (np.arange(NL) + .5) - WZ / 2) / (WZ / 2 + .5), 0, 1) ** 3) ** (1 / 3)
def tolshina(n, q, st=1):
    """Полутолщина косы с одной стороны [слой, точка]: каждый слой лежит на прошлом."""
    s = np.arange(n) * DS; y = HL * (np.arange(NL) + .5) - WZ / 2; v = q['hm'] * ENV[:, None] * (q['q0'] + (1 - q['q0']) * pryad(s[None], y[:, None], q['sh'], st)); a = np.clip((np.minimum(s, s[-1] - s) - 1.5) / 5., 0, 1); v = v * a + q['he'] * ENV[:, None] * (1 - a)
    for k in range(1, NL): p = v[k - 1]; v[k] = np.clip(v[k], mn(p, 5, mode='nearest') - .28, mx(p, 5, mode='nearest') + .22)
    return v
def stenka(k):
    """Сколько нитей в стенке и какой ширины: снизу и сверху сплошь, к верху стенка нарастает внутрь и закрывает пустоту."""
    if k < 3 or k >= NL - 4: return 0, .46
    T = max(.92, 2.9 - .22 * (NL - 2 - k)); n = max(2, int(round(T / .47))); return n, T / n
def strela(D, d, L):
    """Головка язычка: спереди клин, чтобы вдавить в паз, сзади прямые плечи, чтобы не выскочила."""
    p = np.array([-d[1], d[0]]); return Polygon([D(L - 2.7) - p * 2.5, D(L - 1.9) - p * 2.5, D(L) - p * 1.25, D(L) + p * 1.25, D(L - 1.9) + p * 2.5, D(L - 2.7) + p * 2.5]).buffer(-.25).buffer(.25)
def krai(p, w, nt):
    """nt нитей от края внутрь; где двум уже тесно — одна нужной ширины. -> нити, что осталось внутри"""
    r = []; G = [p]
    for _ in range(nt):
        H = []
        for q in [g for a in G for g in parts(a) if g.area > .12]:
            W = [g for g in parts(q.buffer(-w * .93).buffer(w * .93)) if g.area > 1.5 * w]; r += [('ring', P, w) for g in W for P, _ in puti.rings(g, w / 2)]; H += [g.buffer(-w) for g in W]
            for t in parts(q.difference(unary_union(W).buffer(.04)) if W else q):
                if t.area > .12: L = puti.thin(t, w); r += [('line', P, puti.matched(t, L, w, .6, 1.7)) for P in L]
        G = H
    return r, unary_union(G)
def otr(m): e = np.diff(np.r_[False, m, False].astype(int)); return list(zip(np.nonzero(e == 1)[0], np.nonzero(e == -1)[0] - 1))
def lenta(P, N, a, b, i0, i1): return Polygon(np.vstack([P[i0:i1 + 1] + N[i0:i1 + 1] * np.broadcast_to(a, len(P))[i0:i1 + 1, None], (P[i0:i1 + 1] + N[i0:i1 + 1] * np.broadcast_to(b, len(P))[i0:i1 + 1, None])[::-1]])).buffer(0) if i1 - i0 > 1 else Polygon()
KAN = {0: 1.1, 1: .6, NL - 3: .6, NL - 2: 1.2, NL - 1: 1.9}        # канавки между прядями на ребре: слой -> ширина
def kanavki(k, P, N, sh):
    """Косые канавки поперёк ребра там, где прядь переходит с одной стороны на другую."""
    n = len(P); r = []; f = -WZ / 2 - (.5 * sh if k < 5 else 0.); w = KAN[k] / 2; m = 5.
    for j in range(int((n * DS) / sh) + 3):
        s0 = f + j * sh
        if s0 - OB < 7. or s0 > n * DS - 7.: continue
        q = np.linspace(-1.3, 1.3, 9); sc = s0 - OB * (1 - q) / 2; L = []
        for d in (-w, w): i = np.clip(np.round((sc + d * 1.3) / DS).astype(int), 0, n - 1); L.append(P[i] + N[i] * (q * 2.6)[:, None])
        r.append(Polygon(np.vstack([L[0], L[1][::-1]])).buffer(0))
    return unary_union(r)
def pryam(u0, u1, v, r0, r1):
    """Прямоугольник с разными скруглениями у начала и у конца."""
    m = (u0 + u1) / 2; f_ = lambda a, b, r: Polygon([(a, -v), (b, -v), (b, v), (a, v)]).buffer(-r).buffer(r); return f_(u0, u1 + 9, r0).intersection(box(u0, -v, m, v)).union(f_(u0 - 9, u1, r1).intersection(box(m, -v, u1, v)))
KOLC = unary_union([pryam(0, UK, VB, 1.8, 4.2), box(UK - 1, -3.2, UN + 1, 3.2), pryam(UN, UB, VB, 2.2, 1.8)]).buffer(1.4).buffer(-1.4).difference(pryam(4.2, UK - 3.2, 5., 1.1, 2.4))      # полукольцо с просветом, шейка, колодка
def karabin(k, he, ot):
    """Карабин в своих осях: u — от косы наружу, v — вбок. -> синее, зелёный корень косы (через слой длинный с пяткой и короткий — цвета держат друг друга)"""
    z = HL * (k + .5); skr = .25 if k in (0, NL - 2) else .5 if k == NL - 1 else 0.; kb = round(ZBL / HL); blk = KOLC.union(box(0, -he, 2, he)); blk = blk.intersection(box(-1, -20, UK, 20)) if k >= kb else blk.intersection(box(-1, -20, UK - 1, 20).union(blk.buffer(-.25 if k == kb - 2 else -.5))) if k >= kb - 2 else blk; nak = math.asin((RC - VP) / (UR - PZ)) if ot < .01 else 0.; te = math.pi - ot + nak; th = np.linspace(0, te, 40); Ls = UR - PZ + ot * RC
    ar = np.c_[UR + RC * np.sin(th), -RC * np.cos(th)]; d = np.array([math.cos(te), math.sin(te)]); D = lambda q: ar[-1] + d * q; verh = z > ZTB
    noga = LineString(np.vstack([[(UB - 2, -RC), (UR, -RC)], ar[1:], [D(Ls - 6.3 - (1. if verh else 0.))]])).buffer(TK / 2, cap_style=2, join_style=1) if z < ZH else Polygon(); noga = noga.buffer(-.3) if ZH - HL < z < ZH else noga; yaz = Polygon() if verh else unary_union([LineString([D(Ls - 6.6), D(Ls - .1)]).buffer(1.05, cap_style=2), strela(D, d, Ls)])
    q = lambda a, b, c, e: box(UP + a, VP - 4.4 + b, UP + c, VP - 4.4 + e); y = lambda P: Polygon([(UP + a, VP - 4.4 + b) for a, b in P])
    paz = Polygon() if z > ZKR else unary_union([q(2.6, 2.1, 5.9, 6.7) if z < ZBU else q(2.6, 1.6, 5.9, 7.2), q(5.8, 3.05, 8.8, 5.75), y([(7.5, 3.05), (8.7, 2.2), (8.7, 6.6), (7.5, 5.75)])]); hb = he * ENV[k]; ship = Polygon()
    if 1 < k < NL - 2: ship = box(-.4, -hb, 1.7, hb); ship = ship if k % 2 else ship.union(box(.94, -VB + .94, 3.26, VB - .94).buffer(-.8).buffer(.8))
    G = unary_union([blk.difference(paz), noga, yaz]); G = G.buffer(-skr) if skr else G
    G = G.difference(ship.buffer(.01)).difference(box(-9, -12, 0, 12)); K = box(UP + 1.8, VP - 3.5, UB - .94, VB - .92) if ZKR < z and k < kb - 2 else Polygon()      # крышка паза: строчки поперёк, пролёт 5,6 мм
    return G.difference(K), ship, K
def sloy(a):
    """Слой одного ремешка: {головка: [нити]}"""
    k, P, N, v, he, ot, bk, sh = a; n = len(P); nt, w = stenka(k); v1, v2 = v[0][k], v[1][k]; s = np.arange(n) * DS; e = np.minimum(s, s[-1] - s); W = {SI: []}; most = []; telo = lenta(P, N, v1, -v2, 0, n - 1)
    if k in KAN: telo = telo.difference(kanavki(k, P, N, sh))
    zel = [telo]
    for i, g in ((0, 1), (n - 1, -1)):                             # два конца
        d = (P[0] - P[4]) if i == 0 else (P[-1] - P[-5]); d = d / np.hypot(*d); b = np.array([-d[1], d[0]]); b = b * (1 if (b * bk[0 if i == 0 else 1]).sum() > 0 else -1); G, S, K = karabin(k, he, ot); kp = lambda q: P[i] + q[:, :1] * d + q[:, 1:] * b
        W[SI].append(transform(G, kp)); most += [('line', q, .46) for q in puti.infill(transform(K, kp), .46, math.degrees(math.atan2(b[1], b[0])))] if not K.is_empty else []; zel += [transform(S, kp)] if not S.is_empty else []
        dz = HL * (k + .5) - WZ / 2; r = 2.8                          # заклёпка — выпуклая синяя точка, как на картинке
        if abs(dz) < r - .3: hc = math.sqrt(r * r - dz * dz); j = np.nonzero(np.abs((s if i == 0 else s[-1] - s) - 8.5) < hc)[0]; g_ = 1 if (N[j[0]] * b).sum() > 0 else -1; vk = v1 if g_ > 0 else v2; h = .98 * np.sqrt(np.clip(1 - (dz ** 2 + ((s if i == 0 else s[-1] - s) - 8.5) ** 2) / r ** 2, 0, 1)); W[SI].append(lenta(P, N, g_ * (vk + .01), g_ * (vk + np.maximum(h, .42)), j[0], j[-1]))
    zel = unary_union(zel).buffer(.01).buffer(-.01); Z = []
    if nt:                                                     # стенка: каждая нить идёт вдоль всего ремешка без разрыва
        Z, zel = krai(zel, w, nt); m = np.nonzero(e > 5. + 3 * (k % 2))[0]; dy = zel.intersection(lenta(P, N, 7., -7., m[0], m[-1])).buffer(-.12).buffer(.12); zel = zel.difference(dy.buffer(.02)) if not dy.is_empty else zel      # пустота внутри
    if k in (2, NL - 4): Z = [('ring', q, w) for q, _ in puti.rings(zel, w / 2)] + [('line', q, a) for q, a in puti.core(zel.buffer(-w), 45, w)]; zel = Polygon()      # один слой строчками поперёк: ни одной сквозной точки
    return {ZE: Z + [q for p in parts(zel) for q in solid(p, w)], SI: [q for p in W[SI] for q in solid(p, .46)] + most}
def ravno(Q, ds=DS): Q = np.asarray(Q, float); Q = Q[np.r_[True, np.hypot(*np.diff(Q, axis=0).T) > 1e-6]]; d = np.r_[0, np.cumsum(np.hypot(*np.diff(Q, axis=0).T))]; q = np.arange(0, d[-1], ds); P = np.c_[np.interp(q, d, Q[:, 0]), np.interp(q, d, Q[:, 1])]; T = np.gradient(P, axis=0); T /= np.hypot(*T.T)[:, None]; return P, np.c_[-T[:, 1], T[:, 0]]
def okr(cx, cy, r, a0, a1): a = np.radians(np.linspace(a0, a1, 160)); return np.c_[cx + r * np.cos(a), cy + r * np.sin(a)]
def ruchka(L=380.):
    """Дуга ручки: правый карабин — вверх — левый. Начало координат: середина между петлями, у пряжек."""
    H = L / 2 - UB - LK; lo, hi = 40., 220.; t = np.linspace(0, math.pi / 2, 400)
    for _ in range(40):
        b = (lo + hi) / 2; q = np.vstack([[(XH, 0.), (XH, 12.)], np.c_[XH * np.cos(t), 12 + b * np.sin(t)]]); lo, hi = (b, hi) if length(q) < H else (lo, b)
    return np.vstack([q, (q * [-1, 1])[::-1][1:]]), 12 + b
def plecho(L=1100., x0=10.8, R=67., r=43.4):
    """Длинный ремешок: оба конца внутри, дальше вокруг стола; повороты широкие, чтобы не остался скрученным. x0 — от середины до карабина: он шириной 17,2, между двумя должно остаться место."""
    a, b, c, d = 6.2, 248.8, 13.7, 248.8; niz = np.vstack([okr(XC + x0 + r, c + r, r, 180, 270), okr(b - R, c + R, R, 270, 360), okr(b - R, d - R, R, 0, 90)]); pol = length(np.vstack([niz, [(XC, d)]])); pr = L / 2 - UB - LK - pol; q = np.vstack([[(XC + x0, c + r + pr)], niz, [(XC, d)]]); z = q * [-1, 1] + [2 * XC, 0]; return np.vstack([q, z[::-1][1:]])
def remni():
    """[(точки, нормали, толщина, полутолщина у карабина, куда смотрит паз у начала и конца)]"""
    Q, h = ruchka(); P, N = ravno(Q + [XC, YV - h]); R = [(P, N, [tolshina(len(P), RUCHKA, g) for g in (1, -1)], RUCHKA['he'], (np.array([1., 0]), np.array([-1., 0])), RUCHKA['sh'])]; P, N = ravno(plecho()); R.append((P, N, [tolshina(len(P), PLECHO, g) for g in (1, -1)], PLECHO['he'], (np.array([1., 0]), np.array([-1., 0])), PLECHO['sh'])); return R
OT = math.radians(50)                                         # на столе язычок отогнут от паза
def main(fn):
    puti.TEMP = 235; R = remni(); [print('ремешок: коса %.0f мм, X %.0f…%.0f Y %.0f…%.0f' % (len(P) * DS, *P[:, 0][[P[:, 0].argmin(), P[:, 0].argmax()]], *P[:, 1][[P[:, 1].argmin(), P[:, 1].argmax()]])) for P, *_ in R]
    with get_context('fork').Pool(4) as pool: S = pool.map(sloy, [(k, P, N, v, he, OT, bk, sh) for k in range(NL) for P, N, v, he, bk, sh in R], chunksize=1)
    PL = [{t: S[2 * k][t] + S[2 * k + 1][t] for t in (ZE, SI)} for k in range(NL)]; golova.HEAD = golova.HEAD.replace('woven yurt bag', 'braided straps for bag Earth'); o = Out(ZE); tw = type('B', (Tower,), {'shire': lambda *a: None})(66., 48.); o.layer(HL, HL); o.blow(0); first_lines(o, [SI, ZE], 160., 50.); tw.pad(o)
    for k, Q in enumerate(PL):
        if k: o.layer(HL * (k + 1), HL)
        o.blow(0 if k < 2 else 60 if k < 5 else 85); need = [t for t in (ZE, SI) if Q[t]]; od = ([o.T] if o.T in need else []) + [t for t in need if t != o.T]; n = sum(a != b for a, b in zip([o.T] + od, od)); o.slow = .72 if k == 0 else 1.; i = 0
        if n == 0: tw.part(o, 0, 1)
        for t in od:
            if t != o.T: change(o, tw, t, i, n); i += 1
            zh = list(Q[t])
            while zh:
                j = min(range(len(zh)), key=lambda j: ((zh[j][1] if zh[j][0] == 'ring' else zh[j][1][[0, -1]]) - (o.x, o.y)).__pow__(2).sum(1).min()); v, P, w = zh.pop(j)
                if v == 'ring': i0 = int(((P - (o.x, o.y)) ** 2).sum(1).argmin()); P = np.vstack([roll(P, i0), P[i0:i0 + 1]])
                elif ((P[-1] - (o.x, o.y)) ** 2).sum() < ((P[0] - (o.x, o.y)) ** 2).sum(): P = P[::-1]
                o.ext(P, w, 32, wipe=min(3., length(P) / 4))
    o.retract(); IM = 'slot 2 blue, slot 4 green (all TPU)'; finish(o, fn, IM, int(o.t)); T_, tc = vremya.est(fn); q = sum(T_.values()) + 9. * tc + 60; gr = finish(o, fn, IM, int(q)); print('высота %.1f, смен %d, время %d ч %02d мин, г %s' % (NL * HL, len(o.chg), q // 3600, q % 3600 // 60, [round(a, 1) for a in gr]))
if __name__ == '__main__': main(sys.argv[1])
