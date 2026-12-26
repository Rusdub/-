"""Поля -> сетки четырёх цветов, облегчённые: python3 setka.py папка_полей папка_сеток"""
import sys, os, numpy as np, trimesh, fast_simplification as fs
from scipy.ndimage import distance_transform_edt as EDT, gaussian_filter as GF, label
from skimage.measure import marching_cubes
from multiprocessing import get_context
A, OUT = sys.argv[1:3]; F = np.load(A + '/F.npy'); C = np.load(A + '/C.npy'); o = dict(np.load(A + '/os.npz')); st = o['x'][1] - o['x'][0]; b = F > 0; l, n = label(b); q = np.bincount(l.ravel()); q[0] = 0; print('кусков', n, 'лишних', q.sum() - q.max()); F[(l != q.argmax()) & b] = -.5; b = l == q.argmax(); CV = (2, 3, 4); lim = int(6 / st ** 3)
del l
for c in CV:
    a, n = label(b & (C == c)); s = np.bincount(a.ravel()); s[0] = 10 ** 9; bad = (s < lim)[a]; print('цвет', c, 'кусков', n, 'мелких', int((s < lim).sum()))
    if bad.any(): i = EDT(bad | ~b, return_distances=False, return_indices=True); C = np.where(bad, C[tuple(i)], C); del i
    del a, bad
q = np.stack([GF((b & (C == c)).astype(np.float32), .8) for c in CV]); C = np.where(b, np.array(CV, np.uint8)[q.argmax(0)], C); del q
i = EDT(~b, return_distances=False, return_indices=True); C = C[tuple(i)]; del i; near = GF(b.astype(np.float32), 1.5) > .001
def mk(c):
    if c == 1:
        v = np.load(A + '/S.npy'); m_, n_ = label(v > 0); q_ = np.bincount(m_.ravel()); q_[0] = 0; v = np.where((m_ == q_.argmax()) | (v <= 0), v, -.5); v = np.pad(np.maximum(v, -3), 1, constant_values=-3.); V, T, _, _ = marching_cubes(v, 0.); P = (V - 1) * st + [o['x'][0], o['y'][0], o['z'][0]]; M = trimesh.Trimesh(P, T); M.apply_translation([0, 0, -P[:, 2].min()]); return obleg(c, M, T, .93)
    m = (C == c).astype(np.float32); d = (GF(m, .7) - .5) * 3.6 + .02; v = np.minimum(F, d); v[~near] = -1; v = np.pad(v, 1, constant_values=-1.); V, T, _, _ = marching_cubes(v, 0.); P = (V - 1) * st + [o['x'][0], o['y'][0], o['z'][0]]; P[:, 2] = np.maximum(P[:, 2] - st / 2, 0); M = trimesh.Trimesh(P, T)
    return obleg(c, M, T, {2: .9, 3: .75, 4: .8}[c])
def obleg(c, M, T, k):
    if M.volume < 0: M.invert()
    v_, f_ = fs.simplify(np.asarray(M.vertices, np.float32), np.asarray(M.faces, np.int32), k, agg=3); m2 = trimesh.Trimesh(v_, f_); m2.export(OUT + '/c%d.stl' % c); return '%d: %.1f см³, граней %d -> %d, было замкнуто %s, %s' % (c, m2.volume / 1000, len(T), len(f_), M.is_watertight, m2.bounds.round(1).tolist())
if __name__ == '__main__':
    with get_context('fork').Pool(3) as p: print('\n'.join(p.map(mk, (1,) + CV, chunksize=1)))
