"""Каждая игрушка (версия 2) — один кусок? Вес и время печати: python3 celaya.py"""
import numpy as np, risunki2 as r
from shapely.geometry import LineString
from shapely.ops import unary_union
g = 0
for i, (n, f) in enumerate(r.VSE):
    D = r.igrushka(i); C = {}; T = set(); m = 0
    for l in range(9):
        P = [(q[0], p) for q in D if q[0] != 'kap' and q[1] <= l < q[2] for p in q[3]]; m += sum(LineString(p).length for _, p in P) * .46 * .2 * 1.27e-3; T |= {(l, c) for c, _ in P}
        if l < 1: u = unary_union([LineString(p).buffer(.25) for _, p in P]); k = len(getattr(u, 'geoms', [u])); B = u.buffer(.05)
        else: v = unary_union([LineString(p).buffer(.23) for _, p in P]) if P else None; w = 0 if v is None else v.difference(prev).area / v.area; bad = max(w, locals().get('bad', 0) if l > 1 else 0)
        if P: prev = unary_union([LineString(p).buffer(.3) for _, p in P])
    g += m; b = B.bounds; print('%-14s кусков %d  %.1f г  %.0f×%.0f мм  над пустотой не больше %.0f %%' % (n, k, m, b[2] - b[0], b[3] - b[1], bad * 100))
print('восемь: %.1f г' % g)
