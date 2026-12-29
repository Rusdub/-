"""Где шнур и плетение висят: python3 -I visit_kontur.py файл.gcode … — доля пути каждого цвета, где под нитью до нитей ниже дальше 0,45 / 0,8 мм, и сколько концов нитей висит."""
import re, sys, math, numpy as np
from scipy.spatial import cKDTree
W = re.compile(r'([XYZE])(-?\d*\.?\d+)')
def main(fn):
    x = y = z = 0.; t = 0; on = False; D = {}; per = 0; kor = 0; retr = 0
    for l in open(fn):
        if l.startswith(';LAYER:'): on = True
        elif l.startswith(';end_gcode'): break
        elif l[:1] == 'T' and l[1:2].isdigit(): t = int(l[1])
        elif l[:3] in ('G0 ', 'G1 '):
            v = {a: float(b) for a, b in W.findall(l.split(';')[0])}; nx, ny, z = v.get('X', x), v.get('Y', y), v.get('Z', z); d = math.hypot(nx - x, ny - y)
            if on and v.get('E', 0) > 0 and d > 0:
                n = max(1, int(d / .3)); f = np.linspace(0, 1, n + 1); D.setdefault(round(z, 2), []).append(np.c_[x + (nx - x) * f, y + (ny - y) * f, np.full(n + 1, t), np.full(n + 1, d / (n + 1))])
            elif on and d > 1.2 and 'E' not in v and z > 3: per += 1; kor += d < 8
            x, y = nx, ny
    Z = sorted(D); D = {k: np.vstack(v) for k, v in D.items()}; R = {q: [0, 0, 0] for q in range(4)}
    for a, b in zip(Z, Z[1:]):
        if b < 2 or b > 236: continue
        q = D[b]; q = q[~((q[:, 0] > 190) & (q[:, 1] > 200))]; p = cKDTree(D[a][:, :2]).query(q[:, :2])[0]
        for c in range(4): m = q[:, 2] == c; R[c][0] += q[m, 3].sum(); R[c][1] += q[m & (p > .45), 3].sum(); R[c][2] += q[m & (p > .8), 3].sum()
    print(fn.split('/')[-1], '| переездов %d, коротких до 8 мм %d |' % (per, kor), ' '.join('слот %d: >0,45 %.1f %%, >0,8 %.2f %% (%.0f мм);' % (c + 1, 100 * b / a, 100 * d / a, d) for c, (a, b, d) in R.items() if a))
for f in sys.argv[1:]: main(f)
