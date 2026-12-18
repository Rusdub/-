"""Утолщение только тонких мест (кольцо, звёзды, бахрома, корона) до MIN мм: вершины сдвигаются наружу по нормали.
Толщина — луч внутрь до противоположной стороны. Остальная форма не меняется.
python3 thicken.py clean/NN.glb thick/NN.glb [MIN]"""
import sys, os, numpy as np, trimesh
from scipy.sparse import coo_matrix
src, dst = sys.argv[1], sys.argv[2]; MIN = float(sys.argv[3]) if len(sys.argv) > 3 else 0.85
sc = trimesh.load(src); out = trimesh.Scene()
for name, g in sc.geometry.items():
    if len(g.faces) < 2000:                                  # пробка — как есть
        out.add_geometry(g, name); continue
    V, F, C = g.vertices.copy(), g.faces, g.visual.vertex_colors
    key = np.round(V / 1e-5).astype(np.int64)
    _, wid, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); inv = inv.ravel()
    W = V[wid]; WF = inv[F]
    m = trimesh.Trimesh(W, WF, process=False)
    if m.volume < 0: m.invert(); WF = m.faces
    N = m.vertex_normals
    org = W - N * 1e-3
    loc, ri, ti = m.ray.intersects_location(org, -N, multiple_hits=False)
    t = np.full(len(W), np.inf); t[ri] = np.linalg.norm(loc - org[ri], axis=1)
    push = np.clip((MIN - t) / 2, 0, 0.35)
    # сгладить сдвиг по соседям, чтобы не было ступенек
    e = m.edges_unique; A = coo_matrix((np.ones(len(e) * 2), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), shape=(len(W), len(W))).tocsr()
    deg = np.maximum(np.asarray(A.sum(1)).ravel(), 1)
    p = push.copy()
    for _ in range(6): p = np.maximum(push, (A @ p) / deg * 0.9)   # не меньше нужного, плавно к краям
    W2 = W + N * p[:, None]
    print(name, 'вершин', len(W), 'тонких', int((push > 0).sum()), f'({(push > 0).mean() * 100:.1f}%)', 'макс сдвиг %.2f мм' % p.max())
    out.add_geometry(trimesh.Trimesh(W2[inv], F, vertex_colors=C, process=False), name)
os.makedirs(os.path.dirname(dst), exist_ok=True); out.export(dst); print('→', dst)
