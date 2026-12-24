"""ЧЕРНОВИК, НЕ ПЕЧАТАТЬ: владелец согнул первую дугу сам, работа остановлена. Не доделано: петли висят до 1,37 мм (opora.py), замки с ушками и рогами не сверены.
Файл 1б: дуга ободка заново (24.12.2026, владелец: «маленьким и жёстким»). Ушки и рога прежние, замки те же, их переставляют с первой дуги.
Гладкая гибкая полоса 2,6 × 8,1 мм из четырёх нитей, снаружи между замками петельки «барашек», площадки замков: стенки паза сплошные, над скосом редкая решётка под сплошной крышкой.
python3 duga2.py → Barashek_1b_duga_gibkaya_PETG_slot3.gcode (другой слот: SLOTD=4)"""
import os; os.environ['DUGA'] = '2'
import math, numpy as np
from shapely.geometry import Polygon, LineString, Point
from shapely.ops import unary_union
from puti import *; from forma import *
mat('PETG'); SLOT = int(os.environ.get('SLOTD', 3)); FN = 'Barashek_1b_duga_gibkaya_PETG_slot%d.gcode' % SLOT
H, ZA, PW, WL, LP = .3, 8.1, 3.7, .45, 2.3                   # слой, высота полосы, шаг петель, нить петли, длина петли
_a = np.array([(-.5, 0), (-.31, .04), (-.18, .2), (-.25, .47), (-.40, .73), (-.31, .93), (0, 1.0)]); _a = np.vstack([_a, (_a[:-1] * (-1, 1))[::-1]])
PET = spl(_a * (3.4, 5.5), .75) / (3.4, 5.5)                # одна петля «омега»: вдоль (доля шага), наружу (доля длины)
rs = np.random.RandomState(7); _G = rs.rand(6, 64, 64) * 2 - 1
def shum(u, v, c=0):
    """Гладкий шум −1..1: пряди шерсти."""
    u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float)); i, j = np.floor(u).astype(int), np.floor(v).astype(int); a, b = u - i, v - j; a = a * a * (3 - 2 * a); b = b * b * (3 - 2 * b); g = lambda x, y: _G[c, x % 64, y % 64]
    return (g(i, j) * (1 - a) + g(i + 1, j) * a) * (1 - b) + (g(i, j + 1) * (1 - a) + g(i + 1, j + 1) * a) * b
def petli(K, q0, q1, b, l, k, z, closed=False, seed=0, pw=PW):
    """Ряд петель вдоль кривой K от q0 до q1: b(q) — откуда растёт петля, l(q) — длина."""
    n = max(1, int(round((q1 - q0) / pw))); p = (q1 - q0) / n; c = q0 + (np.arange(n + (0 if closed else 1)) + (.5 if k % 2 == 0 or closed else 0.)) * p + (p * .5 * (k % 2) if closed else 0.)
    if n == 1 and not closed: c = np.array([(q0 + q1) / 2])
    elif not closed: c = c[(c > q0 + .45 * p) & (c < q1 - .45 * p)] if k % 2 == 0 else np.r_[q0 + .38 * p, c[(c > q0 + .7 * p) & (c < q1 - .7 * p)], q1 - .38 * p]          # крайние петли — в каждом слое друг на друге
    if len(c) == 0: return None
    ln = 1.25 * np.sin(2 * math.pi * (z / 11. + 1.1 * shum(c / 13., z / 40., 2 + seed)))          # пряди волной
    A = (c[:, None] + PET[None, :, 0] * p + ln[:, None] * PET[None, :, 1] ** 1.5); r = PET[:, 1][None] * l(c)[:, None] + b(c)[:, None]
    A, r = A.ravel(), r.ravel()
    if closed: A = np.mod(A, K.L)
    else: A = np.clip(A, 0, K.L)
    P = K(A, r); return np.vstack([P, P[:1]]) if closed else P
ZAM = sorted([(Rama(sd * 34.), HRO, ZBR) for sd in (-1, 1)] + [(Rama(sd * UGU), HUA, ZBU) for sd in (-1, 1)], key=lambda a: a[0].q); VN = Polygon(IN.P)
nach_ = lambda P, c: int(((P - c) ** 2).sum(1).argmin())
_e = [a[0].q for a in ZAM]; _g = PLW + 1.6                  # петли: между замками, а ниже ушек сходят на нет — за ухом гладко
SEG = [(_e[0] - _g - 24., _e[0] - _g)] + [(_e[i] + _g, _e[i + 1] - _g) for i in range(3)] + [(_e[3] + _g, _e[3] + _g + 24.)]
def dlina(q, z):
    q = np.asarray(q, float); d = np.maximum(_e[0] - _g - q, q - _e[3] - _g); t = np.clip(1 - d / 24., 0, 1); return np.maximum(.35, (LP + .55 * shum(q / 7., z / 5., 1)) * t * t * (3 - 2 * t))
def ploshadka(f, Hz, zb, z):
    """Площадка замка на высоте z: блок над дугой, выше полосы — вместе с местом дуги; внутри паз."""
    zt = Hz + .3
    if z > zt + 1.21: return []
    b = f.poly([(-PLW, -PLH - 4.5), (PLW, -PLH - 4.5), (PLW, -.15), (-PLW, -.15)]) if z < ZA + .01 else f.poly([(-PLW, -PLH - .75), (PLW, -PLH - .75), (PLW, -.15), (-PLW, -.15)]); b = b.difference(DUGA.buffer(-.03)) if z < ZA + .01 else b; b = max(parts(b.difference(VN)), key=lambda a: a.area)
    if z <= zt:
        pz = paz(z, 0., Hz, zb)
        if pz is not None: b = b.difference(Polygon(f.xy(np.array(pz.exterior.coords))))
    return parts(b)
def main(fn=FN):
    D = np.array([128., 128. - (OUT.P[:, 1].max() + PLH + OUT.P[:, 1].min()) / 2]); o = Out(SLOT - 1); n = int(round((HRO + .3 + 1.2) / H))
    for k in range(n):
        z = round((k + 1) * H, 4); o.layer(z, H); o.blow(0 if k < 3 else 60); V = lambda v: 24 if k == 0 else v; r = k % 2; ex = lambda P, w, v, wipe=0.: o.ext(P + D, w, V(v), wipe=wipe); kon = IN.P[-1] if r else IN.P[0]
        if z < ZA + .01:
            for g in (HB * 3 / 8, HB / 8):
                for P, e in rings(DUGA, g): i = nach_(P, kon); ex(np.vstack([roll(P, i), P[i:i + 1]]), HB / 4, 75, 2.)
        J = [('p', s) for s in SEG] if z < ZA + .01 else []; J += [('z', a) for a in ZAM]; J.sort(key=lambda a: a[1][0].q if a[0] == 'z' else sum(a[1]) / 2)
        for t, a in J[::-1] if r else J:
            if t == 'p':
                P = petli(OUT, a[0], a[1], lambda q: .12 + 0 * np.asarray(q, float), lambda q: dlina(q, z), k, z)
                if P is not None: ex(P[::-1] if r else P, WL, 60, 2.)
                continue
            f, Hz, zb = a
            for p in ploshadka(f, Hz, zb, z):
                pz = paz(z, 0., Hz, zb) if z <= Hz + .3 else None; G_ = Polygon(f.xy(np.array(pz.exterior.coords))).buffer(.45) if pz is not None else None
                for P, e in rings(p, .25):                  # стенки паза медленно (посадка замка), остальное быстрее
                    i = nach_(P, f.c - f.n * 9); L = LineString(np.vstack([roll(P, i), P[i:i + 1]])); K_ = [L] if G_ is None else [L.difference(G_), L.intersection(G_)]; K_ = [g for q in K_ if not q.is_empty for g in getattr(q, 'geoms', [q]) if g.geom_type == 'LineString' and g.length > 1e-3]; K_.sort(key=lambda g: L.project(Point(*g.interpolate(.5, normalized=True).coords[0])))
                    for g in K_: ex(np.array(g.coords), .5, 45 if G_ is not None and G_.buffer(1e-6).covers(g) else 73)
                plot = z <= Hz - ZD + .31 or z > Hz + .3 + 1.2 - .91 or k < 3
                for q, w in core(p.buffer(-.48), math.degrees(math.atan2(f.t[1], f.t[0])) + (45 if k % 2 else -45), .5, .5 if plot else 1.7): ex(q, w, 70)
    import vremya; what = 'sheep headband, wide flexible band, looped wool'; slot = 'slot%d yellow PETG' % SLOT; finish(o, fn, slot, 0, what); T, tc = vremya.est(fn); sec = int(sum(T.values())); w = finish(o, fn, slot, sec, what)
    print(fn, 'слоёв', n, 'время %d мин %02d с' % (sec // 60, sec % 60), 'вес %.1f г' % sum(w), 'внутри шириной %.0f, между концами %.0f, высота %.0f мм' % (np.ptp(IN.P[:, 0]), abs(IN.P[-1, 0] - IN.P[0, 0]), np.ptp(IN.P[:, 1]))); return T
if __name__ == '__main__': T = main(); print({k: round(v) for k, v in T.items()})
