"""Ремешок-коса к сумке-юрте: три выпуклые пряди (две чёрные, красная), печатается лёжа спиралью, изнанка плоская. На концах чёрные перекладины.
python3 kosa.py выход.gcode [длина мм = 1100]"""
import sys, math, numpy as np, contourpy
from shapely import transform
from shapely.geometry import Polygon, LineString
from shapely.ops import unary_union
import puti, golova, vremya
from puti import Out, Tower, change, first_lines, finish, length, rings, roll, parts
from gen_yurta import solid
HL, AM, RP, RZ, BZ, ZC, LP = .3, 3.5, 2.7, 1.45, .85, 1.1, 24.     # слой, размах пряди, полуширина, выпуклость, нырок, середина, шаг косы
CH, KR = 0, 2; CP = (CH, CH, KR); BAR, BT = 32., 5.; NL = 11
L0 = float(sys.argv[2]) if len(sys.argv) > 2 and __name__ == '__main__' else 1100.; DS = .4; TL, TO, R0, SH = 58., 44., 42., 15.8
POV = 0.
def os_(L):
    s = np.arange(0, L + DS / 2, DS); r = np.sqrt(R0 ** 2 + np.clip(s - TL, 0, None) * SH / math.pi); k = np.where(s < TL, 1 / 24., np.where(s > L - TO, -1 / 45., 1 / r)); k = np.where((s < 14) | (s > L - 14), 0., k); a = np.cumsum(k) * DS + POV; P = np.cumsum(np.c_[np.cos(a), np.sin(a)], 0) * DS; return s, P, np.c_[np.sin(a), -np.cos(a)]
def vysoty(s, y, L):
    """Высота чёрного и красного верха в точках (s вдоль, y поперёк); −9 — пусто."""
    H = {CH: np.full(np.broadcast(s, y).shape, -9.), KR: np.full(np.broadcast(s, y).shape, -9.)}
    for i, c in enumerate(CP):
        t = 2 * math.pi * (s / LP + i / 3); d = (y - AM * np.sin(t)) / np.hypot(1, AM * 2 * math.pi / LP * np.cos(t)) / RP; h = ZC + BZ * np.sin(2 * t) + RZ * np.sqrt(np.clip(1 - d * d, 0, 1)); h = np.where(np.abs(d) < 1, np.maximum(h, .95), .95 - 12 * (np.abs(d) - 1)); H[c] = np.maximum(H[c], h)
    e = np.minimum(s, L - s); f = np.minimum((e + .01) * 6, np.where(e < BT + .4, 2.85 - 6 * np.maximum(0, np.maximum(np.abs(y) - BAR / 2, e - BT)), -9)); f = np.maximum(f, 2.55 - 3 * np.maximum(0, np.maximum(np.abs(y) - 5.2, e - 13)))
    H[KR] = np.where(e < 14, -9, H[KR]); H[CH] = np.where(e < .0, -9, np.maximum(H[CH] - 99 * (e < 4), f)); return H
def oblasti(k, L):
    """Куски слоя k: {цвет: многоугольники в (s, y)}. Граница цветов в чётных слоях чуть сдвинута — цвета перехлёстываются, а не стоят встык."""
    s = np.arange(-.6, L + .61, .2); y = np.arange(-17., 17.01, .2); S, Y = np.meshgrid(s, y); H = vysoty(S, Y, L); z = HL * (k + .5); d = .12 if k % 2 else -.12; r = {}
    for c, o, q in ((CH, KR, d), (KR, CH, -d)):
        F = np.minimum(H[c] - z, H[c] - H[o] + q); G = contourpy.contour_generator(s, y, F, fill_type='OuterOffset').filled(0, 1e9); R = []
        for P, O in zip(*G): R.append(Polygon(P[O[0]:O[1]], [P[a:b] for a, b in zip(O[1:-1], O[2:])]).buffer(0))
        r[c] = [p for p in parts(unary_union(R).buffer(-.12).buffer(.12)) if p.area > .5]
    return r
def main(fn):
    global POV; best = []
    for g_ in range(0, 360, 5): POV = math.radians(g_); P = os_(L0)[1]; best.append((np.ptp(P[:, 0]) + (0 if np.ptp(P[:, 1]) < 188 else 99), POV))
    POV = min(best)[1]
    s, P, N = os_(L0); from scipy.spatial import cKDTree
    kp = lambda Q: np.c_[np.interp(Q[:, 0], s, P[:, 0]) + np.interp(Q[:, 0], s, N[:, 0]) * Q[:, 1], np.interp(Q[:, 0], s, P[:, 1]) + np.interp(Q[:, 0], s, N[:, 1]) * Q[:, 1]]
    W = [oblasti(k, L0) for k in range(NL)]; allp = np.vstack([kp(np.array(p.exterior.coords)) for c in W[0] for p in W[0][c]]); lo, hi = allp.min(0), allp.max(0); sd = (103., 136.) - (lo + hi) / 2; print('коса на столе X %.0f…%.0f Y %.0f…%.0f' % (lo[0] + sd[0], hi[0] + sd[0], lo[1] + sd[1], hi[1] + sd[1]))
    q = kp(np.c_[np.r_[s, s], np.r_[0 * s + 6.2, 0 * s - 6.2]]); si = np.r_[s, s]; mm = 99
    for b, S0 in ((0, si > 32), (L0, si < L0 - 32)): e = kp(np.array([(abs(b - a), y) for a in (0, BT) for y in np.arange(-16, 16.1, .5)])); mm = min(mm, cKDTree(q[S0]).query(e)[0].min())
    print('чёрных кусков по слоям', [len(w[CH]) for w in W], 'красных', [len(w[KR]) for w in W], 'перекладины до витков %.1f мм' % mm)
    golova.HEAD = golova.HEAD.replace('woven yurt bag', 'braided strap for yurt bag'); o = Out(CH); tw = type('B', (Tower,), {'shire': lambda *a: None})(212., 38.); o.layer(HL, HL); o.blow(0); first_lines(o, [KR, CH], 190., 15.2); tw.pad(o)
    last = max(k for k in range(NL) if W[k][KR])
    for k in range(NL):
        if k: o.layer(HL * (k + 1), HL)
        o.blow(0 if k == 0 else 130 if k < 3 else 200); o.slow = .72 if k == 0 else 1.; od = [t for t in ([o.T] + [c for c in (CH, KR) if c != o.T]) if W[k][t]]
        n = sum(a != b for a, b in zip([o.T] + od, od)); i = 0
        if n == 0 and 0 < k <= last: tw.part(o, 0, 1)
        for t in od:
            if t != o.T: change(o, tw, t, i, n); i += 1
            K = sorted(W[k][t], key=lambda p: p.centroid.x); K = K if ((kp(np.array(K[0].exterior.coords))[0] + sd - (o.x, o.y)) ** 2).sum() < ((kp(np.array(K[-1].exterior.coords))[0] + sd - (o.x, o.y)) ** 2).sum() else K[::-1]
            for p in K:
                m = transform(p.segmentize(.8), lambda Q: kp(Q) + sd).simplify(.015).buffer(0)
                for pp in parts(m):
                    for kind, Q, w in solid(pp):
                        if kind == 'ring': i0 = int(((Q - (o.x, o.y)) ** 2).sum(1).argmin()); Q = np.vstack([roll(Q, i0), Q[i0:i0 + 1]])
                        elif ((Q[-1] - (o.x, o.y)) ** 2).sum() < ((Q[0] - (o.x, o.y)) ** 2).sum(): Q = Q[::-1]
                        o.ext(Q, w, 32, wipe=min(3., length(Q) / 4))
    o.retract(); IM = 'slot 1 black, slot 3 transparent red (all TPU 95A)'; finish(o, fn, IM, int(o.t)); T_, tc = vremya.est(fn); q = sum(T_.values()) + 9. * tc + 60; gr = finish(o, fn, IM, int(q)); print('высота %.1f, смен %d, время %d мин, г чёрный %.1f, красный %.1f' % (NL * HL, len(o.chg), q / 60, gr[CH], gr[KR]), {a: round(b / 60) for a, b in T_.items()})
if __name__ == '__main__': main(sys.argv[1])
