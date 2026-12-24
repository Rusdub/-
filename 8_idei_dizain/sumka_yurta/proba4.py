"""Проба для сумки-юрты на все 4 катушки TPU, около часа: колечко Ø48 со стенкой, как у сумки, — тканьё двумя прозрачными нитями,
чёрный «қошқар мүйіз» петлями снаружи; снизу вверх красный, зелёный, синий; между цветами арканы, края — сплошные кольца.
Синий последним: сопло 2 забивал сырой белый TPU. python3 proba4.py выход.gcode"""
import sys, os, math, numpy as np
from shapely.geometry import Polygon
from shapely.ops import unary_union
from multiprocessing import get_context
import gen_yurta as g, puti, golova, vremya
from gen_yurta import CH, W, HL, M, U, KISS, KB, ss, bed, zamk
from puti import Out, Tower, change, first_lines, finish, roll, length
R0 = 23.; g.osi = lambda z: (R0, R0, 2.); g.N = 44; g.BX, g.BY = 128., 128.   # середина стенки, камышинок, место на столе
CV = (2, 3, 1); IM = 'slot 1 black, slot 2 blue, slot 3 red, slot 4 green (all TPU 95A)'      # снизу вверх: красный, зелёный, синий
ZN = .6; HA, HU = 3.3, 6.6; HK = 1.5; POL = HA + HU; ZV = ZN + 3 * POL                         # низ, высота аркана и узора, верхнее кольцо
g.ARK = tuple((ZN + i * POL, ZN + i * POL + HA, 1.35) for i in range(3)); NN = 6              # рогов по кругу
def rog(u, z):
    """Пара бараньих рогов: + прозрачно, − чёрно (мм, примерно). Перо 3,3 мм вдоль стенки и 1,5 мм в высоту."""
    p = 2 * math.pi * R0 / NN; x = np.abs((NN * np.asarray(u, float) + .5) % 1 - .5) * p; k = .75 / 1.65
    t = np.linspace(math.pi, -math.radians(82), 70); f = (math.pi - t) / math.pi; rx = 5. - 1.4 * np.clip(f, 0, 1); rz = 2.05
    A = np.c_[5. + rx * np.cos(t), 3.5 + rz * np.sin(t)]; d = np.full(x.shape, 9.)
    for (a, b), (c, e) in list(zip(A[:-1], A[1:])) + [((0., -1.), (0., 3.5))]:
        ux, uz = (c - a) * k, e - b; q = np.clip(((x - a) * k * ux + (z - b) * uz) / (ux * ux + uz * uz + 1e-12), 0, 1); d = np.minimum(d, np.hypot((x - a) * k - q * ux, z - b - q * uz))
    return d - .75
def kolco(C, Nn, r0, r1, w=W):
    """Сплошное кольцо от r0 до r1 (мм от середины стенки) гладкими нитями."""
    n = max(1, int(round((r1 - r0) / w))); st = (r1 - r0) / n; return [('ring', zamk(C + Nn * (r0 + (i + .5) * st)), st) for i in range(n)]
NU = int(round((ZV + HK) / HL)); ZZ = HL * np.arange(1, NU + 1)
NIZ = ((-1.3, 1.3), (-1.2, 1.25)); VERH = (.7, 1.02, 1.22, 1.22, 1.0)             # полутолщины сплошных краёв по слоям
def plan(k):
    z = ZZ[k] - HL / 2; C, Nn, P = g.krug(z)
    if z < ZN: return {CV[0]: kolco(C, Nn, *NIZ[k])}
    if z > ZV: r = VERH[min(len(VERH) - 1, int((z - ZV) / HL))]; return {CV[2]: kolco(C, Nn, -r, r)}
    i = min(2, int((z - ZN) / POL)); kr = CV[i]; h = z - ZN - i * POL - HA; S = None
    if h > 0: S = g.ubrat(np.where(rog(U, h) > 0, 1, -1), P); S = S if (S < 0).any() else None
    ar = g.aline(z); q, _ = g.scepki(z, S, P); A = .222 * P / g.N; lens = g.linza(z, q, P, A)
    if z > ZV - 1.5: w = ss((z - ZV + 1.65) / 1.5); lens = lens * (1 - w) + .22 * w                # под верхним кольцом нити сходятся вплотную
    if ar:
        t = min(1., (z - g.ARK[i][0] + .15) / 1.2, (g.ARK[i][1] - z - .15) / 1.2); t = max(0., t); l0 = g.linza(z, g.scepki(z, None, P, False)[0], P, 1.); lens = t * g.linza(z, q, P, 1., False) + (1 - t) * l0
        return {kr: [('ring', zamk(C + Nn * d[:, None]), W) for d in (KISS + (A + ar[0]) * lens, -KISS - A * lens)]}
    if S is None: return {kr: [('ring', zamk(C + Nn * (s * (KISS + lens))[:, None]), W) for s in (1, -1)]}
    d1, d2 = g.niti2(ss((g.vglub(S, P) + .45) / .9), lens); return {kr: [('ring', zamk(C + Nn * d[:, None]), W) for d in (d1, d2)], CH: g.petli(C, Nn, S, lens, P / M)}
class Bash(Tower):
    """Низкая башня: расширять внизу незачем."""
    def shire(s, z): pass
def main(fn):
    with get_context('fork').Pool(4) as p: PL = p.map(plan, range(NU), chunksize=4)
    print('петель', sum(q[0] == 'petlya' for L in PL for q in L.get(CH, [])), 'слоёв с чёрным', sum(CH in L for L in PL)); golova.HEAD = golova.HEAD.replace('woven yurt bag', 'woven test ring for the yurt bag')
    o = Out(CH); tw = Bash(212., 38.); need = [set(q) for q in PL]; last = max(k for k in range(1, len(PL)) if len(need[k]) > 1 or need[k] != need[k - 1])
    o.layer(HL, HL); o.blow(0); first_lines(o, [1, 3, 0, 2], 190., 15.2); tw.pad(o); tb = 125 * .5 * HL / puti.QMAX
    for k, L in enumerate(PL):
        if k: o.layer(ZZ[k], HL)
        z = ZZ[k]; o.blow(0 if k == 0 else 120 if k < 2 else 200); od = ([o.T] if o.T in need[k] else []) + [t for t in need[k] if t != o.T]; n = sum(a != b for a, b in zip([o.T] + od, od))
        tl = sum(length(q[1]) * q[2] * HL / puti.QMAX for t in od for q in L[t]) + n * 10 + (tb if n == 0 and 0 < k <= last else 0); o.slow = 1. if tl > 16 else max(.3, tl / 16); i = 0
        if k == 0: o.slow = .72
        if n == 0 and 0 < k <= last: tw.part(o, 0, 1)
        for t in od:
            if t != o.T: change(o, tw, t, i, n); i += 1
            Q = [(a, bed(P), w) for a, P, w in L[t]]; K = [q for q in Q if q[0] == 'petlya']; Q = [q for q in Q if q[0] != 'petlya']; tyl = np.vstack([bed(q[1]) for q in L.get(CH, []) if q[0] == 'petlya'] or [np.zeros((0, 2))])
            while Q:
                j = min(range(len(Q)), key=lambda j: ((Q[j][1] - (o.x, o.y)) ** 2).sum(1).min()); a, P, w = Q.pop(j); e = ((P - (o.x, o.y)) ** 2).sum(1)
                if t != CH and len(tyl): h = g.cKDTree(tyl).query(P)[0]; e = e + 1e6 * (h > (.62 if h.min() < .5 else 1.))          # шов прозрачной нити — за чёрным узором
                i0 = int(e.argmin()); R = np.vstack([roll(P, i0), P[i0:i0 + 1]]); e = np.hypot(*(R[-1] - R[-2])); R[-1] += (R[-2] - R[-1]) * min(.8, .2 / max(e, .01)); o.ext(R, w, 32, wipe=4.)
            if K: kr = next(q for q in L if q != CH); g.krugom(o, K, bed([q[1] for q in L[kr]][1]))
    o.retract(); finish(o, fn, IM, int(o.t)); T, tc = vremya.est(fn); s = sum(T.values()) + 9. * tc + 60; gr = finish(o, fn, IM, int(s))
    print('слоёв %d, верх %.1f мм, смен %d, время %d мин, граммы (чёрный, синий, красный, зелёный): %s, вместе %.0f, МБ %.1f' % (len(PL), ZZ[-1], len(o.chg), s / 60, ', '.join('%.1f' % x for x in gr), sum(gr), os.path.getsize(fn) / 1e6), {a: round(b / 60, 1) for a, b in T.items()})
if __name__ == '__main__': main(sys.argv[1])
