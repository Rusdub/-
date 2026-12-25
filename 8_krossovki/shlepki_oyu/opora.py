"""Опора под аркой верха: пластина под потолком полости там, где он положе 45°; движок сам опускает её до стельки. python3 opora.py папка_полей папка_сеток [зазор]"""
import sys, numpy as np, trimesh
from scipy import ndimage as nd
A, OUT = sys.argv[1:3]; GAP = float(sys.argv[3]) if len(sys.argv) > 3 else .3; F = np.load(A + '/F.npy'); o = dict(np.load(A + '/os.npz')); x, y, z = o['x'], o['y'], o['z']; st = x[1] - x[0]; b = F > 0
nz = len(z); k = np.arange(nz); up = np.where(b.any(2), nz - 1 - np.argmax(b[:, :, ::-1], 2), 0)            # верхняя точка тела
# идём вниз сквозь верх до пустоты под ним
inn = (~b) & (k[None, None] < up[:, :, None]) & (z[None, None] > 40); has = inn.any(2); top = nz - 1 - np.argmax(inn[:, :, ::-1], 2); a, c = np.indices(has.shape); f0 = F[a, c, top]; f1 = F[a, c, np.minimum(top + 1, nz - 1)]; zc = z[top] + st * np.clip(f0 / (f0 - f1 + 1e-9), 0, 1); zc = np.where(has, zc, 0)
X, Y = np.meshgrid(x, y, indexing='ij'); has &= (np.abs(X) < 60) & (Y > -10) & (Y < 104); zs = nd.gaussian_filter(np.where(has, zc, 0), 2) / np.maximum(nd.gaussian_filter(has.astype(float), 2), .05); gx, gy = np.gradient(zs, st); m = has & (np.hypot(gx, gy) < 1.0); m = nd.binary_opening(nd.binary_erosion(m, iterations=1), iterations=3); l, n = nd.label(m); m = l == 1 + np.argmax(nd.sum(m, l, range(1, n + 1)))
print('под аркой площадь %.0f см²' % (m.sum() * st * st / 100), 'x', x[m.any(1)][[0, -1]].round(), 'y', y[m.any(0)][[0, -1]].round(), 'потолок', zc[m].min().round(1), zc[m].max().round(1)); q = 3; M = m[::q, ::q]; Z = nd.minimum_filter(np.where(m, zc, 999), 3)[::q, ::q] - GAP; xs, ys = x[::q], y[::q]; H = 1.2
idx = -np.ones(M.shape, int); I = np.argwhere(M); idx[M] = np.arange(len(I)); P = np.c_[xs[I[:, 0]], ys[I[:, 1]], Z[M]]; n = len(P); V = np.r_[P, P - [0, 0, H]]; T = []
C = M[:-1, :-1] & M[1:, :-1] & M[:-1, 1:] & M[1:, 1:]; E = {}
for i, j in np.argwhere(C):
    a, b_, c, d = idx[i, j], idx[i + 1, j], idx[i + 1, j + 1], idx[i, j + 1]
    for t in ((a, b_, c), (a, c, d)): T += [t, (t[2] + n, t[1] + n, t[0] + n)]
    for e in ((a, b_), (b_, c), (c, d), (d, a)): E[e] = 1
for e in E:
    if (e[1], e[0]) not in E: u, v = e; T += [(v, u, u + n), (v, u + n, v + n)]
g = trimesh.Trimesh(V, T); print('замкнута', g.is_watertight, 'объём %.1f' % (g.volume / 1000)); g.export(OUT + '/sup.stl')
