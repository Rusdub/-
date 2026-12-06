import numpy as np, pymeshlab, manifold3d as mf, trimesh, sys, colorsys
from scipy.spatial import cKDTree
d = np.load('raw.npz'); V, F, C = d['V'], d['F'], d['C']
V = np.c_[V[:, 0], V[:, 2], -V[:, 1]]            # вверх = -y исходной
P = V[F].mean(1)
H_FIG = 23.5
def colmap(rgb, k=-1):
    r, g, b = rgb.T / 255.0
    h, l, s = np.vectorize(colorsys.rgb_to_hls)(r, g, b); h = h * 360
    out = np.full(len(rgb), 1)                          # 0 W, 1 B, 2 R, 3 G
    grey = s < 0.25
    out[grey & (l > 0.55)] = 0; out[grey & (l <= 0.55)] = 1
    col = ~grey
    out[col & ((h < 18) | (h > 330))] = 2               # красный
    out[col & (h >= 18) & (h < 40) & (l < 0.45)] = 0 if k == 3 else 2    # коричневый -> красный (золото колокола в тени -> белый)
    out[col & (h >= 18) & (h < 40) & (l >= 0.45)] = 0   # беж -> белый
    out[col & (h >= 40) & (h < 70)] = 0                 # золото/жёлтый -> белый
    out[col & (h >= 70) & (h < 170)] = 3                # зелёный
    out[col & (h >= 170) & (h < 330)] = 0               # голубой/синий/фиолет (стекло, шары) -> белый
    out[col & (l < 0.12) & (s < 0.5)] = 1
    return out
GRP = np.load('fgrp.npy')
cuts = [-50, -30, -10, 10, 30, 50]
names = ['ёлка', 'рука', 'олень', 'колокол', 'дракон']
which = int(sys.argv[1]) if len(sys.argv) > 1 else None
for k in range(5):
    if which is not None and k != which: continue
    sel = GRP == k; lab = np.zeros(len(F), int); lab[sel] = colmap(C[sel].astype(float), k)
    f = F[sel]; used, inv = np.unique(f, return_inverse=True); v = V[used]; t = inv.reshape(-1, 3)
    import os
    if os.path.exists(f'vox{k}.npz'):
        vx = np.load(f'vox{k}.npz'); ms = pymeshlab.MeshSet(); ms.add_mesh(pymeshlab.Mesh(vx['V'], vx['F']))
    else:
        key = np.round(v / 1e-4).astype(np.int64); _, wid, inv2 = np.unique(key, axis=0, return_index=True, return_inverse=True)
        ms = pymeshlab.MeshSet(); ms.add_mesh(pymeshlab.Mesh(v[wid], inv2.ravel()[t]))
    ms.meshing_remove_duplicate_faces(); ms.meshing_remove_null_faces()
    ms.meshing_repair_non_manifold_edges(); ms.meshing_repair_non_manifold_vertices()
    ms.meshing_decimation_quadric_edge_collapse(targetfacenum=250000, preservenormal=True, preservetopology=True, qualitythr=0.5, planarquadric=True)
    ms.meshing_repair_non_manifold_edges(); ms.meshing_repair_non_manifold_vertices(); ms.meshing_close_holes(maxholesize=3000)
    m = ms.current_mesh(); Vd, Fd = m.vertex_matrix(), m.face_matrix()
    M = mf.Manifold(mf.Mesh(vert_properties=Vd.astype(np.float32), tri_verts=Fd.astype(np.uint32)))
    if M.status().name != 'NoError':
        tm = trimesh.Trimesh(Vd, Fd, process=True); ps = []
        for p in tm.split(only_watertight=False):
            if not p.is_watertight: trimesh.repair.fill_holes(p)
            trimesh.repair.fix_normals(p)
            if p.is_watertight: ps.append(p)
        tm = trimesh.util.concatenate(ps)
        M = mf.Manifold(mf.Mesh(vert_properties=tm.vertices.astype(np.float32), tri_verts=tm.faces.astype(np.uint32)))
    parts = sorted(M.decompose(), key=lambda p: -p.volume())
    print(names[k], M.status().name, 'parts', [round(p.volume(), 1) for p in parts[:6]], len(parts))
    M = mf.Manifold.batch_boolean([p for p in parts if p.volume() > 0.02 * parts[0].volume()], mf.OpType.Add)
    q = M.to_mesh(); Vm = np.asarray(q.vert_properties)[:, :3].astype(float); Fm = np.asarray(q.tri_verts).astype(np.int64)
    # цвет: 4 точки на грани, большинство
    tree = cKDTree(P[sel]); T = Vm[Fm]
    qq = np.concatenate([T.mean(1)] + [T[:, i] * .6 + T.mean(1) * .4 for i in range(3)])
    _, nn = tree.query(qq, workers=-1); L = lab[sel][nn].reshape(4, -1)
    Cm = np.array([np.bincount(L[:, i], minlength=4).argmax() for i in range(len(Fm))])
    # масштаб и посадка на стол
    bb = Vm.min(0), Vm.max(0); s = H_FIG / (bb[1][2] - bb[0][2])
    c0 = (Vm[:, :2].max(0) + Vm[:, :2].min(0)) / 2
    Vm = np.c_[(Vm[:, :2] - c0) * s, (Vm[:, 2] - bb[0][2]) * s]
    print('  size', np.ptp(Vm, 0).round(1), 'scale', round(s, 3), 'colours', np.bincount(Cm, minlength=4))
    np.savez_compressed(f'f{k}.npz', V=Vm, F=Fm, C=Cm, name=names[k])
