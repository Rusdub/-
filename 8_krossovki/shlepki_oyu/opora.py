"""Опоры корпуса отдельными деталями: o1 под поднятыми носком и пяткой (снаружи), o2 под аркой верха (внутри), o3 в боковых окнах.
python3 opora.py папка_полей папка_сеток [зазор] -> o1, o2, o3.stl и opora.npy (для naves3.py)"""
import sys, numpy as np, trimesh, fast_simplification as fs
from scipy import ndimage as nd
from skimage.measure import marching_cubes
A, OUT = sys.argv[1:3]; GAP = float(sys.argv[3]) if len(sys.argv) > 3 else .3; F = np.load(A + '/F.npy'); o = dict(np.load(A + '/os.npz')); x, y, z = o['x'], o['y'], o['z']; st = x[1] - x[0]; b = F > 0; nz = len(z); X, Y = np.meshgrid(x, y, indexing='ij'); D, zb = o['D'], o['zb']; Z = z[None, None]
sd = lambda m: (nd.distance_transform_edt(m) - nd.distance_transform_edt(~m)) * st
def out(f, n, k=.9):
    v = np.pad(f, 1, constant_values=-1.); V, T, _, _ = marching_cubes(np.clip(v, -2, 2), 0.); P = (V - 1) * st + [x[0], y[0], z[0]]; P[:, 2] = np.maximum(P[:, 2], 0); M = trimesh.Trimesh(P, T); M = M if M.volume > 0 else (M.invert() or M); v_, f_ = fs.simplify(np.asarray(M.vertices, np.float32), np.asarray(M.faces, np.int32), k, agg=3); M = trimesh.Trimesh(v_, f_); M.export(OUT + '/%s.stl' % n); print(n, 'объём %.0f см³' % (M.volume / 1000), 'граней', len(f_), M.bounds.round(1).tolist())
def krup(m, a): l, n = nd.label(m); q = nd.sum(m, l, range(1, n + 1)) * st * st; return np.isin(l, 1 + np.nonzero(q > a)[0])
# 1: снаружи, под подъёмом низа
g = np.gradient(nd.gaussian_filter(zb, 1.), st); m = krup(nd.binary_opening((np.hypot(*g) < 1.02) & (zb > .75) & (D > 1.), iterations=2), 60); f1 = np.minimum(np.minimum(zb[:, :, None] - GAP - Z, Z + .6), sd(m)[:, :, None]).astype(np.float32); out(f1, 'o1')
# 2: внутри, под аркой: потолок полости там, где он положе 45°; книзу опора уже
k = np.arange(nz); up = np.where(b.any(2), nz - 1 - np.argmax(b[:, :, ::-1], 2), 0); inn = (~b) & (k[None, None] < up[:, :, None]) & (Z > 58); has = inn.any(2); top = nz - 1 - np.argmax(inn[:, :, ::-1], 2); a, c = np.indices(has.shape); f0 = F[a, c, top]; fu = F[a, c, np.minimum(top + 1, nz - 1)]; zc = z[top] + st * np.clip(f0 / (f0 - fu + 1e-9), 0, 1); has &= (np.abs(X) < 60) & (Y > -14) & (Y < 106); zc = np.where(has, zc, 0)
zs = nd.gaussian_filter(np.where(has, zc, 0), 2) / np.maximum(nd.gaussian_filter(has.astype(float), 2), .05); g = np.gradient(zs, st); m = krup(nd.binary_opening(has & (np.hypot(*g) < 1.03), iterations=3), 400); print('под аркой %.0f см²' % (m.sum() * st * st / 100), 'потолок', zc[m].min().round(1), zc[m].max().round(1), 'x', x[m.any(1)][[0, -1]].round(), 'y', y[m.any(0)][[0, -1]].round())
zi = zc.copy(); zi[~m] = 0; i = nd.distance_transform_edt(~m, return_distances=False, return_indices=True); zi = nd.gaussian_filter(zi[tuple(i)], 1.); dm = sd(m); f2 = np.minimum(np.minimum(zi[:, :, None] - GAP - Z, Z - 9.9), dm[:, :, None] - np.clip((zi[:, :, None] - Z) * .7, 0, 17)).astype(np.float32); out(f2, 'o2', .95)
# 3: в окнах, между стенками окна
do, vy, Dk = o['do'][None], o['vyem'][None], o['Dk'][None]; f3 = np.minimum(np.minimum(do - GAP, D[:, :, None] - vy - .15), Dk - D[:, :, None] - .15); f3 = np.where(np.abs(X)[:, :, None] > 15, f3, -1.).astype(np.float32); out(f3, 'o3')
np.save(A + '/opora.npy', (f1 > -.05) | (f2 > -.05) | (f3 > -.05))
# под стопой в полу корпуса сетка плотнее
sys.path.insert(0, '.'); import forma as f, shapely
from shapely.geometry import Polygon
P = Polygon(f.kontur()[0]).buffer(-14).simplify(.2); d = trimesh.creation.extrude_polygon(P, 10.3); d.export(OUT + '/den.stl'); print('den %.0f см²' % (P.area / 100))
