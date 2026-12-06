"""Стол: 5 фигурок (гнездо снизу) + 5 ножек №9 (печать стоя). Цвета: белый, чёрный, красный, зелёный."""
import numpy as np, trimesh, os, pymeshlab
from scipy.spatial import cKDTree
import sys; sys.path.insert(0,'../zj'); import peg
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
os.makedirs('dist3', exist_ok=True)
d = np.load('body2c.npz'); V, F, C = dec(d['V'], d['F'], d['C'], 200000)
q = peg.peg().to_mesh(); Vp = np.asarray(q.vert_properties)[:, :3].astype(float); Fp = np.asarray(q.tri_verts)
sc = trimesh.Scene(); sc.add_geometry(tri(V, F, C), 'паровоз'); sc.add_geometry(tri(Vp + [-20, 16, 0], Fp, np.full(len(Fp), 3)), 'ножка')
sc.export('dist3/паровоз_санты.glb'); tri(V, F, C).export('dist3/паровоз_санты_без_ножки.glb')
for f in sorted(os.listdir('dist3')): print(f, os.path.getsize('dist/' + f) // 1024, 'КБ')
