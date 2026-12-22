"""Пролёт до нити предыдущего слоя по G-code: python3 opora.py файл — печатает 3 худших слоя (мм, точек > 0,45, слой, место)."""
import re, math, sys, numpy as np
from scipy.spatial import cKDTree
for nm in sys.argv[1:]:
    L = []; x = y = 0; cur = None
    for l in open(nm):
        if l.startswith(';LAYER:'): cur = []; L.append(cur)
        if l[:2] not in ('G0', 'G1') or cur is None: continue
        v = {a: float(b) for a, b in re.findall(r'([XYE])([-\d.]+)', l)}; nx, ny = v.get('X', x), v.get('Y', y); d = math.hypot(nx - x, ny - y)
        if v.get('E', 0) > 0 and d > .05: n = int(d / .3) + 2; cur += [(x + (nx - x) * i / (n - 1), y + (ny - y) * i / (n - 1)) for i in range(n)]
        x, y = nx, ny
    w = []
    for i in range(1, len(L)):
        if L[i]: a = np.array(L[i]); d, _ = cKDTree(np.array(L[i - 1])).query(a); j = d.argmax(); w.append((round(float(d.max()), 2), int((d > .45).sum()), i, a[j].round(1).tolist()))
    print(nm, sorted(w)[-3:])
