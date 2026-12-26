"""Штырь звезды против гнезда в макушке, размеры по нитям из обоих файлов: python3 posadka_zv.py верх.gcode звезда.gcode"""
import sys, os, re, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import gen_zvezda as g
r = re.compile(r'([XYZE])(-?\d*\.?\d+)')
def tochki(f):
    x = y = z = 0.; Q = {}; go = False
    for l in open(f):
        if l.startswith(';LAYER:'): go = True
        if l[:3] not in ('G0 ', 'G1 ') or not go: continue
        v = dict(r.findall(l.split(';')[0])); nx, ny, z = float(v.get('X', x)), float(v.get('Y', y)), float(v.get('Z', z)); e = float(v.get('E', 0)); d = np.hypot(nx - x, ny - y)
        if e > 0 and d > .02: n = max(1, int(d / .1)); k = (np.arange(n + 1)) / n; Q.setdefault(round(z, 2), []).append(np.c_[x + (nx - x) * k, y + (ny - y) * k, np.full(n + 1, min(.8, e * 2.40528 / d / .3) / 2)])
        x, y = nx, ny
    return {k: np.vstack(q) for k, q in Q.items()}
A, B = tochki(sys.argv[1]), tochki(sys.argv[2]); zt = max(A); H = []
for z in sorted(A):
    q = A[z] - [128, 128, 0]; m = (abs(q[:, 1]) < 2.2) & (abs(q[:, 0]) < 9); n = (abs(q[:, 0]) < 3.5) & (abs(q[:, 1]) < 7)
    if m.any() and n.any() and z > 150: H.append((zt - z, (abs(q[m, 0]) - q[m, 2]).min(), (abs(q[n, 1]) - q[n, 2]).min()))
H = np.array(H); print('гнездо: глубина %.1f мм, отверстие %.2f x %.2f мм (самое узкое место)' % (H[:, 0].max() + .3, 2 * H[:, 1].min(), 2 * H[:, 2].min()))
P = np.vstack([np.c_[q, np.full(len(q), z)] for z, q in B.items()]) - [g.CX, g.CY, 0, 0]; P = P[(P[:, 1] < g.YF - .3) & (abs(P[:, 0]) < 9)]; print('штырь с крючком: длина %.1f мм, толщина %.1f мм; зазор по толщине %.2f мм на обе стороны' % (g.YF - P[:, 1].min() + .2, P[:, 3].max(), 2 * H[:, 2].min() - P[:, 3].max()))
for d in (1, 4, 7, 10, 13, 16, 19):
    q = P[abs(P[:, 1] - (g.YF - d)) < .4]; x = (abs(q[:, 0]) + q[:, 2]).max(); print('  на %2d мм в глубину: ширина штыря %.2f, гнезда %.2f — %s %.2f мм на сторону' % (d, 2 * x, 2 * H[:, 1].min(), 'натяг' if x > H[:, 1].min() else 'зазор', abs(x - H[:, 1].min())))
for d in (22, 25, 28, 31, 34):
    m = P[abs(P[:, 1] - (g.YF - d)) < .4]
    if len(m): print('  крючок на %2d мм: ширина %.2f, по толщине %.1f…%.1f мм' % (d, 2 * (abs(m[:, 0]) + m[:, 2]).max(), m[:, 3].min() - .3, m[:, 3].max()))
m = P[(abs(P[:, 0]) < 1.2) & (P[:, 1] < g.YF - 30)]; t = 2 * H[:, 2].min(); print('дуга крючка по толщине %.1f…%.1f мм, гнездо %.1f: петле остаётся сзади %.1f, спереди %.1f мм; вся длина %.1f' % (m[:, 3].min() - .3, m[:, 3].max(), t, m[:, 3].min() - .3 + (t - 5.4) / 2, t - (t - 5.4) / 2 - m[:, 3].max(), g.YF - P[:, 1].min() + .2))
print('лапка: полоса %.1f x %.1f мм, вылет до середины натяга 13 мм; сила одной лапки %.0f Н, растяжение нити %.2f %%' % (g.LAP, g.NB * .3, 3 * 3000 * g.NB * .3 * g.LAP ** 3 / 12 * (x0 := max(0, (abs(P[abs(P[:, 1] - (g.YF - 13)) < .4][:, 0]) + .21).max() - H[:, 1].min())) / 13 ** 3, 150 * g.LAP * x0 / 13 ** 2))
