import numpy as np, pymeshlab, manifold3d as mf, trimesh
from scipy.cluster.vq import vq
from scipy.spatial import cKDTree
from rd import read
v, t, c = read('src.bin')[0]
rgb = np.c_[(c >> 16) & 255, (c >> 8) & 255, c & 255].astype(float)
cents = np.array([[85,45,32],[237,236,236],[103,95,88],[32,16,12],[166,89,63],[188,156,142],[151,5,12]], float)
MAP = np.array([1, 0, 3, 3, 1, 1, 2])          # 0 белый, 1 кирпич, 2 красный, 3 чёрный
lab = MAP[vq(rgb, cents)[0]]
key = np.round(v / 1e-4).astype(np.int64); _, wid, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); inv = inv.ravel()
ms = pymeshlab.MeshSet(); ms.add_mesh(pymeshlab.Mesh(v[wid], inv[t]))
ms.meshing_remove_duplicate_faces(); ms.meshing_remove_null_faces()
ms.meshing_repair_non_manifold_edges(); ms.meshing_repair_non_manifold_vertices()
ms.meshing_decimation_quadric_edge_collapse(targetfacenum=400000, preservenormal=True, preservetopology=True, qualitythr=0.5, planarquadric=True)
ms.meshing_repair_non_manifold_edges(); ms.meshing_repair_non_manifold_vertices(); ms.meshing_close_holes(maxholesize=3000)
m = ms.current_mesh(); V, F = m.vertex_matrix(), m.face_matrix()
M = mf.Manifold(mf.Mesh(vert_properties=V.astype(np.float32), tri_verts=F.astype(np.uint32)))
print('status', M.status().name, len(F))
if M.status().name != 'NoError':
    tm = trimesh.Trimesh(V, F, process=True); ps = []
    for p in tm.split(only_watertight=False):
        if not p.is_watertight: trimesh.repair.fill_holes(p)
        trimesh.repair.fix_normals(p)
        if p.is_watertight: ps.append(p)
        else: print('drop part', len(p.faces), p.area)
    tm = trimesh.util.concatenate(ps); V, F = tm.vertices, tm.faces
    M = mf.Manifold(mf.Mesh(vert_properties=V.astype(np.float32), tri_verts=F.astype(np.uint32))); print('status2', M.status().name)
print('parts', [round(p.volume()) for p in sorted(M.decompose(), key=lambda p: -p.volume())][:10], 'vol', round(M.volume()))
tree = cKDTree(v[t].mean(1)); T = V[F]
q = np.concatenate([T.mean(1), T[:, 0] * .6 + T.mean(1) * .4, T[:, 1] * .6 + T.mean(1) * .4, T[:, 2] * .6 + T.mean(1) * .4])
_, nn = tree.query(q, workers=-1); L = lab[nn].reshape(4, -1)
C = np.array([np.bincount(L[:, i], minlength=4).argmax() for i in range(len(F))])
np.savez_compressed('clean.npz', V=V, F=F, C=C)
