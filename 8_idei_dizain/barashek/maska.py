"""Файл 3: белый TPU — маска овечки (спиной на столе, рельеф вверх) и резинка-косичка; замки — кнопки-грибки на концах резинки, щёлкают в дырки маски сзади.
Нить идёт волнами по форме лица (кольцами от краёв), кудри на лбу — завитки. python3 maska.py → Barashek_3_maska_rezinka_belyi_TPU_v2.gcode"""
import math, sys, numpy as np, shapely
from shapely.geometry import Polygon, LineString, Point, box
from shapely.ops import unary_union
from shapely import affinity
import puti as Q_; from puti import *; from forma import spl, dense, KG as KG_
mat('TPU'); T_ = 0                                          # головка 1
KG = 1. * KG_; KY = 1.08                                    # маска на пол-лица: голова 25 см высотой и 15 см шириной → 23 × 12 см (без ушек 17 см по дуге лица); KY — вытяжка по высоте к картинке
def vy(L, k=None, c=0.): return [(x, y * KY if k is None else c * KY + (y - c) * k) for x, y in L]
H = .3; HM = .9                                             # слой; толщина самой маски (у дырок под кнопки 1,2)
_K = [(0, -12.6), (6.5, -14.6), (13, -19.8), (21, -27), (30.5, -33.8), (41.6, -38), (54.6, -38.7), (67.5, -34.8), (77.2, -26.5), (82.4, -15.5), (84.2, -4), (83.2, 7), (80.6, 18), (77.5, 27.5), (72, 36.5), (62.5, 42.8), (50, 46), (30, 49), (12, 52), (0, 52)]
_E = [(65.2, 13.2), (54.6, 16.6), (41.6, 18.6), (29.2, 16.2), (20.9, 9.2), (17.6, .6), (18.3, -7.2), (26.8, -11.6), (39.8, -13.2), (50, -10.4), (57.6, -3.6), (62.6, 5.2)]
KUD = [(0, 57, 15.5, 6.8), (0, 39.5, 16.5, 8.4), (0, 24.5, 11.5, 6.2), (20.5, 51.5, 13.5, 6.4), (21, 34.5, 12.2, 6.), (39.5, 42.5, 11., 5.4)]          # кудри: x, y, радиус, высота над маской
KUD = [(x, y * KY, r * 1.04, h) for x, y, r, h in KUD]; _K, _E = vy(_K), vy(_E)
DYR, RD, RN, RSH, HN = (75.2, 21.4), 2.7, 2.4, 3.45, 1.5      # дырка под кнопку: место, радиус; ножка, шляпка, высота ножки (край дырки 1,2 мм)
UH = [(76, 32.5), (88, 32.6), (100, 28), (110, 20.5), (116, 13), (110, 6.8), (100, 3.4), (88, 3.2), (78, 5)]                        # ушко маски
UP = [(84.5, 19.5), (95, 19), (105, 16.6), (112.4, 13.2), (104, 8.6), (94, 7.2), (85.5, 8.6)]                                     # впадина ушка
UH, UP = vy(UH, 1.04, 18.), vy(UP, 1.04, 18.)
def mr(L): return [(-x, y) for x, y in L]
def simm(L): return np.r_[np.array(L, float), np.array(mr(L), float)[::-1][1:-1]] * KG
class Maska:
    def __init__(s, sdv):
        s.sdv = np.array(sdv, float); s.lob = Polygon(spl(simm(_K), .6, True)).buffer(0); s.eye = [Polygon(spl(np.array(e, float) * KG, .5, True)).buffer(0) for e in (_E, mr(_E))]; u = [Polygon(spl(np.array(e, float) * KG, .5, True)).buffer(0) for e in (UH, mr(UH))]; s.up = [Polygon(spl(np.array(e, float) * KG, .5, True)).buffer(0) for e in (UP, mr(UP))]; s.uh = u
        k = [Point(x * sg * KG, y * KG).buffer(r * KG, 48) for x, y, r, h in KUD for sg in (1, -1)]
        s.shch = [Point(DYR[0] * KG * sg, DYR[1] * KG).buffer(RD, 32) for sg in (1, -1)]
        s.kon = unary_union([s.lob] + u + k).buffer(1.2).buffer(-2.4).buffer(1.2).difference(unary_union(s.eye + s.shch)); s._pole()
    def _pole(s):
        from scipy.ndimage import distance_transform_edt as E, gaussian_filter as G
        x0, y0, x1, y1 = s.kon.buffer(2).bounds; d_ = .35; s.gx = np.arange(x0, x1, d_); s.gy = np.arange(y0, y1, d_); X, Y = np.meshgrid(s.gx, s.gy); m = shapely.contains_xy(s.kon, X, Y); V = np.where(m, HM, -9.); x, y = np.abs(X) / KG, Y / KG
        nos = 3.6 * np.exp(-(x / 8.2) ** 2 - ((y + 4.5) / 12.) ** 2); V = V + nos * m; dy = np.minimum(np.hypot(X - DYR[0] * KG, Y - DYR[1] * KG), np.hypot(X + DYR[0] * KG, Y - DYR[1] * KG))                                           # переносица
        for e in s.eye: d = E(~shapely.contains_xy(e, X, Y)) * d_; V = V + m * 1.3 * np.exp(-((d - 2.4) / 2.) ** 2) * (d < 7)               # валик вокруг глаз
        k = np.zeros_like(X)
        for a, b, r, h in KUD:
            for sg in (1, -1): t = 1 - ((X / KG - a * sg) ** 2 + (Y / KG - b) ** 2) / r ** 2; k = np.maximum(k, h * np.sqrt(np.clip(t, 0, 1)) ** 1.15)
        V = np.where(k > .3, np.maximum(V, HM + k), V)
        for u, p in zip(s.uh, s.up):                        # ушко: валиком, внутри впадина
            du = E(shapely.contains_xy(u, X, Y)) * d_; dp = E(~shapely.contains_xy(p, X, Y)) * d_; iu = shapely.contains_xy(u, X, Y); z = HM + 4.4 * np.sqrt(np.clip(1 - (1 - np.clip(du / 6., 0, 1)) ** 2, 0, 1)) * np.clip(dp / 3.2, 0, 1) ** .8; fade = np.clip((np.abs(X) / KG - 76) / 7., 0, 1); V = np.where(iu & m, np.maximum(V, HM + (z - HM) * fade), V); V = np.where(shapely.contains_xy(p, X, Y), HM, V)
        V = np.where(dy < 5.4, 1.2, V); s.V = np.where(m, V, -9.); s.top = round(math.floor(s.V.max() / H) * H, 3)
    def sech(s, z):
        if z < HM + .01: return s.kon
        from skimage.measure import find_contours
        V = np.pad(s.V, 1, constant_values=-9.); g = Polygon(); f = lambda c, a: np.interp(c - 1, np.arange(len(a)), a)
        for p in sorted([Polygon(np.c_[f(c[:, 1], s.gx), f(c[:, 0], s.gy)]).buffer(0) for c in find_contours(V, z - .02) if len(c) > 8], key=lambda p: -p.area): g = g.symmetric_difference(p)
        return g.buffer(-.12).buffer(.12).simplify(.04).intersection(s.kon)
def zapolnit(o, R, D, V):
    """Клинышки и дырочки между кольцами шире 0,15 мм — короткими тонкими нитями, иначе на просвет виден пунктир."""
    Q = []
    for a in parts(R):
        e = .1 if not a.buffer(-.1).is_empty else .075
        if a.buffer(-e).is_empty: continue
        P = np.array(a.minimum_rotated_rectangle.exterior.coords)[:4]; u, v = sorted((P[1] - P[0], P[2] - P[1]), key=lambda q: -(q @ q)); lu, lv = math.hypot(*u), math.hypot(*v)
        if lu < min(1.8 * lv, 1.4) and a.area > .5 * lu * lv: t = np.linspace(0, 2 * math.pi, 9); Q.append((np.array(a.centroid.coords[0]) + a.area / math.pi * np.c_[np.cos(t), np.sin(t)], .5)); continue          # круглая ямка (макушка кудри) — точкой: нить ровно на её площадь
        M = [np.vstack([P_, P_[:1]]) for b in parts(a.buffer(-e)) if len(b.interiors) for P_ in [ring_pts(b.exterior)]] + [q for b in parts(a.buffer(-e)) if not len(b.interiors) for q in thin(b.buffer(e), .08 + 2 * e) if length(q) > .5]          # замкнутая щель вокруг глаза — целым кольцом
        if M: w = min(.5, max(.2, a.area / sum(map(length, M)))); Q += [(q, w) for q in M]; continue
        l = max(.3, lu - .3); u = u / lu * l / 2; Q.append((np.array([P.mean(0) - u, P.mean(0) + u]), min(.5, max(.2, a.area / l))))
    p = np.array([o.x, o.y]) - D
    while Q:                                                # по очереди — ближайший
        d = [min(math.hypot(*(q[0] - p)), math.hypot(*(q[-1] - p))) for q, w in Q]; q, w = Q.pop(int(np.argmin(d))); q = q if math.hypot(*(q[0] - p)) <= math.hypot(*(q[-1] - p)) else q[::-1]; o.ext(q + D, w, V); p = q[-1]
def koltsa(o, g, D, k, V, nad=None, w=.5, zal=None, shtrih=False):
    """Кольца от края внутрь — нить повторяет форму лица волнами; nad — где сверху ещё три слоя: там вместо колец редкие строчки крест-накрест;
    zal — где закрыть клинышки между кольцами (то, что видно сверху); shtrih — внутри сплошные строчки под 45°: держат кольца соседних слоёв и закрывают их стыки."""
    sk = g.difference(nad) if nad is not None and not nad.is_empty else None
    for p in sorted(parts(g), key=lambda p: p.bounds[0] if k % 2 else -p.bounds[0]):
        j = 0; g_ = w / 2; L = []
        while not (shtrih and j > 1):
            r = rings(p, g_)
            if not r: break
            for P, e in r:
                if j > 1 and sk is not None: q = LineString(np.vstack([P, P[:1]])).intersection(sk); L += [np.array(a.coords) for a in getattr(shapely.line_merge(q), 'geoms', [shapely.line_merge(q)]) if a.geom_type == 'LineString' and a.length > 1.]
                else: i = int(P[:, 1].argmax()) if e else 0; P = roll(P, i); L.append(np.vstack([P, P[:1]]))
            j += 1; g_ += w * .985
        if sk is not None:
            for a in parts(nad.intersection(p.buffer(-.9))):
                for q in infill(a.buffer(.25), 3.5, 120 if k % 2 else 30, .8, .5): o.ext(q + D, w, V, wipe=1.5)          # крест-накрест через слой: мосты не длиннее 3 мм
        for q in L if sk is not None else L[::-1]: o.ext(q + D, w, V if len(q) > 3 else 20, wipe=1.5)          # над редкими стенками — от края внутрь: нить держится за соседнюю
        if shtrih:
            for q, we in core(p.buffer(-2 * w * .985 - .12), 45, w): o.ext(q + D, we, V, wipe=1.5)
        elif zal is not None: zapolnit(o, p.intersection(zal).difference(unary_union([LineString(q).buffer(w / 2 + .01) for q in L])), D, V)
class Rezinka:
    """Косичка из двух волнистых прядей по две нити, печатается одним контуром с глазками; на концах лента с кнопкой-грибком."""
    W, LM, KN, KON, WP, HP = 11.6, 14., (6.,), 16., .6, 1.8; TL = 1.5; top = TL + HN + 2.4
    def __init__(s, c, a, b, dl):
        """Дуга со скруглёнными плечами длиной dl, концами вниз."""
        from forma import Kriv
        t = np.radians(np.linspace(-40, 220, 6000)); f = lambda v: np.sign(v) * np.abs(v) ** (2 / 2.7); P = dense(np.c_[a * f(np.cos(t)), b * f(np.sin(t))] + c, .25); q = Kriv(P); m = np.abs(q.s - q.L / 2) <= dl / 2; s.K = Kriv(P[m]); s.L = s.K.L
        q = np.linspace(0., s.KON, 60); w = np.minimum(s.W / 2, np.sqrt(np.clip(s.W ** 2 / 4 - np.clip(s.W / 2 - q, 0, None) ** 2, 0, None)) + .05); s.lenta = [Polygon(np.vstack([s.K(f(q), w), s.K(f(q), -w)[::-1]])).buffer(0) for f in (lambda q: q, lambda q: s.K.L - q)]
        n = round((s.L - 2 * s.KON + 2.4) / s.LM); q = np.linspace(s.KON - 1.2, s.L - s.KON + 1.2, n * 28 + 1); A = s.W / 2 - s.WP; s.kosa = unary_union([LineString(s.K(q, A * np.sin(2 * math.pi * n * (q - q[0]) / (q[-1] - q[0]) + i * math.pi))).buffer(s.WP, cap_style=2, join_style=1) for i in (0, 1)]).buffer(.12).buffer(-.12)
    def grib(s, h):
        """Радиус кнопки на высоте h над лентой: ножка, скос 45°, шляпка, купол."""
        n = HN + .02; return RN if h <= n else min(RSH, RN + (h - n) * 1.05) if h < n + 1.2 else RSH * math.sqrt(max(0., 1 - ((h - n - 1.) / 1.45) ** 2 * .8))
    def sloi(s, o, z, k):
        V = 26 if k else 18; h = z - s.TL; z0 = z <= s.TL + .01; nul = np.zeros(2)
        if z <= s.HP + .01:                                 # наружные нити — одной линией вдоль всей резинки, внутренние — глазками
            g = unary_union([s.kosa] + s.lenta) if z0 else s.kosa.difference(unary_union(s.lenta).buffer(-.6)); w = s.WP
            for P, e in sorted(rings(g, w / 2), key=lambda q: (not q[1], q[0][0][0])): o.ext(np.vstack([P, P[:1]]), w, V, wipe=1.5)
            for a in parts(g.buffer(-w - .02).buffer(.08)):
                if z0 and a.area > 30: koltsa(o, a, nul, k, V)
                elif a.area > .12: [o.ext(q, min(.6, max(.3, a.area / length(q))), 20) for q in thin(a, .4) if length(q) > .4]
        if not z0:
            for f in (0., s.K.L):
                for x in s.KN:
                    c = s.K(np.array([abs(f - x)]), np.zeros(1))[0]; r = s.grib(h)
                    if r > .5: b = Point(*c).buffer(r, 24); koltsa(o, b, nul, k, 16, zal=b)
def sobrat():
    m = Maska((0, 0)); x0, y0, x1, y1 = m.kon.bounds; m.sdv = np.array([128. - (x0 + x1) / 2, 16.2 - y0]); return m, Rezinka((128., 128.), 117.5, 106., 337.)
def main(fn='Barashek_3_maska_rezinka_belyi_TPU_v2.gcode'):
    m, r = sobrat(); o = Out(T_); n = round(m.top / H); S = [m.sech((k + 1) * H) for k in range(n)]
    for k in range(n):
        z = round((k + 1) * H, 4); o.layer(z, H); o.blow(0 if k < 2 else 60); g = S[k]; nad = S[k + 3].buffer(-.7).buffer(.1) if 1 < k < n - 3 else None
        koltsa(o, g, m.sdv, k, 20 if k == 0 else 26, nad, zal=(g.difference(S[k + 1].buffer(-.45).buffer(.55)) if k < n - 1 else g) if k > 1 else None, shtrih=k == 1)          # кусочек уже 0,9 мм сам не печатается — макушку под ним тоже закрыть
        if z <= r.top + .01: r.sloi(o, z, k)
    import vremya; what = 'sheep mask with elastic strap'; slot = 'slot1 white TPU'; finish(o, fn, slot, 0, what); T, tc = vremya.est(fn); sec = int(sum(T.values())); w = finish(o, fn, slot, sec, what)
    print(fn, 'слоёв', n, 'высота', m.top, 'резинка %.0f мм' % r.L, 'время %d ч %02d мин' % (sec // 3600, sec % 3600 // 60), 'вес %.1f' % sum(w))
if __name__ == '__main__': main()
