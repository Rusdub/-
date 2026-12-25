"""Крышка-торец к бочонку №8: диск с шаңыраком и шесть застёжек (перекладина сложить вдоль, продеть в отверстие). python3 krishka8.py выход.gcode"""
import sys, os, math, numpy as np
os.environ['SUMKA'] = 'sumka8'; import yadro as y, sumka8 as m, puti, golova, vremya
from shapely.geometry import Point, box
from shapely import affinity
from yadro import unary_union, parts, solid, ploskoe, HL, Out, Tower, change, first_lines, finish, length, roll
def main(fn):
    puti.TEMP = 235; puti.QT[2] = 2.8; R = 47.; a = unary_union([box(34, -4, R + 1, 4), box(R - 1, -1.9, R + 21, 1.9), box(R + 17, -9, R + 21.2, 9)]).buffer(1., join_style=1).buffer(-2.).buffer(1.); a = unary_union([a, box(R - 1, -1.9, R + 20, 1.9)]); L_ = unary_union([affinity.rotate(a, 60 * i, origin=(0, 0)) for i in range(6)]); D = Point(0, 0).buffer(R, 90)
    golova.HEAD = golova.HEAD.replace('woven yurt bag', 'lid for barrel bag 8'); o = Out(0); tw = type('B', (Tower,), {'shire': lambda *a: None})(212., 38.); o.layer(HL, HL); o.blow(0); first_lines(o, [2, 0], 190., 15.2); tw.pad(o); c = np.array([100., 130.])
    for k in range(7):
        if k: o.layer(HL * (k + 1), HL)
        o.blow(0 if k < 3 else 70); o.slow = .72 if k == 0 else 1.; F = unary_union([D, L_]) if k < 5 else L_; T = {0: [q for p in parts(F.difference(m.ZNAK) if k == 0 else F) for q in (ploskoe(p, (45, -45)[k % 2]) if p.area > 80 else solid(p))]}
        if k == 0: T[2] = [q for p in parts(m.ZNAK) for q in solid(p)]
        for t in ([o.T] + [t for t in T if t != o.T]):
            if t not in T: continue
            if t != o.T: change(o, tw, t, 0, 1)
            Q = [(v, P + c, w) for v, P, w in T[t]]
            while Q:
                j = min(range(len(Q)), key=lambda j: ((Q[j][1] if Q[j][0] == 'ring' else Q[j][1][[0, -1]]) - (o.x, o.y)).__pow__(2).sum(1).min()); v, P, w = Q.pop(j)
                if v == 'ring': i0 = int(((P - (o.x, o.y)) ** 2).sum(1).argmin()); P = np.vstack([roll(P, i0), P[i0:i0 + 1]])
                elif ((P[-1] - (o.x, o.y)) ** 2).sum() < ((P[0] - (o.x, o.y)) ** 2).sum(): P = P[::-1]
                o.ext(P, w, 32, wipe=min(3., length(P) / 4))
    o.retract(); IM = 'slot 1 black TPU 95A, slot 3 red TPU 85A'; finish(o, fn, IM, int(o.t)); T_, tc = vremya.est(fn); q = sum(T_.values()) + 9 * tc + 60; gr = finish(o, fn, IM, int(q)); print('смен %d, время %d мин, г %s' % (len(o.chg), q // 60, [round(x, 1) for x in gr]))
main(sys.argv[1])
