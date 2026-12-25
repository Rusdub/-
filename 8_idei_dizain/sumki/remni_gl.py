"""Гладкие ремни и ручки, лёжа. На концах перекладина (сложить вдоль, продеть в отверстие); у длинных с одного конца прорези: конец продеть в ушко и застегнуть в любую — длина меняется.
python3 remni_gl.py номер выход.gcode"""
import sys, numpy as np
_a = sys.argv[:]; sys.argv = sys.argv[:1]
from lyamki9 import *
# длина, полуширина, прорезей, прямых в змейке, радиус витка, слоёв
NABOR = {'4': (0, [(1000., 9., 12, 9, 11.2, 7)]), '6': (0, [(1150., 6.6, 10, 9, 8.4, 7), (270., 6., 0, 2, 11., 10)]), '8': (0, [(330., 6., 0, 2, 14., 11)]), '3': (0, [(330., 6., 0, 2, 14., 11), (700., 2.6, 0, 6, 6., 6)])}
def lenta_(L, hw, nd):
    q = unary_union([box(38, -hw, L - 38, hw), Polygon([(17, -1.9), (39, -hw), (39, hw), (17, 1.9)]), Polygon([(L - 17, -1.9), (L - 39, -hw), (L - 39, hw), (L - 17, 1.9)]), konec(), konec(L)]).buffer(1).buffer(-1)
    return q.difference(unary_union([Point(L - 56 - 20 * i, 0).buffer(3.4) for i in range(nd)])) if nd else q
def main(nom, fn):
    T, V = NABOR[nom]; IM = 'slot 1 %s TPU 95A' % ('WHITE' if nom == '3' else 'black'); puti.TEMP = 235; D = []; y = 27.
    for L, hw, nd, n, R, NS in V:
        s, P, N = rn.zmeika(L, n, R); kp = lambda Q: np.c_[np.interp(Q[:, 0], s, P[:, 0]) + np.interp(Q[:, 0], s, N[:, 0]) * Q[:, 1], np.interp(Q[:, 0], s, P[:, 1]) + np.interp(Q[:, 0], s, N[:, 1]) * Q[:, 1]]
        g = transform(lenta_(L, hw, nd).segmentize(.6), kp); assert g.is_valid, 'витки пересеклись'
        if n == 2 and len(V) > 1: g = affinity.rotate(g, 90, origin=(0, 0))
        b = g.bounds; g = affinity.translate(g, 8 - b[0], y - b[1]).simplify(.015); y = g.bounds[3] + 6; D.append((g, NS)); print([round(v) for v in g.bounds], 'кусков', len(parts(g)))
    golova.HEAD = golova.HEAD.replace('woven yurt bag', 'smooth straps for bag ' + nom); o = Out(T); o.layer(HL, HL); o.blow(0); first_lines(o, [T], 190., 15.2); K = {}
    for k in range(max(q[1] for q in D)):
        if k: o.layer(HL * (k + 1), HL)
        o.blow(0 if k < 3 else 75); o.slow = .72 if k == 0 else 1.
        for i, (g, NS) in list(enumerate(D))[::-1 if k % 2 else 1]:
            if k >= NS: continue
            e = .12 if k == 0 else .3 if k == NS - 1 else 0.
            if (i, e) not in K: K[i, e] = solid(g.buffer(-e))
            Q = list(K[i, e])
            while Q:
                j = min(range(len(Q)), key=lambda j: ((Q[j][1] if Q[j][0] == 'ring' else Q[j][1][[0, -1]]) - (o.x, o.y)).__pow__(2).sum(1).min()); v, P, w = Q.pop(j)
                if v == 'ring': i0 = int(((P - (o.x, o.y)) ** 2).sum(1).argmin()); P = np.vstack([roll(P, i0), P[i0:i0 + 1]])
                elif ((P[-1] - (o.x, o.y)) ** 2).sum() < ((P[0] - (o.x, o.y)) ** 2).sum(): P = P[::-1]
                o.ext(P, w, 32, wipe=min(3., length(P) / 4))
    o.retract(); finish(o, fn, IM, int(o.t)); T_, tc = vremya.est(fn); q = sum(T_.values()) + 60; gr = finish(o, fn, IM, int(q)); print('время %d ч %02d мин, г %.1f' % (q // 3600, q % 3600 // 60, sum(gr)))
main(_a[1], _a[2])
