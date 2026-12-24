"""Сумка-юрта «Қара шаңырақ» из TPU 95A, одной деталью, без опор.
Стенка — тканьё двумя нитями: одна снаружи, другая внутри, на каждой «камышинке» они сцеплены; где меняется узор, нити меняются местами,
поэтому узор сидит в самой стенке, а изнутри виден тот же узор наоборот. python3 gen_yurta.py выход.gcode"""
import sys, os, math, numpy as np, shapely
from shapely.geometry import Polygon, LineString, box, Point
from shapely.ops import unary_union
from multiprocessing import get_context
import uzor as uz, puti
from puti import parts, rings, infill, thin, matched, length, roll, Out, Tower, change, first_lines, finish
W, HL = .42, .3; KISS = .18; N = 138; M = 5760                 # ширина нити, слой, полразноса нитей в сцепке, камышинок, точек по кругу
ZF = .9; ZB = 19.; ZE = 96.; ZR = 156.; ZT = 167.4               # дно, низ пояса, край крыши, низ и верх шаңырақа
CH, KR = 0, 2; SLOT = 'slot 1 black TPU, slot 3 red TPU'
ss = lambda t: np.clip(t, 0, 1) ** 2 * (3 - 2 * np.clip(t, 0, 1))
def osi(z):
    """Полуоси стенки (середина) и скруглённость на высоте z."""
    w = 1 - max(0., 1 - z / 70.) ** 2; t = min(1., max(0., (z - ZE) / (ZR - .6 - ZE))); f = .5 * t + .5 * t * t
    return 90.5 + 4 * w - 29. * f, 37. + 2.5 * w - 12. * f, 2.55 - .3 * f
def krug(z):
    """Точки середины стенки через равную длину: u=0 — середина двери, дальше вправо. -> точки, нормали, длина"""
    a, b, n = osi(z); t = np.linspace(0, 2 * math.pi, 7201) - math.pi / 2; c, s = np.cos(t), np.sin(t); P = np.c_[a * np.sign(c) * np.abs(c) ** (2 / n), b * np.sign(s) * np.abs(s) ** (2 / n)]
    L = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; q = np.linspace(0, L[-1], M + 1)[:-1]; C = np.c_[np.interp(q, L, P[:, 0]), np.interp(q, L, P[:, 1])]; d = np.roll(C, -6, 0) - np.roll(C, 6, 0); d /= np.hypot(*d.T)[:, None]; return C, np.c_[d[:, 1], -d[:, 0]], L[-1]
U = np.arange(M) / M
ARK = ((6.3, 12.0, 1.9), (88.2, 93.9, 1.9))                   # красные арканы: низ, верх, выпуклость
RC = 1.75                                                    # радиус шнура по краю окон
OKNA = ((110.6, 44., 7., 1.24, 2.), (137.6, 7.6, 3.5, 1.2, 3.))  # окна-тұмар (треугольники): низ, полуширина, радиус угла, наклон, прямой кусок: два под пальцы и два по бокам под ремешок
def _okno(z0, w, r, k, pr):
    """Край окна (правая половина): точки (по стенке, высота). Верх сходится углом — мостика нет."""
    a = np.linspace(-math.pi / 2, 0, 24); q = [(0., z0)] + [(w - r + r * math.cos(c), z0 + r + r * math.sin(c)) for c in a]; s, z = w, z0 + r
    while s > 0: z += .15; s -= .15 * k * float(ss((z - z0 - r) / pr)); q.append((max(s, 0.), z))
    q = np.array(q); return q[-1, 1], Polygon(np.vstack([q, (q * [-1, 1])[::-1]])).buffer(0)
OK_ = [_okno(*q) for q in OKNA]; ZA = max(q[0] for q in OK_); LN_ = [q[1].boundary for q in OK_]
def do_okon(z, P):
    """Где стенка прервана окном и какой там полутолщины шнур по краю."""
    cut, t = np.zeros(M, bool), np.zeros(M)
    for i, (sh, lim, kt) in enumerate(((P / 4, 1.6, 1.), (0., 1.33, .8))):                          # маленькие окна: шнур тоньше, крыша там идёт внутрь быстрее
        s = np.abs((U * P + sh) % (P / 2) - P / 4)
        if OKNA[i][0] - 9 < z < OK_[i][0] + 9:
            n = np.nonzero(s < OKNA[i][1] + 9)[0]; p = shapely.points(s[n], np.full(len(n), z)); d = shapely.distance(p, LN_[i]); d = np.where(shapely.contains(OK_[i][1], p), d, -d); c = d > -lim; cut[n] |= c; t[n] = np.maximum(t[n], np.where(c, kt * np.sqrt(np.maximum(0, RC ** 2 - d ** 2)), 0))
    return cut, t
def aline(z):
    """Аркан на высоте z: (выпуклость, сдвиг витка) или None"""
    for a, b, h in ARK:
        if a <= z <= b: c, r = (a + b) / 2, (b - a) / 2; return min(h * math.sqrt(max(0., 1 - ((z - c) / (r + .35)) ** 2)), .1 + (z - a), .1 + (b - z)), z - c, min(1., (z - a + .15) / .95, (b - z + .15) / .95)
def scepki(z, S, P, ark=True):
    """Где нити сцеплены: у камышинок и там, где меняется узор. S — кто снаружи (+1 цвет, −1 стена) или None. -> места (доли круга), какие из них — перекрёсток"""
    ar = aline(z) if ark else None
    if ar: n = N // 2; t = ((np.arange(n) + ar[1] * .62 / (P / n)) / n) % 1
    else: t = np.arange(N) / N
    x = np.array([]) if S is None else (np.nonzero(S != np.roll(S, 1))[0] - .5) / M % 1
    if len(x): d = np.abs((t[:, None] - x[None] + .5) % 1 - .5).min(1) * P; t = t[d > 1.25]
    q = np.r_[t, x]; f = np.r_[np.zeros(len(t), bool), np.ones(len(x), bool)]; i = np.argsort(q); return q[i], f[i]
def linza(z, q, P, A, vit=True):
    """Насколько нить отходит от середины: 0 в сцепке, A посередине камышинки; vit — витая, как шнур."""
    n = len(q); j = np.searchsorted(q, U, 'right') - 1; a = q[j % n] + np.where(j < 0, -1, 0); b = q[(j + 1) % n] + np.where(j + 1 >= n, 1, 0); l = (b - a) * P; t = (U - a) / (b - a); g = np.sin(np.pi * np.clip(t, 0, 1)) ** .75 * np.minimum(1, l / 3.) 
    if vit: g = g * (1 - .26 * (.5 + .5 * np.cos(2 * np.pi * (z / 3. - 1.0 * t))) ** 1.5)
    return A * g
def ubrat(S, P, m=1.7):
    """Слишком короткие кусочки узора убрать."""
    S = S.copy()
    for _ in range(3):
        c = np.nonzero(S != np.roll(S, 1))[0]
        if len(c) < 2: break
        l = (np.roll(c, -1) - c) % M * P / M; i = int(l.argmin())
        for i in np.nonzero(l < m)[0]:
            a, b = c[i], c[(i + 1) % len(c)]; ix = np.arange(a, a + (b - a) % M) % M; S[ix] = -S[ix]
        if (l >= m).all(): break
    return S
def off_cross(S, q, f, P, lens):
    """Сдвиг цветной нити от середины (нить стены — наоборот): на перекрёстках проходит через ноль."""
    x = q[f]
    if len(x): j = np.searchsorted(x, U); d = np.minimum(np.abs(U - x[(j - 1) % len(x)]), np.abs(U - x[j % len(x)])); d = np.minimum(d, 1 - d) * P; k = np.clip(d / .4, 0, 1)
    else: k = 1.
    return S * (lens + KISS * k)
def uzor_steny(z):
    s = np.abs((U + .5) % 1 - .5)
    if ZB <= z < ZB + uz.HB:
        S = np.where(uz.poyas(U, z - ZB) > 0, 1, -1); return np.where(s * 470 < uz.DW + 5., -1, S)        # у двери — тёмная кайма
    if ZE + 4 <= z < ZE + 12: S = np.where(uz.tumar(U, z - ZE - 4) > 0, 1, -1); return S if (S > 0).any() else None
    return None
def solid(p, w=W):
    """Сплошной кусок кольцами."""
    r = [('ring', P, w) for P, _ in rings(p, w / 2)]; g = w
    while True:
        q = p.buffer(-g)
        if q.is_empty: break
        a = [('ring', P, w) for P, _ in rings(q, w / 2)] if q.area > .3 else []
        if a: r += a
        for t in parts(q.difference(q.buffer(-w / 2 - .01).buffer(w / 2 + .03))):
            if t.area > .15: L = thin(t, w); r += [('line', P, matched(t, L, w, .5)) for P in L]
        g += w
        if not a: break
    return r
def cvet(z):
    """Каким цветом стена там, где узора нет."""
    return KR if z >= ZR - .6 or any(a <= z <= b for a, b, _ in ARK) else CH
def dver(z, C, Nn, P):
    """Дверь-карман: ещё одна стенка из двух нитей, спереди, открыта сверху. -> {цвет: точки}, сплошной край"""
    s = ((U + .5) % 1 - .5) * P; m = np.abs(s) < uz.DW; i = np.nonzero(m)[0]; i = i[np.argsort(s[i])]; s = s[i]; e = np.clip((uz.DW - np.abs(s)) / 5., 0, 1); D = 1.25 + 4.0 * np.sqrt(1 - (1 - e) ** 2); top = z > uz.DH - .1
    B, n = C[i], Nn[i]; S = np.where(uz.dver(s, z) > 0, 1, -1); c = np.nonzero(S[1:] != S[:-1])[0]
    for a, b in zip(c[:-1], c[1:]):
        if s[b] - s[a] < 1.6: S[a + 1:b + 1] = S[a]
    x = s[np.nonzero(S[1:] != S[:-1])[0]] + .04; t = np.arange(-uz.DW, uz.DW + .1, uz.DW / 9); t = t[np.abs(t[:, None] - x[None]).min(1) > 1.2] if len(x) else t; q = np.sort(np.r_[t, x]); j = np.clip(np.searchsorted(q, s, 'right') - 1, 0, len(q) - 2); l = q[j + 1] - q[j]; g = .42 * np.sin(np.pi * np.clip((s - q[j]) / l, 0, 1)) ** .75 * np.minimum(1, l / 3)
    k = np.clip(np.abs(s[:, None] - x[None]).min(1) / .4, 0, 1) if len(x) else 1.
    if top: r = .62 + .85 * math.sqrt(max(0., 1 - ((z - uz.DH - 1.7) / 1.95) ** 2)); return None, Polygon(np.vstack([B + n * (D + r)[:, None], (B + n * (D - r)[:, None])[::-1]])).buffer(0)
    o = S * (g + KISS * k); return {KR: B + n * (D + o)[:, None], CH: B + n * (D - o)[:, None]}, None
def kanat(z, C, Nn, P):
    """Шаңырақ — толстый витой аркан: наружный и внутренний край, сколько сплошного."""
    zc, ro = ZR + 5.4, 5.2; up = z > zc; b = ro * math.sqrt(max(0., 1 - ((z - zc) / (ZT - zc + .25)) ** 2)) if up else min(ro, .78 + (z - ZR + .6) * 1.03); f = math.asin(max(-1., min(1., (z - zc) / 6.2))); lp = P / 36; s = U * P; gd = 1.25 * min(1., b / 3.2)
    gr = lambda fi: 1 - np.abs(np.sin(np.pi * (s / lp - 3 * fi / 2 / math.pi))) ** .7
    return b - gd * gr(f), -(b - gd * gr(math.pi - f)), b
def znak():
    """Знак на дне: шаңырақ (круг и крест из трёх дуг) и лучи-уықи вокруг."""
    r = [Point(0, 0).buffer(20.5, 64).difference(Point(0, 0).buffer(17.2, 64))]
    for d in (-1, 0, 1):
        t = np.linspace(-1, 1, 41); q = LineString(np.c_[t * 19, d * (4.3 + 2.6 * t ** 2)]).buffer(1.05); r += [q, shapely.transform(q, lambda A: A[:, ::-1])]
    r = [unary_union(r).intersection(Point(0, 0).buffer(20.5, 64))]
    for i in range(24): c, q = math.cos(i * math.pi / 12), math.sin(i * math.pi / 12); r.append(LineString([(23. * c, 23. * q), (29.5 * c, 29.5 * q)]).buffer(1.05))
    return unary_union(r)
def ploskoe(poly, ang, w=W):
    """Сплошной слой дна: два кольца и строчки."""
    r = [('ring', P, w) for g in (w / 2, 1.5 * w) for P, _ in rings(poly, g)]
    for p in parts(poly.buffer(-2 * w + .08)):
        if p.area > 1.: L = infill(p, w, ang); r += [('line', P, matched(p, L, w, .85, 1.2)) for P in L]
    return r
def pr(P, tol=.022): return np.array(LineString(P).simplify(tol).coords)
def zamk(P, tol=.022):
    q = np.array(Polygon(P).exterior.simplify(tol).coords)[:-1]; return q if len(q) > 3 else P
NL = int(round((ZT - .3) / HL)) + 1; NU = NL; ZZ = np.r_[HL, HL + HL * np.arange(1, NU)]
def plan(k):
    """Слой k: {головка: [(вид, точки, ширина)]}"""
    z = ZZ[k] - HL / 2; o = {}; add = lambda t, q: o.setdefault(t, []).extend(q)
    C, Nn, P = krug(z)
    if z < ZF:
        D = 1.25 + 4.0 * np.sqrt(1 - (1 - np.clip((uz.DW - np.abs(((U + .5) % 1 - .5) * P)) / 5., 0, 1)) ** 2); b = .85 + .35 * min(1., z / .9); poly = Polygon(C + Nn * np.where(D > 1.25, D + .62, b)[:, None]).buffer(0)
        if k == 0: zn = znak(); add(KR, ploskoe(zn, 45)); add(CH, ploskoe(poly.difference(zn), 45))
        else: add(CH, ploskoe(poly, (45, -45)[k % 2]))
        return o
    if z < ZT:
        if z < ZR - .6:
            S = uzor_steny(z); S = ubrat(S, P) if S is not None else None; q, f = scepki(z, S, P); A = .222 * P / N; ar = aline(z); lens = linza(z, q, P, A); okn = OKNA[0][0] - RC - .2 < z < ZA + RC + .2
            hem = 1.5 * max(0., 1 - abs(z - ZE - .6) / 1.7) if not ar else 0.                               # край войлока крыши — валик
            if okn: cut, tw = do_okon(z, P)
            else: cut = np.zeros(M, bool)
            def chain(offs):
                """Нити по кругу; где окно — две отдельные петли, наружная и внутренняя нить соединены у края."""
                if not cut.any(): return [('ring', zamk(C + Nn * d[:, None]), W) for d in offs]
                r = []; st = np.nonzero(~cut & np.roll(cut, 1))[0]; en = np.nonzero(~cut & np.roll(cut, -1))[0]
                for a in st: b = en[((en - a) % M).argmin()]; ix = np.arange(a - 3, a + (b - a) % M + 4) % M; r.append(('ring', zamk(np.vstack([C[ix] + Nn[ix] * offs[0][ix, None], (C[ix] + Nn[ix] * offs[1][ix, None])[::-1]])), W))
                return r
            if S is None:
                t = cvet(z)
                if ar: l0 = linza(z, scepki(z, None, P, False)[0], P, 1.); lens = ar[2] * linza(z, q, P, 1., False) + (1 - ar[2]) * l0; d1 = KISS + (A + ar[0]) * lens; d2 = -KISS - A * lens
                else: d1 = KISS + lens + hem; d2 = -KISS - lens
                add(t, chain((d1, d2)))
            else:
                d = off_cross(S, q, f, P, lens)
                if cut.any(): add(CH, chain((d, -d)))
                else: add(KR, [('ring', zamk(C + Nn * d[:, None]), W)]); add(CH, [('ring', zamk(C - Nn * d[:, None]), W)])
            if okn:
                t = tw; on = t > .3; st = np.nonzero(on & ~np.roll(on, 1))[0]; en = np.nonzero(on & ~np.roll(on, -1))[0]
                for a in st:
                    b = en[((en - a) % M).argmin()]; ix = np.arange(a, a + (b - a) % M + 1) % M
                    if len(ix) > 4: g = Polygon(np.vstack([C[ix] + Nn[ix] * t[ix, None], (C[ix] - Nn[ix] * t[ix, None])[::-1]])).buffer(0); [add(CH, solid(p)) for p in parts(g) if p.area > .5]
        else:
            a, b, bb = kanat(z, C, Nn, P); w2 = W / 2; add(KR, [('ring', zamk(C + Nn * (a - w2)[:, None]), W), ('ring', zamk(C + Nn * (b + w2)[:, None]), W)])
            e = bb - W; h = bb - 1.25 * min(1., bb / 3.2) - .6 * W
            if z > ZT - 1.35:                                    # верх — сплошной, кольцами
                while e > .3: add(KR, [('ring', zamk(C + Nn * np.maximum(a - w2 - (bb - e), 0)[:, None]), W), ('ring', zamk(C + Nn * np.minimum(b + w2 + (bb - e), 0)[:, None]), W)]); e -= W
                if e > .1: add(KR, [('ring', zamk(C), min(.6, max(.3, 2 * e)))])
            elif h > .45: i = np.linspace(0, M, 113)[:-1].astype(int); sg = np.where(np.arange(112) % 2, 1., -1.); add(KR, [('ring', C[i] + Nn[i] * (sg * h)[:, None], W)])   # внутри — пружинка-зигзаг, на неё ложится верх
        if ZF <= z < uz.DH + 3.4:
            D, kr = dver(z, C, Nn, P)
            if kr is not None: add(KR, solid(kr))
            else: [add(t, [('line', pr(L), W)]) for t, L in D.items()]
    return o
BX, BY = 112., 160.
def bed(P): return P + [BX, BY]
class Net:
    """Без башни: последняя смена головки, дальше башня была бы слишком высокой для мягкого TPU."""
    def part(s, *a): pass
def main(fn):
    with get_context('fork').Pool(4) as p: PL = p.map(plan, range(NU), chunksize=4)
    while not PL[-1]: PL.pop()
    v = [sum(length(q[1]) * q[2] * HL * puti.FLOW * 1.22 / 1000 for k, L in enumerate(PL) if a <= ZZ[k] - HL / 2 < b for t in L for q in L[t]) for a, b in ((0, ZF), (ZF, ZE), (ZE, ZR - .6), (ZR - .6, 999))]; dv = sum(length(q[1]) * q[2] * HL * puti.FLOW * 1.22 / 1000 for k, L in enumerate(PL) if ZF <= ZZ[k] - HL / 2 < uz.DH - .1 for t in L for q in L[t] if q[0] == 'line'); print('граммы: дно %.0f, стены %.0f (из них дверь %.0f), крыша %.0f, шаңырақ %.0f' % (v[0], v[1], dv, v[2], v[3]))
    TWR, LIN = (212., 34.), (190., 15.2); o = Out(CH); tw = Tower(*TWR); need = [set(q) for q in PL]; last = max(k for k in range(1, len(PL)) if ZZ[k] < ZE + 14 and (len(need[k]) > 1 or need[k] != need[k - 1])); G = {}
    o.layer(HL, HL); o.blow(0); first_lines(o, [KR, CH], *LIN); tw.shire(0.); tw.pad(o)
    for k, L in enumerate(PL):
        if k: o.layer(ZZ[k], HL)
        z = ZZ[k]; o.blow(0 if k == 0 else 120 if z < 4 else 200 if z < ZE else 230); od = ([o.T] if o.T in need[k] else []) + [t for t in need[k] if t != o.T]; n = sum(a != b for a, b in zip([o.T] + od, od)); tl = sum(length(q[1]) * q[2] * HL / puti.QMAX for t in od for q in L[t]) + n * 10; o.slow = 1. if tl > 16 else max(.3, tl / 16); i = 0
        if k == 0: o.slow = .72
        if n == 0 and 0 < k <= last: tw.part(o, 0, 1)
        for t in od:
            vy = t != o.T and k > last                                    # шаңырақ: выдавить с запасом и начать с внутренней нити на боку, где не видно
            if t != o.T: change(o, Net() if vy else tw, t, i, n, 1.4 if vy else 0.); i += 1
            Q = [(a, bed(P), w) for a, P, w in L[t]]
            if vy: j = min(range(len(Q)), key=lambda j: np.abs(Q[j][1][:, 0] - BX).max()); o.x, o.y = BX + 50., BY; a, P, w = Q[j]; Q = [Q[j]] + Q[:j] + Q[j + 1:]; print('шаңырақ начат внутри, слой', k)
            while Q:
                j = min(range(len(Q)), key=lambda j: ((Q[j][1] if Q[j][0] == 'ring' else Q[j][1][[0, -1]]) - (o.x, o.y)).__pow__(2).sum(1).min()); a, P, w = Q.pop(j)
                if a == 'ring': i0 = int(((P - (o.x, o.y)) ** 2).sum(1).argmin()); R = np.vstack([roll(P, i0), P[i0:i0 + 1]]); e = np.hypot(*(R[-1] - R[-2])); R[-1] += (R[-2] - R[-1]) * min(.8, .2 / max(e, .01)); o.ext(R, w, 32, wipe=4.)
                else:
                    if ((P[-1] - (o.x, o.y)) ** 2).sum() < ((P[0] - (o.x, o.y)) ** 2).sum(): P = P[::-1]
                    o.ext(P, w, 32, wipe=3. if length(P) > 4 else 0)
    o.retract(); import vremya; finish(o, fn, SLOT, int(o.t)); T, tc = vremya.est(fn); s = sum(T.values()) + 9. * tc + 60; g = finish(o, fn, SLOT, int(s)); print('слоёв %d, верх %.1f мм, смен %d, время %d ч %02d мин, г: чёрный %.0f, красный %.0f, вместе %.0f, МБ %.1f' % (len(PL), ZZ[len(PL) - 1], len(o.chg), s // 3600, s % 3600 // 60, g[CH], g[KR], sum(g), os.path.getsize(fn) / 1e6), {a: round(b / 60) for a, b in T.items()})
if __name__ == '__main__': main(sys.argv[1])
