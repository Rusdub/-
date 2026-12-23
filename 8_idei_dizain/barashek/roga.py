"""Файл 2: золотой PETG — два рога (намотка: каждый виток нити виден валиком, 14 колец как на картинке) и бубенчики с колечками.
Рог лежит плоской спиной на столе, внутри пустой; стенка — одна нить 0,7 мм, к верху от стенок навстречу друг другу растёт крышка. python3 roga.py → Barashek_2_roga_zoloto_PETG_v2.gcode"""
import math, sys, numpy as np, shapely
from shapely.geometry import Polygon, LineString, Point, box
from shapely.ops import unary_union
from shapely import affinity
import puti as P_; from puti import *; from forma import *
mat('PETG'); T_ = int(3)                                    # головка 4
H1, H, WR = .3, .3, .7                                      # слой; стенка рога — одна нить
PN, AN = 2.2, .55                                           # виток намотки: шаг и высота валика
C7 = math.cos(math.radians(45))
class Rog:
    def __init__(s, side, sdv):
        s.f, s.K, r, sk = rog(side); s.S = np.arange(0., s.K.L + 1e-6, .16); s.r = np.interp(s.S, s.K.s, r); s.zc = C7 * s.r; B = [9.] + [q for q in sk[1:-1]] + [s.K.L]
        rel = np.zeros_like(s.S)                            # витки и кольца
        for a, b in zip(B[:-1], B[1:]):
            m = (s.S >= a) & (s.S < b + (b == B[-1])); x = (s.S[m] - a) / (b - a); n = max(2, round((b - a) / PN)); rel[m] += AN * (np.abs(np.sin(math.pi * n * x)) - .5) + .05 * s.r[m] * np.sin(math.pi * x)
        for b in B[1:-1]: k = np.interp(b, s.S, s.r) / 19.; d = s.S - b; rel -= (.55 + .75 * k) * np.exp(-(d / .8) ** 2); rel += (.25 + .35 * k) * (np.exp(-((d - 1.7) / .8) ** 2) + np.exp(-((d + 1.7) / .8) ** 2))
        end = np.clip((s.K.L - s.S) / 3.2, 0, 1); s.r = np.where(end < 1, s.r * np.sqrt(np.clip(1 - (1 - end) ** 2, 0, 1)), s.r); s.R = np.clip(s.r + rel * np.clip(s.r / 5., .25, 1), 0, None); s.R[s.S < 9.] = np.interp(9.3, s.S, s.r); s.zc = C7 * s.r
        s.p, s.n = s.K.at(s.S); s.sdv = np.array(sdv); s.side = side; f = s.f; s.pol = f.poly([(-25, 0), (25, 0), (25, -20), (-25, -20)]); s.ug = math.degrees(math.atan2(f.n[1], f.n[0])); s.top = float((s.zc + s.R).max())
    def U(s, z, R=None): R = s.R if R is None else R; return np.sqrt(np.clip(R * R - (z - s.zc) ** 2, 0, None)) * (R > np.abs(z - s.zc))
    def sech(s, z):
        """Сечение рога на высоте z от спины: список полигонов в общих координатах."""
        u = s.U(z); ok = u > .3; out = []; i = 0; n = len(u)
        while i < n:
            if not ok[i]: i += 1; continue
            j = i
            while j < n and ok[j]: j += 1
            if j - i > 4: a, b = s.p[i:j], s.n[i:j]; w = u[i:j, None]; g = Polygon(np.vstack([a + b * w, (a - b * w)[::-1]])).buffer(0); out += parts(g)
            i = j
        g = unary_union(out).difference(s.pol) if out else Polygon(); return [p for p in parts(g) if p.area > .25]
    def koren(s, z):
        """Сплошное: язычок, его корень внутри рога и полка по лицу площадки."""
        y, sl = yazyk(z, HRO, ZBR)
        if z > HRO + .01: return Polygon()
        g = unary_union([s.f.poly([(-6, -.02), (6, -.02), (6, 4.4), (-6, 4.4)]), s.f.poly([(-11, 0), (11, 0), (11, 1.9), (-11, 1.9)])])
        if y is not None: g = unary_union([g, Polygon(s.f.xy(np.array(y.exterior.coords))).buffer(.01)])
        if sl is not None: g = g.difference(Polygon(s.f.xy(np.array(sl.exterior.coords))))
        return g
    def kryshka(s, z):
        """Пологий верх: строчки поперёк рога, как намотка; каждый слой заходит внутрь чуть дальше прежнего, последние мм закрываются мостиком."""
        u, u1, v = s.U(z), s.U(z + H), s.U(z + 3 * H); J = np.arange(9.3, s.K.L - .4, .5); f = lambda A: np.interp(J, s.S, A); st = f(s.U(z, s.r) - s.U(z + H, s.r)); uu = f(u) - WR - .16; vv = np.where(f(v) - .3 <= .6, 0., np.minimum(f(v) - .3, uu - .35)); p, n = s.K.at(J); out = []
        for sg in (1, -1):
            cur = []; fl = 0
            for k in range(len(J)):
                full = vv[k] <= .3; a, b = (-uu[k] if full else vv[k], uu[k]); w = b - a
                if uu[k] < .2 or (full and sg < 0) or (not full and st[k] < .4) or s.f.loc(np.array([p[k] + n[k] * sg * a, p[k] + n[k] * sg * b]))[:, 1].min() < .85 and J[k] < 40:
                    if len(cur) > 1: out.append(np.array(cur))
                    cur = []; continue
                q = [p[k] + n[k] * sg * a, p[k] + n[k] * sg * b]; cur += q if fl == 0 else q[::-1]; fl ^= 1
            if len(cur) > 1: out.append(np.array(cur))
        return out
    def sloi(s, o, z, k):
        G = s.sech(z); V = (24, 28, 32) if k == 0 else (48, 60, 60); D = s.sdv; F = s.koren(z); Fb = F.buffer(WR / 2 - .12)
        for p in parts(F):                                  # язычок и корень — сплошные, строчки вдоль тяги
            for P, e in rings(p, .225): i = nach(P, s.K.P[60]); o.ext(np.vstack([roll(P, i), P[i:i + 1]]) + D, .45, 40 if k else 22)
            for q, w in core(p.buffer(-.4), s.ug): o.ext(q + D, w, V[2])
        for g in sorted(G, key=lambda g: -g.area):
            for P, ext in sorted(rings(g, WR / 2), key=lambda q: q[1]):
                i = nach(P, s.K.P[60]); L = LineString(np.vstack([roll(P, i), P[i:i + 1]])); L = L if F.is_empty else L.difference(Fb); L = shapely.line_merge(L) if L.geom_type == 'MultiLineString' else L
                for a in getattr(L, 'geoms', [L]):
                    if a.length > .6: o.ext(np.array(a.coords) + D, WR, V[0], wipe=2.)
            for q in parts(g.difference(g.buffer(-WR / 2).buffer(WR / 2 + .03))):
                if q.area > .3:
                    for M in thin(q, .5): o.ext(M + D, .5, V[1])
        if k < 2:                                           # спина на столе: сплошь, строчки наискось
            u = unary_union(G).buffer(-WR + .06).difference(F.buffer(-.02))
            for q, w in core(u, s.ug + (45 if k else -45), .6, .6): o.ext(q + D, w, V[2])
        else:
            for q in s.kryshka(z): o.ext(q + D, .5, V[2])
def nach(P, c):
    """Начало кольца — там, где ближе к точке c (шов у шерсти, не на виду)."""
    return int(((P - c) ** 2).sum(1).argmin())
def lenta(g):
    """Стенка-полоска: одна нить посередине на всю ширину (шире 0,86 — две рядом). -> [(точки, ширина)]"""
    t = 2 * g.area / g.length; n = 1 if t < .86 else 2; r = []
    if len(g.interiors):
        for i in range(n):
            for P, e in rings(Polygon(g.exterior), t / n * (i + .5)): j = nach(P, np.array([-20., 20.])); r.append((np.vstack([roll(P, j), P[j:j + 1]]), t / n))
        return r
    if n == 1: M = thin(g, t); w = matched(g, M, t, .8, 1.25); return [(q, w) for q in M]
    return [(np.vstack([P, P[:1]]), t / 2) for P, e in rings(g, t / 4)]
class Bub:
    """Бубенчик: полый, 4 прорези с круглым глазком, внутри шарик на ломкой ножке, сверху ушко."""
    R = 12.
    def __init__(s, x, y): s.c = (x, y); s.zc = s.R * math.cos(math.radians(38)); s.z1 = s.zc + s.R * math.cos(math.radians(40)); s.r1 = s.R * math.sin(math.radians(40)); s.z2 = s.z1 + (s.r1 - 2.7) / math.tan(math.radians(50)); s.top = s.z2 + 6.6
    def rad(s, z):
        if z <= s.z1: return math.sqrt(s.R ** 2 - (z - s.zc) ** 2) + max(0., 1.1 - abs(z - s.zc))
        return s.r1 - (z - s.z1) * math.tan(math.radians(50)) if z < s.z2 else 0.
    def sech(s, z):
        r = s.rad(z); a = Polygon()
        if r > 0:
            a = Point(0, 0).buffer(r, 48); a = a if z < H1 + 2.5 * H or r < 3.6 else a.difference(Point(0, 0).buffer(r - .64 / max(.62, math.sqrt(1 - min(1, (z - s.zc) / s.R) ** 2)), 48)); zh = s.zc - 3.2; w = .9 if z < zh else 0.
            if abs(z - zh) < 2.4: w = max(w, math.sqrt(2.4 ** 2 - (z - zh) ** 2))
            if w > .15: a = a.difference(unary_union([box(3.6, -w, 20, w), box(-20, -w, -3.6, w), box(-w, 3.6, w, 20), box(-w, -20, w, -3.6)]))
        h = z - s.z2 + 1.2
        if 0 < h and r < 3.6:                               # ушко — с того слоя, где макушка уже сплошная:: дужка Ø7,6, дырка Ø4
            q = 3.8 ** 2 - (h - 3.6) ** 2; e = math.sqrt(q) if h > 3.6 and q > 0 else (3.0 + .8 * min(1, h / 3.6) if h <= 3.6 else 0.)
            if e > .2:
                b = box(-e, -1.15, e, 1.15); i = 2.05 ** 2 - (h - 3.6) ** 2
                if i > 0: b = b.difference(box(-math.sqrt(i), -3, math.sqrt(i), 3))
                a = unary_union([a, b])
        return a
    def sloi(s, o, z, k):
        a = s.sech(z); V = (20, 25) if k == 0 else (42, 50); D = np.array(s.c); sol = k < 3 or s.rad(z) < 3.6
        for g in parts(a):
            if not sol:
                for P, w in lenta(g): o.ext(P + D, w, V[0], wipe=1.5)
                continue
            for P, e in rings(g, .70): o.ext(np.vstack([P, P[:1]]) + D, .5, V[1])
            for P, e in rings(g, .225): i = nach(P, np.array([-20., 20.])); o.ext(np.vstack([roll(P, i), P[i:i + 1]]) + D, .45, V[0], wipe=1.5)
            for q, w in core(g.buffer(-.92), 45 if k % 2 else -45): o.ext(q + D, w, V[1])
        zb = z - (H1 + 2 * H)                               # шарик Ø7 на ножке
        if 0 < zb < 7.4:
            r = .8 if zb < .62 else min(.8 + (zb - .6) * 1.1, math.sqrt(max(0, 3.5 ** 2 - (zb - 4.0) ** 2)))
            if r > .3:
                b = Point(0, 0).buffer(r, 24)
                for g_ in (.225, .7):
                    for P, e in rings(b, g_): o.ext(np.vstack([P, P[:1]]) + D, .45, 25)
                if r > 1.6 and (zb < 2.2 or zb > 6.):
                    for q, w in core(b.buffer(-.92), 45): o.ext(q + D, w, 30)
class Kol:
    """Колечко-серёжка: цельное, в четыре нити, с разрезом 1,5 мм — ушко 1,9 мм проходит нажимом, само не соскочит."""
    top = 2.1; RS = 5.3; GAP = 1.5
    def __init__(s, x, y): s.c = np.array([x, y])
    def put(s):
        P = []
        for i, r in enumerate(s.RS + (np.arange(4) - 1.5) * .475): a = np.linspace(*(lambda q: (q, 2 * math.pi - q))(math.asin((s.GAP / 2 + .24) / r)), 60); q = np.c_[r * np.cos(a), r * np.sin(a)]; P.append(q[::-1] if i % 2 else q)
        return np.vstack(P)
    def sech(s, z): return LineString(s.put()).buffer(.25) if z < s.top + .01 else Polygon()
    def sloi(s, o, z, k): q = s.put() + s.c; o.ext(q if k % 2 else q[::-1], .485, 18 if k == 0 else 28)
def sobrat():
    a = Rog(-1, (0, 0)); b = Rog(1, (0, 0)); a.sdv = np.array([127.14 + 29, 128 - 38.7]); b.sdv = np.array([-33.7 + 128 + 2.5, 128 - 38.7])
    a.sdv = np.array([127.14 + 31, 118 - 38.7]); b.sdv = np.array([-33.7 + 132, 118 - 38.7])
    return [a, b] + ([Bub(70, 72), Bub(110, 72), Kol(140, 72), Kol(158, 72), Kol(140, 92), Kol(158, 92)] if SERGI else [])
def main(fn=F2):
    W = sobrat(); top = max(w.top for w in W); o = Out(T_); k = 0; z = H1
    while z < top - .05:
        o.layer(z, H1 if k == 0 else H); o.blow(0 if k < 2 else 90)
        for w in W:
            if z <= w.top + .01: w.sloi(o, z - (0 if k == 0 else 0), k)
        k += 1; z = round(z + H, 4)
    import vremya; g = finish(o, fn, 'slot4 gold PETG', 0, 'sheep costume: horns%s, wound thread' % (' and bells' if SERGI else '')); T, tc = vremya.est(fn); sec = int(sum(T.values()) + tc * 10); g = finish(o, fn, 'slot4 gold PETG', sec, 'sheep costume: horns%s, wound thread' % (' and bells' if SERGI else ''))
    print(fn, 'слоёв', k, 'высота %.1f' % top, 'время %d ч %02d мин' % (sec // 3600, sec % 3600 // 60), 'вес %.1f г' % sum(g))
if __name__ == '__main__': main()
