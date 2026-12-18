import numpy as np, trimesh
from scipy import ndimage as nd
from skimage.measure import marching_cubes
d = np.load('raw.npz'); V, F = d['V'], d['F']; h = 0.32
tm = trimesh.Trimesh(V, F, process=False)
pts, _ = trimesh.sample.sample_surface(tm, int(tm.area / (h * h * 0.15)))
lo = pts.min(0) - 3 * h; idx = np.floor((pts - lo) / h).astype(np.int32); shp = idx.max(0) + 4
G = np.zeros(shp, bool); G[tuple(idx.T)] = True; del pts, idx
G = nd.binary_dilation(G, iterations=1)
lab, n = nd.label(~G); solid = lab != lab[0, 0, 0]; del lab, G
vs, fs, _, _ = marching_cubes(np.pad(solid, 1).astype(np.float32), 0.5, step_size=1)
vs = (vs - 1) * h + lo + h / 2
m = trimesh.Trimesh(vs, fs[:, ::-1]); print('watertight', m.is_watertight, 'faces', len(m.faces))
import pymeshlab
ms = pymeshlab.MeshSet(); ms.add_mesh(pymeshlab.Mesh(m.vertices, m.faces))
ms.meshing_decimation_quadric_edge_collapse(targetfacenum=400000, preservenormal=True, preservetopology=True, qualitythr=0.5, planarquadric=True)
q = ms.current_mesh(); np.savez('vox.npz', V=q.vertex_matrix(), F=q.face_matrix())
import manifold3d as mf
M = mf.Manifold(mf.Mesh(vert_properties=q.vertex_matrix().astype(np.float32), tri_verts=q.face_matrix().astype(np.uint32)))
print(M.status().name, [round(p.volume()) for p in sorted(M.decompose(), key=lambda p: -p.volume())[:5]])
