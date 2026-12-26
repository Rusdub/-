"""Каждая игрушка — один кусок? Вес и время печати: python3 celaya.py"""
import numpy as np, risunki as r
from shapely.geometry import LineString
from shapely.ops import unary_union
from vid_kat import NL, LH
g = 0
for n, f in r.VSE:
    fr, F = f(); A = [unary_union([LineString(p).buffer(.25) for p in fr + F[l % len(F)]]) for l in range(NL)]; u = unary_union(A); k = len(getattr(u, 'geoms', [u])); L = sum(LineString(p).length for l in range(NL) for p in fr + F[l % len(F)])
    m = L * .5 * LH * 1.24e-3; g += m; print('%-16s кусков %d  %.1f г  нить %.1f м  ~%.0f мин при 30 мм/с  размер %.0f×%.0f' % (n, k, m, L / 1e3, L / 30 / 60 * 1.3, u.bounds[2] - u.bounds[0], u.bounds[3] - u.bounds[1]))
print('восемь: %.1f г' % g)
