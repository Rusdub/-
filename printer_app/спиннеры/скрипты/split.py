"""a.glb / b.glb → items_X.npz: по каждому спиннеру — точки поверхности с цветом (для вида сверху) и нормаль плоскости."""
import sys, numpy as np, trimesh
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
X = sys.argv[1]
sc = trimesh.load(f'{X}.glb'); g = list(sc.geometry.values())[0]
V, F = g.vertices, g.faces; uv = g.visual.uv
tex = np.asarray(g.visual.material.baseColorTexture.convert('RGB'))
th, tw = tex.shape[:2]
# компоненты по склеенным вершинам
key = np.round(V / 1e-6).astype(np.int64); _, inv = np.unique(key, axis=0, return_inverse=True); inv = inv.ravel()
e = np.r_[inv[F[:, [0, 1]]], inv[F[:, [1, 2]]]]
n, lab = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(inv.max() + 1,) * 2), directed=False)
fl = lab[inv[F[:, 0]]]
bb = np.array([np.r_[V[F[fl == i]].reshape(-1, 3).min(0), V[F[fl == i]].reshape(-1, 3).max(0)] for i in range(n)])
# компоненты одного спиннера: рамки пересекаются (с запасом)
pad = 0.004
ov = ((bb[:, None, :3] - pad <= bb[None, :, 3:]) & (bb[None, :, :3] - pad <= bb[:, None, 3:])).all(-1)
m2, grp = connected_components(coo_matrix(ov), directed=False)
print(X, 'компонент', n, 'спиннеров', m2)
items = []
for k in range(m2):
    fi = np.where(grp[fl] == k)[0]
    P = V[F[fi]]
    c = P.reshape(-1, 3).mean(0)
    # плоскость спиннера: самая тонкая ось рамки
    ext = P.reshape(-1, 3).max(0) - P.reshape(-1, 3).min(0); ax = int(np.argmin(ext))
    # плотные точки на треугольниках + цвет текстуры
    L = np.linalg.norm(P - P[:, [1, 2, 0]], axis=2).max(1); nsub = np.clip(np.ceil(L / (ext.max() / 900)).astype(int), 1, 12)
    pts, cols = [], []
    for s in np.unique(nsub):
        ii = fi[nsub == s]; a, b = np.meshgrid(np.arange(s + 1), np.arange(s + 1)); mm = a + b <= s
        w = np.c_[a[mm], b[mm], s - a[mm] - b[mm]] / s
        pts.append(np.einsum('kw,twc->tkc', w, V[F[ii]]).reshape(-1, 3))
        u = np.einsum('kw,twc->tkc', w, uv[F[ii]]).reshape(-1, 2)
        cols.append(tex[np.clip(((1 - u[:, 1]) % 1 * th).astype(int), 0, th - 1), np.clip((u[:, 0] % 1 * tw).astype(int), 0, tw - 1)])
    pts = np.concatenate(pts); cols = np.concatenate(cols)
    items.append(dict(c=c, ax=ax, ext=ext, pts=pts.astype(np.float32), cols=cols.astype(np.uint8)))
    print(k, 'центр', c.round(3), 'размер', ext.round(3), 'ось', ax, 'точек', len(pts))
# порядок: ряды как на картинке (сверху вниз, слева направо)
np.save(f'items_{X}.npy', np.array(items, dtype=object), allow_pickle=True)
