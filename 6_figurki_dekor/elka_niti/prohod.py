"""Проход снизу внутрь ёлки по нитям из файла: python3 -I prohod.py низ.gcode — на какой высоте какой самый узкий радиус и насколько дальше уходят углы.
Нужно для подставки: она входит снизу, поворачивается и цепляется выступами за нижние нити."""
import re, sys, math, numpy as np
r = re.compile(r'([XYZE])(-?\d*\.?\d+)'); x = y = z = 0.; Q = {}; L = -1
for l in open(sys.argv[1]):
    if l.startswith(';LAYER:'):
        L = int(l[7:]);
        if L > 140: break
        continue
    if l[:3] not in ('G0 ', 'G1 ') or L < 0: continue
    v = dict(r.findall(l.split(';')[0])); nx, ny, z = float(v.get('X', x)), float(v.get('Y', y)), float(v.get('Z', z)); e = float(v.get('E', 0)); d = math.hypot(nx - x, ny - y)
    if e > 0 and d > .02: Q.setdefault(L, [z, []])[1].append((x, y, nx, ny, e * 2.40528 / d / .3))
    x, y = nx, ny
T = np.radians(np.arange(0, 360, .5)); R = {}
for L, (z, S) in Q.items():
    S = np.array(S); n = np.maximum(1, np.ceil(np.hypot(S[:, 2] - S[:, 0], S[:, 3] - S[:, 1]) / .3)).astype(int); i = np.repeat(np.arange(len(S)), n); k = (np.arange(n.sum()) - np.repeat(np.cumsum(n) - n, n) + .5) / n[i]
    X = S[i, 0] + (S[i, 2] - S[i, 0]) * k - 128; Y = S[i, 1] + (S[i, 3] - S[i, 1]) * k - 128; q = np.hypot(X, Y) - np.minimum(S[i, 4], .8) / 2; a = (np.degrees(np.arctan2(Y, X)) * 2 % 720).astype(int); m = np.full(720, 1e9); np.minimum.at(m, a, q); R[L] = (z, m)
print('высота мм | самое узкое, радиус | угол прохода, радиус | поворот угла °')
for L in list(range(0, 41, 5)) + [60, 80, 100, 116, 130]:
    z, m = R[L]; j = int(np.argmax(np.where(m > 1e8, 0, m))); print('%6.1f %10.1f %14.1f %10.1f' % (z, m.min(), np.where(m > 1e8, 0, m).max(), (j / 2) % 30))
lo = min(m.min() for z, m in R.values() if z <= 3.1); print('вход снизу Ø%.1f; ниже 9 мм самое узкое Ø%.1f; на 15-35 мм самое узкое Ø%.1f' % (2 * lo, 2 * min(m.min() for z, m in R.values() if z <= 9), 2 * min(m.min() for z, m in R.values() if 15 <= z <= 35)))
