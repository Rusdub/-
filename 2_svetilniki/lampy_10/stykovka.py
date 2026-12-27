"""Сходятся ли корпус и основание по G-code: python3 -I stykovka.py корпус.gcode основание.gcode — отверстия под саморезы и провод в первом слое обеих деталей (основание переворачивается)."""
import sys, re, numpy as np
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union
def sloy(fn, k0):
    r = re.compile(r'([XYE])(-?\d*\.?\d+)'); x = y = 0.; k = -1; L = []; P = []
    for l in open(fn, errors='ignore'):
        if l.startswith(';LAYER:'):
            k += 1
            if k > k0: break
        if l[:3] not in ('G0 ', 'G1 '): continue
        v = {a: float(b) for a, b in r.findall(l.split(';')[0])}; nx, ny = v.get('X', x), v.get('Y', y)
        if k == k0 and v.get('E', 0) > 0 and (nx, ny) != (x, y): L.append(LineString([(x, y), (nx, ny)]))
        x, y = nx, ny
    return unary_union([l.buffer(.24, 4) for l in L])
def dyry(g):
    o = []
    for p in getattr(g, 'geoms', [g]):
        for h in p.interiors:
            q = Polygon(h)
            if q.area > 4: a = 2 * np.sqrt(q.area / np.pi); o.append((round(a, 1), q.centroid.x, q.centroid.y, q.length ** 2 / q.area / 4 / np.pi))
    return sorted((q for q in o if q[3] < 1.2), reverse=True)
def otn(fn, zerk):
    d = dyry(sloy(fn, 1)); c = d[0]; print(fn.split('/')[-1], '| провод Ø%.1f, центр (%.1f, %.1f)' % c[:3]); S = [(a, round(x - c[1], 1), round((y - c[2]) * zerk, 1)) for a, x, y, _ in d[1:] if a < 6]; print('   саморезы:', S); return S
a, b = otn(sys.argv[1], 1), otn(sys.argv[2], -1)
for q in b: print('   расхождение %.2f мм' % min(np.hypot(q[1] - p[1], q[2] - p[2]) for p in a))
