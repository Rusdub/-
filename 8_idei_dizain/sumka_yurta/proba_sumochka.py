"""Проба сумки-юрты на все 4 катушки TPU, около часа: та же сумка, но маленькая (5 × 3 × 4 см), одной деталью, без опор.
Снизу вверх: чёрное дно, красный аркан и красный пояс с чёрным «қошқар мүйіз», зелёный пояс, синий аркан и синие тұмар по краю крыши,
чёрная крыша с окнами-ручками, красный витой обод; спереди карман-дверь. Стенка и карман — тканьё двумя нитями, узор — чёрные петли снаружи.
Синий — выше красного и зелёного: сопло 2 забивал сырой белый TPU. python3 proba_sumochka.py выход.gcode"""
import sys, os, math, numpy as np, shapely
from shapely.geometry import Polygon, LineString
from multiprocessing import get_context
from scipy.spatial import cKDTree
import gen_yurta as g, uzor as uz, puti, golova, vremya
from gen_yurta import CH, W, HL, M, U, KISS, KB, ss, bed, zamk, solid, ploskoe, parts
from puti import Out, Tower, change, first_lines, finish, roll, length
KRA, ZEL, SIN = 2, 3, 1; IM = 'slot 1 black, slot 2 blue, slot 3 red, slot 4 green (all TPU 95A)'
ZF, ZE, ZR, ZT = .9, 20.7, 36., 39.3                              # дно, край крыши, низ и верх обода
def osi(z):
    w = 1 - max(0., 1 - z / 17.) ** 2; t = min(1., max(0., (z - ZE) / (ZR - ZE))); f = .5 * t + .5 * t * t; return 23. + w - 7.4 * f, 10.2 + .7 * w - 3.1 * f, 2.5 - .25 * f
g.osi = osi; g.N = 44; g.BX, g.BY = 160., 100.; uz.DW, uz.DH = 7.5, 15.6; g.DD, g.R1, g.R2, g.POL = 4.2, .6, 1.3, 1.7   # дверь: полуширина, верх, вынос, радиусы, полка
g.ARK = ((1.8, 4.2, 1.05), (18.3, 20.7, 1.05)); P0 = g.krug(10.)[2]; S0 = uz.DW + g.POL + 1.
ZO = ((.9, 1.8, 'w', CH), (1.8, 4.2, 'a', KRA), (4.2, 10.5, 'r', KRA), (10.5, 11.1, 'w', CH), (11.1, 17.7, 'r', ZEL), (17.7, 18.3, 'w', CH), (18.3, 20.7, 'a', SIN), (20.7, 21.9, 'w', CH), (21.9, 24.9, 't', SIN), (24.9, ZR, 'w', CH), (ZR, ZT, 'k', KRA))
NU = int(round(ZT / HL)); ZZ = HL * np.arange(1, NU + 1)
def rog(s, h):
    """Пары бараньих рогов по бокам от двери: + прозрачно, − чёрно. Перо 3,3 мм вдоль стенки и 1,5 мм в высоту."""
    p = (P0 / 2 - S0) / 2; x = np.abs((np.abs(s) - S0) % p - p / 2); k = .75 / 1.65; t = np.linspace(math.pi, -math.radians(82), 70); f = (math.pi - t) / math.pi
    A = np.c_[5. + (5. - 1.4 * np.clip(f, 0, 1)) * np.cos(t), 3.5 + 2.05 * np.sin(t)]; d = np.full(x.shape, 9.)
    for (a, b), (c, e) in list(zip(A[:-1], A[1:])) + [((0., -1.), (0., 3.5))]:
        ux, uz_ = (c - a) * k, e - b; q = np.clip(((x - a) * k * ux + (h - b) * uz_) / (ux * ux + uz_ * uz_ + 1e-12), 0, 1); d = np.minimum(d, np.hypot((x - a) * k - q * ux, h - b - q * uz_))
    return np.where(np.abs(s) < S0, 9., d - .75)
def tumar(h): n = 13; return 2.75 * (1 - h / 3.8) - np.abs((U * n + .5) % 1 - .5) * P0 / n
Z0, WO, RC, LIM = 26.1, 8.7, 1.15, .9                              # окно-ручка: низ, полуширина; шнур по краю
ZA, OKN = g._okno(Z0, WO, 1.4, 1.24, 1.); KRAY = OKN.boundary
def okna(z, P):
    """Где стенка прервана окном, полутолщина шнура по краю, где перед ним нити сходятся вплотную."""
    cut, t, pl = np.zeros(M, bool), np.zeros(M), np.zeros(M)
    if not Z0 - 3.5 < z < ZA + 3.5: return cut, t, pl
    s = np.abs((U * P + P / 4) % (P / 2) - P / 4); n = np.nonzero(s < WO + 5)[0]; p = shapely.points(s[n], np.full(len(n), z)); d = shapely.distance(p, KRAY); d = np.where(shapely.contains(OKN, p), d, -d)
    c = d > -LIM; pl[n] = ss((d + LIM + 1.5) / 1.3); cut[n] = c; t[n] = np.where(c, np.minimum(np.sqrt(np.maximum(0, RC ** 2 - d ** 2)), .62 + 1.15 * np.maximum(d + LIM, 0)), 0); return cut, t, pl
def obod(z, C, Nn, P):
    """Витой обод: сплошной, все нити идут рядом и вместе изгибаются витками."""
    h = z - ZR; H = ZT - ZR; b = min(.66 + .9 * (h - .15), 1.6 * math.sqrt(max(0., 1 - ((h - H / 2) / (H / 2 + .4)) ** 2))); n = max(1, int(round(2 * b / W))); w = 2 * b / n; lp = P / 16
    wob = -.55 * min(1., (h - .15) / 1.2) * (1 - np.abs(np.sin(np.pi * (U * P / lp - .7 * h / H))) ** .7); return [('ring', zamk(C + Nn * ((i - (n - 1) / 2) * w + wob)[:, None]), w) for i in range(n)]
def karman(z, C, Nn, P, V, h, ex=0.):
    """Карман-дверь: стенка из двух нитей, края полкой приварены к стенке сумки; на поясах — чёрный ромб. -> кольцо, петли, сплошной край"""
    if z > uz.DH - .1:
        q = z - uz.DH + .1; r = min(.6 + .9 * (q - .15), .55 + .5 * math.sqrt(max(0., 1 - ((q - 1.05) / 1.15) ** 2))); return None, None, LineString(g.os_dveri(z, C, Nn, P, V)).buffer(r).difference(Polygon(C + Nn * (V + .13)[:, None]).buffer(0))
    F0 = uz.DW - g.R2; s = ((U + .5) % 1 - .5) * P; i = np.nonzero(np.abs(s) < F0)[0]; i = i[np.argsort(s[i])]; s = s[i]; B, n = C[i], Nn[i]; S = np.ones(len(s), int)
    if h is not None: c = np.abs(s) / 3.3 + abs(h - 3.2) / 3.1 < 1; S = np.where(c, -1, 1) if c.sum() * P / M > 2.4 else S
    x = s[np.nonzero(S[1:] != S[:-1])[0]] + .01; t = np.linspace(-F0, F0, 5); t = t[np.abs(t[:, None] - x[None]).min(1) > 1.2] if len(x) else t; q = np.unique(np.r_[-F0, t, x, F0]); j = np.clip(np.searchsorted(q, s, 'right') - 1, 0, len(q) - 2); l = q[j + 1] - q[j]; a = .42 * np.sin(np.pi * np.clip((s - q[j]) / l, 0, 1)) ** .75 * np.minimum(1, l / 3)
    k = ss((-S * np.abs(s[:, None] - x[None]).min(1) + .45) / .9) if len(x) else np.zeros(len(s)); d1, d2 = g.niti2(k, a); kr = {}
    for sg, e in g.kraya(z, P, V, ex): T_ = np.gradient(e, axis=0); T_ /= np.hypot(*T_.T)[:, None]; m = np.c_[T_[:, 1], -T_[:, 0]]; kr[sg] = [g.na_stenu(C, Nn, P, sg * (e + m * o)[:, 0], (e + m * o)[:, 1]) for o in (KISS, -KISS)]
    return ('ring', zamk(np.vstack([kr[-1][0], B + n * (g.DD + d1)[:, None], kr[1][0][::-1], kr[1][1], (B + n * (g.DD + d2)[:, None])[::-1], kr[-1][1][::-1]])), W), g.petli(B, n, S, a, P / M, g.DD), None
def plan(k):
    """Слой k: {головка: [(вид, точки, ширина)]}"""
    z = ZZ[k] - HL / 2; C, Nn, P = g.krug(z); so = ((U + .5) % 1 - .5) * P
    if z < ZF:
        b = .85 + .35 * min(1., z / .9); V = KB + .9 * g.linza(ZF + .15, g.scepki(ZF + .15, None, P)[0], P, .222 * P / g.N); d = g.os_dveri(z, C, Nn, P, V); i = np.nonzero(np.abs(so) < uz.DW + g.POL)[0]; i = i[np.argsort(-so[i])]
        return {CH: ploskoe(Polygon(C + Nn * b).union(Polygon(np.vstack([d, C[i]])).buffer(.62)).buffer(0), (45, -45)[k % 2])}
    za, zb, vid, t = next(q for q in ZO if q[0] <= z < q[1])
    if vid == 'k': return {t: obod(z, C, Nn, P)}
    S = np.where(rog(((U + .5) % 1 - .5) * P0, z - za) > 0, 1, -1) if vid == 'r' else np.where(tumar(z - za) > 0, 1, -1) if vid == 't' else None
    if S is not None:
        S = g.ubrat(S, P, 3., 1.7 if vid == 'r' else 1.3)
        if not (S > 0).any(): S, t = None, CH
    ar = g.aline(z); q, _ = g.scepki(z, S, P); A = .222 * P / g.N; lens = g.linza(z, q, P, A); cut, tw, pl = okna(z, P); lens = lens * (1 - pl) + .22 * pl
    if z > ZR - 1.6: w = ss((z - ZR + 1.65) / 1.5); lens = lens * (1 - w) + .22 * w                      # под ободом нити сходятся вплотную
    def chain(offs):
        """Нити по кругу; где окно — отдельные петли: наружная и внутренняя нить соединены у края."""
        if not cut.any(): return [('ring', zamk(C + Nn * d[:, None]), W) for d in offs]
        r = []; st = np.nonzero(~cut & np.roll(cut, 1))[0]; en = np.nonzero(~cut & np.roll(cut, -1))[0]
        for a in st: b = en[((en - a) % M).argmin()]; ix = np.arange(a - 3, a + (b - a) % M + 4) % M; r.append(('ring', zamk(np.vstack([C[ix] + Nn[ix] * offs[0][ix, None], (C[ix] + Nn[ix] * offs[1][ix, None])[::-1]])), W))
        return r
    o = {}; add = lambda c, L: o.setdefault(c, []).extend(L)
    if ar:
        v = max(0., min(1., (z - za + .15) / 1.05, (zb - z - .15) / 1.05)) * (ss((np.abs(so) - uz.DW - g.POL - .3) / 2.) if z < uz.DH else 1.); l0 = g.linza(z, g.scepki(z, None, P, False)[0], P, 1.); lens = np.maximum(0, v * g.linza(z, q, P, 1., False) + (1 - v) * l0 - .1) / .9      # в сцепке нити идут рядом хотя бы 0,2 мм
        d1 = KISS + (A + ar[0] * v) * lens; add(t, chain((d1, -KISS - A * lens))); V = d1
    elif S is None: d1 = KISS + lens * (1 + .6 / A * max(0., 1 - abs(z - ZE - .75) / .95)); add(t, chain((d1, -KISS - lens))); V = d1       # край войлока крыши — валик
    else: d1, d2 = g.niti2(ss((g.vglub(S, P) + .45) / .9), lens); add(t, chain((d1, d2))); add(CH, g.petli(C, Nn, S, lens, P / M)); V = np.where(S < 0, KB + .9 * lens, d1)
    on = tw > .3; st = np.nonzero(on & ~np.roll(on, 1))[0]; en = np.nonzero(on & ~np.roll(on, -1))[0]
    for a in st:
        b = en[((en - a) % M).argmin()]; ix = np.arange(a, a + (b - a) % M + 1) % M
        if len(ix) > 4: add(CH, [q for p in parts(Polygon(np.vstack([C[ix] + Nn[ix] * tw[ix, None], (C[ix] - Nn[ix] * tw[ix, None])[::-1]])).buffer(0)) if p.area > .4 for q in solid(p)])
    if z < uz.DH + 2.:
        kol, pe, kray = karman(z, C, Nn, P, V, z - za if vid == 'r' else None)
        if kray is not None: add(CH, solid(kray))
        else: add(t, [kol]); pe and add(CH, pe)
    return o
class Bash(Tower):
    """Низкая башня: расширять внизу незачем."""
    def shire(s, z): pass
def main(fn, tmin=13.):
    with get_context('fork').Pool(4) as p: PL = p.map(plan, range(NU), chunksize=4)
    print('стенка %.0f мм по кругу, верх окна %.1f, петель %d, слоёв с двумя цветами %d' % (P0, ZA, sum(q[0] == 'petlya' for L in PL for q in L.get(CH, [])), sum(len(L) > 1 for L in PL))); golova.HEAD = golova.HEAD.replace('woven yurt bag', 'small woven yurt bag, test')
    o = Out(CH); tw = Bash(212., 38.); need = [set(q) for q in PL]; last = max(k for k in range(1, NU) if len(need[k]) > 1 or need[k] != need[k - 1])
    o.layer(HL, HL); o.blow(0); first_lines(o, [SIN, ZEL, KRA, CH], 190., 15.2); tw.pad(o); tb = 125 * .5 * HL / puti.QMAX
    for k, L in enumerate(PL):
        if k: o.layer(ZZ[k], HL)
        z = ZZ[k]; o.blow(0 if k == 0 else 120 if k < 3 else 200 if z < ZE else 230); od = ([o.T] if o.T in need[k] else []) + [t for t in need[k] if t != o.T]; n = sum(a != b for a, b in zip([o.T] + od, od))
        tl = sum(length(q[1]) * q[2] * HL / puti.QMAX for t in od for q in L[t]) + n * 10 + (tb if n == 0 and 0 < k <= last else 0); o.slow = .72 if k == 0 else 1. if tl > tmin else max(.3, tl / tmin); i = 0
        if n == 0 and 0 < k <= last: tw.part(o, 0, 1)
        for t in od:
            if t != o.T: change(o, tw, t, i, n); i += 1
            Q = [(a, bed(P), w) for a, P, w in L[t]]; K = [q for q in Q if q[0] == 'petlya']; Q = [q for q in Q if q[0] != 'petlya']; tyl = np.vstack([bed(q[1]) for q in L.get(CH, []) if q[0] == 'petlya'] or [np.zeros((0, 2))])
            while Q:
                j = min(range(len(Q)), key=lambda j: ((Q[j][1] if Q[j][0] == 'ring' else Q[j][1][[0, -1]]) - (o.x, o.y)).__pow__(2).sum(1).min()); a, P, w = Q.pop(j)
                if a == 'ring':
                    e = ((P - (o.x, o.y)) ** 2).sum(1)
                    if t != CH and len(tyl): h = cKDTree(tyl).query(P)[0]; e = e + 1e6 * (h > (.62 if h.min() < .5 else 1.))          # шов прозрачной нити — за чёрным узором
                    i0 = int(e.argmin()); R = np.vstack([roll(P, i0), P[i0:i0 + 1]]); e = np.hypot(*(R[-1] - R[-2])); R[-1] += (R[-2] - R[-1]) * min(.8, .2 / max(e, .01)); o.ext(R, w, 32, wipe=min(4., length(P) / 4))
                else:
                    if ((P[-1] - (o.x, o.y)) ** 2).sum() < ((P[0] - (o.x, o.y)) ** 2).sum(): P = P[::-1]
                    o.ext(P, w, 32, wipe=3. if length(P) > 4 else 0)
            if K: g.krugom(o, K, bed([q[1] for q in L[next(c for c in L if c != CH)] if q[0] == 'ring'][1]))
    o.retract(); finish(o, fn, IM, int(o.t)); T, tc = vremya.est(fn); s = sum(T.values()) + 9. * tc + 60; gr = finish(o, fn, IM, int(s))
    print('слоёв %d, верх %.1f мм, смен %d, время %d мин, граммы (чёрный, синий, красный, зелёный): %s, вместе %.0f, МБ %.1f' % (NU, ZZ[-1], len(o.chg), s / 60, ', '.join('%.1f' % x for x in gr), sum(gr), os.path.getsize(fn) / 1e6), {a: round(b / 60, 1) for a, b in T.items()})
if __name__ == '__main__': main(sys.argv[1])
