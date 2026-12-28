"""Низ лампы на печать: python3 gen_figura.py номер(0..3) выход.gcode [pla]. PETG 240/80 или шёлк PLA 225/60, 4 головки.
Основание звёздным плетением; фигура: два внутренних круга золотом (каркас), снаружи цветные куски с полосками и выпуклый золотой шнур; сверху стаканчик под мини-патрон E14 (Ø26–30).
Провод: из стаканчика вниз сквозь пустую фигуру, под основанием канавка назад."""
import sys, os, math, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); SU = HERE + '/../../8_idei_dizain/'; sys.path[:0] = [HERE, SU + 'sumka_shelkunchik', SU + 'sumka_yurta']
A_ = sys.argv; sys.argv = ['x']
import golova, puti, risunki as r
from puti import Out, change, first_lines, finish, length
from shapely.geometry import Polygon, LineString, Point, box
from shapely.ops import unary_union
from shapely import affinity
from scipy import ndimage as nd
from multiprocessing import get_context
golova.HEAD = golova.HEAD.replace('bead weave (sumka shelkunchik)', 'table lamp body')
puti.TEMP, puti.IDLE, puti.BED, puti.QMAX, puti.FLOW, puti.PA = 240, 205, 80, 8., 1., .0325
BASH = (16., 18., 4., 60.)                                               # башня: ширина, глубина, на сколько шире у стола, до какой высоты сужается (была 20×24 + 9 до 130 мм: лишний пластик, заметил владелец 27.12.2026)
PLA = False; VV = (34., 48.)                                                          # мм/с: цветные нити, каркас
def na_pla(t=225):
    """Шёлк CC3D: 195–225° (список владельца 16.12), PA .025, обдув сильнее."""
    global PLA; PLA = True; puti.TEMP, puti.IDLE, puti.BED, puti.QMAX, puti.PA = t, 185, 60, 7., .025
    golova.HEAD = golova.HEAD.replace('ADVANCE=0.0325', 'ADVANCE=0.025').replace('PETG;PETG;PETG;PETG', 'PLA;PLA;PLA;PLA'); golova.TAIL = golova.TAIL.replace('PETG;PETG;PETG;PETG', 'PLA;PLA;PLA;PLA')
import rezba
LH, W = .3, .45; PI2 = 2 * math.pi; V5 = 5.1 if 'V255' in os.environ else 0.; ZO, ZF, ZL, ZN = 24.9, 230.1 + V5, 238.2 + V5, 249.9 + V5; M = (ZF - ZO) / 700.; YV, YN = 95., 795.
XC = [222, 263, 277, 266]; N_ = [2.5, 2.7, 2.5, 4.5]; RBASE = 60.; PX, PY = 86., 92.                # середина рисунка, угловатость, радиус основания, место на столе
GL = [[56, 60, 72, 82, 86, 84, 78, 70, 62, 50, 44], [60, 66, 74, 80, 88, 84, 78, 72, 66, 60, 46], [54, 70, 78, 74, 68, 66, 70, 74, 70, 50, 46], [54, 62, 66, 68, 68, 66, 64, 62, 60, 52, 47]]
SLOT = [dict(g=2, r=3, b=1, w=0)] * 3 + [dict(g=2, r=3, k=1, z=0)]; NZ = int(round(ZN / LH)); TG = 2
RT, RIB, RH = 15.5, 12.8, 5.5; ZP = 231.3 + V5; ZS = 233.1 + V5                    # гнездо: внутри, рёбра, дырка под провод; низ и верх полки
def chasti(g, a=.1): return [p for p in getattr(g, 'geoms', [g]) if p.geom_type == 'Polygon' and p.area > a]
def lin(g): return [np.array(s.coords) for s in getattr(g, 'geoms', [g]) if s.geom_type == 'LineString' and s.length > .5]
class Fig:
    def __init__(s, i):
        s.i = i; m, R, C, lab = r.karta(i); K = r.K; s.sil = Polygon(r.MOD[i]()[0]).buffer(0); s.C = C; px = M / K
        zak = nd.distance_transform_edt(nd.distance_transform_edt(~R) * px <= .8) * px > .8; nov = zak & m & ~R; j_ = tuple(nd.distance_transform_edt(~R, return_distances=False, return_indices=True)); C[nov] = C[j_][nov]; R = R | nov      # щели уже 1,6 мм между линиями закрыты
        ds = nd.distance_transform_edt(R) * px; vs = np.minimum(1.2, np.sqrt(np.maximum(0, 1.8 * ds))) * R; dc = nd.distance_transform_edt(~R & m) * px; u = (lab * 2.399) % math.pi; Y, X = np.mgrid[:m.shape[0], :m.shape[1]] * px
        rel = nd.gaussian_filter(vs + .26 * np.sin(PI2 / 2.4 * (X * np.cos(u) + Y * np.sin(u))) * ~R * np.clip(dc / 1.5, 0, 1) + np.minimum(dc, 6) * .1 * ~R, 1.5)
        yy = np.arange(int(YV * K), int(YN * K)); xr = np.array([(q[0], q[-1]) if len(q := np.flatnonzero(m[y])) else (0, 0) for y in yy], float) * px; sl = np.zeros(m.shape[0])
        d = int(3 / px); xs = np.c_[nd.gaussian_filter1d(xr[:, 0], d / 3), nd.gaussian_filter1d(xr[:, 1], d / 3)]; sl[yy] = np.maximum(0, np.maximum(-np.gradient(xs[:, 0]), np.gradient(xs[:, 1])) * -1) / px
        for y in range(int(YN * K) - 2, int(YV * K), -1): rel[y] = np.minimum(rel[y], rel[y + 1] + np.clip(1.1 - sl[y], .2, .8) * px)      # снизу вверх рельеф растёт полого, нити не висят
        for y in range(int(YV * K) + 1, int(YN * K)): rel[y] = np.minimum(rel[y], rel[y - 1] + .73 * px)      # и сверху вниз: линии без полочек (владелец, 28.12.2026)
        if i == 2:                                                       # баран: низ рогов не положе 45°, без опор
            q = []; ys = np.arange(300., 560., 1.)
            for y in ys: b = s.sil.intersection(LineString([(-50, y), (650, y)])).bounds; q.append((b[0], b[2]))
            q = np.array(q)
            for j in range(1, len(q)): q[j, 0] = min(q[j, 0], q[j - 1, 0] + .8); q[j, 1] = max(q[j, 1], q[j - 1, 1] - .8)
            s.sil = s.sil.union(Polygon(np.r_[np.c_[q[:, 0], ys], np.c_[q[::-1, 1], ys[::-1]]]).buffer(0)).buffer(.01)
        n_ = nd.distance_transform_edt(C == ' ', return_distances=False, return_indices=True); s.C = C[tuple(n_)]
        s.rel = rel; s.K = K; s.svod = np.zeros(NZ)
        gr = np.zeros((NZ, 3))                                          # полуширины фигуры по слоям: свод к гнезду растёт внутрь с учётом наклона самой стенки
        for k in range(NZ):
            z = (k + .5) * LH
            if ZO < z < ZF:
                q = [(a, b) for a, b in s.otr(z)[0] if a < 0 < b]
                if q: gr[k] = -q[0][0] * M, q[0][1] * M, np.interp((z - ZO) / (ZF - ZO), np.linspace(0, 1, 11), GL[i]) / 2
        ub = np.clip(np.r_[gr[:-1] - gr[1:], np.zeros((1, 3))].max(1), 0, .2); st = np.clip(.27 - ub, .08, .27); kv = int(ZF / LH) - 1; nado = gr[int(ZP / LH) - 5 if ZP < ZF else kv].min()
        k0 = kv
        while st[k0:kv].sum() < nado - 1.0: k0 -= 1
        s.svod[k0:int(ZF / LH) + 1] = np.cumsum(st[k0:int(ZF / LH) + 1]); s.k0 = k0; s.op = {}
        s.mat = {}; s.dob = {}                                           # внутренний скос: каждый слой лежит на прошлом, где стенка уходит внутрь
        if i in (1, 2):
            m_ = None; kp = int(ZF / LH) - 5; s.svod[:] = 0; s.svod[kp:] = 99.; dyr = Point(0, 0).buffer(RH, 24)       # верхние 1,5 мм сплошные, ниже свод 38° от вертикали
            for k in range(kp, int(ZO / LH), -1):
                q = srez(s, (k + .5) * LH); t = s.svod[k]; B = q.difference(q.buffer(-1.8)) if k < kp else q.difference(dyr)
                m_ = B if m_ is None else unary_union([B, m_.buffer(-.24).intersection(q)])
                e_ = m_.difference(B).buffer(-.03).buffer(.03); e_ = unary_union([p for p in chasti(e_, .25)]); m_ = unary_union([B, e_.buffer(.02)])
                s.mat[k] = m_; e_ = unary_union([e_, e_.buffer(-.05).buffer(.27)]).intersection(q).difference(B); s.dob[k] = chasti(e_.buffer(-.12).buffer(.12), .4)
        if i == 1:                                                       # беркут: опора под клюв, стоит на груди
            zona = box(34, -40, 80, 40); q = {k: srez(s, (k + .5) * LH) for k in range(KL(330), KL(638) + 2)}; S = Polygon()
            for k in range(KL(638), KL(330), -1):
                S = unary_union([S, q[k + 1].difference(q[k].buffer(.4)).intersection(zona).buffer(-.15).buffer(1.5)]).difference(q[k].buffer(.3)); S = unary_union([p for p in chasti(S.buffer(-.4).buffer(.4), 2.)])
                if k < KL(602): S = S.buffer(2.).buffer(-2.).difference(q[k].buffer(.3))
                if S.is_empty and k < KL(600): break
                s.op[k] = S
    def otr(s, z):
        """Куски силуэта на высоте z, мм от середины."""
        y = YN - (z - ZO) / M; g = s.sil.intersection(LineString([(-50, y), (650, y)])); return sorted((q.bounds[0] - XC[s.i], q.bounds[2] - XC[s.i]) for q in getattr(g, 'geoms', [g]) if q.length > 4) if not g.is_empty else [], y
def kontur(xa, xb, D, n, sh=.5):
    a = (xb - xa) / 2; t = np.linspace(0, PI2, 2400); c, s = np.cos(t), np.sin(t); P = np.c_[(xa + xb) / 2 + a * np.sign(c) * np.abs(c) ** (2 / n), D / 2 * np.sign(s) * np.abs(s) ** (2 / n)]; L = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; N = int(L[-1] / sh); q = np.arange(N) * L[-1] / N; return np.c_[np.interp(q, L, P[:, 0]), np.interp(q, L, P[:, 1])]
def KL(k): return round((ZO + (k * LH - ZO) * (ZF - ZO) / 205.2) / LH)      # слой по корпусу 25 см → слой при нынешней высоте
def klyuv(P, z):
    """Клюв беркута: вперёд голова сужается, толщина 2·h(x)."""
    z = ZO + (z - ZO) * 205.2 / (ZF - ZO)      # числа высот даны для корпуса 25 см
    h = np.interp(P[:, 0], [22, 34, 46, 58, 70], [60, 27, 14, 5.5, 4.5]); h = np.maximum(h, 62 - (z - 130) * 1.) + 150 * max(0., 1 - (z - 130) / 25) ** 2; y = P[:, 1]; q = np.c_[P[:, 0], y / (1 + (np.abs(y) / h) ** 5) ** .2]
    L = np.r_[0, np.cumsum(np.hypot(*np.diff(np.vstack([q, q[:1]]), axis=0).T))]; N = int(L[-1] / .5); t = np.arange(N) * L[-1] / N; q = np.vstack([q, q[:1]]); return np.c_[np.interp(t, L, q[:, 0]), np.interp(t, L, q[:, 1])]
def srez(f, z):
    o = []
    for a, b in f.otr(z)[0]:
        xa, xb = a * M, b * M
        if xb - xa < 3: continue
        P = kontur(xa, xb, min(np.interp((z - ZO) / (ZF - ZO), np.linspace(0, 1, 11), GL[f.i]), xb - xa + 6), N_[f.i], 1.); o.append(Polygon(klyuv(P, z) if f.i == 1 and z > 130 else P).buffer(0))
    return unary_union(o)
def kolca(g, n, w=W):
    o = []
    for k in range(n):
        q = g.buffer(-(k + .5) * w, join_style=2)
        if q.is_empty: break
        for p in chasti(q, .02):
            for e in [p.exterior, *p.interiors]: o.append(('ring', np.array(e.coords)[:-1], w))
    return o
def setka(g, i, sp, w=W):
    a = math.radians(45 if i % 2 else 135); u = np.array((math.cos(a), math.sin(a))); v = np.array((-u[1], u[0])); o = []
    for k, d in enumerate(np.arange(-120, 120, sp)):
        for s in lin(LineString([v * d - u * 130, v * d + u * 130]).intersection(g)): o.append(('l', s, w))
    return o
def zubcy(ra, rb, n, f, cut=None):
    t = (np.arange(2 * n + 1) + f) * math.pi / n; q = np.where(np.arange(2 * n + 1) % 2, ra, rb); P = np.c_[q * np.cos(t), q * np.sin(t)]
    return [('l', s, .5) for s in (lin(LineString(P).difference(cut)) if cut is not None else [P])]
F = None
def plan(k):
    """Слой k: {головка: [(вид, точки, ширина)]}"""
    z = (k + .5) * LH; O = {t: [] for t in range(4)}; G = O[TG]; tz = SLOT[F.i]
    if z < ZO:                                                          # основание
        fs = .9 * (k < 1); e = max(0., 1.5 - z, z - ZO + 1.5); R = RBASE - .8 * e; h = 3.4 - max(0., z - 4.); cut = box(-h, 0, h, 90) if h > 0 else None; hole = Point(0, 0).buffer(20., 48); tv = k < 3 or z > ZO - 1.5; bk = z < .9 or z > ZO - .9
        g = Point(0, 0).buffer(R if bk else R - 1.8, 90).difference(hole); g = g if cut is None else g.difference(cut)
        if tv: G += kolca(g, 2) + setka(g.buffer(-1.85 * W), k, W)
        else: G += kolca(g, 2) + setka(g.buffer(-1.9 * W), k, 3.6 if z < ZO - 5 else 2.4)
        if not bk: G += zubcy(R - 1.75, R - .25, 110, k // 10 % 2, None if cut is None else box(-h - .8, 0, h + .8, 90))
        return O
    if z < ZF:
        X, y = F.otr(z); D = np.interp((z - ZO) / (ZF - ZO), np.linspace(0, 1, 11), GL[F.i]); row = min(F.C.shape[0] - 1, int(y * F.K))
        for a, b in X:
            xa, xb = a * M, b * M
            if xb - xa < 3: continue
            P = kontur(xa, xb, min(D, xb - xa + 6), N_[F.i])
            if F.i == 1 and z > 130: P = klyuv(P, z)
            T = np.roll(P, -1, 0) - np.roll(P, 1, 0); n = np.c_[T[:, 1], -T[:, 0]]; n /= np.hypot(*n.T)[:, None]; ix = np.clip((((P[:, 0] - (xa + xb) / 2) * .985 + (xa + xb) / 2) / M + XC[F.i]) * F.K, a * F.K + XC[F.i] * F.K + 2, b * F.K + XC[F.i] * F.K - 3).astype(int); c = F.C[row, ix]; rel = F.rel[row, ix]
            c = np.where(c == ' ', 'g', c); N = np.maximum(2, np.round((rel + .9) / W)).astype(int); w = (rel + .9) / N; m = len(P); cu = np.flatnonzero(c != np.roll(c, 1))
            for l in ((1.125,) if F.svod[k] > 0 and a < 0 < b else (1.125, 1.575)): G.append(('ring', P - n * l, W))
            for q in range(N.max()):
                Q = P + n * (rel - w * (q + .5))[:, None]; ok = N > q
                if ok.all() and not len(cu): O[tz[c[0]]].append(('ring', Q, float(w.mean()))); continue
                st = np.flatnonzero(ok & (~np.roll(ok, 1) | (c != np.roll(c, 1))))
                for s in st:
                    e = 1
                    while e < m and ok[(s + e) % m] and c[(s + e) % m] == c[s]: e += 1
                    id_ = (s + np.arange(e)) % m
                    if e < 3: continue
                    L = Q[id_]; O[tz[c[s]]].append(('l', L, float(np.clip(w[id_].mean(), .36, .56))))
            # свод внутрь к гнезду
            t = F.svod[k]
            if t > 0 and a < 0 < b:
                q = Polygon(P - n * 1.35).buffer(0)
                if t < 2.3:                                              # свод начинается: внутренняя нить толстеет, потом делится
                    T_ = W + t; nn = max(1, round(T_ / W)); w_ = T_ / nn
                    for j in range(nn):
                        for p in chasti(q.buffer(-w_ * (j + .5), join_style=1)): G.append(('ring', np.array(p.exterior.coords)[:-1], w_))
                else:
                    g = q.difference(unary_union([q.buffer(-W - t, join_style=1).difference(F.mat.get(k, Polygon())) if t < F.svod.max() - .01 else Polygon(), Point(0, 0).buffer(RH, 24)])).buffer(-.05).buffer(.05); tv = z > ZF - 1.3; G += kolca(g, 3) + setka(g.buffer(-2.85 * W), k, W if tv else 3.)
        if F.svod[k] < 2.3:
            for p in F.dob.get(k, ()) if F.svod[k] == 0 else ():
                L_ = kolca(p, 2, .42) + setka(p.buffer(-.82), k, 3.); G += L_ if L_ else [('l', q_, .4) for q_ in puti.thin(p, .4)]
        if k in F.op and not F.op[k].is_empty:
            g = F.op[k]; G += [(a, P, .42) for a, P, w in kolca(g, 1)] + setka(g.buffer(-.4), 0, 2.4, .42)
        return O
    ro = 20.4                                                          # выше ZL — резьба под абажур (rezba.py)
    if z < ZS: g = Point(0, 0).buffer(ro, 64).difference(Point(0, 0).buffer(RH, 24)); G += kolca(g, 60); return O
    if z < ZL: g = Point(0, 0).buffer(ro, 64).difference(Point(0, 0).buffer(RT, 64)); G += kolca(g, 12)
    else: G += rezba.vorot(z - ZL, RT, kolca)
    e = 12.6 + 2.35 * max(0., 1 - (z - ZS) / 5.) + max(0., z - ZN + 2.6) * .85; th = np.linspace(0, 1, 14)      # шесть гибких усиков в одну нить: гнутся к стенке, патрон Ø26–30
    for q in range(6): u = np.radians(60 * q + 30 + 38 * th); rr = RT + .1 + (e - RT - .1) * np.sin(th * math.pi / 2); G.append(('l', np.c_[rr * np.cos(u), rr * np.sin(u)], .42))
    return O
def init(i): global F; F = Fig(i)
def main(i, fn):
    global F; F = Fig(i)
    with get_context('fork').Pool(4) as p: PL = p.map(plan, range(NZ), chunksize=8)
    PL = [{t: v for t, v in L.items() if v} for L in PL]; use = sorted({t for L in PL for t in L}); last = max(k for k, L in enumerate(PL) if len(L) > 1)
    sys.path.insert(0, SU + 'sumka_zemlya'); from puti import Tower
    class Bash(Tower):
        def shire(s, z):
            if not hasattr(s, 'b0'): s.b0 = (s.x, s.y, s.a, s.b)
            e = BASH[2] * max(0., 1 - z / BASH[3]); x, y, a, b = s.b0; s.x, s.y, s.a, s.b = x - e, y - e, a + 2 * e, b + 2 * e
    BASH = globals()['BASH'] if NZ * LH < 150 else (16., 18., 6., 120.)              # высокой — пошире у стола, чтобы не качалась
    o = Out(use[0] if use[0] != TG else use[1]); tw = Bash(238. - BASH[0], 238. - BASH[1], *BASH[:2]); o.layer(LH, LH); o.blow(0); first_lines(o, [t for t in use if t not in (o.T, TG)] + [TG], 150., 236.); tw.shire(0.); tw.pad(o); VH = np.random.default_rng(3).uniform(0, PI2, 40); nv = 0
    for k, L in enumerate(PL):
        z = (k + 1) * LH
        if k: o.layer(z, LH)
        o.blow((0 if k < 1 else 100 if k < 3 else 200 if z < ZF - 25 else 230) if PLA else 0 if k < 2 else 70 if k < 5 else 110 if z < ZF - 25 else 140); od = ([o.T] if o.T in L else []) + [t for t in L if t != o.T]; niz = [any(q[0] == 'niz' for q in PL[i].get(TG, ())) if i < len(PL) else False for i in (k, k + 1)]
        if niz[0]: od = [TG] + [t for t in od if t != TG]                   # половинный слой каркаса кладётся первым, пока соседние цвета ниже
        elif niz[1] and TG in od and len(od) > 1: od = [t for t in od if t != TG] + [TG]
        n = sum(a != b for a, b in zip([o.T] + od, od)); tl = sum(length(q[1]) * q[2] * LH * (.5 if q[0] in ('niz', 'verh') else 1) / puti.QMAX for t in od for q in L[t]) + n * 10; o.slow = 1. if tl > 12 or k == 0 else max(.35, tl / 12); j = 0
        if n == 0 and 0 < k <= last: tw.part(o, 0, 1)
        for t in od:
            v0 = t != o.T
            if v0: change(o, tw, t, j, n); j += 1; nv += 1; vh = np.array([PX, PY]) + 60 * np.array([math.cos(VH[nv % 40]), math.sin(VH[nv % 40])])
            for sl_, zz, hh in (('niz', z - LH / 2, LH / 2), ('verh', z, LH / 2), ('', z, LH)):
                LQ = [q for q in L[t] if (q[0] if q[0] in ('niz', 'verh') else '') == sl_]
                if not LQ: continue
                o.zl, o.h = zz, hh
                Q = [(a, P + (PX, PY), w) for a, P, w in LQ]; E = np.array([[P[0], P[-1]] for a, P, w in Q]); c = vh if v0 else np.array([o.x, o.y]); v0 = False; live = np.ones(len(Q), bool)
                while live.any():
                    d = np.where(live, ((E - c) ** 2).sum(2).min(1), 1e9); q = int(d.argmin()); live[q] = False; a, P, w = Q[q]; v = 20. if k == 0 else VV[0] if t != TG else VV[1]
                    if a == 'ring': i0 = int(((P - c) ** 2).sum(1).argmin()); R = np.vstack([P[i0:], P[:i0 + 1]]); e = np.hypot(*(R[-1] - R[-2])); R[-1] += (R[-2] - R[-1]) * min(.8, .15 / max(e, .01)); R = np.array(LineString(R).simplify(.012).coords); o.ext(R, w, v, wipe=3.)
                    else:
                        if ((P[-1] - c) ** 2).sum() < ((P[0] - c) ** 2).sum(): P = P[::-1]
                        P = np.array(LineString(P).simplify(.012).coords); o.ext(P, w, v, wipe=min(2.5, length(P) / 3) if length(P) > 2 else 0)
                    c = np.array([o.x, o.y])
    o.retract(); sl = ','.join(str(t + 1) for t in use); finish(o, fn, sl, int(o.t)); sys.argv = ['x']; import vremya; T, tc = vremya.est(fn); q = sum(T.values()) + 9. * tc + 60; g = finish(o, fn, sl, int(q)); g = [x * (1.24 if PLA else 1.27) / 1.22 for x in g]
    print('%s: слоёв %d, смен %d, время %d ч %02d мин, г по слотам 1–4: %s, вместе %.0f, МБ %.1f' % (r.IMYA[i], len(PL), len(o.chg), q // 3600, q % 3600 // 60, ', '.join('%.0f' % x for x in g), sum(g), os.path.getsize(fn) / 1e6))
if __name__ == '__main__':
    if 'pla' in A_: na_pla()
    main(int(A_[1]), A_[2])
