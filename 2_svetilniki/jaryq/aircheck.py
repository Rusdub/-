"""Проверка «нить в воздухе»: каждый отрезок должен лежать на нитях слоя ниже или на уже положенных нитях этого слоя."""
import re, sys
from shapely.geometry import LineString
from shapely.strtree import STRtree
L = -1; x = y = 0; lay = {}; pid = 0; PID = {}
for l in open(sys.argv[1]):
    if l.startswith(';LAYER:'): L = int(l[7:]); continue
    m = re.match(r'G1 X([\d.]+) Y([\d.]+)(?: Z[\d.]+)? E([\d.]+)', l)
    if m:
        nx, ny = float(m[1]), float(m[2])
        if (nx, ny) != (x, y):
            import math
            n = max(1, int(math.hypot(nx - x, ny - y) / 0.8) + 1)
            for q in range(n):
                g_ = LineString([(x + (nx - x) * q / n, y + (ny - y) * q / n), (x + (nx - x) * (q + 1) / n, y + (ny - y) * (q + 1) / n)]); PID[id(g_)] = pid; lay.setdefault(L, []).append(g_)
        x, y = nx, ny; continue
    m = re.match(r'G[01] X([\d.]+) Y([\d.]+)', l)
    if m: x, y = float(m[1]), float(m[2]); pid += 1
bad = 0
for L in sorted(lay):
    if L == 0: continue
    prevg = lay.get(L - 1, []) + lay.get(L - 2, []); prev = STRtree(prevg)
    grid = {}; worst = 0; nbad = 0; run = 0; lastend = None
    for i, s in enumerate(lay[L]):
        if lastend is None or s.coords[0] != lastend: run = 0
        lastend = s.coords[-1]
        cand = [prevg[j] for j in prev.query(s.buffer(0.5))]
        d = min([s.distance(c) for c in cand], default=99)
        if d > 0.45:
            near = [c for c in grid.get((int(s.centroid.x // 2), int(s.centroid.y // 2)), []) + sum([grid.get((int(s.centroid.x // 2) + a, int(s.centroid.y // 2) + b), []) for a in (-1, 0, 1) for b in (-1, 0, 1) if a or b], []) if PID[id(c)] != PID[id(s)] and c.distance(s) <= 0.45]
            if not near:
                run += s.length
                if run > 5.0:
                    nbad += 1; worst = max(worst, run)
                    if nbad <= 3 and len(sys.argv) > 2: print("  ", L, i, [tuple(round(v, 2) for v in c) for c in s.coords])
            else: run = 0
        else: run = 0
        grid.setdefault((int(s.centroid.x // 2), int(s.centroid.y // 2)), []).append(s)
    if nbad: print('слой %d: %d отрезков висят дальше 5 мм (пролёт до %.1f мм)' % (L, nbad, worst)); bad += nbad
print('итого в воздухе:', bad)
