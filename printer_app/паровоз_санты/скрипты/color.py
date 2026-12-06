import numpy as np, json, manifold3d as mf, trimesh
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
x = json.load(open('xf.json')); CH0 = np.array([17.2, -22.6])
d = np.load('raw.npz'); P = d['V'][d['F']].mean(1); lab = np.load('lab.npy')
r = np.hypot(P[:, 0] - CH0[0], P[:, 1] - CH0[1]); ch = (r < 11) & (P[:, 2] > 6)
P[ch, :2] = CH0 + (P[ch, :2] - CH0) * x['K']
P = (P - [CH0[0], CH0[1], -50]) * x['S']; a = np.radians(x['ang'])
P[:, :2] = P[:, :2] @ np.array([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]]) + x['flue_c']
b = np.load('body0.npz'); V, F = b['V'].astype(float), b['F'].astype(np.int64); c = V[F].mean(1)
dd, nn = cKDTree(P).query(c, workers=-1); C = lab[nn]
C[(dd > 0.4) & (c[:, 2] < 9.5)] = 1                    # низ: воронка, гнездо — чёрные
sh = np.load('shell.npz'); import manifold3d as mf
SHM = mf.Manifold(mf.Mesh(vert_properties=np.array(sh['V'], np.float32), tri_verts=np.array(sh['F'], np.uint32))).refine_to_length(0.4).to_mesh()
ds, _ = cKDTree(np.asarray(SHM.vert_properties)[:, :3]).query(c)
C[(dd > 0.4) & (ds < 0.3) & (c[:, 2] > 2.0)] = 0       # горка над воронкой снаружи — снег
G = (C == 1) & (c[:, 2] > 1.45)                          # всё чёрное выше подставки -> зелёное
fl = np.hypot(c[:, 0] - x['flue_c'][0], c[:, 1] - x['flue_c'][1]) < 7
G |= (dd > 0.4) & (c[:, 2] > 9.5) & ~fl                  # заполненная кабина изнутри -> зелёная
C[G] = 3
tm = trimesh.Trimesh(V, F, process=False); A = tm.area_faces; adj = tm.face_adjacency
AMIN = 4.0
for it in range(8):                                     # мелочи < 1,5 мм² -> цвет фона
    same = C[adj[:, 0]] == C[adj[:, 1]]; e = adj[same]
    n, L = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(len(F), len(F))), directed=False)
    area = np.bincount(L, A, n); small = area[L] < AMIN
    if not small.any(): break
    bb = adj[~same]; votes = np.zeros((n, 4)); np.add.at(votes, (L[bb[:, 0]], C[bb[:, 1]]), 1); np.add.at(votes, (L[bb[:, 1]], C[bb[:, 0]]), 1)
    C = np.where(small, votes.argmax(1)[L], C)
np.savez('body1.npz', V=V, F=F, C=C); print('цвета', np.bincount(C, minlength=4))
