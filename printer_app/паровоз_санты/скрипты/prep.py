import numpy as np, pymeshlab, manifold3d as mf, trimesh, colorsys
from scipy.spatial import cKDTree
d = np.load('raw.npz'); V, F, C = d['V'], d['F'], d['C'].astype(float)
def colmap(rgb):
    r, g, b = rgb.T / 255.0
    h, l, s = np.vectorize(colorsys.rgb_to_hls)(r, g, b); h = h * 360
    out = np.full(len(rgb), 1)
    grey = s < 0.25
    out[grey & (l > 0.55)] = 0; out[grey & (l <= 0.55)] = 1
    col = ~grey
    out[col & ((h < 25) | (h > 330))] = 2
    out[col & (h >= 25) & (h < 70)] = 0          # золото -> белый
    out[col & (h >= 70) & (h < 170)] = 3
    out[col & (h >= 170) & (h < 330)] = 0
    out[col & (l < 0.12) & (s < 0.5)] = 1
    return out
lab = colmap(C)
key = np.round(V / 1e-4).astype(np.int64); _, wid, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
ms = pymeshlab.MeshSet(); ms.add_mesh(pymeshlab.Mesh(V[wid], inv.ravel()[F]))
ms.meshing_remove_duplicate_faces(); ms.meshing_remove_null_faces()
ms.meshing_repair_non_manifold_edges(); ms.meshing_repair_non_manifold_vertices()
ms.meshing_decimation_quadric_edge_collapse(targetfacenum=300000, preservenormal=True, preservetopology=True, qualitythr=0.5, planarquadric=True)
ms.meshing_repair_non_manifold_edges(); ms.meshing_repair_non_manifold_vertices(); ms.meshing_close_holes(maxholesize=3000)
m = ms.current_mesh(); Vd, Fd = m.vertex_matrix(), m.face_matrix()
tm = trimesh.Trimesh(Vd, Fd, process=True); ps = []; drop = 0
for p in tm.split(only_watertight=False):
    if not p.is_watertight: trimesh.repair.fill_holes(p)
    trimesh.repair.fix_normals(p)
    if p.is_watertight: ps.append(p)
    else: drop += p.area
tm = trimesh.util.concatenate(ps)
M = mf.Manifold(mf.Mesh(vert_properties=tm.vertices.astype(np.float32), tri_verts=tm.faces.astype(np.uint32)))
parts = sorted(M.decompose(), key=lambda p: -p.volume())
print(M.status().name, 'parts', [round(p.volume()) for p in parts[:8]], len(parts), 'dropped area', round(drop), 'of', round(tm.area))
np.savez('dec.npz', V=tm.vertices, F=tm.faces)
P = V[F].mean(1); np.save('lab.npy', lab)
