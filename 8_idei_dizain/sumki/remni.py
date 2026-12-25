"""Ручки и ремни к сумкам: та же плоская коса, что у клатча, лёжа, одной головкой (слот 1). На концах перекладина: сложить вдоль, продеть в отверстие, развернуть.
python3 remni.py номер выход.gcode"""
import sys, os, math, numpy as np
Z = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [Z + '/../klatch', Z + '/../sumka_yurta']
import remeshki as rm, puti, golova, vremya
from remeshki import transform, unary_union, parts, solid, HL, NL, DS, Out, first_lines, finish, length, roll
NABOR = {'5': [(300, 'T', 2)] * 2, '10': [(300, 'T', 2)] * 2, '9': [(720, 'T', 4)] * 2 + [(230, 'T', 2)], '4': [(1000, 'L', 6)], '3': [(380, 'T', 2), (820, 'T', 4)], '6': [(330, 'T', 2)], '8': [(300, 'T', 2)]}         # длина, конец (T — перекладина, L — ещё и прорези для длины), сколько раз сложен на столе
LA, LB, SHAG = 34., 254., 22.                                    # лесенка прорезей: от конца, до, шаг
def vys(s, y, L, kind):
    H = rm.vys(s, y, L, False)
    if kind != 'L': return H
    c = L - s; m = (c > LA - 8) & (c < LB + 8); hw = np.interp(c, [LA - 8, LA, LB, LB + 8], [4.2, 6.9, 6.9, 4.2]); n = np.round((c - LA - 10) / SHAG); d = np.hypot(c - LA - 10 - SHAG * np.clip(n, 0, 9), y); F = np.minimum(2.5 - 6 * np.maximum(0, np.abs(y) - hw), 2.5 - 6 * np.maximum(0, 3.4 - d)); return np.where(m, F, H)
_v0 = rm.vys
def zmeika(L, n, R=11.):
    """Ремень лежит змейкой в n прямых."""
    a = (L - (n - 1) * math.pi * R) / n; P = []; 
    for i in range(n):
        q = np.linspace(0, a, max(2, int(a / .2))); P.append(np.c_[np.full(len(q), 2 * R * i), q if i % 2 == 0 else a - q])
        if i < n - 1: f = np.linspace(0, math.pi, 180)[1:-1]; P.append(np.c_[2 * R * i + R - R * np.cos(f), (a + R * np.sin(f)) if i % 2 == 0 else -R * np.sin(f)])
    P = np.vstack(P); t = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; s = np.arange(0, L + DS / 2, DS); P = np.c_[np.interp(s, t, P[:, 0]), np.interp(s, t, P[:, 1])]; T = np.gradient(P, axis=0); T /= np.hypot(*T.T)[:, None]; return s, P, np.c_[T[:, 1], -T[:, 0]]
def main(nom, fn):
    puti.TEMP = 235; D = []; x = 6.
    for L, kind, n in NABOR[nom]:
        s, P, N = zmeika(L, n); kp = lambda Q: np.c_[np.interp(Q[:, 0], s, P[:, 0]) + np.interp(Q[:, 0], s, N[:, 0]) * Q[:, 1], np.interp(Q[:, 0], s, P[:, 1]) + np.interp(Q[:, 0], s, N[:, 1]) * Q[:, 1]]; rm.vys = lambda a, b, c, d, kind=kind: _vk(a, b, c, kind)
        w = [[transform(p.segmentize(.8), kp).simplify(.015).buffer(0) for p in rm.kuski(k, L, False)] for k in range(NL)]; b = unary_union(w[0]).bounds; sd = (x - b[0], 34. - b[1]); w = [[transform(p, lambda q: q + sd) for p in v] for v in w]; D.append(w); print('X %.0f…%.0f Y 34…%.0f' % (x, x + b[2] - b[0], 34 + b[3] - b[1]), 'кусков в слое 1:', len(parts(unary_union(w[0]))), 'в первом рисунке', len(w[0])); x += b[2] - b[0] + 5.
    golova.HEAD = golova.HEAD.replace('woven yurt bag', 'braided straps for bag ' + nom); o = Out(0); o.layer(HL, HL); o.blow(0); first_lines(o, [0], 190., 15.2)
    for k in range(NL):
        if k: o.layer(HL * (k + 1), HL)
        o.blow(0 if k < 3 else 75); o.slow = .72 if k == 0 else 1.
        for w in D[::-1 if k % 2 else 1]:
            for p in sorted((q for r in w[k] for q in parts(r)), key=lambda p: p.centroid.x):
                for kind, Q, wd in solid(p):
                    if kind == 'ring': i0 = int(((Q - (o.x, o.y)) ** 2).sum(1).argmin()); Q = np.vstack([roll(Q, i0), Q[i0:i0 + 1]])
                    elif ((Q[-1] - (o.x, o.y)) ** 2).sum() < ((Q[0] - (o.x, o.y)) ** 2).sum(): Q = Q[::-1]
                    o.ext(Q, wd, 32, wipe=min(3., length(Q) / 4))
    o.retract(); IM = 'slot 1 TPU 95A'; finish(o, fn, IM, int(o.t)); T_, tc = vremya.est(fn); q = sum(T_.values()) + 60; gr = finish(o, fn, IM, int(q)); print('высота %.1f, время %d ч %02d мин, г %.1f' % (NL * HL, q // 3600, q % 3600 // 60, sum(gr)))
def _vk(a, b, c, kind):
    rm.vys = _v0
    try: return vys(a, b, c, kind)
    finally: pass
if __name__ == '__main__': main(sys.argv[1], sys.argv[2])
