"""Оригинальная сетка → чистая замкнутая (без изменения формы), ~250 тыс. треугольников, цвет треугольника — от исходного."""
import sys, numpy as np, pymeshlab, manifold3d as mf
from scipy.spatial import cKDTree
from load import rgb
from vox import quant
N = 120000
for n in sys.argv[1:]:
    d = np.load(f'raw/{n}.npz'); v, t, tc = d['v'].astype(float), d['t'], d['tc']
    lab = quant(rgb(tc), n)
    key = np.round(v / 1e-4).astype(np.int64); _, wid, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); inv = inv.ravel()
    ms = pymeshlab.MeshSet(); ms.add_mesh(pymeshlab.Mesh(v[wid], inv[t]))
    ms.meshing_remove_duplicate_faces(); ms.meshing_remove_null_faces()
    ms.meshing_repair_non_manifold_edges(); ms.meshing_repair_non_manifold_vertices()
    ms.meshing_decimation_quadric_edge_collapse(targetfacenum=N, preservenormal=True, preservetopology=True, qualitythr=0.5, planarquadric=True)
    ms.meshing_repair_non_manifold_edges(); ms.meshing_repair_non_manifold_vertices()
    ms.meshing_close_holes(maxholesize=2000)
    m = ms.current_mesh(); V, F = m.vertex_matrix(), m.face_matrix()
    M = mf.Manifold(mf.Mesh(vert_properties=V.astype(np.float32), tri_verts=F.astype(np.uint32)))
    st = M.status().name
    if st != 'NoError':
        import trimesh
        tm = trimesh.Trimesh(V, F, process=True); ps = []
        for p in tm.split(only_watertight=False):
            if not p.is_watertight: trimesh.repair.fill_holes(p)
            trimesh.repair.fix_normals(p)
            if p.is_watertight: ps.append(p)
        tm = trimesh.util.concatenate(ps); V, F = tm.vertices, tm.faces
        M = mf.Manifold(mf.Mesh(vert_properties=V.astype(np.float32), tri_verts=F.astype(np.uint32))); st = M.status().name
    # цвет: голос 4 точек по ближайшим исходным треугольникам
    tree = cKDTree(v[t].mean(1)); T = V[F]
    q = np.concatenate([T.mean(1), T[:, 0] * .6 + T.mean(1) * .4, T[:, 1] * .6 + T.mean(1) * .4, T[:, 2] * .6 + T.mean(1) * .4])
    _, nn = tree.query(q, workers=-1); L = lab[nn].reshape(4, -1)
    C = np.array([np.bincount(L[:, i], minlength=4).argmax() for i in range(len(F))])
    np.savez_compressed(f'raw/{n}_clean.npz', V=V, F=F, C=C)
    print(n, st, len(F), 'объём', round(M.volume(), 1) if st == 'NoError' else '-')
