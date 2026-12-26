"""Концы нитей в воздухе: где нить начинается или кончается дальше 0,45 мм от прошлого слоя. python3 koncy.py файл.gcode [слои]"""
import re, sys, numpy as np
from scipy.spatial import cKDTree
r = re.compile(r'([XYZE])(-?\d*\.?\d+)'); x = y = 0.; L = {}; c = None; n = -1
for l in open(sys.argv[1]):
    if l.startswith(';LAYER:'): n = int(l[7:]); c = L.setdefault(n, [])
    if l[:3] not in ('G0 ', 'G1 ') or c is None: continue
    v = dict(r.findall(l.split(';')[0])); nx, ny = float(v.get('X', x)), float(v.get('Y', y)); d = np.hypot(nx - x, ny - y)
    if d > .004: c.append((x - 128, y - 128, nx - 128, ny - 128, float(v.get('E', 0)) > 0))
    x, y = nx, ny
def pts(Q): return np.vstack([np.c_[np.linspace(a, p, m := max(2, int(np.hypot(p - a, q - b) / .08))), np.linspace(b, q, m)] for a, b, p, q, e in Q if e])
bad = 0; hud = {}
for n in sorted(L):
    if n < 1 or not any(s[4] for s in L[n]): continue
    T = cKDTree(pts(L[n - 1])); prev = False; ch = []
    for s in L[n]:
        if s[4] and not prev: ch.append([s])
        elif s[4]: ch[-1].append(s)
        prev = s[4]
    for c in ch:
        for p in (c[0][:2], c[-1][2:4]):
            d = T.query(p)[0]
            if d > .45: bad += 1; hud.setdefault(n, []).append((round(float(d), 2), [round(t, 1) for t in p]))
print(sys.argv[1].split('/')[-1], 'концов в воздухе', bad); [print('  слой', n, len(q), 'шт, худший', max(q)) for n, q in hud.items()]
