"""Лямки и ручка к рюкзачку №9, чёрный TPU, лёжа. Лямка: сверху перекладина (в отверстие на спинке), решётка из ромбов, снизу полоса с прорезями: перекладину продеть в ушко у дна и застегнуть в любую прорезь.
python3 lyamki9.py выход.gcode"""
import sys, os, math, numpy as np
Z = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [Z + '/../klatch', Z + '/../sumka_yurta']
import remni as rn, puti, golova, vremya
from remeshki import transform, unary_union, parts, solid, HL, Out, first_lines, finish, length, roll
from shapely.geometry import Point, Polygon, box, LineString
from shapely import affinity
NL, L1, L2 = 8, 640., 230.
def konec(L=None):
    q = unary_union([box(0, -9, 4.2, 9), box(0, -1.9, 22, 1.9), Polygon([(15, -1.9), (24, -4.5), (24, 4.5), (15, 1.9)])]).buffer(1.2).buffer(-2.4).buffer(1.2).union(box(.6, -1.9, 22, 1.9)); return q if L is None else affinity.translate(affinity.scale(q, -1, 1, origin=(0, 0)), L, 0)
def lyamka(L=L1, a=40., e=330., hw=11., b=2.9):
    k = Polygon([(a - 18, -4.5), (a, -hw), (e, -hw), (e + 16, -6.9), (e + 16, 6.9), (e, hw), (a, hw), (a - 18, 4.5)]); inn = box(a + 5, -hw + b, e - 5, hw - b); h = 2 * (hw - b); n = int((e - a - 10) / h); h1 = (e - a - 10) / n; pr = unary_union([LineString([(a + 5 + i * h1, -hw + b), (a + 5 + (i + 1) * h1, hw - b)]).buffer(1.45) for i in range(n)] + [LineString([(a + 5 + i * h1, hw - b), (a + 5 + (i + 1) * h1, -hw + b)]).buffer(1.45) for i in range(n)])
    k = k.difference(inn.difference(pr).buffer(-.5).buffer(.5)); x1 = L - 60; k = unary_union([k, box(e + 15, -6.9, x1, 6.9), Polygon([(x1 - .1, -6.9), (x1 + 14, -4.5), (L - 21, -4.5), (L - 21, 4.5), (x1 + 14, 4.5), (x1 - .1, 6.9)])]); D = [Point(x, 0).buffer(3.4) for x in np.arange(e + 28, x1 - 6, 20.)]
    return unary_union([k.difference(unary_union(D)), konec(), konec(L)]), len(D)
def ruchka(L=L2): return unary_union([box(23, -4.5, L - 23, 4.5), konec(), konec(L)])
def main(fn):
    puti.TEMP = 235; p, nd = lyamka(); V = [(p, L1, 4, 13.6), (p, L1, 4, 13.6), (ruchka(), L2, 2, 11.)]; D = []; x = 6.
    for i, (q, L, n, R) in enumerate(V):
        s, P, N = rn.zmeika(L, n, R); kp = lambda Q: np.c_[np.interp(Q[:, 0], s, P[:, 0]) + np.interp(Q[:, 0], s, N[:, 0]) * Q[:, 1], np.interp(Q[:, 0], s, P[:, 1]) + np.interp(Q[:, 0], s, N[:, 1]) * Q[:, 1]]
        g = transform(q.segmentize(.6), kp); g = affinity.rotate(g, 90, origin=(0, 0)) if i == 2 else g; assert g.is_valid, 'витки пересеклись'; b = g.bounds; g = affinity.translate(g, x - b[0], (27. if i < 2 else y1 + 6) - b[1]) if i < 2 else affinity.translate(g, 40 - b[0], y1 + 6 - b[1]); D.append(g.simplify(.015)); x += b[2] - b[0] + 4; y1 = D[0].bounds[3]; print([round(v) for v in g.bounds], 'кусков', len(parts(g)))
    print('прорезей', nd, 'не касаются:', all(D[i].distance(D[j]) > 2 for i in range(3) for j in range(i))); golova.HEAD = golova.HEAD.replace('woven yurt bag', 'lattice straps for backpack 9'); o = Out(0); o.layer(HL, HL); o.blow(0); first_lines(o, [0], 190., 15.2); S = {e: [solid(g.buffer(-e)) for g in D] for e in (0., .12, .3)}
    for k in range(NL):
        if k: o.layer(HL * (k + 1), HL)
        o.blow(0 if k < 3 else 75); o.slow = .72 if k == 0 else 1.
        for Q_ in S[.12 if k == 0 else .3 if k == NL - 1 else 0.][::-1 if k % 2 else 1]:
            Q = list(Q_)
            while Q:
                j = min(range(len(Q)), key=lambda j: ((Q[j][1] if Q[j][0] == 'ring' else Q[j][1][[0, -1]]) - (o.x, o.y)).__pow__(2).sum(1).min()); v, P, w = Q.pop(j)
                if v == 'ring': i0 = int(((P - (o.x, o.y)) ** 2).sum(1).argmin()); P = np.vstack([roll(P, i0), P[i0:i0 + 1]])
                elif ((P[-1] - (o.x, o.y)) ** 2).sum() < ((P[0] - (o.x, o.y)) ** 2).sum(): P = P[::-1]
                o.ext(P, w, 32, wipe=min(3., length(P) / 4))
    o.retract(); IM = 'slot 1 black TPU 95A'; finish(o, fn, IM, int(o.t)); T_, tc = vremya.est(fn); q = sum(T_.values()) + 60; gr = finish(o, fn, IM, int(q)); print('время %d ч %02d мин, г %.1f' % (q // 3600, q % 3600 // 60, sum(gr)))
if __name__ == '__main__': main(sys.argv[1])
