"""Садится ли ёлка в паз подставки, по нитям обоих файлов: python3 posadka_pod.py подставка.gcode низ_ёлки.gcode [пол паза=54]
Ёлку ставят прямо сверху, поэтому каждый слой борта и язычков сверяется со всеми слоями ёлки, которые проходят мимо него. Зазор — от края нити до края нити."""
import sys, re, numpy as np
from scipy.spatial import cKDTree
H = float(sys.argv[3]) if len(sys.argv) > 3 else 54.; r = re.compile(r'([XYZE])(-?\d*\.?\d+)')
def sloi(f, lo, hi):
    x = y = z = 0.; Q = {}; go = False
    for l in open(f):
        if l.startswith(';LAYER:'): go = True
        if l[:3] not in ('G0 ', 'G1 ') or not go: continue
        v = dict(r.findall(l.split(';')[0])); nx, ny, z = float(v.get('X', x)), float(v.get('Y', y)), float(v.get('Z', z)); e = float(v.get('E', 0)); d = np.hypot(nx - x, ny - y)
        if e > 0 and d > .02 and lo - 1e-6 < z < hi + 1e-6:
            n = max(1, int(d / .15)); k = (np.arange(n) + .5) / n; Q.setdefault(round(z, 2), []).append(np.c_[x + (nx - x) * k, y + (ny - y) * k, np.full(n, min(.8, e * 2.40528 / d / .3) / 2)])
        x, y = nx, ny
        if z > hi + 5: break
    return {k: np.vstack(q) for k, q in Q.items()}
A = sloi(sys.argv[1], H - .1, H + 15); B = sloi(sys.argv[2], 0, 15); pol = A.pop(round(H, 2)); m = {'борт': 9., 'язычки': 9.}
for h in sorted(A):
    V = np.vstack([B[q] for q in B if q <= h - H + .01]); d, i = cKDTree(V[:, :2]).query(A[h][:, :2]); g = d - A[h][:, 2] - V[i, 2]; R = np.hypot(A[h][:, 0] - 128, A[h][:, 1] - 128); s = []
    for nm, q in (('борт', R > 106.5), ('язычки', R <= 106.5)):
        if q.any(): m[nm] = min(m[nm], g[q].min()); s.append('%s %.2f' % (nm, g[q].min()))
    if round((h - H) / .3) % 5 == 1: print('  на %4.1f мм над полом: %s' % (h - H, ', '.join(s)))
b = B[.3]; d, i = cKDTree(pol[:, :2]).query(b[:, :2]); on = d < pol[i, 2] + .02; an = np.degrees(np.arctan2(b[on, 1] - 128, b[on, 0] - 128)) % 360; dl = .15
print('самый маленький зазор: борт %.2f мм, язычки %.2f мм; первый слой ёлки лежит на полочках %.0f мм нити, секторов по 60° с опорой %d из 6' % (m['борт'], m['язычки'], on.sum() * dl, len(np.unique(an // 60))))
