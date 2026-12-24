"""Файл 2, быстрый (24.12.2026, владелец: «метод крепления и размер оставить, убрать толщину»): рога той же величины спереди и с тем же язычком, но плоские.
Пластина 0,6 мм (два слоя крест-накрест), по ней валики намотки поперёк рога (к середине выше), кромка 3 мм для жёсткости, у ободка 5,1 мм (там рог ломается); язычок держат два подкоса. python3 roga_ploskie.py → Barashek_2_roga_ploskie_PETG_slot3.gcode (другой слот: SLOTR=4 python3 roga_ploskie.py)"""
import math, os, numpy as np, shapely
from shapely.geometry import Polygon, LineString
from shapely.ops import unary_union
import roga as G; from roga import *
mat('PETG'); SLOT = int(os.environ.get('SLOTR', 3)); FN = 'Barashek_2_roga_ploskie_PETG_slot%d.gcode' % SLOT; HK, HKR, WK, PV = 3., 5.1, .8, 2.6          # кромка: высота, высота у ободка, ширина нити; шаг валиков
class RogP(Rog):
    def __init__(s, side, sdv):
        super().__init__(side, sdv); i = np.r_[np.arange(0, len(s.S), 3), len(s.S) - 1]; a, n, w = s.p[i], s.n[i], np.maximum(s.R[i], .05)[:, None]; q = np.stack([a[:-1] + n[:-1] * w[:-1], a[1:] + n[1:] * w[1:], a[1:] - n[1:] * w[1:], a[:-1] - n[:-1] * w[:-1]], 1)
        s.kv = [(s.S[j], Polygon(p).buffer(1.2)) for j, p in zip(i, q)]; s.sil = max(parts(unary_union([Polygon(p).buffer(.02) for p in q]).buffer(.4).buffer(-.8).buffer(.4).difference(s.pol)), key=lambda p: p.area); B = [9.] + [q for q in rog(side)[3][1:-1]] + [s.K.L]; s.val = []
        for a, b in zip(B[:-1], B[1:]):                     # валики между кольцами, у самого кольца — просвет-желобок
            m = max(1, round((b - a - 1.6) / PV)); s.val += [a + .8 + (j + .5) * (b - a - 1.6) / m for j in range(m)]
    def valiki(s, um):
        """Дужки поперёк рога: середина сдвинута к кончику, как витки на круглом роге. um — на какую долю ширины."""
        out = []; z = s.sil.buffer(-WK - .25).difference(s.pyatka(.6).buffer(.45))
        for j, c in enumerate(s.val):
            u = np.linspace(-um, um, 25); r = float(np.interp(c, s.S, s.r)); q = np.clip(c + 3.4 * r / 19 * (1 - u * u) - 1.2 * r / 19, 0, s.K.L - .3); p, n = s.K.at(q); w = np.interp(q, s.S, s.R); L = LineString(p + n * (u * np.maximum(w - WK - .2, 0.))[:, None]).intersection(z)
            for g in getattr(L, 'geoms', [L]):
                if g.geom_type == 'LineString' and g.length > .8: P = np.array(g.coords); out.append(P[::-1] if j % 2 else P)
        return out
    def pyatka(s, z):
        """Сплошное: язычок как был, шейка, под ней площадка 1,5 мм и два подкоса под 45°."""
        y, sl = yazyk(z, HRO, ZBR)
        if y is None: return Polygon()
        g = [Polygon(s.f.xy(np.array(y.exterior.coords))).buffer(.01), s.f.poly([(-5, -.02), (5, -.02), (5, 1.4), (-5, 1.4)])]; l = HRO - .6 - z
        if z < 1.51: g.append(s.f.poly([(-8, -.0), (8, -.0), (8, 7), (-8, 7)]))
        if l > .4: g += [s.f.poly([(c - .5, 1.), (c + .5, 1.), (c + .5, 1.4 + l), (c - .5, 1.4 + l)]) for c in (-3.9, 3.9)]
        g = unary_union(g)
        return g if sl is None else g.difference(Polygon(s.f.xy(np.array(sl.exterior.coords))))
    def sloi(s, o, z, k):
        F = s.pyatka(z); D = s.sdv; o.ins = shapely.affinity.translate(s.sil, *D); V = (24, 30) if k == 0 else (34, 45) if z < HK else (28, 36)
        for p in sorted(parts(F), key=lambda p: -p.area):
            for P, e in rings(p, .225): i = nach(P, s.K.P[60]); o.ext(np.vstack([roll(P, i), P[i:i + 1]]) + D, .45, V[0])
            for q, w in core(p.buffer(-.4), s.ug + (90 if k % 2 else 0)): o.ext(q + D, w, V[1])
        if z > HKR + .01: return
        vys = None if z < HK + .01 else unary_union([p for c, p in s.kv if c < 9. + 66. - 40. * (z - HK) / (HKR - HK)])          # выше 3 мм кромка только у ободка, с пологим спуском
        Fb = F.buffer(WK / 2 - .12)
        for P, e in rings(s.sil, WK / 2):
            i = nach(P, s.f.xy(np.array([[0., 0.]]))[0]); L = LineString(np.vstack([roll(P, i), P[i:i + 1]])).difference(Fb); L = L if vys is None else L.intersection(vys); L = shapely.line_merge(L) if L.geom_type == 'MultiLineString' else L
            for a in getattr(L, 'geoms', [L]):
                if a.length > .6: o.ext(np.array(a.coords) + D, WK, 30 if k == 0 else 44, wipe=2.)
        if k < 2:                                           # пластина: слой 1 поперёк рога, слой 2 вдоль; остаток закрывают кольца вплотную к кромке
            zona = s.sil.buffer(-WK + .1).difference(F.buffer(-.05)); zan = []
            for q, w in core(zona, s.ug + (90 if k == 0 else 0), .6, .6): o.ext(q + D, w, 45 if k == 0 else 60); zan.append(LineString(q).buffer(w / 2 + .02, cap_style=2))
            for d in parts(zona.difference(unary_union(zan)).buffer(-.13).buffer(.13)):          # щели у кромки, где строчки кончаются ступеньками
                if d.area < .12: continue
                m = d.minimum_rotated_rectangle; c = np.array(m.exterior.coords)[:4]; e = np.hypot(*(np.roll(c, -1, 0) - c).T); i = int(e.argmax()); w = max(.3, min(.6, e.min())); a, b = (c[i] + c[(i + 3) % 4]) / 2, (c[(i + 1) % 4] + c[(i + 2) % 4]) / 2; l = np.hypot(*(b - a)); t = (b - a) / max(l, 1e-6) * min(w * .35, l * .3); o.ext(np.vstack([a + t, b - t]) + D, w, 30)
        elif k < 7:
            for q in s.valiki((1., .9, .76, .58, .36)[k - 2]): o.ext(q + D, .7, 50)
def main(fn=FN):
    a = RogP(-1, (0, 0)); b = RogP(1, (0, 0)); a.sdv = np.array([158.14, 79.3]); b.sdv = np.array([98.3, 79.3]); o = Out(SLOT - 1); n = int(round(HRO / .3))
    for k in range(n):
        z = round(.3 * (k + 1), 4); o.layer(z, .3); o.blow(0 if k < 2 else 90 if z <= HKR + .01 else 160)
        for w in (a, b) if k % 2 else (b, a): w.sloi(o, z, k)
    import vremya; wh = 'sheep costume: flat horns, wound relief'; finish(o, fn, 'slot%d gold PETG' % SLOT, 0, wh); T, tc = vremya.est(fn); sec = int(sum(T.values())); g = finish(o, fn, 'slot%d gold PETG' % SLOT, sec, wh)
    print(fn, 'слоёв', n, 'время %d мин %02d с' % (sec // 60, sec % 60), 'вес %.1f г' % sum(g), 'площадь спереди %.0f см²' % ((a.sil.area + b.sil.area) / 100)); return T
if __name__ == '__main__':
    T = main(); v = list(T.values()) if isinstance(T, dict) else T; print('по слоям, с:', [round(x) for x in v[:12]], '…', [round(x) for x in v[-6:]])
