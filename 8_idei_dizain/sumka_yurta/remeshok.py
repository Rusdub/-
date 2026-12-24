"""Ремешок к сумке-юрте: плетёная лента на ребре, свёрнута на столе спиралью. Посередине прямая нить держит вес, по бокам две волнистые — клетки.
Полосы вдоль ленты: красная, синяя, зелёная, между ними чёрные канты. На концах перекладины: продеваются в боковые окошки сумки и встают поперёк.
python3 remeshok.py выход.gcode [длина мм = 1100]"""
import sys, os, math, numpy as np
from shapely.geometry import Polygon
import puti, golova, vremya
from puti import Out, Tower, change, first_lines, finish, length, rings, roll
HL, A0, DN, PER, BAR, BT = .3, 1.0, .42, 6., 28., 2.5         # слой, выпуклость клетки, шаг нитей, две клетки вдоль, перекладина
CH, SIN, KR, ZEL = 0, 1, 2, 3
POL = ((CH, 2, 0), (KR, 10, 1), (CH, 3, 0), (SIN, 10, -1), (CH, 3, 0), (ZEL, 10, 1), (CH, 2, 0)); CV, AM, ZN = [], [], []
for c, n, s in POL:
    for i in range(n): CV.append(c); ZN.append(s); AM.append(min(A0, .24 * (min(i, n - 1 - i) + 1)) if s else 0.)
NL = len(CV); L0 = float(sys.argv[2]) if len(sys.argv) > 2 and __name__ == '__main__' else 1100.; DS = .4; TL, TO, R0, SH = 52., 42., 46., 8.6
def os_(L=L0):
    """Середина ленты на столе: внутренний хвост загнут внутрь, наружный — наружу, чтобы перекладины не касались витков."""
    s = np.arange(0, L + DS / 2, DS); r = np.sqrt(R0 ** 2 + np.clip(s - TL, 0, None) * SH / math.pi); k = np.where(s < TL, 1 / 23., np.where(s > L - TO, -1 / 55., 1 / r)); a = np.cumsum(k) * DS; P = np.cumsum(np.c_[np.cos(a), np.sin(a)], 0) * DS; return s, P, np.c_[np.sin(a), -np.cos(a)]
def smesh(k, s, L=L0):
    """Отступ трёх нитей слоя k от середины ленты: наружная, прямая, внутренняя."""
    f = np.tanh(1.5 * np.sin(2 * math.pi * s / PER)) / math.tanh(1.5) * ZN[k] * np.clip((np.minimum(s, L - s) - 5) / 6, 0, 1); return DN + AM[k] * np.maximum(f, 0), 0 * s, -DN - AM[k] * np.maximum(-f, 0)
def main(fn):
    s, P, N = os_(); P = P - (P.max(0) + P.min(0)) / 2 + (108., 132.); T = np.c_[-N[:, 1], N[:, 0]]
    B = [Polygon([P[i] + T[i] * z * a + N[i] * b * BAR / 2 for a, b in ((0, -1), (BT, -1), (BT, 1), (0, 1))]).buffer(-.6).buffer(.6) for i, z in ((0, 1), (-1, -1))]; m = (s > BT + .2) & (s < s[-1] - BT - .2)
    def ruka(i, z, b):
        """Боковая нить ленты без разрыва уходит в перекладину: до её конца и обратно."""
        h = BAR / 2 - .24; return np.array([P[i] + T[i] * z * a + N[i] * b * q for a, q in ((BT - .5, DN), (BT - .24, DN + .26), (BT - .24, h - .4), (BT - .64, h), (.64, h), (.24, h - .4), (.24, .22))])
    golova.HEAD = golova.HEAD.replace('woven yurt bag', 'woven strap for yurt bag'); o = Out(CH); tw = type('B', (Tower,), {'shire': lambda *a: None})(212., 38.); o.layer(HL, HL); o.blow(0); first_lines(o, [SIN, ZEL, KR, CH], 190., 15.2); tw.pad(o); last = max(k for k in range(1, NL) if CV[k] != CV[k - 1]); vp = True
    for k in range(NL):
        if k: o.layer(HL * (k + 1), HL)
        o.blow(0 if k == 0 else 120 if k < 3 else 200); o.slow = .72 if k == 0 else 1.
        if CV[k] != o.T: change(o, tw, CV[k], 0, 1)
        elif 0 < k <= last: tw.part(o, 0, 1)
        def bar(b):
            for G, _ in rings(b, .62) + rings(b, 1.): i = int(((G - (o.x, o.y)) ** 2).sum(1).argmin()); R = roll(G, i); o.ext(np.vstack([R, R[:1]]), .5, 25, wipe=2)
        vp = ((P[0] - (o.x, o.y)) ** 2).sum() < ((P[-1] - (o.x, o.y)) ** 2).sum(); bar(B[0 if vp else 1])
        for j, d in enumerate(smesh(k, s)): Q = (P + N * d[:, None])[m if j != 1 else (s > BT - .4) & (s < s[-1] - BT + .4)]; Q = Q if j == 1 else np.vstack([ruka(0, 1, 1 - j)[::-1], Q, ruka(-1, -1, 1 - j)]); o.ext(Q if vp == (j % 2 == 0) else Q[::-1], .5, 32, wipe=3)
        bar(B[1 if vp else 0])
    o.retract(); IM = 'slot 1 black, slot 2 blue, slot 3 red, slot 4 green (all TPU 95A)'; finish(o, fn, IM, int(o.t)); T_, tc = vremya.est(fn); q = sum(T_.values()) + 9. * tc + 60; gr = finish(o, fn, IM, int(q))
    print('слоёв %d, ширина %.1f, смен %d, время %d мин, г (чёрный, синий, красный, зелёный) %s, вместе %.0f, X %.0f…%.0f Y %.0f…%.0f' % (NL, NL * HL, len(o.chg), q / 60, [round(x, 1) for x in gr], sum(gr), *[f(P[:, i]) for i in (0, 1) for f in (np.min, np.max)]))
    from scipy.spatial import cKDTree
    for b, n in zip(B, ('внутр', 'наруж')):
        e = np.array(b.exterior.segmentize(.5).coords); far = s > 25 if n == 'внутр' else s < s[-1] - 25; print('перекладина', n, 'до витков %.1f мм' % (cKDTree(P[far]).query(e)[0].min() - 1.7))
if __name__ == '__main__': main(sys.argv[1])
