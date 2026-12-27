"""Замки по G-code: внешний радиус папы и внутренний мамы на каждой высоте от плоскости стыка (край нити = центр ± .225). python3 stykovka.py папка"""
import sys, re, numpy as np
def niti(fn, cx, cy, R=19.):
    D = {}; z = x = y = 0.; on = False
    for l in open(fn):
        if l.startswith(';LAYER:'): on = True
        if l[:3] in ('G0 ', 'G1 '):
            v = dict(re.findall(r'([XYZE])(-?\d*\.?\d+)', l)); z = float(v.get('Z', z)); nx, ny = float(v.get('X', x)), float(v.get('Y', y))
            if on and float(v.get('E', 0)) > 0:
                t = np.linspace(0, 1, 9); r = np.hypot(x + (nx - x) * t - cx, y + (ny - y) * t - cy)
                if r.max() < R and r.max() < 17: D.setdefault(round(z / .3), []).append(r)
            x, y = nx, ny
    return {k: np.concatenate(v) for k, v in D.items()}
d = sys.argv[1]; k = {j: niti('%s/k%d.gcode' % (d, j), 92, 78) for j in range(1, 6)}; n = {1: 238, 2: 143, 3: 208, 4: 161, 5: 168}
def papa(Q, s, up=1): return [Q[s + up * m].max() + .225 for m in range(1, 23)]
def mama(Q, s, up=1): return [np.sort(Q[s + up * m][Q[s + up * m] > 14.6])[0] - .225 for m in range(1, 23)]
pod = {q: niti(d + '/pod.gcode', *c) for q, c in dict(p=(84, 62), k=(84, 160), z=(200, 60), s=(200, 150)).items()}
T = [('камень %d в %d' % (j, j - 1), papa(k[j], n[j]), mama(k[j - 1], 0)) for j in range(2, 6)] + [('кольцо в камень 5', papa(pod['z'], 24), mama(k[5], 0)), ('кольцо в подставку', papa(pod['z'], 25, -1), mama(pod['p'], 0)), ('крышка в подставку', papa(pod['k'], 4), mama(pod['p'], 65, -1)), ('шейка в камень 1', papa({m: q[q < 15.8] for m, q in pod['s'].items() if (q < 15.8).any()}, 25, -1), mama(k[1], 239, -1))]
for t, a, b in T:
    a, b = np.array(a), np.array(b); print('%-20s зазор у бортика %.2f, валик заходит за бортик на %.2f, свободно под валиком %.2f, натяг плеча %s' % (t, b[2:7].min() - a[:5].min(), a[:13].max() - b[4:7].min(), b[9:13].min() - a[9:13].max(), np.round(a[6:9] - b[6:9], 2)))
