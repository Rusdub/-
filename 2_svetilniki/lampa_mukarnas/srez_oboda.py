"""Обод крупно: сверху срезы стенки (между рёбрами и на ребре), снизу вид снаружи-сверху. python3 -I srez_oboda.py выход.png файл1 файл2"""
import re, sys, numpy as np
from PIL import Image, ImageDraw
def chit(f, zm=16.):
    L = []; x = y = z = 0.; k = -1; w = .45
    for l in open(f):
        if l.startswith(';LAYER:'): k = int(l[7:]); continue
        q = re.search(r' Z([\d.]+)', l)
        if q and l[0] == 'G': z = float(q[1])
        if k >= 0 and z > zm + 3: break
        m = re.match(r'G[01] X([\d.]+) Y([\d.]+)', l)
        if m:
            a, b = float(m[1]), float(m[2]); q = re.search(r' E([\d.]+)', l)
            if q and k >= 0: L.append((x, y, a, b, z, float(q[1]) * 2.405 / max(.01, np.hypot(a - x, b - y))))
            x, y = a, b
    return np.array(L)
O = Image.new('RGB', (1500, 780 * len(sys.argv[2:])), 'white')
for n, f in enumerate(sys.argv[2:]):
    L = chit(f); d = ImageDraw.Draw(O); zz = np.unique(L[:, 4]); hh = dict(zip(zz, np.diff(np.r_[0, zz])))
    f0, f1 = [np.degrees(np.arctan2(L[:, j + 1] - 128, L[:, j] - 128)) % 360 for j in (0, 2)]
    for p, A in enumerate((np.r_[40.:62.:5j])[[0, 1, 2, 3]]):
        k = (np.minimum(f0, f1) <= A) & (np.maximum(f0, f1) > A) & (np.abs(f0 - f1) < 90)
        for q, a, b in zip(L[k], f0[k], f1[k]):
            t = (A - a) / (b - a); r = np.hypot(q[0] + (q[2] - q[0]) * t - 128, q[1] + (q[3] - q[1]) * t - 128); h = hh[q[4]]; w = min(1.2, q[5] / h)
            if r < 117: continue
            X = lambda r: p * 370 + 20 + (r - 117) * 38; Y = lambda z: n * 780 + 760 - z * 46
            d.ellipse([X(r - w / 2), Y(q[4]), X(r + w / 2), Y(q[4] - h)], fill=(205, 120, 50), outline=(70, 30, 10))
        d.text((p * 370 + 20, n * 780 + 5), '%s  %.0f°' % (f.split('/')[-1][-28:], A), fill='red')
O.save(sys.argv[1])
