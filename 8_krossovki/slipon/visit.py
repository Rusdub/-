"""Где нить висит дальше 0,45 мм от прошлого слоя, без стельки (там мост между волнами): python3 -I visit.py файл.gcode"""
import re, sys, math, numpy as np
from scipy.spatial import cKDTree
from multiprocessing import get_context
L = []; Z = []; x = y = z = 0.; t = 0; cur = None; r = re.compile(r'([XYZE])(-?\d*\.?\d+)')
for l in open(sys.argv[1], errors='ignore'):
    if l.startswith(';LAYER:'): cur = []; L.append(cur); Z.append(z); continue
    if l[0] == 'T' and l[1:2].isdigit(): t = int(l[1]); continue
    if l[:2] not in ('G0', 'G1'): continue
    v = {a: float(b) for a, b in r.findall(l.split(';')[0])}; nx, ny, z = v.get('X', x), v.get('Y', y), v.get('Z', z); d = math.hypot(nx - x, ny - y)
    if cur is not None:
        Z[-1] = z if v.get('E', 0) > 0 else Z[-1]
        if v.get('E', 0) > 0 and d > .02 and not (nx > 206 and ny < 56): cur.append((x, y, nx, ny, t))
    x, y = nx, ny
def pts(S, s=.25):
    S = np.array(S, float).reshape(-1, 5); d = np.hypot(S[:, 2] - S[:, 0], S[:, 3] - S[:, 1]); n = (d / s).astype(int) + 2; i = np.repeat(np.arange(len(S)), n); o = np.concatenate([np.linspace(0, 1, a) for a in n]) if len(n) else np.zeros(0); return np.c_[S[i, 0] + (S[i, 2] - S[i, 0]) * o, S[i, 1] + (S[i, 3] - S[i, 1]) * o], S[i, 4], np.repeat(d / np.maximum(n - 1, 1), n)
def f(k):
    if not L[k] or not L[k - 1]: return []
    P, T, w = pts(L[k]); d, _ = cKDTree(pts(L[k - 1])[0]).query(P, distance_upper_bound=6); d = np.minimum(d, 6); out = []
    for a in (0, 2, 3):
        m = (T == a) & (d > .47)
        if m.any(): i = np.where(m)[0]; j = i[d[i].argmax()]; out.append((k, round(Z[k], 2), a, round(float(w[m].sum()), 1), round(float(d[j]), 2), P[j].round(0).astype(int).tolist()))
    return out
if __name__ == '__main__':
    with get_context('fork').Pool(3) as p: R = [q for a in p.map(f, range(1, len(L)), chunksize=8) for q in a]
    for lo, hi in ((0, 6), (6, 26), (26, 42), (42, 60), (60, 76), (76, 200)):
        q = [a for a in R if lo <= a[1] < hi]; print('z %d–%d: висит %.0f мм нити; худшие (слой, z, цвет, мм, до опоры, место):' % (lo, hi, sum(a[3] for a in q)), sorted(q, key=lambda a: -a[4])[:4], '| длиннее всего:', sorted(q, key=lambda a: -a[3])[:2])
