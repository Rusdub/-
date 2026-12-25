"""Клог -> сетки по цветам для нарезки: python3 setka.py папка [шаг=.5]. Правый; левый — зеркало (LEV=1 в narezka)."""
import sys, os, numpy as np, klog as k, trimesh
from multiprocessing import get_context
from scipy.ndimage import distance_transform_edt as EDT, gaussian_filter as GF, label
from skimage.measure import marching_cubes
OUT = sys.argv[1]; st = float(sys.argv[2]) if len(sys.argv) > 2 else .5; K, f = k.K, k.f; g = k.Grid(st, -76., 76., -146., 158.); N = int(108 / st) + 2
PY, PZ, RO = -20., 53.5, 3.55 / K                                   # ушко под заклёпку ремешка: место и радиус дырки
def one(i):
    z = (i - .5) * st
    if z < 0: return np.full(g.D.shape, -3., np.float32), np.zeros(g.D.shape, np.uint8)
    F, C = k.layer(g, z); F = F.astype(np.float32)
    if abs(z - PZ) < RO + 5:
        m = np.abs(g.Y - PY) < RO + 5; n = f.inner(g.X[m], g.Y[m], z, g.D[m]); ro = np.hypot(g.Y[m] - PY, z - PZ); w = np.minimum(np.minimum(n, k.T + .3 - n), RO + 4.2 - ro); a = F[m]; b = w > a; a = np.where(b, w, a); c = C[m]; c[b & (w > -.8)] = k.GR; C[m] = c; F[m] = np.where((n > -4) & (n < 12), np.minimum(a, ro - RO), a)
    if os.environ.get('CVET') != '1': C = np.full(C.shape, k.GR, np.uint8)          # владелец 25.12.2026: весь зелёный
    return np.clip(F, -3, 3), C
if __name__ == '__main__':
    with get_context('fork').Pool(4) as p: L = p.map(one, range(N), chunksize=3)
    F = np.stack([a for a, _ in L]); C = np.stack([c for _, c in L]); np.save(OUT + '/F.npy', F.astype(np.float16)); np.save(OUT + '/C.npy', C)
    x = np.array([v for v in np.arange(30, 75, .1) if 0 < f.inner(np.array([v]), np.array([PY]), PZ)[0] < k.T]); print('стенка у заклёпки x %.1f…%.1f (настоящих мм %.1f…%.1f)' % (x.min(), x.max(), x.min() * K, x.max() * K))
