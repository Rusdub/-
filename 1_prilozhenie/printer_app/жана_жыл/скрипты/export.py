"""Стол: 5 фигурок (гнездо снизу) + 5 ножек №9 (печать стоя). Цвета: белый, чёрный, красный, зелёный."""
import numpy as np, trimesh, os, pymeshlab
from scipy.spatial import cKDTree
import peg
PAL = np.array([[242, 240, 234], [30, 30, 30], [200, 32, 40], [38, 150, 75]])
def tri(V, F, C):
    vv = V[F].reshape(-1, 3); vv = np.c_[vv[:, 0], vv[:, 2], -vv[:, 1]]
    col = PAL[np.repeat(C, 3)]
    return trimesh.Trimesh(vv, np.arange(len(vv)).reshape(-1, 3), vertex_colors=np.c_[col, np.full(len(vv), 255)].astype(np.uint8), process=False)
def dec(V, F, C, n=150000):
    ms = pymeshlab.MeshSet(); ms.add_mesh(pymeshlab.Mesh(V, F))
    ms.meshing_decimation_quadric_edge_collapse(targetfacenum=n, preservenormal=True, preservetopology=True, qualitythr=0.6, planarquadric=True)
    m = ms.current_mesh(); V2, F2 = m.vertex_matrix(), m.face_matrix()
    _, nn = cKDTree(V[F].mean(1)).query(V2[F2].mean(1)); return V2, F2, C[nn]
os.makedirs('dist', exist_ok=True)
pos = [(-28, 14), (0, 14), (28, 14), (-14, -14), (14, -14)]
sc = trimesh.Scene(); vw = trimesh.Scene()
q = peg.peg().to_mesh(); Vp = np.asarray(q.vert_properties)[:, :3].astype(float); Fp = np.asarray(q.tri_verts)
for k in range(5):
    d = np.load(f'w{k}.npz'); V, F, C = dec(d['V'], d['F'], d['C']); nm = str(d['name'])
    np.savez_compressed(f'e{k}.npz', V=V, F=F, C=C, name=nm)
    sc.add_geometry(tri(V + [pos[k][0], pos[k][1], 0], F, C), nm)
    sc.add_geometry(tri(Vp + [-34 + 17 * k, -36, 0], Fp, np.full(len(Fp), 1)), f'ножка_{k + 1}')
    t = tri(V, F, C); t.export(f'dist/{nm}.glb')
sc.export('dist/жана_жыл_стол.glb')
for f in sorted(os.listdir('dist')): print(f, os.path.getsize('dist/' + f) // 1024, 'КБ')
