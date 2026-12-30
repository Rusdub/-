"""Корпус лампы с листа из десяти (основание и абажур у всех общие, печатаются отдельно): python3 gen.py номер выход.gcode [pla|petg]. Рисунки — figury.py.
Корпус — звёздное плетение (зубцы цветом поля, через 12 слоёв сдвиг на полшага) и такими же зубцами изнутри: гладкой стенки нет, внутри пусто (просьба владельца 27.12.2026), под полкой только рёбрышки в одну нить; контуры — выпуклый гладкий шнур.
Низ у всех одинаковый: дно 1,2 мм, посередине дырка под провод Ø24, три стаканчика под саморезы 4×16 снизу через основание (круг R17,5; сзади место под провод); вокруг дна юбка в один слой 5 мм, срезается.
Патрон: полка с отверстием и гнездо с гибкими усиками наверху, как у четырёх прошлых ламп (../lampy_4/gen_figura.py)."""
import sys, os, math, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); A = sys.argv; sys.argv = ['x', 'y']; sys.path[:0] = [HERE, HERE + '/../lampy_4']
import gen_figura as G, figury
ARKA = "ARKA" in os.environ      # 1.3 стоит без основания: сама выше на его толщину
for n_ in () if ARKA else ("ZF", "ZL", "ZN", "ZP", "ZS"): setattr(G, n_, getattr(G, n_) - G.ZO)      # корпус стоит прямо на столе
VYS = (5.1 if ARKA else 30.) if 'v255' in A else 5. if 'v230' in A else 0.      # корпус 255 мм вместо 225 (владелец, 28.12.2026): рисунок растёт целиком, резьба, гнездо и низ под основание прежние
for n_ in ("ZF", "ZL", "ZN", "ZP", "ZS"): setattr(G, n_, getattr(G, n_) + VYS)
G.ZO = 0.; G.NZ = int(round(G.ZN / G.LH))
from gen_figura import kolca, setka, lin, chasti, LH, W, ZO, ZF, ZP, RH, NZ, RBASE, PI2
from scipy import ndimage as nd
from PIL import Image, ImageDraw
from shapely.geometry import Polygon, Point, LineString, box
from shapely.ops import unary_union
KS = 2; SHAG, GLB, GLM, POL, RELM = 3.4, 2.0, .9, 12, 1.7; KRAI = 1.5; TONKO = 'tonko' in A; TOOL = dict(w=3, b=2, g=2, r=3) if 'dva' in A else dict(w=0, b=1, g=2, r=3); G.PX, G.PY = 120. if A[1:2] == ['2'] else 106., 100.
from gladko import gladko
LEGKO = 'legko' in A
def mak(k):
    """Сколько макушка уходит внутрь за слой: у облегчённых — нарастает, чтобы плечо было круглым, без угла."""
    return min(1.9, .35 * 1.24 ** ((k + .5) * LH - ZF) ** 1 * (1 + .28 * ((k + .5) * LH - ZF) / LH)) if LEGKO else .95
class Fig:
    def karta(s, i):
        d = s.d = figury.FIG[i](); d['gl'] = [q * (1 + VYS / (ZF - ZO - VYS)) for q in d['gl']]; s.M = (ZF - ZO) / (d['niz'] - d['verh']); s.i = 0; WI, HI = 1300 * KS, 1500 * KS; T = lambda P: [tuple(q) for q in np.asarray(P) * KS]
        new = lambda: Image.new('L', (WI, HI), 0); C = np.full((HI, WI), ' ', '<U1'); R = np.zeros((HI, WI), np.float32); ln = np.zeros((HI, WI), bool); s.sil = Polygon(d['sil']).buffer(0)
        def shtr(P, w):
            im = new(); q = ImageDraw.Draw(im); q.line(T(P), fill=255, width=int(w * KS), joint='curve'); e = w * KS / 2
            for x, y in T(P)[::4] + T(P)[-1:]: q.ellipse([x - e, y - e, x + e, y + e], fill=255)
            return np.asarray(im) > 0
        for P, c, h in d['bug']: im = new(); ImageDraw.Draw(im).polygon(T(P), fill=255); m = np.asarray(im) > 0; C[m] = c; R[m] = h; ln |= m
        for P, w, c in d['lin']: m = shtr(P, w); C[m] = c; R[m] = RELM; ln |= m
        px = s.M / KS; kr = lambda m, r: nd.distance_transform_edt(~m) * px <= r                      # щели уже 1,6 мм между линиями закрываются: там оставались огрызки нитей (ваза, фото 27.12.2026)
        zak = nd.distance_transform_edt(kr(ln, .8)) * px > .8; zak |= ln; j = tuple(nd.distance_transform_edt(~ln, return_distances=False, return_indices=True)); nov = zak & ~ln; C[nov] = C[j][nov]; R[nov] = R[j][nov]; ln = zak
        e = np.clip(nd.distance_transform_edt(ln) * px / KRAI, 0, 1); R = nd.gaussian_filter(R * np.sqrt(1 - (1 - e) ** 2), 1.5) * ln      # шнур круглый: к краям сходит на нет, на пологих линиях нет ступенек
        im = new(); ImageDraw.Draw(im).polygon(T(d['sil']), fill=255); vn = np.asarray(im) > 0
        if 'shchel' in d: im = new(); q = ImageDraw.Draw(im); cx, a_, yc, yt = np.array(d['shchel']) * KS; q.rectangle([cx - a_, yc, cx + a_, HI], fill=255); q.ellipse([cx - a_, yt, cx + a_, 2 * yc - yt], fill=255); vn &= np.asarray(im) == 0
        lab, n = nd.label(vn & ~ln); Z = np.full(n + 1, ' ', '<U1')
        for (x, y), c in d['zona'].items():
            j = lab[int(y * KS), int(x * KS)]
            if j: Z[j] = c
            else: print('точка поля на линии', x, y)
        s.nezad = [(int((lab == j).sum() / KS ** 2), *[int(q) for q in np.argwhere(lab == j)[(lab == j).sum() // 2][::-1] / KS]) for j in range(1, n + 1) if Z[j] == ' ' and (lab == j).sum() > 150 * KS ** 2]; F = Z[lab]; C = np.where(ln, C, F); C = C[tuple(nd.distance_transform_edt(C == ' ', return_distances=False, return_indices=True))]
        s.C, s.R = C, R
    def __init__(s, i):
        s.karta(i); C, R, d, HI = s.C, s.R, s.d, 1500 * KS; s.gr = [s.kray(k) for k in range(NZ)]
        for k in range(1, NZ):                                          # наружу бок расходится не положе 45°
            if s.gr[k]: a0, b0 = s.gr[k - 1]; q = (.26 if LEGKO else .5) if (k + .5) * LH < ZF else mak(k); s.gr[k] = min(max(s.gr[k][0], a0 - .29), a0 + q), max(min(s.gr[k][1], b0 + .29), b0 - q)      # и внутрь не положе 59°
        s.dg = {}; y0 = s.sil.bounds[1]                                    # макушка до горлышка — той же стенкой: плетение и шнуры, а не гладкие кольца (лампа 1.7 с печати, 28.12.2026)
        for k in range(NZ):
            if s.gr[k] and (k + .5) * LH >= ZF: y = s.d['niz'] - ((k + .5) * LH - ZO) / s.M; D = max(s.d['gl'][-1] * max(0., (y - y0) / max(1e-6, s.d['verh'] - y0)) ** .35, 6.); s.dg[k] = min(D, s.dg.get(k - 1, 1e9)) if k - 1 not in s.dg else min(s.dg[k - 1], max(D, s.dg[k - 1] - 2 * mak(k)))
        s.kont = {}; s.rel = {}; s.cv = {}; pr = None
        for k in range(NZ):                                              # высота шнура по точкам стенки: наружу не круче 45°
            if s.gr[k] is None: continue
            P, N, c, u, S = s.kont[k] = s.forma(k); y = min(HI - 1, int((d['niz'] - ((k + .5) * LH - ZO) / s.M) * KS)); t = R[y][c] * (k >= KD); h = np.zeros(len(P)); cv = C[y][c]
            if pr is not None:
                P0, h0, u0 = pr; f = u / S; q = np.c_[np.interp(f, u0, P0[:, 0], period=1), np.interp(f, u0, P0[:, 1], period=1)]; ro = np.clip(.3 - ((P - q) * N).sum(1), .08, .3); p = nd.maximum_filter1d(np.interp(f, u0, h0, period=1), 5, mode='wrap'); h = np.where(p > .01, p + ro, .02)
            h = np.where(t > 0, np.maximum(np.minimum(h, t), .02), 0); s.rel[k] = h; pr = (P, h, u / S); s.cv[k] = cv
        s.plavno(); s.svod_(); s.NZub = int(round(np.mean([s.kont[k][4] for k in s.kont if (k + .5) * LH < ZF]) / SHAG)); s.svod = np.zeros(NZ); s.op = {}; s.opora_()
    def plavno(s, st=.22):
        """Лежачие контуры без полочек (лампа 1.7 с печати, 28.12.2026): между соседними слоями шнур меняет высоту не больше st и вверх, и вниз, а не только снизу."""
        K = sorted(s.rel); R = [s.rel[k] for k in K]; gladko([s.kont[k][0] for k in K], R, st); s.rel.update(zip(K, R))
    def opora_(s, st=.25, most=17):
        """Шнур опирается на то, что напечатано ниже («Домбра» с печати, 29.12.2026: края шнура висели над впадинами плетения и расходились петлями).
        nar[k] — наружная грань шнура, может быть глубже стенки: от плетения растёт не больше st за слой, мостиком — только через впадину до 3,4 мм с опорой с обеих сторон."""
        s.nar = {}; pr = None; niz = -GLB + 2 * W + .2
        for k in sorted(s.rel):
            P, N, c, u, S = s.kont[k]; h = s.rel[k]; pol = h > 0; g = nd.gaussian_filter1d(np.where(s.cv[k] == s.d['melko'], GLM, GLB), 6, mode='wrap'); tr = 1 - np.abs(2 * ((u / S * s.NZub + .5 * ((k // POL) % 2)) % 1) - 1); pole = (-g + .13) * (1 - tr); f = u / S; d = h.copy()
            if k < KD: pole = np.zeros(len(P))
            elif pr is not None:
                P0, S0, u0 = pr; q = np.c_[np.interp(f, u0, P0[:, 0], period=1), np.interp(f, u0, P0[:, 1], period=1)]; dv = np.clip(st - ((P - q) * N).sum(1), .03, st)
                a = nd.maximum_filter1d(np.interp(f, u0, S0, period=1), 3, mode='wrap') + dv; a = np.where(pol, a, -9.); a = np.maximum(a, np.where(pol, nd.grey_closing(a, most, mode='wrap'), -9.)); d = np.where(pol, np.minimum(h, a), h)
            s.nar[k] = np.where(pol & (d < niz), niz, d); pr = (P, np.where(pol, np.maximum(d, -1.75), pole), f)      # ровно niz — шнуру там ещё не на что лечь, пока только плетение
    def kray(s, k):
        z = (k + .5) * LH
        y = s.d['niz'] - (z - ZO) / s.M
        if not ZO < z < G.ZL or z >= ZF and y < s.sil.bounds[1] + 1: return None
        b = s.sil.intersection(LineString([(-50, y), (1350, y)])).bounds; return (b[0] - s.d['os']) * s.M, (b[2] - s.d['os']) * s.M
    def forma(s, k):
        a, b = s.gr[k]; z = (k + .5) * LH; D = np.interp((z - ZO) / (ZF - ZO), np.linspace(0, 1, 11), s.d['gl']) if z < ZF else s.dg[k]; n = s.d.get('ugol', 2.5); t = np.linspace(0, PI2, 4001)
        P = np.c_[(a + b) / 2 + (b - a) / 2 * np.sign(np.cos(t)) * np.abs(np.cos(t)) ** (2 / n), D / 2 * np.sign(np.sin(t)) * np.abs(np.sin(t)) ** (2 / n)]; q = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; m = int(round(q[-1] / .2)); u = np.linspace(0, q[-1], m + 1)[:-1]
        P = np.c_[np.interp(u, q, P[:, 0]), np.interp(u, q, P[:, 1])]; T = np.roll(P, -2, 0) - np.roll(P, 2, 0); N = np.c_[T[:, 1], -T[:, 0]]; N /= np.hypot(*N.T)[:, None]; x = (P[:, 0] - (a + b) / 2) * .985 + (a + b) / 2
        return P, N, np.clip((x / s.M + s.d['os']) * KS, 0, s.C.shape[1] - 1).astype(int), u, q[-1]
    def svod_(s):
        """Полка наверху лежит на тонких рёбрах поперёк корпуса через 4,8 мм; каждое ребро растёт от передней и задней стенки навстречу, не положе 45°."""
        K = max(k for k in s.kont if (k + .5) * LH < ZF); s.kp = K - 4; dyr = Point(0, 0).buffer(RH, 24); s.verh = {}; s.reb = {}
        vn = lambda k: Polygon(s.kont[k][0]).buffer(-GLB - W - .9)
        for k in range(s.kp, K + 1): s.verh[k] = vn(k).difference(dyr)
        x0, _, x1, _ = vn(s.kp).bounds; n = max(2, int(math.ceil((x1 - x0) / 4.8))); X = x0 + (x1 - x0) * np.arange(1, n) / n; s.rx = X
        for k in range(s.kp - 1, -1, -1):
            q = vn(k); o = []
            for x in X:
                g = .29 * (s.kp - 1 - k) + (math.sqrt(max(0., (RH + .6) ** 2 - x * x)) if abs(x) < RH + .6 else 0.)
                for l in lin(LineString([(x, -90), (x, 90)]).intersection(q)):
                    a, b = sorted(l[:, 1]); a, b = a - .9, b + .9
                    if g < .3: o.append(np.array([(x, a), (x, b)])); continue
                    if a < -g - .8: o.append(np.array([(x, a), (x, -g)]))
                    if b > g + .8: o.append(np.array([(x, g), (x, b)]))
            if not o: break
            s.reb[k] = o
F = None
def vnutri(P, N, h, g, u, S, n, k):
    """Зубцы изнутри: наружной вершиной касаются впадины наружных зубцов."""
    f = (u / S * n + .5 * ((k // POL) % 2)) % 1; tr = 1 - np.abs(2 * f - 1); w = np.where(h > 0, -GLB, -g) - W * .5 + .13 - .3; q = P + N * (w + (-GLB - W / 2 - 1.4 - w) * tr)[:, None]; return np.vstack([q, q[:1]])
def zub(P, N, h, cv, g, u, S, n, k, pol_=None, dd=None):
    """Плетение одного слоя: куски (цвет, точки). На шнуре нить идёт вперёд-назад-вперёд и опирается на зубцы сзади."""
    m = len(P); f = (u / S * n + .5 * ((k // POL) % 2)) % 1; tr = 1 - np.abs(2 * f - 1); pol = h > 0; h = h if dd is None else dd; v = np.where(pol, np.maximum(h - 2 * W, -GLB + .3), 0.) - W / 2; w = np.where(pol, -GLB, -g) - W * .5 + .13
    if LEGKO: v, w = F.vz[k], F.wz[k]
    q = P + N * (w + (v - w) * tr)[:, None]; o = []
    b = np.flatnonzero((pol != np.roll(pol, 1)) | (cv != np.roll(cv, 1)))
    if not len(b): return [(cv[0], np.vstack([q, q[:1]]))]
    R = [[int(s), int((e - s) % m) or m] for s, e in zip(b, np.roll(b, -1))]
    for (s, e) in R:
        i = (s + np.arange(e + 1)) % m; c = cv[s]
        if pol[s]:
            if e < 4: o.append([cv[s - 1], q[i]]); continue
            if pol_ is not None and c == 'g' and np.abs(pol_[1][i[:-1]] - pol_[2][i[:-1]]).mean() > .085 and e > 20:      # лежачий контур: снаружи две нити по 0,15 вместо одной 0,3
                j = i[:-1]
                for a_, d in (('niz', pol_[1][j]), ('verh', pol_[2][j])): pol_[0].append((a_, np.vstack([P[j] + N[j] * (d - W / 2)[:, None], (P[j] + N[j] * (d - 1.5 * W)[:, None])[::-1]]), W))
                o.append([c, q[i]]); continue
            j = i[:-1]
            if dd is not None:
                q_ = np.flatnonzero(F.fr[k][j] if LEGKO else h[j] > -GLB + 2 * W + .2 + 1e-9)
                if len(q_) < 4: o.append([c, q[i]]); continue
                j = j[q_[0]:q_[-1] + 1]; d = h[j]; o.append([c, np.vstack([q[i], (P[j] + N[j] * (d - W / 2)[:, None])[::-1], P[j] + N[j] * (d - 1.5 * W)[:, None], q[i][-1:]])]); continue
            d = h[j]; L_ = np.vstack([q[i], (P[j] + N[j] * (d - W / 2)[:, None])[::-1], P[j] + N[j] * (d - 1.5 * W)[:, None], q[i][-1:]])      # начало и конец нити в глубине, наружная — в середине хода
        else:
            L_ = q[i]
            if e < 5: c = cv[s - 1]
        o.append([c, L_])
    r = []
    for c, L_ in o:                                                      # соседние куски одного цвета — одной нитью
        if r and r[-1][0] == c: r[-1][1] = np.vstack([r[-1][1], L_])
        else: r.append([c, L_])
    if len(r) > 1 and r[0][0] == r[-1][0]: r[0][1] = np.vstack([r[-1][1], r[0][1]]); r.pop()
    return r
SAM = [(17.5 * math.cos(q), 17.5 * math.sin(q)) for q in np.radians((30, 150, 270))]; DYR = unary_union([Point(q).buffer(1.6, 24) for q in SAM]); KD, KB = 4, 47      # саморезы: дно, верх стаканчиков
KAIMA = 6. if 'kaima' in A else 0.; KD = 7 if KAIMA else KD; RST = 6.2 if KAIMA else 4.7; PLOSH = unary_union([Point(q).buffer(10., 48).union(LineString([q, (q[0], q[1] + math.copysign(60, q[1]))]).buffer(8., cap_style=2)) for q in SAM])      # вместо сплошного дна кайма и площадки под саморезы, усиленные (владелец, 28.12.2026)
def kolco(r0, r1):
    """Кольца ровно по ширине, без лишнего."""
    n = max(1, round((r1 - r0) / W)); w = (r1 - r0) / n; t = np.linspace(0, PI2, 145)[:-1]; return [('ring', np.c_[(r1 - (j + .5) * w) * np.cos(t), (r1 - (j + .5) * w) * np.sin(t)], w) for j in range(n)]
def makushka(k, z):
    """Круглая макушка вокруг гнезда — от полки до верха силуэта, цвет поля под ней."""
    y = F.d['verh'] - (z - ZF) / F.M; o = {}; s = F.sil.intersection(LineString([(-50, y), (1350, y)]))
    if s.is_empty: return o
    a, _, b, _ = s.bounds; y0 = F.sil.bounds[1]; q = math.sqrt(max(0., (y - y0) / (F.d['verh'] - y0))); D = max(F.d['gl'][-1] * q ** .7, 6.); t = np.linspace(0, PI2, 200); X = lambda v: (v - F.d['os']) * F.M
    p = Polygon(np.c_[X((a + b) / 2) + (b - a) / 2 * F.M * np.cos(t), D / 2 * np.sin(t)]).buffer(0).intersection(Polygon(F.kont[max(F.kont)][0]).buffer(0)).difference(Point(0, 0).buffer(20.4, 64)); c = F.C[int((F.d['verh'] + 14) * KS)]; xs = np.arange(int(a), int(b) + 1); cc = c[xs * KS]; i = 0
    while i < len(xs):
        j = i
        while j < len(xs) and cc[j] == cc[i]: j += 1
        if j - i > 3: o.setdefault(TOOL[cc[i]], []).extend(kolca(p.intersection(box(X(xs[i]), -80, X(xs[j - 1] + 1), 80)), 60))
        i = j
    return o
def length_(l): return float(np.hypot(*np.diff(l, axis=0).T).sum())
def shtrih(g, j):
    """Сплошной слой полки: первый — поперёк рёбер, дальше через один."""
    return [('l', l, W) for d in np.arange(-90, 90, W) for l in lin(LineString([(-120, d), (120, d)] if j % 2 == 0 else [(d, -120), (d, 120)]).intersection(g))]
# legko: 30.12.2026, просьба владельца «уменьшить вес и время»: без второй нити внутри; жёлтый заходит за золотой контур изнутри, рёбрышки и полка достают до самой стенки
def glubina():
    """Одна нить без внутренней: мелкие зубцы к лежачему контуру углубляются заранее, по 0,25 мм за слой, иначе нить под шнуром ложилась мимо нижней. Сам шнур не трогать: сдвинутый начинается рваным."""
    n = 3000; f = np.arange(n) / n; K = sorted(F.kont); D = np.zeros((len(K), n)); F.vz, F.wz, F.fr = {}, {}, {}
    for i, k in enumerate(K):
        u, S = F.kont[k][3:5]; pol = F.rel[k] > 0; g = nd.gaussian_filter1d(np.where(F.cv[k] == F.d['melko'], GLM, GLB), 6, mode='wrap'); h = F.nar.get(k, F.rel[k]); m = len(h)
        v = np.where(pol, np.maximum(h - 2 * W, -GLB + .3), 0.); fr = pol & (h > -GLB + 2 * W + .2 + 1e-9)
        F.vz[k] = v - W / 2; F.fr[k] = fr; D[i] = np.interp(f, u / S, np.where(pol, -GLB, -g) - W * .5 + .13, period=1)
    for i in range(1, len(K)): D[i] = np.minimum(D[i], D[i - 1] + .25)
    for i in range(len(K) - 2, -1, -1): D[i] = np.minimum(D[i], D[i + 1] + .25)
    F.wz = {k: np.interp(F.kont[k][3] / F.kont[k][4], f, D[i], period=1) for i, k in enumerate(K)}
def zubec(P, N, h, g, u, S, n, k, vn=0.):
    f = (u / S * n + .5 * ((k // POL) % 2)) % 1; tr = 1 - np.abs(2 * f - 1); v, w = F.vz[k], F.wz[k]; return P + N * (w + (v - w) * tr - vn)[:, None]
def nahlest(O, P, N, h, cv, g, u, S, k, dl=25):
    """Каждый кусок второго цвета продолжается на 5 мм за соседним контуром, вплотную изнутри: стык цветов держится боком, а не торцом."""
    y = np.array([TOOL[c] == 3 for c in cv]); m = len(y)
    if y.all() or not y.any(): return
    q = zubec(P, N, F.nar[k], g, u, S, F.NZub, k); e = zubec(P, N, F.nar[k], g, u, S, F.NZub, k, W * .95); b = np.flatnonzero(y != np.roll(y, 1)); z_ = [(int(a), int((c - a) % m)) for a, c in zip(b, np.roll(b, -1)) if not y[a]]
    for a, n in z_:
        d = min(dl, n // 2 - 1)
        if d < 4: continue
        for i, H_ in ((a, e[(a + np.arange(1, d)) % m]), ((a + n) % m, e[(a + n - np.arange(1, d)) % m])):
            best = min(((np.hypot(*(x[1][j] - q[i])), t, j) for t, x in enumerate(O[3]) for j in (0, -1) if x[0] == 'l'), default=(9, 0, 0))
            if best[0] < .7: x = O[3][best[1]]; O[3][best[1]] = ('l', np.vstack([x[1], H_]) if best[2] == -1 else np.vstack([H_[::-1], x[1]]), x[2])
def rebra(k, pl):
    """Рёбрышки под полкой: от самой стенки навстречу друг другу, не положе 45°."""
    o = []; X = F.rx
    for x in X:
        g = .29 * (F.kp - 1 - k) + (math.sqrt(max(0., (RH + .6) ** 2 - x * x)) if abs(x) < RH + .6 else 0.)
        for l in lin(LineString([(x, -90), (x, 90)]).intersection(pl)):
            a, b = sorted(l[:, 1])
            if g < .3: o.append(np.array([(x, a), (x, b)])); continue
            if a < -g - .5: o.append(np.array([(x, a), (x, -g)]))
            if b > g + .5: o.append(np.array([(x, g), (x, b)]))
    return o
def plan(k):
    z = (k + .5) * LH
    if z >= ZF:
        G.F = F; O = ORIG(k); r = 20.4; r0 = RH if z < G.ZS else G.RT
        if z >= G.ZL: return O                                          # горлышко с резьбой целиком из gen_figura.py
        O[2] = kolco(r0, r) + [x for x in O[2] if x[0] == 'l']
        if k not in getattr(F, 'kont', {}): [O[t].extend(v) for t, v in makushka(k, z).items()]; return O
        P, N, c, u, S = F.kont[k]; g = nd.gaussian_filter1d(np.where(F.cv[k] == F.d['melko'], GLM, GLB), 6, mode='wrap'); sh = Point(0, 0).buffer(r + W / 2 - .05, 64)
        for t, L_ in zub(P, N, F.rel[k], F.cv[k], g, u, S, F.NZub, k, None, F.nar.get(k)): O[TOOL[t]] += [('l', l, W) for l in lin(LineString(L_).difference(sh)) if length_(l) > .8]
        vn = max(chasti(Polygon(zubec(P, N, F.nar[k], g, u, S, F.NZub, k)).buffer(0).buffer(-.42)), key=lambda p: p.area) if LEGKO else Polygon(P - N * (np.where(F.rel[k] > 0, GLB, g) + .33)[:, None]).buffer(0)
        O[2] += kolca(vn.difference(Point(0, 0).buffer(r - .02, 64)), 60); return O
    P, N, c, u, S = F.kont[k]; g = np.where(F.cv[k] == F.d['melko'], GLM, GLB); g = nd.gaussian_filter1d(g, 6, mode='wrap'); O = {t: [] for t in range(4)}; LEGKO and k >= KD or O[2].append(('ring', vnutri(P, N, F.rel[k], g, u, S, F.NZub, k)[:-1], W))
    h = F.rel[k]; f = u / S; sos = lambda j: np.interp(f, F.kont[j][3] / F.kont[j][4], F.rel[j], period=1) if j in F.rel else h; hn, hv = (np.where(h > 0, np.maximum(h + .25 * (sos(j) - h), .02), 0) for j in (k - 1, k + 1)); pol = []
    for t, L_ in zub(P, N, h, F.cv[k], g, u, S, F.NZub, k, (pol, hn, hv) if TONKO and k > KD else None, F.nar[k]): O[TOOL[t]].append(('l', L_, .5 + .1 * min(1., max(0., (z - ZF + 16) / 4)) if LEGKO and k >= KD else W))
    if LEGKO and k >= KD:
        nahlest(O, P, N, h, F.cv[k], g, u, S, k); pl = Polygon(zubec(P, N, F.nar[k], g, u, S, F.NZub, k)).buffer(0)
        if k in F.verh: v = max(chasti(pl.buffer(-.42)), key=lambda p: p.area).difference(Point(0, 0).buffer(RH, 24)); return {t: q for t, q in {**O, 2: O[2] + (shtrih(v, 0) if k == F.kp else kolca(v, 1) + shtrih(v.buffer(-.6 * W), k - F.kp))}.items() if q}
        if k < F.kp: O[2] += [('l', L_, .48) for L_ in rebra(k, pl.buffer(-.15))]
    O[2] += pol
    if k == 0: q = Polygon(P).buffer(.02); O[2] += [('ring', np.array(max(chasti(q.buffer(W * (j + .55), join_style=1)), key=lambda p: p.area).exterior.coords)[:-1], W) for j in range(10, -1, -1)]
    if k < KD: d = Polygon(P - N * (W + .02)).buffer(0).difference(Point(0, 0).buffer(12, 48)).difference(DYR); d = d.intersection(d.difference(d.buffer(-KAIMA)).union(PLOSH)).buffer(-.6).buffer(.6) if KAIMA else d; return {2: (O[2][1:] if k == 0 else []) + kolca(Polygon(P).buffer(0), 1) + kolca(d, 2) + setka(d.buffer(-1.85 * W), k, W)}
    if k < KB: O[2] += [x for p in SAM for x in kolca(Point(p).buffer(RST, 32).difference(Point(p).buffer(1.6, 24)), 10 if KAIMA else 4)]
    if k in F.verh: O[2] += shtrih(F.verh[k].buffer(.5).difference(Point(0, 0).buffer(RH, 24)), 0) if k == F.kp else kolca(F.verh[k], 1) + shtrih(F.verh[k].buffer(-.85 * W), k - F.kp)
    if not LEGKO: O[2] += [('l', L_, .48) for L_ in F.reb.get(k, ())]
    return O
ORIG = G.plan
def sdelat(i):
    global F; F = Fig(i); return F
if __name__ == '__main__':
    i = int(A[1])
    if 'petg' not in A: G.na_pla()
    if LEGKO: G.VV = (44., 48.)
    F = sdelat(i); LEGKO and glubina(); print('поля без цвета (номер, площадь):', F.nezad); G.plan = plan; G.Fig = lambda _: F; G.r.IMYA[0] = F.d['imya']; G.golova.HEAD = G.golova.HEAD.replace('table lamp body', 'star weave lamp'); G.main(0, A[2])
