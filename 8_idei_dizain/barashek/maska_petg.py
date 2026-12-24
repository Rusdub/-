"""Файл 3, запасной (24.12.2026: TPU сырой, забивает сопло, остался жёлтый PETG). Маска, которая гнётся по лицу сама, без нагрева:
лист 0,5 мм — строчки поперёк лица и кольца от краёв; кудри, нос и ушки — невысокие завитки одной нитью; завитки в один слой: высокие (2 мм) давали изломы между столбиками, низкие — ровную дугу (izgib.py); кромка 0,8 мм; сбоку прорези «замочной скважиной» под кнопки.
Вместо резинки — змейка-пружинка из той же нити с кнопками. python3 maska_petg.py → Barashek_3_maska_plavnaya_PETG_slot3.gcode (прежняя, с высокими завитками: RELEF=6,6,6 SGIB=1)"""
import math, os, numpy as np, shapely
from shapely.geometry import Polygon, LineString, LinearRing, Point
from shapely.ops import unary_union
import maska as M
from puti import *
from forma import spl, dense
mat('PETG'); SLOT = int(os.environ.get('SLOTP', 3)); T_ = SLOT - 1; FP = 'Barashek_3_maska_plavnaya_PETG_slot%d.gcode' % SLOT
SLOI = [.3, .5] + [round(.8 + .3 * i, 2) for i in range(15)]; KG = M.KG; W0 = .6; SH = 2.1                         # слой; нить листа; шаг завитка
V0, V1, VR = 42, 60, 45                                      # скорость: первый слой, лист, рельеф
pol = lambda L: Polygon(spl(np.array(L, float) * KG, .5, True)).buffer(0)
lob = Polygon(spl(M.simm(M._K), .6, True)).buffer(0); eye = [pol(M._E), pol(M.mr(M._E))]; uh = [pol(M.UH), pol(M.mr(M.UH))]; up = [pol(M.UP), pol(M.mr(M.UP))]
KR = [(x * sg * KG, y * KG, r * KG) for x, y, r in ((0, 60, 15.), (24.8, 53, 12.8), (45.5, 43.5, 10.6)) for sg in ((1, -1) if x else (1,))]          # волны верхнего края
SGIB = unary_union([shapely.box(sg * x - .5 * b, -99, sg * x + .5 * b, 99) for x, b in ((13.5, 3.2), (36., 2.8), (58., 2.8)) for sg in (1, -1)]) if os.environ.get('SGIB', '0') == '1' else Polygon()          # промежутки, где лист гнётся: ни завитков, ни кромки
XB, YB, DL, RB, RS = 72.2 * KG, M.DYR[1] * KG, 6.5, 3.9, 2.65   # скважина: круг под шляпку Ø6,9, прорезь наружу под ножку Ø4,8
skv = [unary_union([Point(XB * g, YB).buffer(RB, 32), LineString([(XB * g, YB), ((XB + DL) * g, YB)]).buffer(RS, 32)]) for g in (1, -1)]
kon = unary_union([lob] + uh + [Point(x, y).buffer(r, 48) for x, y, r in KR]).buffer(1.2).buffer(-2.4).buffer(1.2).difference(unary_union(eye + skv))
pyat = unary_union([s.buffer(4.2) for s in skv]).intersection(kon); obod = unary_union([kon.difference(kon.buffer(-1.1)).difference(SGIB), pyat]).buffer(.01)
zona = kon.buffer(-1.6).difference(pyat.buffer(.5))
KUDRI = [(0, 60, 11.5), (0, 35, 11.5), (0, 17.2, 4.6), (24.8, 53, 9.5), (24.8, 32.2, 9.), (45.5, 43.5, 8.), (45.5, 29.8, 4.4), (9.2, 47.5, 2.8), (18.1, 42.7, 2.5), (31.5, 42.7, 2.5), (8.4, 21.6, 2.9)]          # завитки: x, y, радиус
RELEF = [int(v) for v in os.environ.get('RELEF', '1,1,1').split(',')]          # сколько слоёв рельефа у завитков: середина, дальше, у висков
def visota(x): x = abs(x) / KG; return RELEF[0 if x < 12 else 1 if x < 37 else 2]
KV = [(x * sg * KG, y * KG, r * KG) for x, y, r in KUDRI for sg in ((1, -1) if x else (1,))]
def spiral(x, y, r, j0, sx=1.):
    """Завиток: наружный виток — полный круг, дальше к центру с шагом SH. j0 — с какого витка (выше — уже)."""
    q0 = r - .3; n = max(1., 1 + (q0 - .5) / SH); t = np.arange(j0, n, max(.004, .5 / (2 * math.pi * max(q0, 1.)))); 
    if len(t) < 3: return None
    q = q0 - SH * np.clip(t - 1, 0, None); a = math.radians(-90 if x == 0 else -60 if x > 0 else -120) + 2 * math.pi * t * (1 if x >= 0 else -1); return np.c_[x + sx * q * np.cos(a), y + q * np.sin(a)]
NOS = (0., -2.6 * KG, 9. * KG)
zanyato = unary_union([Point(x, y).buffer(r + .8) for x, y, r in KV] + [shapely.affinity.scale(Point(0, NOS[1]).buffer(1, 48), .74 * NOS[2] + .8, NOS[2] + .8)])
veki = [q for e in eye for g in [LineString(e.buffer(3.0, 32).exterior).intersection(zona.difference(zanyato).difference(SGIB))] for q in getattr(shapely.line_merge(g) if g.geom_type == 'MultiLineString' else g, 'geoms', [g]) if q.length > 4]
UK = [[(P, g) for g in (.5, 2., 3.5) for z in sorted(parts(u.intersection(zona)), key=lambda z: -z.area)[:1] for P, e in rings(z, g) if e] for u in uh]          # ушко: валик по краю
def zakr(P): return np.vstack([P, P[:1]])
def splosh(o, g, D, ang, V, w=.5, kol=1):
    for p in parts(g):
        for j in range(kol):
            for P, e in rings(p, w / 2 + j * w * .985): o.ext(zakr(P) + D, w, V, wipe=1.5)
        for q, we in core(p.buffer(-kol * w * .985 - .1), ang, w, w): o.ext(q + D, we, V, wipe=1.5)
def maska(o, k, D):
    if k == 0: splosh(o, kon, D, 0, V0, W0)
    elif k == 1: M.koltsa(o, kon, D, k, V1, zal=kon, w=W0)
    if k < 2: return
    if k == 2:                                              # кромка и веки
        M.koltsa(o, obod, D, k, VR, zal=obod, w=.55)
        for q in veki: o.ext(np.array(q.coords) + D, .6, VR, wipe=1.5)
    if k == 3: M.koltsa(o, pyat, D, k, VR, zal=pyat, w=.55)          # пятачки у прорезей толще
    J = [spiral(x, y, r, max(0, k - 3)) for x, y, r in KV if k < 2 + min(6, visota(x))]; J += [spiral(*NOS, max(0, k - 3), .74)] if k < 2 + min(4, visota(0)) else []; J = [q for q in J if q is not None]
    J += [zakr(P) for U in UK for P, g in U if g >= (.5, .5, 2., 3.5, 9., 9., 9.)[min(k - 2, 6)]]
    p = np.array([o.x, o.y]) - D
    while J: d = [math.hypot(*(q[0] - p)) for q in J]; q = J.pop(int(np.argmin(d))); o.ext(q + D, .6, VR, wipe=1.5); p = q[-1]
class Zmeika:
    """Змейка-пружинка: прямые ножки и круглые повороты, нить 0,8 × 1,7 мм; на концах лента 1,1 мм с кнопкой."""
    A, LM, WP, HP, TL, KN, KON = 4.2, 5., .8, 1.7, 1.1, 6., 16.; top = TL + M.HN + 2.4
    def __init__(s, dl=337.):
        r = M.Rezinka((128., 128.), 117.5, 106., dl); s.K, s.L, s.lenta, s.grib = r.K, r.L, r.lenta, r.grib; n = 2 * int((s.L - 2 * s.KON - .6) / s.LM) + 1; st = (s.L - 2 * s.KON - .6) / (n - 1); rh = st / 2; t = np.linspace(0, math.pi, 13)[1:-1]; P = []
        for i in range(n):                                  # ножка, потом полукруг к следующей
            u = s.KON + .3 + i * st; sg = 1 if i % 2 else -1; P += [(u, -sg * (s.A - rh)), (u, 0.), (u, sg * (s.A - rh))]
            if i < n - 1: P += [(u + rh - rh * math.cos(a), sg * (s.A - rh + rh * math.sin(a))) for a in t]
        P = np.array(P); s.put = s.K(P[:, 0], P[:, 1]); s.n = n; s.st = st
    def sloi(s, o, z, k):
        h = z - s.TL; nul = np.zeros(2); V = 26 if k == 0 else 40
        if z < s.TL + .01:
            for g in s.lenta: splosh(o, g, nul, 45 if k % 2 else -45, 30 if k == 0 else 45)
        if z < s.HP + .01: q = s.put; o.ext(q if math.hypot(q[0][0] - o.x, q[0][1] - o.y) < math.hypot(q[-1][0] - o.x, q[-1][1] - o.y) else q[::-1], s.WP, V, wipe=1.5)
        if h > .01:
            for f in (0., s.K.L):
                c = s.K(np.array([abs(f - s.KN)]), np.zeros(1))[0]; r = s.grib(h)
                if r > .5: M.koltsa(o, Point(*c).buffer(r, 24), nul, k, 24, zal=Point(*c).buffer(r, 24), w=.45)
def main(fn=FP):
    x0, y0, x1, y1 = kon.bounds; D = np.array([128. - (x0 + x1) / 2, 16.2 - y0]); r = Zmeika(); o = Out(T_); n = len(SLOI)
    for k, z in enumerate(SLOI):
        o.layer(z, round(z - (SLOI[k - 1] if k else 0), 3)); o.blow(0 if k < 2 else 90); maska(o, k, D); r.sloi(o, z, k)
    import vremya; what = 'sheep mask, flexible 0.5 mm sheet, spring strap'; slot = 'slot%d yellow PETG' % SLOT; finish(o, fn, slot, 0, what); T, tc = vremya.est(fn); sec = int(sum(T.values())); w = finish(o, fn, slot, sec, what)
    print(fn, 'слоёв', n, 'время %d мин %02d с' % (sec // 60, sec % 60), 'вес %.1f г' % sum(w), 'площадь листа %.0f см²' % (kon.area / 100), 'завитков', len(KV), 'змейка: ножек', r.n, 'шаг %.2f' % r.st)
if __name__ == '__main__': main()
