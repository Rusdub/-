"""Файл 1, вариант «звёздное плетение»: ободок и ушки пустые внутри, стенка — одна нить 0,75 мм зубцами 3,9 × 2,2 мм, полосы по 3 мм со сдвигом на ползубца
(как у плафонов). Замки, силуэт ушка, розовое донышко — те же, что в obodok.py. python3 obodok_zvezda.py → Barashek_1z_….gcode"""
import math, sys, numpy as np, shapely
from shapely.geometry import Polygon, LineString, Point
from shapely.ops import unary_union
from scipy.ndimage import distance_transform_edt as EDT, map_coordinates, gaussian_filter1d as G1, minimum_filter1d as MN, maximum_filter1d as MX
from puti import *; from forma import *
import obodok as OB
from obodok import Uho, ZAM, nach_, smena, MESTO, TB, TR, ROGA, siluet
mat('PETG'); H = .3; ZC_ = 15.                               # слой; глубина ободка (спереди назад)
WS, SHAG, GL, POL, VS = .75, 3.9, 2.2, 3.0, 45.             # нить, шаг зубца, глубина, высота полосы, скорость
def zub(u, z):
    """0 — кончик, 1 — впадина; соседние полосы сдвинуты на ползубца, между ними один слой на четверть."""
    b = int((z - 1e-6) / POL); ph = .25 if b and z - b * POL < H * .99 else .5 * (b & 1); q = u / SHAG + ph; return 1 - np.abs(2 * (q - np.floor(q)) - 1)
def kuski_(P, ok, d=1.6):
    """Ломаная по точкам с ok; рвётся, где соседние годные точки дальше d."""
    Q = P[ok]
    if len(Q) < 2: return []
    j = np.where(np.hypot(*np.diff(Q, axis=0).T) > d)[0] + 1; return [q for q in np.split(Q, j) if len(q) > 1]
def bez(L, sol):
    """Ломаные L без мест, где уже сплошное sol."""
    r = []
    for P in L:
        g = LineString(P) if sol.is_empty else LineString(P).difference(sol); r += [np.array(a.coords) for a in getattr(g, 'geoms', [g]) if a.geom_type == 'LineString' and a.length > .6]
    return r
def elka(p, f, w=.5):
    """Сплошной слой ёлочкой в осях замка f — рисунок как у звёздной стенки. -> [(нить, ширина)]"""
    Q = f.loc(np.array(p.exterior.coords)); a, b = Q.min(0), Q.max(0); i = np.arange(math.floor(a[0] / SHAG * 2) - 1, math.ceil(b[0] / SHAG * 2) + 2); dn = w / math.cos(math.atan2(2 * GL, SHAG)); q = p.buffer(-w / 2); R = []; fl = 0
    for n0 in np.arange(a[1] - GL, b[1] + dn, dn):
        g = LineString(f.xy(np.c_[i * SHAG / 2, n0 + GL * (i % 2)])).intersection(q); S = sorted([np.array(s.coords) for s in getattr(g, 'geoms', [g]) if s.geom_type == 'LineString' and s.length > .6], key=lambda s: f.loc(s[:1])[0, 0])
        if S: R += S if fl % 2 == 0 else [s[::-1] for s in S[::-1]]; fl += 1
    we = matched(p, R, w, .8, 1.25) if R else w; return [(s, we) for s in R]
# ---------- ободок: подушка вдоль дуги ----------
A_, HC = 7., .65                                            # на сколько подушка выступает; где нить касается дуги
SK = .6                                                     # стенка дуги: одна нить с каждой стороны, между ними зигзаг
QO = np.arange(5.5, OUT.L - 5.5 + .1, .25)
def _luch(Z):
    p, n = OUT.at(QO); R = np.full(len(QO), 30.)
    for i in range(len(QO)):
        g = LineString([p[i] + n[i] * .2, p[i] + n[i] * 26]).intersection(Z)
        if not g.is_empty: R[i] = max(.2, Point(*p[i]).distance(g) - .3)
    return np.minimum(G1(MN(R, 25), 3.), MN(R, 21))
class Podushka:
    def __init__(s):
        n = round(ZC_ / H); s.n = n; d = np.minimum(QO, OUT.L - QO); t = np.clip((d - 6.) / 26., 0, 1); A = HC + A_ * t * t * (3 - 2 * t); m0 = _luch(OB.ZAPR); s.R = np.zeros((n, len(QO))); s.est = np.zeros((n, len(QO)), bool)
        for k in range(n):
            z = (k + 1) * H; pr = HC + A_ * min(1., z / A_, (ZC_ - z) / A_); r = np.minimum(np.minimum(HC + (A - HC) * (pr - HC) / A_, A), m0); ok = np.ones(len(QO), bool)
            for f, z0, Hz, zb in ZAM:
                w = np.abs(QO - f.q) < PLW - .3
                if z <= z0 + Hz + 1.2 + .01: ok &= ~w       # площадка кончилась — подушка идёт поверх неё
                elif z <= z0 + Hz + 1.2 + H + .01: r = np.where(np.abs(QO - f.q) < PLW - .2, np.minimum(r, PLH - .3), r)
            for q in (1, -1):                               # вдоль дуги — без ступенек
                a = r[::q].copy(); e = ok[::q]
                for i in range(1, len(a)): a[i] = min(a[i], (a[i - 1] if e[i - 1] else 99.) + 1.2 * .25)
                r = a[::q]
            if k:
                pl = np.zeros(len(QO))
                for f, z0, Hz, zb in ZAM: pl = np.where(np.abs(QO - f.q) < PLW - .1, np.where(((k) * H <= z0 + Hz + 1.2 + .01), PLH - .3, 0.), pl)
                r = np.minimum(r, np.maximum(MX(s.R[k - 1], 3), pl) + .31)          # наружу не круче 46°
            s.R[k] = np.maximum(r, HC); s.est[k] = ok
    def sloi(s, z, k):
        r = s.R[k]; g = np.clip(r - WS + .02, 0, GL); u = QO - OUT.L / 2; return [q for q in kuski_(OUT(QO, r - WS / 2 - g * zub(u, z)), s.est[k], 1.8)]
PO = Podushka()
def duga(o, z, k, D):
    """Дуга: по одной нити 0,6 с каждой стороны и зигзаг, у площадок чаще; низ 1 слой и верх 2 слоя сплошные."""
    V = lambda v: 24 if k == 0 else v; ex = lambda P, w, v, wipe=0.: o.ext(P + D, w, V(v), wipe=wipe); solid = k < 1 or z > ZC_ - .5
    for g_ in [HB / 8 * (i + .5) for i in (3, 2, 1, 0)] if solid else (SK / 2,):
        for P, e in rings(DUGA, g_): i = nach_(P, IN.P[0]); ex(np.vstack([roll(P, i), P[i:i + 1]]), HB / 8 if solid else SK, 75 if g_ > .4 else 55, 2.)
    if not solid:
        zq = [IN.s[np.argmin(((IN.P - f.c) ** 2).sum(1))] for f, z0, Hz, zb in ZAM]; a = [.2]; ch = z > ZC_ - 1.1          # под верхними сплошными слоями — чаще, чтобы мосты были короткие
        while a[-1] < IN.L - .2: a.append(a[-1] + (1.4 if ch else 1.6 if min(abs(a[-1] - q) for q in zq) < PLW + 1 else 2.8))
        a = np.array(a[:-1]); ex(IN(a, HB / 2 + (HB / 2 - .64) * np.where(np.arange(len(a)) % 2, 1, -1)), .45, 70)
def ploshchadki(o, z, k, D):
    V = lambda v: 24 if k == 0 else v; ex = lambda P, w, v, wipe=0.: o.ext(P + D, w, V(v), wipe=wipe)
    for f, z0, Hz, zb in ZAM:
        zt = z0 + Hz + .3
        if z > zt + .91: continue
        pl = f.poly([(-PLW, -PLH - 3), (PLW, -PLH - 3), (PLW, -.15), (-PLW, -.15)]).difference(DUGA.buffer(-.03)); pl = max(parts(pl), key=lambda a: a.area); pz = paz(z, z0, Hz, zb) if z <= zt else None; g = pl.difference(Polygon(f.xy(np.array(pz.exterior.coords)))) if pz is not None else pl
        for p in parts(g):
            sp = k < 2 or z > zt - .35; wr = .5 if sp else .6
            for P, e in rings(p, wr / 2): i = nach_(P, f.c - f.n * 9); ex(np.vstack([roll(P, i), P[i:i + 1]]), wr, 50)
            ug = math.degrees(math.atan2(f.t[1], f.t[0])) + (45 if k % 2 else -45)
            if sp:                                          # дно и крыша площадки сплошные, между ними — нить 0,6 по краю и редкие строчки, как в самой дуге
                for q, w in elka(p.buffer(-.48), f) if z > zt + .61 else core(p.buffer(-.48), ug): ex(q, w, 60 if z <= zt + .61 else 45)          # самый верх — ёлочкой
            else:
                for q, w in core(p.buffer(-.56), ug, pitch=1.9): ex(q, w, 65)
# ---------- ушко: пустая оболочка со складкой, скаты около 40° ----------
class UhoZ(Uho):
    """Высота оболочки HP на сетке: скаты от края и от розового сходятся складкой, у корня плечо над замком."""
    def _pole(s):
        x0, y0, x1, y1 = s.kon.buffer(3).bounds; s.d = .25; s.gx = np.arange(x0, x1, s.d); s.gy = np.arange(y0, y1, s.d); s.X, s.Y = X, Y = np.meshgrid(s.gx, s.gy); f = s.f
        ext = unary_union([s.kon, f.poly([(-40, -30), (40, -30), (40, .6), (-40, .6)])]); s.pol = s.pink.buffer(1.); s.D1, D2 = s.vnutri(ext), s.snaruzhi(s.pol); h1, h2 = 1.5 + .84 * s.D1, 1.2 + .95 * D2
        s.HP = np.maximum(np.minimum(h1, h2), np.minimum(11.6 - 1.3 * np.clip(s.snaruzhi(s.root) - .8, 0, None), 1.5 + 6. * s.D1)); s.HP[(D2 <= 0) | ~shapely.contains_xy(s.kon, X, Y)] = -9.; s.roz = h2 < h1; s.PL = np.minimum(h1, h2) - np.minimum(11.6 - 1.3 * np.clip(s.snaruzhi(s.root) - .8, 0, None), 1.5 + 6. * s.D1)          # roz — скат к розовому, PL — далеко ли от плеча
        s.DR = s.snaruzhi(s.root); s.ZT = s.top = round(math.floor(s.HP.max() / H) * H, 3); s.baza = []; s.glub = f.poly([(-30, 2.4), (30, 2.4), (30, 30), (-30, 30)]).difference(s.tab.buffer(.6))
        q = np.array(s.pol.minimum_rotated_rectangle.exterior.coords)[:3]; q = np.diff(q, axis=0); q = q[np.hypot(*q.T).argmax()]; s.os = q / math.hypot(*q)          # ось розового
        for g in (s.kon, s.pol):
            r = np.array(g.simplify(.01).exterior.coords)[:-1]; r = r if Polygon(r).exterior.is_ccw else r[::-1]; i = int(((r - f.c) @ f.n).argmax()); l = LineString(np.vstack([roll(r, i), r[i:i + 1]])); s.baza.append((l, max(1, round(l.length / SHAG)) * SHAG / l.length))
    def vnutri(s, g): return EDT(shapely.contains_xy(g, s.X, s.Y)) * s.d
    def snaruzhi(s, g): return EDT(~shapely.contains_xy(g, s.X, s.Y)) * s.d
    def v(s, F, P, o=1): return map_coordinates(F, [(P[..., 1] - s.gy[0]) / s.d, (P[..., 0] - s.gx[0]) / s.d], order=o, mode='nearest')
    def srez(s, z):
        """Сечение оболочки на высоте z."""
        if z < 1.21: g = s.kon if z < .61 else s.kon.difference(s.pol); return parts(g)
        from skimage.measure import find_contours
        f = lambda c, a: np.interp(c - 1, np.arange(len(a)), a); g = Polygon()
        for p in sorted([Polygon(np.c_[f(c[:, 1], s.gx), f(c[:, 0], s.gy)]).buffer(0) for c in find_contours(np.pad(s.HP, 1, constant_values=-9.), z - H / 2) if len(c) > 8], key=lambda p: -p.area): g = g.symmetric_difference(p)
        g = g.buffer(-.2).buffer(.4).buffer(-.2).intersection(s.kon); return [p for p in parts(g) if p.area > .8]
    def stenka(s, p, z, sol):
        """Нити звёздной стенки по краю куска p. -> [ломаные], [замкнутые кольца для заливки]"""
        w = p.buffer(-.62).buffer(.65).intersection(p); R, Z = [], []; E = s.vnutri(p); S = s.snaruzhi(sol) if not sol.is_empty else None; t = np.arange(0, 3.4, .15)
        for a in parts(w):
            for c in parts(a.buffer(-WS / 2)):
                for j, rg in enumerate([c.exterior] + list(c.interiors)):
                    if rg.length < 3.: continue
                    P = dense(np.array(rg.simplify(.02).coords)[:-1], .25, True); P = P if Polygon(P).exterior.is_ccw else P[::-1]; T = np.roll(P, -3, 0) - np.roll(P, 3, 0); T /= np.hypot(*T.T)[:, None] + 1e-9; N = np.c_[-T[:, 1], T[:, 0]] * (-1 if j else 1); N = np.c_[G1(N[:, 0], 2., mode='wrap'), G1(N[:, 1], 2., mode='wrap')]; N /= np.hypot(*N.T)[:, None] + 1e-9
                    Q = P[:, None] + N[:, None] * t[None, :, None]; e = s.v(E, Q); plo = e < t[None] + WS / 2 - .3; M = np.where(plo.any(1), t[plo.argmax(1)], t[-1]) + WS / 2; g = np.clip(M - .75, 0, GL)          # до середины куска
                    if S is not None: b = s.v(S, Q) < WS / 2; g = np.minimum(g, np.where(b.any(1), t[b.argmax(1)], 9.))          # до сплошного корня
                    g *= np.clip((s.v(s.DR, P) - 1.5) / 3., 0, 1); g[np.abs((P - s.f.c) @ s.f.n) < WS / 2 + .2] = 0.;          # у корня — гладкое плечо
                    if USHI < 1: g *= np.clip(s.v(s.PL, P) / 2.5, 0, 1)          # плечо у замка гладкое до самого перегиба, зубцы — за ним
                    g = G1(MN(g, 5, mode='wrap'), 1.6, mode='wrap')
                    rz = s.v(s.roz.astype(float), P + N * .4, 0) > .5; u = np.zeros(len(P)); u_ = [shapely.line_locate_point(l, shapely.points(P)) * k for l, k in s.baza]
                    if USHI < 1: u_[1] = (P - s.f.c) @ s.os          # у маленького ушка зубцы над розовым отсчитаны вдоль оси: в изгибе они не сжимаются
                    u = np.where(rz, u_[1], u_[0]); du = np.abs(np.roll(u, -2) - np.roll(u, 2)) / 1.; g = G1(g * np.clip((du - .35) / .35, 0, 1) * np.clip((2.3 - du) / .7, 0, 1), 1.6, mode='wrap')          # где зубцы сжались бы или растянулись — гладко
                    K = P + N * (g * zub(u, z))[:, None]; i = int(((K - s.f.c) @ s.f.n).argmin()); K = roll(K, i); K = np.vstack([K, K[:1]]); R.append(K); Z.append((K, j))
        for q in parts(p.difference(w.buffer(.02))):
            if q.area > .5: R += thin(q, .5)
        return R, Z
def uho_sloi(s, o, z, k, tool):
    D = s.sdv; V = lambda v: 24 if k == 0 else v; ex = lambda P, w, v, wipe=0.: o.ext(P + D, w, V(v), wipe=wipe); f = s.f
    if tool == TR:
        if 1 < k < 4:
            for p in parts(s.pink.buffer(.95)):
                for P, e in rings(p, .25): ex(np.vstack([P, P[:1]]), .5, 35)
                for q, w in core(p.buffer(-.48), -14 * s.side if k == 3 else 60): ex(q, w, 45)
        return
    y, sl = yazyk(z, HUA, ZBU); sol = s.root if z < HUA + .3 else Polygon()
    if y is not None: sol = unary_union([sol, Polygon(f.xy(np.array(y.exterior.coords))).buffer(.01)])
    if y is not None and sl is not None: sol = sol.difference(Polygon(f.xy(np.array(sl.exterior.coords))))
    if z < 2.11: sol = unary_union([sol, s.tab.difference(s.hol)])
    for p in parts(sol):
        for P, e in rings(p, .25): i = nach_(P, s.kon.centroid.coords[0]); ex(np.vstack([roll(P, i), P[i:i + 1]]), .45 if y is not None else .5, 40)
        q0 = p.buffer(-.46); red_ = Polygon() if k < 2 or z > HUA - .6 else s.glub
        for q, w in core(q0.difference(red_), math.degrees(math.atan2(f.n[1], f.n[0])) if y is not None and p.area > 60 else 45): ex(q, w, 55)
        for a in parts(q0.intersection(red_)):              # глубже 2,4 мм от площадки корень ушка редкий
            for P, e in rings(a, .25): ex(np.vstack([P, P[:1]]), .5, 60)
            for q, w in core(a.buffer(-.48), 45 if k % 2 else -45, pitch=1.8): ex(q, w, 60)
    sb = sol.buffer(.22)
    for p in s.srez(z):
        R, Z = s.stenka(p, z, sol)
        for q in bez(R, sb): ex(q, WS, VS, 2.)
        kr = z > HUA + .29                                  # спина — два сплошных слоя (под розовым ещё два розовых); крышка над корнем
        if (k < 2 or kr) and Z:
            g = Polygon(Z[0][0]).buffer(0)
            for K, j in Z[1:]: g = g.difference(Polygon(K).buffer(0)) if j else unary_union([g, Polygon(K).buffer(0)])
            g = g.buffer(-WS / 2 + .06).difference(sol.buffer(.06)); g = g.intersection(s.root.buffer(1.6)) if kr else g
            for a in parts(g):
                if a.area > .8:
                    for q, w in elka(a, f) if kr and z > 11.3 else core(a, (45 if k % 2 else -45) if kr else -14 * s.side if k % 2 else 76, .5 if kr else .6, .5 if kr else .6): o.ext(q + D, w, 32 if k == 0 else 45 if kr else 56)
def main(fn=F1):
    D = np.array([128., 128.]); uh = [UhoZ(-1), UhoZ(1)]
    for u, m in zip(uh, MESTO): u.sdv = np.array(m) - u.f.c
    o = Out(TB); n = max([PO.n] + [round(u.ZT / H) for u in uh])
    for k in range(n):
        z = round((k + 1) * H, 4); o.layer(z, H); o.blow(0 if k < 3 else 60)
        if k == 3: [uho_sloi(u, o, z, k, TR) for u in uh]; smena(o, TB, 1)
        for u in uh:
            if z <= u.ZT + .01: uho_sloi(u, o, z, k, TB)
        if k < PO.n: duga(o, z, k, D); ploshchadki(o, z, k, D)
        for q in PO.sloi(z, k) if k < PO.n else []: o.ext((q if k % 2 else q[::-1]) + D, WS, 24 if k == 0 else VS, wipe=2.)
        if k == 2: smena(o, TR, 0); [uho_sloi(u, o, z, k, TR) for u in uh]
    import vremya; what = 'sheep costume: headband and ears, star weave'; slot = 'slot2 pink PETG, slot3 white PETG'
    finish(o, fn, slot, 0, what); T, tc = vremya.est(fn); sec = int(sum(T.values()) + tc * 10); g = finish(o, fn, slot, sec, what); print(fn, 'слоёв', n, 'время %d ч %02d мин' % (sec // 3600, sec % 3600 // 60), 'вес', [round(x, 1) for x in g], 'смен', tc, 'ушко высотой', uh[0].ZT)
if __name__ == '__main__': main(*sys.argv[1:])
