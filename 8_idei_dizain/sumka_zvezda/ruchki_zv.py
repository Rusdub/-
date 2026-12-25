"""Ручки, хвосты с кистями и ремень к сумке со звездой, всё TPU. Слоты: 1 чёрный, 3 красный, 4 зелёный.
python3 ruchki_zv.py ruchki выход.gcode — две толстые ручки-косы лёжа: чёрный каркас от конца до конца, снаружи цветные стежки ёлочкой, на концах ушки Ø7 под кольца; внутри дуг четыре косы с кистями.
python3 ruchki_zv.py remen выход.gcode — чёрный ремень на ребре, с вязкой с обеих сторон, на концах отверстия под карабины."""
import sys, os, math, time, numpy as np, contourpy, shapely
from shapely import transform, affinity
from shapely.geometry import Polygon, LineString, box
from shapely.ops import unary_union
from multiprocessing import get_context
import gen_zvezda as gz, puti, golova, vremya
from gen_zvezda import solid, Bash, CH, KR, ZE, WC, HL, pr, verevka, vyaz, ss
from puti import Out, change, first_lines, finish, length, roll, parts
def kontury(s, w, F, mi=.35):
    """Многоугольники, где поле F больше нуля."""
    G = contourpy.contour_generator(s, w, F, fill_type='OuterOffset').filled(0, 1e9); return [p for p in parts(unary_union([Polygon(P[O[0]:O[1]], [P[a:b] for a, b in zip(O[1:-1], O[2:])]).buffer(0) for P, O in zip(*G) if len(P) > 3]).buffer(-.08).buffer(.08)) if p.area > mi]
def po_osi(P, ds=.25):
    """Линия через равные шаги: место, точки, нормали."""
    P = np.asarray(P, float); t = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; s = np.linspace(0, t[-1], int(t[-1] / ds) + 1); Q = np.c_[np.interp(s, t, P[:, 0]), np.interp(s, t, P[:, 1])]; T = np.gradient(Q, axis=0); T /= np.hypot(*T.T)[:, None]; return s, Q, np.c_[-T[:, 1], T[:, 0]]
def na_os(s, Q, N): return lambda X: np.c_[np.interp(X[:, 0], s, Q[:, 0]) + np.interp(X[:, 0], s, N[:, 0]) * X[:, 1], np.interp(X[:, 0], s, Q[:, 1]) + np.interp(X[:, 0], s, N[:, 1]) * X[:, 1]]
def cveta(faza, cv, sh):
    """Цвет стежка и сколько мм до границы своего цвета."""
    i = np.floor(faza).astype(int); c = np.asarray(cv)[i % len(cv)]; m = int(i.max()) + 3; q = np.asarray(cv)[np.arange(-2, m) % len(cv)]; e = np.arange(-2, m)[1:][q[1:] != q[:-1]]; j = np.clip(np.searchsorted(e, faza), 1, len(e) - 1); return c, np.minimum(np.abs(faza - e[j - 1]), np.abs(e[j] - faza)) * sh
# ---------- ручка
SK = 1.45; A_, B_, NOGA, USH = 83.5, 70., 36., 13.              # толщина цветного слоя, полуоси дуги, прямая часть, ушко
CVR = [ZE, ZE, CH, KR, KR, CH]; CVM = [KR, KR, ZE, ZE, CH, KR, KR, ZE, KR]; NLR = 39
def os_ruchki(): t = np.linspace(0, math.pi, 900); return po_osi(np.vstack([[-A_, -14.], np.c_[-A_ * np.cos(t), 22. + B_ * np.sin(t)], [A_, -14.]]))
def ruchka(k):
    z = HL * (k + .5); s, Q, N = os_ruchki(); w = np.arange(-11.4, 11.41, .2); S, V = np.meshgrid(s, w); L = s[-1]; e = np.minimum(S, L - S); a = np.abs(V); mk = e < NOGA; hw = np.where(mk, 9.5, 8.7); hz, R, cut = 6.6, 6.3, 1.9; zz = z + cut
    qx, qz = a - (hw - R), np.full_like(a, abs(zz - hz) - (hz - R)); d = R - np.hypot(np.maximum(qx, 0), np.maximum(qz, 0)) - np.minimum(np.maximum(qx, qz), 0); g = (math.pi / 2 - np.arctan2(zz - hz, a + 1e-6)) * 8.; tri = np.abs((g / 13.4) % 2 - 1); st = np.abs(g / 13.4 - np.round(g / 13.4)) * 13.4
    f1 = (S - NOGA) / 8. - 1.15 * tri + 20; f2 = (e - USH) / 2.55; r1 = np.abs(np.sin(np.pi * f1)); r2 = np.abs(np.sin(np.pi * f2)); dep = np.where(mk, .85 * (1 - r2 ** .5), 1.25 * (1 - r1 ** .5) + .8 * np.exp(-(st / .8) ** 2)); F = np.minimum(d - dep, e - USH)
    ush = np.minimum(np.minimum(5.8 - np.hypot(np.minimum(e - 5.8, 0), V), np.hypot(e - 6., V) - 3.5), 24 - e) if z < 4.5 else np.full_like(d, -9.); ush = ush - max(0, z - 3.9) - max(0, .5 - z)
    c1, m1 = cveta(f1, CVR, 8.1); c2, m2 = cveta(np.maximum(f2, 0), CVM, 2.55); c = np.where(mk, c2, c1); m = np.where(mk, m2, m1); o = {}; K = []
    kp = na_os(s, Q, N); vse = unary_union(kontury(s, w, np.maximum(F, ush)))
    for t in (KR, ZE): p = kontury(s, w, np.minimum(np.minimum(np.minimum(F, SK - F), 2.3 - d), np.where(c == t, m, -m))) if k else []; K += p; o[t] = p
    B = vse.difference(unary_union(K).buffer(.01)) if K else vse; U = [q for q in kontury(s, w, np.minimum(d - 3.25, e - USH - 4.)) if q.area > 8] if k >= 5 else []; r = {}
    if U: B = B.difference(unary_union(U))
    tr = lambda q: [(v, transform(LineString(np.vstack([P, P[:1]]) if v == 'ring' else P).segmentize(.7), kp).simplify(.02), wd) for v, P, wd in q]
    r[CH] = tr([q for p in parts(B.buffer(-.02).buffer(.02)) if p.area > .3 for q in solid(p, sh=.96)])
    for u in U: x0, _, x1, h = u.bounds; x = np.arange(x0 + .2, x1 - .2, 2.5); r[CH] += tr([('line', np.c_[x, (h + .12) * np.where(np.arange(len(x)) % 2, 1, -1)], .5)])
    for t in (KR, ZE): r[t] = tr([q for p in o[t] for q in solid(p, sh=.96)])
    return {t: [(v, np.array(P.coords), wd) for v, P, wd in q] for t, q in r.items() if q}
# ---------- коса с кистью
LT, LK0, LK1 = 94., 44., 51.; NLT = 19; NN = 11; HK = 1.5                 # длина, где начинается и кончается головка кисти, слои, нитей в кисти, их высота
def hvost(k):
    z = HL * (k + .5); s = np.arange(-.5, LT + .6, .2); w = np.arange(-20., 20.01, .2); S, V = np.meshgrid(s, w); o = {CH: [], KR: [], ZE: []}; D = []
    for i, c in enumerate((KR, ZE, KR)): a = 2 * math.pi * (S / 17. + i / 3); q = (1 - np.hypot((V - 3.2 * np.sin(a)) / 2.7, (z - 3.0 - 1.2 * np.sin(2 * a)) / 2.35)) * 2.4; D.append(np.minimum(np.minimum(q, S - 8.3), LK0 + 1 - S))
    kar = np.minimum(np.minimum(np.minimum(4.8 - np.hypot(np.minimum(S - 4.8, 0), V), np.hypot(S - 5., V) - 2.5), 15 - S) if z < 3.0 else np.full_like(S, -9.), 9.); kar = np.maximum(kar, np.minimum(np.minimum(1.7 - np.abs(V), S - 9.), LK1 + 3 - S) if z < 1.5 else -9.)
    gol = np.minimum(np.minimum(6.0 - np.hypot(np.abs(V) * .92, max(0., z - 2.2) * 1.55), S - LK0), LK1 - S) - .45 * (1 - np.abs(np.sin(np.pi * (S - LK0) / 2.67)) ** .5) if z < 5.6 else np.full_like(S, -9.); D = np.array(D); j = D.argmax(0); r2 = np.sort(D, 0); gr = (r2[2] - np.maximum(r2[1], -.3)) / 2
    vse = {t: np.maximum.reduce([np.minimum(D[i], np.where(j == i, gr, -9)) for i, c in enumerate((KR, ZE, KR)) if c == t]) for t in (KR, ZE)}; vse[KR] = np.maximum(vse[KR], gol); p = {t: kontury(s, w, np.minimum(F, -kar)) for t, F in vse.items()}; p[CH] = kontury(s, w, kar)
    if z < HK:                                                    # нити кисти идут через всю головку: внутри неё вплотную, к концу толще, между соседними .4 мм, цвета парами; головка сверху припечатана к ним
        N2 = (NN - 1) / 2; st = []; zan = unary_union(p[CH]).buffer(.01) if p.get(CH) else Polygon()
        for n in range(NN):
            u = (n - N2) / N2; x = np.linspace(LK0 + .8, LT - 2.2 * u * u - 1.4 * (n % 2), 70); t = np.clip((x - LK1) / (LT - LK1), 0, 1); sh = 5.8 + 11.2 * t ** .85; y = u * sh; w2 = np.clip(sh / N2 - .38 * np.clip(t * 8, 0, 1), .84, 3.1) / 2 - (.05 if z < .3 else .13 if z > HK - .3 else 0) * np.clip(t * 6, 0, 1); q = Polygon(np.r_[np.c_[x, y - w2], np.c_[x, y + w2][::-1]]).buffer(0).difference(zan); st += [((KR, KR, ZE, ZE, CH, KR, KR, ZE, ZE, KR, KR)[n], a) for a in parts(q) if a.area > .4]
        U = unary_union([q for _, q in st]); p = {c: [a for g in p[c] for a in parts(g.difference(U).buffer(-.12).buffer(.12)) if a.area > .4] for c in p}
        for c, q in st: p[c].append(q)
    return {t: [(v, np.array(LineString(np.vstack([P, P[:1]]) if v == 'ring' else P).simplify(.02).coords), wd) for g in q for v, P, wd in solid(g, sh=.96)] for t, q in p.items() if q}
# ---------- ремень на ребре
LR, HR, TR = 1160., 14.7, 2.7
def zmeika(L, n, R):
    a = (L - (n - 1) * math.pi * R) / n; P = []
    for i in range(n):
        q = np.linspace(0, a, 400); P.append(np.c_[q if i % 2 == 0 else a - q, np.full(len(q), 2 * R * i)])
        if i < n - 1: f = np.linspace(0, math.pi, 120)[1:-1]; P.append(np.c_[(a + R * np.sin(f)) if i % 2 == 0 else -R * np.sin(f), 2 * R * i + R - R * np.cos(f)])
    return np.vstack(P)
def remen(k):
    z = HL * (k + .5); s, Q, N = po_osi(zmeika(LR, 5, 6.), .2); L = s[-1]; e = np.minimum(s, L - s); leg, b = vyaz(s, z, 4.4, 3.3); kr = np.clip(min(z, HR - z) / 1.2, 0, 1); h = TR / 2 - .5 + (.05 + .75 * leg * (.35 + .65 * b)) * kr; h = np.where(e < 16, np.maximum(h, 1.05 + 1.15 * ss((16 - e) / 5)), h) - .25 * max(0, 1 - z / .5); dz = z - HR / 2; r = np.hypot(e - 7.5, dz) if dz <= 0 else np.maximum(np.hypot(e - 7.5, dz), (np.abs(e - 7.5) + dz) / 1.4142); m = (r > 3.7) & (e >= max(0., 3. - np.sqrt(max(0., 9 - max(0., abs(dz) - HR / 2 + 3) ** 2)))); kp = na_os(s, Q, N); o = []
    i = np.nonzero(m)[0]
    for ix in np.split(i, np.nonzero(np.diff(i) > 1)[0] + 1):
        if len(ix) * .2 < .8: continue
        A = Polygon(np.vstack([np.c_[s[ix], h[ix]], np.c_[s[ix], -h[ix]][::-1]])).buffer(0); o += [(v, transform(LineString(np.vstack([P, P[:1]]) if v == 'ring' else P).segmentize(.8), kp).simplify(.02), wd) for p in parts(A) if p.area > .3 for v, P, wd in solid(p, sh=.96)]
    return {CH: [(v, np.array(P.coords), wd) for v, P, wd in o]}
# ---------- печать
def pechat(PL, fn, IM, nazv, bash, fl, tmin=14.):
    """PL: слой -> [вещь: {головка: нити}]"""
    puti.TEMP = 235; puti.QT[KR] = 2.8; golova.HEAD = golova.HEAD.replace('woven yurt bag', nazv); o = Out(CH); tw = Bash(*bash); need = [set().union(*[set(d) for d in L]) for L in PL]; last = max([k for k in range(len(PL)) if len(need[k]) > 1] or [0]); o.layer(HL, HL); o.blow(0); first_lines(o, sorted(set().union(*need) - {CH}, reverse=True) + [CH], *fl); nv = 0; pred = 0
    if last: tw.shire(0.); tw.pad(o)
    for k, L in enumerate(PL):
        if k: o.layer(HL * (k + 1), HL)
        o.blow(0 if k < 3 else 75); od = ([o.T] if o.T in need[k] else []) + sorted((t for t in need[k] if t != o.T), key=lambda t: t != CH if o.T != CH else t); n = sum(a != b for a, b in zip([o.T] + od, od)); tl = sum(length(q[1]) * q[2] * HL / puti.QMAX for d in L for t in d for q in d[t]) + n * 10; o.slow = .72 if k == 0 else 1. if tl > tmin else max(.3, tl / tmin); i = 0
        if n == 0 and 0 < k <= last: tw.part(o, 0, 1)
        for t in od:
            if t != o.T: change(o, tw, t, i, n); i += 1; nv += 1
            pri = nv != pred; pred = nv; W = [d for d in L if t in d]; kuda = None
            if pri: g = W[int(len(W) * ((nv * .6180) % 1))]; W = [g] + sorted((d for d in W if d is not g), key=lambda d: np.hypot(*(d[t][0][1].mean(0) - g[t][0][1].mean(0)))); A = np.vstack([q[1] for q in g[t]]); kuda = A[int(len(A) * ((nv * .7549) % 1))]
            for d in W:
                Q = list(d[t]); o.x0 = None
                while Q:
                    j = min(range(len(Q)), key=lambda j: ((Q[j][1] if Q[j][0] == 'ring' else Q[j][1][[0, -1]]) - (kuda if kuda is not None else (o.x, o.y))).__pow__(2).sum(1).min()); v, P, w = Q.pop(j)
                    if v == 'ring': P = P[:-1] if np.allclose(P[0], P[-1]) else P; i0 = int(((P - (kuda if kuda is not None else (o.x, o.y))) ** 2).sum(1).argmin()); P = np.vstack([roll(P, i0), P[i0:i0 + 1]]); e = np.hypot(*(P[-1] - P[-2])); P[-1] += (P[-2] - P[-1]) * min(.8, .15 / max(e, .01))
                    elif ((P[-1] - (o.x, o.y)) ** 2).sum() < ((P[0] - (o.x, o.y)) ** 2).sum(): P = P[::-1]
                    kuda = None; o.ext(P, w, 32, wipe=min(3., length(P) / 4))
    o.retract(); finish(o, fn, IM, int(o.t)); T, tc = vremya.est(fn); q = sum(T.values()) + 9. * tc + 60; gr = finish(o, fn, IM, int(q)); print('слоёв %d, смен %d, время %d ч %02d мин, г (чёрный, синий, красный, зелёный): %s, вместе %.0f, МБ %.1f' % (len(PL), len(o.chg), q // 3600, q % 3600 // 60, ', '.join('%.0f' % x for x in gr), sum(gr), os.path.getsize(fn) / 1e6), {a: round(b / 60) for a, b in T.items()})
MR = ((101., 21.), (101., 143.)); MT = tuple((x - 47., y + h) for x, y in MR for h in (5., 43.))                    # места ручек и кистей на столе
def sdvig(d, x, y, g=0): c, s = math.cos(math.radians(g)), math.sin(math.radians(g)); M = np.array([[c, s], [-s, c]]); return {t: [(v, P @ M + (x, y), w) for v, P, w in q] for t, q in d.items()}
if __name__ == '__main__':
    t0 = time.time(); chto, fn = sys.argv[1:3]
    with get_context('fork').Pool(4) as p:
        if chto == 'ruchki': T = p.map(hvost, range(NLT)); R = p.map(ruchka, range(NLR)); PL = [[sdvig(d, *q) for q in MR] + ([sdvig(T[k], *q) for q in MT] if k < NLT else []) for k, d in enumerate(R)]; a = ('slot 1 black TPU 95A, slot 3 red TPU 85A, slot 4 green TPU', 'two braided handles and four tassels for the star bag', (223.4, 218., 19., 24.), (201., 24.))
        else: PL = [[sdvig(d, 15., 104.)] for d in p.map(remen, range(int(round(HR / HL))))]; a = ('slot 1 black TPU 95A', 'strap for the star bag', (224., 218., 19., 24.), (20., 224.))
    XY = np.vstack([P for L in PL for d in L for q in d.values() for _, P, _ in q]); print('место на столе X %.0f…%.0f Y %.0f…%.0f' % (XY[:, 0].min(), XY[:, 0].max(), XY[:, 1].min(), XY[:, 1].max()), 'пути %.0f с' % (time.time() - t0), flush=True); pechat(PL, fn, *a); print('считалось %.0f с' % (time.time() - t0))
