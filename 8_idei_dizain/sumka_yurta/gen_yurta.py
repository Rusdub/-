"""Сумка-юрта «Қара шаңырақ» из TPU 95A, одной деталью, без опор.
Цветной TPU прозрачный, плотные только чёрный и белый (владелец, 24.12.2026), поэтому за цветом чёрной нити нет — «витраж»:
стенка — тканьё двумя прозрачными нитями, на каждой «камышинке» они сцеплены и нигде не рвутся; чёрный узор лежит на ней снаружи петлями,
начало и конец каждой петли спрятаны за её наружной нитью. python3 gen_yurta.py выход.gcode"""
import sys, os, math, numpy as np, shapely
from shapely.geometry import Polygon, LineString, box, Point
from shapely.ops import unary_union
from multiprocessing import get_context
from scipy.spatial import cKDTree
import uzor as uz, puti
from puti import parts, rings, infill, thin, matched, length, roll, Out, Tower, change, first_lines, finish
W, HL = .42, .3; KISS = .18; N = 140; M = 5760                 # ширина нити, слой, полразноса нитей в сцепке, камышинок, точек по кругу
ZF = .9; ZB = 19.; ZE = 96.; ZR = 156.; ZT = 167.4               # дно, низ пояса, край крыши, низ и верх шаңырақа
CH, KR, SIN, ZEL = 0, 2, 1, 3; C4 = '4' in sys.argv[2:]           # 4 — пояс и дверь красные, верхний аркан синий, треугольники зелёные, обод красный
SLOT = 'slot 1 black TPU 95A, slot 2 blue TPU, slot 3 red TPU 85A, slot 4 green TPU' if C4 else 'slot 1 black TPU, slot 3 transparent red TPU'
def prz(z):
    """Какой цвет идёт внутри стенки на высоте z. Меняется только там, где снаружи сплошь лежит чёрная двойная петля."""
    return KR if not C4 or z < 84 or z > ZR - 5 else SIN if z < ZE + 1.2 else ZEL
KB = .55                                                     # чёрная петля: наружная нить от середины стенки в сцепке; внутренняя на 0,38 ближе
ss = lambda t: np.clip(t, 0, 1) ** 2 * (3 - 2 * np.clip(t, 0, 1))
def osi(z):
    """Полуоси стенки (середина) и скруглённость на высоте z."""
    w = 1 - max(0., 1 - z / 70.) ** 2; t = min(1., max(0., (z - ZE) / (ZR - .6 - ZE))); f = .5 * t + .5 * t * t
    return 90.5 + 4 * w - 29. * f, 37. + 2.5 * w - 12. * f, 2.55 - .3 * f
KA, KH, KN, KF = .9, 4.2, 35, 1.1                                      # корзинное плетение: выпуклость, высота ряда, пар клеток по кругу
KR_ = .2                                                    # на крыше клетки чуть мельче: стенка там и так уходит внутрь
WS, KS = .56, .22                                            # крыша — только две чёрные нити: они шире, слой крепче держится за прошлый
NZ, HZ = 36, 2.7                                              # «молния» на смене цвета: зубцов по кругу, высота зубца
def zubcy(h, H):
    """«Молния»: на расстоянии h от полосы цвета, +1 — цветной зубец, −1 — чёрный. Зубцы к концу шире («ласточкин хвост») — вытянуть нельзя."""
    return np.where(np.abs((np.arange(M) / M * NZ) % 1 - .5) * 2 < .40 + .22 * h / H, 1, -1)
ZV, ZS = 151.5, ZR - 1.35                                           # отсюда красный идёт внутри чёрной крыши к ободу
def korzina(z):
    """Насколько вся стенка выгнута наружу (+) или внутрь (−): клетки в шахматном порядке. У дна, арканов, края крыши и обода стенка ровная."""
    f = lambda x: np.tanh(1.6 * x) / math.tanh(1.6); fz = lambda x: math.tanh(KF * x) / math.tanh(KF); w = min(1., max(0., (z - ZF - .3) / 2.5), 1.) * min(1., max(0., (ZR - 2.5 - z) / 4.))
    for a, b in ((ARK[0][0], ARK[0][1]), (ARK[1][0], ZE + 2.6)): w *= min(1., max(0., a - z, z - b) / 2.5)
    return KA * w * (1 - KR_ * min(1., max(0., (z - ZE - 8) / 8))) * fz(math.sin(math.pi * z / KH)) * f(np.sin(2 * math.pi * KN * np.arange(M) / M))
def vdali(z, P):
    """0 у края окон (там стенка ровная), 1 подальше от них."""
    v = np.ones(M)
    for i, sh in enumerate((P / 4, 0.)):
        if OKNA[i][0] - 7 < z < OK_[i][0] + 7:
            s = np.abs((U * P + sh) % (P / 2) - P / 4); n = np.nonzero(s < OKNA[i][1] + 7)[0]; v[n] = np.minimum(v[n], np.clip((shapely.distance(OK_[i][1], shapely.points(s[n], np.full(len(n), z))) - 2.6) / 3.2, 0, 1))
    return v
def krug(z):
    """Точки середины стенки через равную длину: u=0 — середина двери, дальше вправо. -> точки, нормали, длина"""
    a, b, n = osi(z); t = np.linspace(0, 2 * math.pi, 7201) - math.pi / 2; c, s = np.cos(t), np.sin(t); P = np.c_[a * np.sign(c) * np.abs(c) ** (2 / n), b * np.sign(s) * np.abs(s) ** (2 / n)]
    L = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; q = np.linspace(0, L[-1], M + 1)[:-1]; C = np.c_[np.interp(q, L, P[:, 0]), np.interp(q, L, P[:, 1])]; d = np.roll(C, -6, 0) - np.roll(C, 6, 0); d /= np.hypot(*d.T)[:, None]; n = np.c_[d[:, 1], -d[:, 0]]; return C + n * (korzina(z) * vdali(z, L[-1]))[:, None], n, L[-1]
U = np.arange(M) / M
ARK = ((6.3, 12.0, 1.9), (88.2, 93.9, 1.9))                   # красные арканы: низ, верх, выпуклость
RC = 1.75                                                    # радиус шнура по краю окон
OKNA = ((110.6, 42.4, 7., 1.28, 2.), (131.6, 10.5, 3.5, 1.2, 3.))  # окна-тұмар (треугольники): низ, полуширина, радиус угла, наклон, прямой кусок: два под пальцы и два по бокам под ремешок
def _okno(z0, w, r, k, pr):
    """Край окна (правая половина): точки (по стенке, высота). Верх сходится углом — мостика нет."""
    a = np.linspace(-math.pi / 2, 0, 24); q = [(0., z0)] + [(w - r + r * math.cos(c), z0 + r + r * math.sin(c)) for c in a]; s, z = w, z0 + r
    while s > 0: z += .15; s -= .15 * k * float(ss((z - z0 - r) / pr)); q.append((max(s, 0.), z))
    q = np.array(q); return q[-1, 1], Polygon(np.vstack([q, (q * [-1, 1])[::-1]])).buffer(0)
OK_ = [_okno(*q) for q in OKNA]; ZA = max(q[0] for q in OK_); LN_ = [q[1].boundary for q in OK_]
def do_okon(z, P):
    """Где стенка прервана окном, какой там полутолщины шнур по краю и где перед ним нити стенки сходятся вплотную (0…1)."""
    cut, t, pl = np.zeros(M, bool), np.zeros(M), np.zeros(M)
    for i, (sh, lim, kt) in enumerate(((P / 4, 1.6, 1.), (0., 1.33, .8))):                          # маленькие окна: шнур тоньше, крыша там идёт внутрь быстрее
        s = np.abs((U * P + sh) % (P / 2) - P / 4)
        if OKNA[i][0] - 9 < z < OK_[i][0] + 9:
            n = np.nonzero(s < OKNA[i][1] + 9)[0]; p = shapely.points(s[n], np.full(len(n), z)); d = shapely.distance(p, LN_[i]); d = np.where(shapely.contains(OK_[i][1], p), d, -d); pl[n] = np.maximum(pl[n], ss((d + lim + 1.5) / 1.3)); c = d > -lim; cut[n] |= c; t[n] = np.maximum(t[n], np.where(c, kt * np.minimum(np.sqrt(np.maximum(0, RC ** 2 - d ** 2)), .62 + (1.15, .8)[i] * np.maximum(d + 1.6, 0)), 0))
    return cut, t, pl
def aline(z):
    """Аркан на высоте z: (выпуклость, сдвиг витка) или None"""
    for a, b, h in ARK:
        if a <= z <= b: c, r = (a + b) / 2, (b - a) / 2; return min(h * math.sqrt(max(0., 1 - ((z - c) / (r + .35)) ** 2)), .1 + (z - a), max(0., b - z - .15)), z - c, max(0., min(1., (z - a - .15) / 1.5, (b - z - .15) / 1.5))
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
def ubrat(S, P, mc=3., mk=1.7):
    """Убрать слишком короткие кусочки: чёрные короче mc (TPU мелочь не держит), прозрачные короче mk."""
    S = S.copy()
    for _ in range(3):
        c = np.nonzero(S != np.roll(S, 1))[0]
        if len(c) < 2: break
        l = (np.roll(c, -1) - c) % M * P / M; bad = l < np.where(S[c] < 0, mc, mk)
        for i in np.nonzero(bad)[0]: a, b = c[i], c[(i + 1) % len(c)]; ix = np.arange(a, a + (b - a) % M) % M; S[ix] = -S[ix]
        if not bad.any(): break
    return S
def arkan(z): return any(a <= z <= b for a, b, _ in ARK)
def uzor_steny(z):
    """+1 — прозрачно, −1 — поверх лежит чёрная петля; None — слой одного цвета."""
    s = np.abs((U + .5) % 1 - .5) * 470
    if arkan(z): return None
    if ZE + 4 <= z < ZE + 12: S = np.where(uz.tumar(U, z - ZE - 4) > 0, 1, -1); return S if (S > 0).any() else np.full(M, -1)
    if ZE + 12 <= z < ZV: return None
    S = np.full(M, -1)
    if z >= ZV: return zubcy(ZS - z, 2.25) if z > ZS - 2.25 else S
    for a, b, _ in ARK:
        for h, H in ((a - z, HZ), (z - b, HZ if b < 50 else 2.4)):
            if 0 < h < H: S = zubcy(h, H)
    if ZB <= z < ZB + uz.HB: S = np.where(uz.poyas(U, z - ZB) > 0, 1, -1)
    if z >= uz.DH + 3.6: return S
    return np.where(s < uz.DW - 2., 1, np.where(s < uz.DW + 5., -1, S))                                 # за дверью светло, по бокам от неё тёмная кайма
def vglub(S, P):
    """Сколько мм от каждой точки до границы узора: + внутри чёрного, − внутри прозрачного."""
    c = np.nonzero(S != np.roll(S, 1))[0]
    if not len(c): return -S * 99.
    x = (c - .5) / M; j = np.searchsorted(x, U); d = np.minimum(np.abs(U - x[(j - 1) % len(x)]), np.abs(U - x[j % len(x)])); return -S * np.minimum(d, 1 - d) * P
def plavno(z, S, P):
    """Насколько цветные нити убраны внутрь: 1 под чёрной петлёй; над ней возвращаются за три слоя — слой лежит на прошлом шире. Под петлёй — сразу: иначе петле не на что лечь."""
    k = ss((vglub(S, P) + .45) / .9)
    for d, v in ((1, .67), (2, .33)):
        if z - d * HL > ZF and (T := uzor_steny(z - d * HL)) is not None: k = np.maximum(k, v * ss((vglub(ubrat(T, P), P) + .45) / .9))
    return k
def niti2(k, lens):
    """Две прозрачные нити: k=0 — обычное тканьё, k=1 — подвинуты внутрь под чёрную петлю."""
    return (1 - k) * (KISS + lens) + k * (KB - .76 + .95 * lens), -(1 - k) * (KISS + lens) - k * (KISS + .39 + .75 * lens)
def petli(B, n, S, lens, ds, D=0., z0=None):
    """Чёрные петли на участках S<0: снаружи ровная нить, начало и конец — в середине задней нити. Чёрное по всему кругу — два замкнутых кольца, швы вразброс сзади."""
    if z0 is not None and (S < 0).all():
        r = []
        for q, o in enumerate((.38, 0.)): i = int(len(S) * (.5 + .16 * math.sin(z0 * 7.3 + 2 * q))); P = np.roll(B + n * (KB + .9 * lens - o)[:, None], -i, 0); r.append(('petlya', pr(np.vstack([P, P[:1]])), W))
        return r
    r = []; m = S < 0; L = len(S); st = np.nonzero(m & ~np.roll(m, 1))[0] if not m.all() else np.array([0]); g = int(round(.36 / ds))
    for a in st:
        e = a
        while m[(e + 1) % L] and e - a < L - 1: e += 1
        ix = np.arange(a + g, e - g + 1) % L
        if len(ix) * ds < 1.2: continue
        d = (D[ix] if np.ndim(D) else D) + KB + .9 * lens[ix]; f = B[ix] + n[ix] * d[:, None]; z = (B[ix] + n[ix] * (d - .38)[:, None])[::-1]; h = len(z) // 2
        r.append(('petlya', pr(np.vstack([z[h:], f, z[:h + 1]])), W))
    return r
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
    return prz(z) if z >= ZR - .6 or arkan(z) else CH
DD, R1, R2, POL = 5.25, .8, 2.5, 2.6                          # дверь: вынос от стенки, радиусы у стенки и наружного угла, ширина полки, которой край приварен к стенке
def kraya(z, P, V, ex=0.):
    """Середина боковых краёв двери (слева и справа) от полки к полотну: (вдоль стенки, от стенки). V — где наружная нить стенки, полка лежит на ней."""
    so = ((U + .5) % 1 - .5) * P; i = np.argsort(so); r = []
    for sg in (-1, 1):
        t = np.arange(uz.DW + POL, uz.DW + R1, -.1); d = np.interp(sg * t, so[i], V[i]) + .55 + ex; f = d[-1]; a = np.linspace(-math.pi / 2, -math.pi, 9)[1:]; b = np.linspace(0, math.pi / 2, 15)
        r.append((sg, np.vstack([np.c_[t, d], np.c_[uz.DW + R1 + R1 * np.cos(a), f + R1 + R1 * np.sin(a)], np.c_[uz.DW - R2 + R2 * np.cos(b), DD - R2 + R2 * np.sin(b)]])))
    return r
def na_stenu(C, Nn, P, s, d):
    """(вдоль стенки, от стенки) -> точки на столе"""
    so = ((U + .5) % 1 - .5) * P; i = np.argsort(so); g = lambda q: np.interp(s, so[i], q[i]); return np.c_[g(C[:, 0]) + g(Nn[:, 0]) * d, g(C[:, 1]) + g(Nn[:, 1]) * d]
def os_dveri(z, C, Nn, P, V):
    """Середина всей двери, от полки до полки."""
    (_, l), (_, r) = kraya(z, P, V); t = np.arange(-uz.DW + R2, uz.DW - R2, .5)[1:]; q = np.vstack([l * [-1, 1], np.c_[t, np.full(len(t), DD)], r[::-1]]); return na_stenu(C, Nn, P, q[:, 0], q[:, 1])
def dver(z, C, Nn, P, V, ex=0.):
    """Дверь-карман: ещё одна стенка из двух нитей, спереди, открыта сверху; края — полкой на стенке. -> {цвет: точки}, сплошной край"""
    if z > uz.DH - .1:                                                                                 # край кармана — валик, снизу растёт под 45°
        h = z - uz.DH + .1; r = min(.6 + .95 * (h - .15), .6 + .85 * math.sqrt(max(0., 1 - ((h - 1.8) / 1.95) ** 2))) if h < 1.8 else .6 + .85 * math.sqrt(max(0., 1 - ((h - 1.8) / 1.95) ** 2))
        return None, LineString(os_dveri(z, C, Nn, P, V)).buffer(r).difference(Polygon(C + Nn * (V + .13)[:, None]).buffer(0))
    F0 = uz.DW - R2; s = ((U + .5) % 1 - .5) * P; i = np.nonzero(np.abs(s) < F0)[0]; i = i[np.argsort(s[i])]; s = s[i]; B, n = C[i], Nn[i]; S = np.where(uz.dver(s, z) > 0, 1, -1); S[:3] = S[-3:] = 1
    for v, mn in ((-1, 2.4), (1, 1.7)):                                                                # короче — убрать: мелочь TPU не держит
        c = np.r_[0, np.nonzero(S[1:] != S[:-1])[0] + 1, len(S)]
        for a, b in zip(c[:-1], c[1:]):
            if S[a] == v and (b - a) * P / M < mn and a > 0 and b < len(S): S[a:b] = -v
    x = s[np.nonzero(S[1:] != S[:-1])[0]] + .04; t = np.linspace(-F0, F0, 17); t = t[np.abs(t[:, None] - x[None]).min(1) > 1.2] if len(x) else t; q = np.unique(np.r_[-F0, t, x, F0]); j = np.clip(np.searchsorted(q, s, 'right') - 1, 0, len(q) - 2); l = q[j + 1] - q[j]; g = .42 * np.sin(np.pi * np.clip((s - q[j]) / l, 0, 1)) ** .75 * np.minimum(1, l / 3)
    k = ss((-S * np.abs(s[:, None] - x[None]).min(1) + .45) / .9) if len(x) else np.zeros(len(s)); d1, d2 = niti2(k, g); kr = {}
    for sg, e in kraya(z, P, V, ex):
        T_ = np.gradient(e, axis=0); T_ /= np.hypot(*T_.T)[:, None]; m = np.c_[T_[:, 1], -T_[:, 0]]; kr[sg] = [na_stenu(C, Nn, P, sg * (e + m * o)[:, 0], (e + m * o)[:, 1]) for o in (KISS, -KISS)]
    return {KR: [('ring', zamk(np.vstack([kr[-1][0], B + n * (DD + d1)[:, None], kr[1][0][::-1], kr[1][1], (B + n * (DD + d2)[:, None])[::-1], kr[-1][1][::-1]])), W)], CH: petli(B, n, S, g, P / M, DD)}, None
def kanat(z, C, Nn, P):
    """Шаңырақ — толстый витой аркан: наружный и внутренний край, сколько сплошного."""
    zc, ro = ZR + 5.4, 5.2; up = z > zc; b = ro * math.sqrt(max(0., 1 - ((z - zc) / (ZT - zc + .25)) ** 2)) if up else min(ro, .78 + max(0., z - ZR + .6) * 1.03); f = math.asin(max(-1., min(1., (z - zc) / 6.2))); lp = P / 36; s = U * P; gd = 1.25 * min(1., b / 3.2)
    gr = lambda fi: 1 - np.abs(np.sin(np.pi * (s / lp - 3 * fi / 2 / math.pi))) ** .7
    return b - gd * gr(f), -(b - gd * gr(math.pi - f)), b
def obhod(kus, k):
    """Слой крыши с окнами одним обходом: от заднего окна вперёд по наружным нитям и шнурам, назад по внутренним. Переднее окно сопло не пересекает совсем, заднее — один раз за слой: меньше волосков."""
    H = {1: [], -1: []}
    for u, vid, q in kus: h = 1 if min(u, 1 - u) < .01 or .01 <= u < .49 else -1; H[h].append(((.5 - (0 if u > .99 else u)) if h > 0 else u - .5, vid, q))
    r = []
    for h in ((1, -1), (-1, 1))[k % 2]:
        t = sorted(H[h], key=lambda q: q[0]); nz = []
        for _, vid, q in t:
            if vid == 'shnur': r += [('r1' if a == 'ring' else 'l1', P, w) for a, P, w in q]
            else: f, z = (q[0][::-1], q[1][::-1]) if h > 0 else q; r.append(('l1', pr(np.vstack([f, z[-1:]])), W)); e = f[0] - z[0]; nz.append(('l1', pr(np.vstack([z[::-1], z[:1] + e * .8])), W))
        r += nz[::-1]
    return r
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
    for p in parts(poly.buffer(-2 * w + .14)):
        if p.area > 1.: L = infill(p, w, ang); r += [('line', P, matched(p, L, w, .85, 1.2)) for P in L]
    return r
def pr(P, tol=.022): return np.array(LineString(P).simplify(tol).coords)
def zamk(P, tol=.022):
    q = np.array(Polygon(P).exterior.simplify(tol).coords)[:-1]; return q if len(q) > 3 else P
NL = int(round((ZT - .3) / HL)) + 1; NU = NL; ZZ = np.r_[HL, HL + HL * np.arange(1, NU)]
def plan(k):
    """Слой k: {головка: [(вид, точки, ширина)]}"""
    z = ZZ[k] - HL / 2; o = {}; add = lambda t, q: o.setdefault(t, []).extend(q) if len(q) else None
    C, Nn, P = krug(z)
    if z < ZF:
        b = .85 + .35 * min(1., z / .9); q, f = scepki(ZF + .15, None, P); V = KB + .9 * linza(ZF + .15, q, P, .222 * P / N); d = os_dveri(z, C, Nn, P, V); s = ((U + .5) % 1 - .5) * P; i = np.nonzero(np.abs(s) < uz.DW + POL)[0]; i = i[np.argsort(-s[i])]; poly = Polygon(C + Nn * b).union(Polygon(np.vstack([d, C[i]])).buffer(.62)).buffer(0)
        if k == 0:
            zn = znak(); [add(CH, solid(p)) for p in parts(zn)]
            for p in parts(poly.difference(zn)): add(KR, ploskoe(p, 45) if p.area > 80 else solid(p))
        else: add(KR, ploskoe(poly, (45, -45)[k % 2]))
        return o
    if z < ZT:
        if z < ZS:
            S = uzor_steny(z); S = ubrat(S, P) if S is not None else None; q, f = scepki(z, S, P); A = .222 * P / N; ar = aline(z); lens = linza(z, q, P, A); okn = OKNA[0][0] - RC - 1.8 < z < min(ZV, ZA + RC + 1.8)
            hem = 1.5 * max(0., 1 - abs(z - ZE - 1.9) / 1.6) if not ar else 0.                               # край войлока крыши — валик
            if ZE + 2.8 <= z < ZE + 4: w = (z - ZE - 2.55) / 1.2; lens = (1 - w) * lens + w * linza(z, scepki(z, ubrat(uzor_steny(ZE + 4.15), P), P)[0], P, A)   # перед треугольниками камышинки плавно встают на новые места
            if okn: cut, tw, pl = do_okon(z, P); lens = lens * (1 - pl) + .22 * pl
            else: cut = np.zeros(M, bool)
            kus = []
            def chain(offs):
                """Нити по кругу; где окно — отдельные куски стенки, их порядок — в obhod."""
                if not cut.any(): return [('ring', zamk(C + Nn * d[:, None]), W if ar else WS) for d in offs]
                st = np.nonzero(~cut & np.roll(cut, 1))[0]; en = np.nonzero(~cut & np.roll(cut, -1))[0]
                for a in st: b = en[((en - a) % M).argmin()]; ix = np.arange(a - 3, a + (b - a) % M + 4) % M; kus.append((((a + ((b - a) % M) / 2) / M) % 1, 'nit', (C[ix] + Nn[ix] * offs[0][ix, None], C[ix] + Nn[ix] * offs[1][ix, None])))
                return []
            if S is None:
                t = cvet(z)
                if ar: l0 = linza(z, scepki(z, None, P, False)[0], P, 1.); za = ss((np.abs(((U + .5) % 1 - .5) * P) - uz.DW - POL - .4) / 3.5) if z < uz.DH else 1.; lens = np.maximum(0, ar[2] * za * linza(z, q, P, 1., False) + (1 - ar[2] * za) * l0 - .1) / .9; d1 = KISS + (A + ar[0] * za) * lens; d2 = -KISS - A * lens; add(t, chain((d2 - .38,)))      # третья нить изнутри: жгут держится за стенку всей толщиной
                else: d1 = KS + lens + .12 * min(1., max(0., z - ZV + 2.1) / 1.8); d2 = -KS - lens - .3 * min(1., max(0., z - ZV + 2.1) / 1.8)           # перед «молнией» обода задняя нить заранее уходит внутрь: на неё ляжет красная
                add(t, chain((d1, d2))); V = d1
            else:
                d1, d2 = niti2(plavno(z, S, P), lens); add(prz(z), [('ring', zamk(C + Nn * d[:, None]), W) for d in (d1, d2)]); lh = lens * (1 + hem / A); add(CH, petli(C, Nn, S, lh, P / M, 0., z)); V = np.where(S < 0, KB + .9 * lh, d1)
            if okn:
                t = tw; on = t > .3; st = np.nonzero(on & ~np.roll(on, 1))[0]; en = np.nonzero(on & ~np.roll(on, -1))[0]
                for a in st:
                    b = en[((en - a) % M).argmin()]; ix = np.arange(a, a + (b - a) % M + 1) % M
                    if len(ix) > 4: g = Polygon(np.vstack([C[ix] + Nn[ix] * t[ix, None], (C[ix] - Nn[ix] * t[ix, None])[::-1]])).buffer(0); kus.append((((a + ((b - a) % M) / 2) / M) % 1, 'shnur', [q for p in parts(g) if p.area > .5 for q in solid(p)]))
                if kus: add(CH, obhod(kus, k))
        else:
            a, b, bb = kanat(z, C, Nn, P); w2 = W / 2
            if z < ZR + .6 or z > ZT - 1.35: add(KR, [(v, p, w * .96) for v, p, w in solid(Polygon(C + Nn * a[:, None]).buffer(0).difference(Polygon(C + Nn * b[:, None]).buffer(0)).buffer(-.03).buffer(.03))]); return o     # низ и верх обода сплошные
            add(KR, [('ring', zamk(C + Nn * (a - w2)[:, None]), W), ('ring', zamk(C + Nn * (b + w2)[:, None]), W)])
            e = bb - W; h = bb - 1.25 * min(1., bb / 3.2) - .6 * W
            if z > ZT - 1.35:                                    # верх — сплошной, кольцами
                while e > .3: add(KR, [('ring', zamk(C + Nn * np.maximum(a - w2 - (bb - e), 0)[:, None]), W), ('ring', zamk(C + Nn * np.minimum(b + w2 + (bb - e), 0)[:, None]), W)]); e -= W
                if e > .1: add(KR, [('ring', zamk(C), min(.6, max(.3, 2 * e)))])
            elif h > .45: i = np.linspace(0, M, 113)[:-1].astype(int); sg = np.where(np.arange(112) % 2, 1., -1.); add(KR, [('ring', C[i] + Nn[i] * (sg * h)[:, None], W)])   # внутри — пружинка-зигзаг, на неё ложится верх
        if ZF <= z < uz.DH + 3.4:
            D, kr = dver(z, C, Nn, P, V, .16 if ar and min(z - ARK[0][0], ARK[0][1] - z) < .2 else 0.)
            if kr is not None: add(KR, solid(kr))
            else: [add(t, q) for t, q in D.items() if q]
    return o
BX, BY = 112., 100.
def bed(P): return P + [BX, BY]
class Net:
    """Без башни: последняя смена головки, дальше башня была бы слишком высокой для мягкого TPU."""
    def part(s, *a): pass
def krugom(o, K, put):
    """Чёрные петли одна за другой по кругу; между ними сопло едет не по воздуху, а по верху стенки, с отведённой нитью."""
    n = max(200, int(length(np.vstack([put, put[:1]])) / .5)); L_ = LineString(np.vstack([put, put[:1]])); W_ = shapely.get_coordinates(shapely.line_interpolate_point(L_, np.arange(n) * L_.length / n)); W_ = W_ if Polygon(put).exterior.is_ccw else W_[::-1]; T_ = cKDTree(W_); ug = lambda x, y: math.atan2((y - BY) / 39., (x - BX) / 94.); d0 = [math.hypot(P[0][0] - o.x, P[0][1] - o.y) for _, P, _ in K]; a0 = ug(*K[int(np.argmin(d0))][1][0]); K = sorted(K, key=lambda q: (ug(*q[1][0]) - a0 + 1e-6) % (2 * math.pi))
    for i, (_, P, w) in enumerate(K):
        o.RET = Out.RET                                              # между петлями на стенке отвод короче: TPU меньше ходит туда-сюда под шестернёй
        if i:
            (r0, i0), (r1, i1) = T_.query((o.x, o.y)), T_.query(P[0]); d = (i1 - i0 + n // 2) % n - n // 2
            if r0 < 2.6 and r1 < 2.6:
                o.RET = .6; o.retract(); o.zto(max(o.top, o.zl) + .12)
                for x, y in [W_[(i0 + q) % n] for q in range(int(math.copysign(2, d)), d, int(math.copysign(4, d)))] + [P[0]]: q = math.hypot(x - o.x, y - o.y); o.w('G0 X%.2f Y%.2f%s' % (x, y, o._f(180)), q / 180 + .002); o.x, o.y = x, y
                o.zto(o.zl)
        q = P[0] - P[-1]; R = P.copy(); e = np.hypot(*(R[-1] - R[-2])); R[-1] += (R[-2] - R[-1]) * min(.8, .15 / max(e, .01)); o.ext(R, w, 30, wipe=min(4., max(.8, length(P) / 4 - .4)))
    o.sled(); o.RET = Out.RET; o.retract()
def main(fn):
    puti.QT[KR] = 2.8; puti.TEMP = 235                          # красный 85A мягкий — подавать медленнее; чуть горячее — слои крепче
    with get_context('fork').Pool(4) as p: PL = p.map(plan, range(NU), chunksize=4); print('петель', sum(q[0] == 'petlya' for L in PL for q in L.get(CH, [])), 'на слой до', max(sum(q[0] == 'petlya' for q in L.get(CH, [])) for L in PL))
    while not PL[-1]: PL.pop()
    v = [sum(length(q[1]) * q[2] * HL * puti.FLOW * 1.22 / 1000 for k, L in enumerate(PL) if a <= ZZ[k] - HL / 2 < b for t in L for q in L[t]) for a, b in ((0, ZF), (ZF, ZE), (ZE, ZR - .6), (ZR - .6, 999))]; dv = sum(length(q[1]) * q[2] * HL * puti.FLOW * 1.22 / 1000 for k, L in enumerate(PL) if ZF <= ZZ[k] - HL / 2 < uz.DH - .1 for t in L for q in L[t] if q[0] == 'line'); print('граммы: дно %.0f, стены %.0f (из них дверь %.0f), крыша %.0f, шаңырақ %.0f' % (v[0], v[1], dv, v[2], v[3]))
    TWR, LIN = (225., BY - 8.5), (190., 15.2); o = Out(CH); tw = Tower(*TWR); need = [set(q) for q in PL]; last = max(k for k in range(1, len(PL)) if ZZ[k] < ZE + 14 and (len(need[k]) > 1 or need[k] != need[k - 1])); G = {}
    o.layer(HL, HL); o.blow(0); first_lines(o, [t for t in (SIN, ZEL, KR) if any(t in q for q in need)] + [CH], *LIN); tw.shire(0.); tw.pad(o)
    for k, L in enumerate(PL):
        if k: o.layer(ZZ[k], HL)
        z = ZZ[k]; o.blow(0 if k < 3 else 70 if z < ZE else 90); od = ([o.T] if o.T in need[k] else []) + [t for t in need[k] if t != o.T]; n = sum(a != b for a, b in zip([o.T] + od, od)); tl = sum(length(q[1]) * q[2] * HL / puti.QMAX for t in od for q in L[t]) + n * 10; o.slow = 1. if tl > 16 else max(.3, tl / 16); i = 0
        if k == 0: o.slow = .72
        if n == 0 and 0 < k <= last: tw.part(o, 0, 1)
        for t in od:
            vy = t != o.T and k > last                                    # шаңырақ: выдавить с запасом и начать с внутренней нити на боку, где не видно
            if t != o.T: change(o, Net() if vy else tw, t, i, n, 1.4 if vy else 0.); i += 1
            Q = [(a, bed(P), w) for a, P, w in L[t]]
            if vy: j = min(range(len(Q)), key=lambda j: np.abs(Q[j][1][:, 0] - BX).max()); o.x, o.y = BX + 50., BY; a, P, w = Q[j]; Q = [Q[j]] + Q[:j] + Q[j + 1:]; print('шаңырақ начат внутри, слой', k)
            K = [q for q in Q if q[0] == 'petlya']; Q = [q for q in Q if q[0] != 'petlya']; tyl = np.vstack([bed(q[1]) for q in L.get(CH, []) if q[0] == 'petlya'] or [np.zeros((0, 2))])
            while Q:
                j = 0 if Q[0][0] in ('r1', 'l1') else min(range(len(Q)), key=lambda j: ((Q[j][1] if Q[j][0] == 'ring' else Q[j][1][[0, -1]]) - (o.x, o.y)).__pow__(2).sum(1).min()); a, P, w = Q.pop(j)
                if a in ('ring', 'r1'):
                    e = ((P - (o.x, o.y)) ** 2).sum(1)
                    if t != CH and len(tyl): h = cKDTree(tyl).query(P)[0]; e = e + 1e6 * (h > (.62 if h.min() < .5 else 1.))                    # шов прозрачной нити — за чёрным узором
                    i0 = int(e.argmin()); R = np.vstack([roll(P, i0), P[i0:i0 + 1]]); e = np.hypot(*(R[-1] - R[-2])); R[-1] += (R[-2] - R[-1]) * min(.8, .2 / max(e, .01)); o.ext(R, w, 32, wipe=4.)
                else:
                    if a == 'line' and ((P[-1] - (o.x, o.y)) ** 2).sum() < ((P[0] - (o.x, o.y)) ** 2).sum(): P = P[::-1]
                    o.ext(P, w, 32, wipe=3. if length(P) > 4 else 0)
            if K: krugom(o, K, bed(max(([q[1] for q in L[c] if q[0] == 'ring'] for c in L), key=lambda r: (len(r) > 1, len(r)))[1]))
    o.retract(); import vremya; finish(o, fn, SLOT, int(o.t)); T, tc = vremya.est(fn); s = sum(T.values()) + 9. * tc + 60; g = finish(o, fn, SLOT, int(s)); print('слоёв %d, верх %.1f мм, смен %d, время %d ч %02d мин, г (чёрный, синий, красный, зелёный): %s, вместе %.0f, МБ %.1f' % (len(PL), ZZ[len(PL) - 1], len(o.chg), s // 3600, s % 3600 // 60, ', '.join('%.0f' % x for x in g), sum(g), os.path.getsize(fn) / 1e6), {a: round(b / 60) for a, b in T.items()})
if __name__ == '__main__': main(sys.argv[1])
