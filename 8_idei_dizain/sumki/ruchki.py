"""Две гладкие ручки к сумке №5 или №10, лёжа: перекладины на концах продеть в отверстия. python3 ruchki.py номер выход.gcode"""
import sys, numpy as np
sys_argv = sys.argv[:]; sys.argv = sys.argv[:1]
from lyamki9 import *
def main(nom, fn):
    T = {5: 1, 10: 0}[nom]; IM = {5: 'slot 2 blue TPU', 10: 'slot 1 black TPU 95A'}[nom]; L, NL = 270., 11; puti.TEMP = 235; D = []
    q = unary_union([box(23, -5.2, L - 23, 5.2), konec(), konec(L), Polygon([(17, -1.9), (30, -5.2), (30, 5.2), (17, 1.9)]), Polygon([(L - 17, -1.9), (L - 30, -5.2), (L - 30, 5.2), (L - 17, 1.9)])]).buffer(1).buffer(-1)
    for i in range(2): D.append(affinity.translate(affinity.rotate(transform(q.segmentize(.6), DUGA(L)), 0, origin=(0, 0)), 128, 30 + 111 * i))
    print([[round(v) for v in g.bounds] for g in D], 'зазор', round(D[0].distance(D[1]), 1)); golova.HEAD = golova.HEAD.replace('woven yurt bag', 'handles for bag %d' % nom); o = Out(T); o.layer(HL, HL); o.blow(0); first_lines(o, [T], 190., 15.2); S = {e: [solid(g.buffer(-e)) for g in D] for e in (0., .15, .45)}
    for k in range(NL):
        if k: o.layer(HL * (k + 1), HL)
        o.blow(0 if k < 3 else 75); o.slow = .72 if k == 0 else 1.
        for Q_ in S[.15 if k in (0, NL - 2) else .45 if k == NL - 1 else 0.][::-1 if k % 2 else 1]:
            Q = list(Q_)
            while Q:
                j = min(range(len(Q)), key=lambda j: ((Q[j][1] if Q[j][0] == 'ring' else Q[j][1][[0, -1]]) - (o.x, o.y)).__pow__(2).sum(1).min()); v, P, w = Q.pop(j)
                if v == 'ring': i0 = int(((P - (o.x, o.y)) ** 2).sum(1).argmin()); P = np.vstack([roll(P, i0), P[i0:i0 + 1]])
                elif ((P[-1] - (o.x, o.y)) ** 2).sum() < ((P[0] - (o.x, o.y)) ** 2).sum(): P = P[::-1]
                o.ext(P, w, 32, wipe=min(3., length(P) / 4))
    o.retract(); finish(o, fn, IM, int(o.t)); T_, tc = vremya.est(fn); q = sum(T_.values()) + 60; gr = finish(o, fn, IM, int(q)); print('время %d ч %02d мин, г %.1f' % (q // 3600, q % 3600 // 60, sum(gr)))
def DUGA(L):
    """Ручка печатается уже дугой: сама держит форму, как на фото."""
    R = 62.; a = np.pi * R; b = (L - a) / 2
    def f(Q):
        s, w = Q[:, 0], Q[:, 1]; t = (s - b) / R; c = (s >= b) & (s <= b + a); r = np.empty_like(Q); r[c] = np.c_[-(R + w[c]) * np.cos(t[c]), (R + w[c]) * np.sin(t[c]) + b]
        m = s < b; r[m] = np.c_[-(R + w[m]), s[m]]; m = s > b + a; r[m] = np.c_[R + w[m], L - s[m]]; return r
    return f
main(int(sys_argv[1]), sys_argv[2])
