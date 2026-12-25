"""Цепь к сумке-юрте (№7): 36 плоских звеньев «восьмёркой». Звено сложить пополам, следующее продеть в оба кольца. На концы — две застёжки с перекладинами: одна в крайнее звено, другая в боковое окно сумки.
python3 cep7.py выход.gcode"""
import sys, os, math, numpy as np
Z = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [Z + '/../klatch', Z + '/../sumka_yurta']
import remeshki as rm, puti, golova, vremya
from remeshki import transform, unary_union, parts, solid, HL, Out, first_lines, finish, length, roll
from shapely.geometry import Point, box
R, r, C, HW, NL = 9., 5.2, 12.5, 4.2, 8                          # кольцо снаружи и внутри, полрасстояния между кольцами, полуширина перемычки, слоёв
def zveno(k):
    e = .28 * max(0, 1 - k) + (.3 * max(0, k - NL + 3)); p = unary_union([Point(-C, 0).buffer(R, 32), Point(C, 0).buffer(R, 32), box(-C, -HW, C, HW)]).buffer(2.5).buffer(-2.5); return p.difference(unary_union([Point(-C, 0).buffer(r, 32), Point(C, 0).buffer(r, 32)])).buffer(-e)
def zast(k):
    e = .28 * max(0, 1 - k) + (.3 * max(0, k - NL + 3)); q = [box(-24, -2.3, 24, 2.3)] + [box(s * 24 - 2.3, -14, s * 24 + 2.3, 14) for s in (-1, 1)]; return unary_union(q).buffer(1.6).buffer(-3.2).buffer(1.6).buffer(-e)
def main(fn):
    puti.TEMP = 235; M = [(zveno, 27. + 21.5 * (i % 9) + 0, 58. + 46.5 * (i // 9), 90) for i in range(36)] + [(zast, 225., 70. + 56 * i, 90) for i in range(2)]
    from shapely import affinity
    golova.HEAD = golova.HEAD.replace('woven yurt bag', 'link chain for bag 7'); o = Out(0); o.layer(HL, HL); o.blow(0); first_lines(o, [0], 190., 15.2); S = {f: [solid(affinity.rotate(f(k), 90, origin=(0, 0))) for k in range(NL)] for f in (zveno, zast)}
    for k in range(NL):
        if k: o.layer(HL * (k + 1), HL)
        o.blow(0 if k < 3 else 75); o.slow = .72 if k == 0 else 1.
        for f, x, y, _ in sorted(M, key=lambda q: (q[1], q[2] if int((q[1] - 27) / 21.5 + .5) % 2 == 0 else -q[2]))[::-1 if k % 2 else 1]:
            for kind, Q, w in S[f][k]:
                Q = Q + [x, y]
                if kind == 'ring': i0 = int(((Q - (o.x, o.y)) ** 2).sum(1).argmin()); Q = np.vstack([roll(Q, i0), Q[i0:i0 + 1]])
                o.ext(Q, w, 32, wipe=min(3., length(Q) / 4))
    o.retract(); IM = 'slot 1 black TPU 95A'; finish(o, fn, IM, int(o.t)); T_, tc = vremya.est(fn); q = sum(T_.values()) + 60; gr = finish(o, fn, IM, int(q)); print('звеньев 36, время %d ч %02d мин, г %.1f' % (q // 3600, q % 3600 // 60, sum(gr)))
main(sys.argv[1])
