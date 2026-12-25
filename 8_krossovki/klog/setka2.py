"""Второй шаг: поля -> замкнутые сетки зелёного, синего, красного (настоящие мм). python3 setka2.py папка [шаг]"""
import sys, numpy as np, trimesh
from scipy.ndimage import distance_transform_edt as EDT, gaussian_filter as GF, label
from skimage.measure import marching_cubes
from multiprocessing import get_context
OUT = sys.argv[1]; st = float(sys.argv[2]) if len(sys.argv) > 2 else .5; K = 175 / 255.; F = np.load(OUT + '/F.npy').astype(np.float32); C = np.load(OUT + '/C.npy')
b = F > 0; l, n = label(b); q = np.bincount(l.ravel()); q[0] = 0; main = q.argmax(); print('кусков', n, 'лишних вокселей', int(q.sum() - q[main])); F[(l != main) & b] = -.5; b = l == main; C[C == 2] = 4; C[b & (C == 0)] = 1
CV = [c for c in (1, 3, 4) if (b & (C == c)).any()]
for c in CV:                                              # крошки цвета перекрасить в соседний
    a, n = label(b & (C == c)); s = np.bincount(a.ravel()); s[0] = 10 ** 9; bad = (s < 700)[a]; print('цвет', c, 'кусков', n, 'мелких', int((s < 700).sum()))
    if bad.any(): i = EDT(bad | ~b, return_distances=False, return_indices=True); C = np.where(bad, C[tuple(i)], C)
for _ in range(2): q = np.stack([GF((b & (C == c)).astype(np.float32), 1.7) for c in CV]); C = np.where(b, np.array(CV, C.dtype)[q.argmax(0)], C) if len(CV) > 1 else C      # тонкие цветные нитки убрать
i = EDT(~b, return_distances=False, return_indices=True); C = C[tuple(i)]; near = GF(b.astype(np.float32), 1.5) > .001
def mk(c):
    m = (C == c).astype(np.float32); d = (GF(m, .9) - .5) * 4.5 + .03; v = np.minimum(F, d); v[~near] = -1; v = np.pad(v, 1, constant_values=-1.); V, T_, _, _ = marching_cubes(v, 0.); V = (V - 1) * st; P = np.c_[V[:, 2] - 76., V[:, 1] - 146., V[:, 0] - st / 2] * K; P[:, 2] = np.maximum(P[:, 2], 0)
    M = trimesh.Trimesh(P, T_[:, ::-1]); M = M if M.volume > 0 else trimesh.Trimesh(P, T_); return c, M
if __name__ == '__main__':
    with get_context('fork').Pool(3) as p: R = p.map(mk, CV)
    for c, M in R: M.export(OUT + '/c%d.stl' % c); print(c, 'объём %.1f см³' % (M.volume / 1000), 'граней', len(M.faces), 'замкнут', M.is_watertight, M.bounds.round(1).tolist())
