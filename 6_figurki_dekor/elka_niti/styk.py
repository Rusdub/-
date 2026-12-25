"""Стык двух частей по G-code: язычки низа против нитей верха, на одной высоте над стыком: python3 -I styk.py низ.gcode верх.gcode"""
import re, sys, numpy as np
from scipy.spatial import cKDTree
r = re.compile(r'([XYZE])(-?\d*\.?\d+)')
def layers(f):
    x = y = z = 0.; L = {}
    for l in open(f):
        if l[:3] not in ('G0 ', 'G1 '): continue
        v = dict(r.findall(l.split(';')[0])); nx, ny, z = float(v.get('X', x)), float(v.get('Y', y)), float(v.get('Z', z)); d = float(np.hypot(nx - x, ny - y))
        if float(v.get('E', 0)) > 0 and d > .01 and 1 < nx < 255 and ny > .5:
            t = np.linspace(0, 1, max(2, int(d / .1) + 1)); L.setdefault(round(z, 2), []).append(np.c_[x + (nx - x) * t, y + (ny - y) * t])
        x, y = nx, ny
    return {k: np.concatenate(v) for k, v in L.items()}
A, B = layers(sys.argv[1]), layers(sys.argv[2]); za = sorted(A); rad = lambda p: np.hypot(p[:, 0] - 128, p[:, 1] - 128); W = .42
top = [z for z in za if rad(A[z]).max() - rad(A[z]).min() < 4 and z > 200]; zs = round(top[0] - .3, 2)
print('стык на %.1f мм, язычки %d слоёв, высота %.1f мм; весь низ %.1f, верх %.1f, вместе %.1f мм' % (zs, len(top), len(top) * .3, za[-1], max(B), zs + max(B)))
for z in top[::3] + [top[-1]]:
    b = B[round(z - zs, 2)]; d, i = cKDTree(b).query(A[z]); k = int(d.argmin()); print('  над стыком %.1f мм: зазор язычок — верх %.2f мм (наружный край язычка R %.2f, нити верха изнутри R %.2f)' % (z - zs, d.min() - W, rad(A[z]).max() + W / 2, rad(b).min() - W / 2))
a = A[zs]; b = B[min(B)]; d = cKDTree(a).query(b)[0]; print('верх стоит на низе: касается %.0f мм нити из %.0f; радиусы лучей: низ %.1f, верх %.1f' % ((d < .3).sum() * .1, len(b) * .1, rad(a).max(), rad(b).max()))
