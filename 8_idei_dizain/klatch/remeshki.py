"""Ремешки к клатчу №2, чёрный TPU, лёжа, одной головкой: длинный через плечо 110 см и петля на руку. Плоская коса из трёх выпуклых прядей; нити идут вдоль ремешка целиком.
На концах перекладина на тонкой шейке: сложить вдоль, продеть в ушко сумки, развернуть. У петли на втором конце колечко — надевается на ту же шейку. python3 remeshki.py выход.gcode"""
import sys, os, math, numpy as np, contourpy
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.dirname(os.path.abspath(__file__)) + '/../sumka_yurta']
from shapely import transform
from shapely.geometry import Polygon
from shapely.ops import unary_union
import puti, golova, vremya, kosa as ks
from puti import Out, first_lines, finish, length, roll, parts
from gen_klatch import solid
HL, AM, RP, RZ, BZ, ZC, Z0, LP, DS, NL = .3, 2.55, 1.85, 1., .5, .75, .62, 18., ks.DS, 8      # коса уже и тоньше, чем к юрте: 8,8 × 2,3 мм
BR, BT, SH, KO, KD = 9., 4.2, 1.9, 7.4, 3.4                       # перекладина: полудлина и ширина; полуширина шейки; колечко: радиус и отверстие
def konec_t(e, y):
    """Перекладина, шейка 13 мм (ушко 6 мм + колечко) и расширение к косе."""
    hw = np.interp(e, [0, BT, BT + 1.6, 17.5, 24], [SH + 1.6, SH + 1.6, SH, SH, 4.]); return np.maximum(2.5 - 6 * np.maximum(0, np.maximum(np.abs(y) - BR, e - BT)), 2.5 - 6 * np.maximum(0, np.maximum(np.abs(y) - hw, e - 27)))
def konec_o(e, y):
    r = np.hypot(e - KO, y); hw = np.interp(e, [KO, 14, 21], [3.2, 3.2, 4.]); return np.minimum(np.maximum(2.5 - 6 * np.maximum(0, r - KO), 2.5 - 6 * np.maximum(0, np.maximum(np.maximum(np.abs(y) - hw, e - 27), KO - e))), 2.5 - 6 * np.maximum(0, KD - r))
def vys(s, y, L, kolco):
    H = np.full(np.broadcast(s, y).shape, -9.)
    for i in range(3): t = 2 * math.pi * (s / LP + i / 3); d = (y - AM * np.sin(t)) / np.hypot(1, AM * 2 * math.pi / LP * np.cos(t)) / RP; h = ZC + BZ * np.sin(2 * t) + RZ * np.sqrt(np.clip(1 - d * d, 0, 1)); H = np.maximum(H, np.where(np.abs(d) < 1, np.maximum(h, Z0), Z0 - 12 * (np.abs(d) - 1)))
    b, c = s, L - s; H = np.where(np.minimum(b, c) < 22, -9, H); H = np.maximum(H, np.where(b < 28, konec_t(b, y), -9)); return np.where(np.minimum(b, c) < 0, -9, np.maximum(H, np.where(c < 28, (konec_o if kolco else konec_t)(c, y), -9)))
def kuski(k, L, kolco):
    s = np.arange(-.6, L + .61, .25); y = np.arange(-10., 10.01, .2); G = contourpy.contour_generator(s, y, vys(s[None], y[:, None], L, kolco) - HL * (k + .5), fill_type='OuterOffset').filled(0, 1e9)
    return [p for p in parts(unary_union([Polygon(P[O[0]:O[1]], [P[a:b] for a, b in zip(O[1:-1], O[2:])]).buffer(0) for P, O in zip(*G)]).buffer(-.12).buffer(.12)) if p.area > .5]
def shpilka(L, R=11.):
    """Петля на руку лежит шпилькой."""
    a = (L - math.pi * R) / 2; s = np.arange(0, L + DS / 2, DS); f = np.clip((s - a) / R, 0, math.pi); P = np.c_[np.where(s < a, 0, np.where(s > L - a, 2 * R, R - R * np.cos(f))), np.where(s < a, s, np.where(s > L - a, L - s, a + R * np.sin(f)))]; T = np.gradient(P, axis=0); T /= np.hypot(*T.T)[:, None]; return s, P, np.c_[T[:, 1], -T[:, 0]]
def main(fn, L1=1100., L2=340.):
    puti.TEMP = 235; best = []
    for q in range(0, 360, 5):
        ks.POV = math.radians(q); P = ks.os_(L1)[1]; best.append((np.ptp(P[:, 0]) + (0 if np.ptp(P[:, 1]) < 196 else 99), ks.POV))
    ks.POV = min(best)[1]; D = []
    for L, o_, kol in ((L1, ks.os_(L1), False), (L2, shpilka(L2), True)):
        s, P, N = o_; kp = lambda Q, s=s, P=P, N=N: np.c_[np.interp(Q[:, 0], s, P[:, 0]) + np.interp(Q[:, 0], s, N[:, 0]) * Q[:, 1], np.interp(Q[:, 0], s, P[:, 1]) + np.interp(Q[:, 0], s, N[:, 1]) * Q[:, 1]]
        W = [[transform(p.segmentize(.8), kp).simplify(.015).buffer(0) for p in kuski(k, L, kol)] for k in range(NL)]; b = unary_union(W[0]).bounds; D.append([W, b])
    x = 6.
    for d in D:
        b = d[1]; sd = (x - b[0], 32. - b[1]); d[0] = [[transform(p, lambda q: q + sd) for p in w] for w in d[0]]; print('на столе X %.0f…%.0f Y %.0f…%.0f, кусков по слоям' % (x, x + b[2] - b[0], 32, 32 + b[3] - b[1]), [len(w) for w in d[0]]); x += b[2] - b[0] + 5.
    print('витки не касаются друг друга:', all(len(parts(unary_union(d[0][0]))) == 1 and unary_union(d[0][0]).is_valid for d in D))
    golova.HEAD = golova.HEAD.replace('woven yurt bag', 'braided straps for clutch'); o = Out(0); o.layer(HL, HL); o.blow(0); first_lines(o, [0], 190., 15.2)
    for k in range(NL):
        if k: o.layer(HL * (k + 1), HL)
        o.blow(0 if k == 0 else 50 if k < 3 else 75); o.slow = .72 if k == 0 else 1.
        for w in ([d[0][k] for d in D][::-1 if k % 2 else 1]):
            for p in sorted((q for r in w for q in parts(r)), key=lambda p: p.centroid.x):
                for kind, Q, wd in solid(p):
                    if kind == 'ring': i0 = int(((Q - (o.x, o.y)) ** 2).sum(1).argmin()); Q = np.vstack([roll(Q, i0), Q[i0:i0 + 1]])
                    elif ((Q[-1] - (o.x, o.y)) ** 2).sum() < ((Q[0] - (o.x, o.y)) ** 2).sum(): Q = Q[::-1]
                    o.ext(Q, wd, 32, wipe=min(3., length(Q) / 4))
    o.retract(); IM = 'slot 1 black TPU 95A'; finish(o, fn, IM, int(o.t)); T_, tc = vremya.est(fn); q = sum(T_.values()) + 60; gr = finish(o, fn, IM, int(q)); print('высота %.1f, время %d ч %02d мин, г %.1f' % (NL * HL, q // 3600, q % 3600 // 60, sum(gr)))
if __name__ == '__main__': main(sys.argv[1])
