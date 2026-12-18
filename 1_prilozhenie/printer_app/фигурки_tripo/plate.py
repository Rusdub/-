"""5 фигурок (thick/*.glb) → один стол: облегчение до N треугольников на фигурку, цвет по исходным треугольникам, ряд с зазором 6 мм."""
import glob, os, sys, numpy as np, trimesh, pymeshlab
from scipy.spatial import cKDTree
N = int(sys.argv[1]) if len(sys.argv) > 1 else 120000; GAP = 6.0
out = trimesh.Scene(); x = 0.0; tot = 0
for p in sorted(glob.glob(os.path.join(os.path.dirname(__file__), 'thick', '*.glb'))):
    sc = trimesh.load(p); parts = []
    for name, g in sc.geometry.items():
        V, F = g.vertices, g.faces; C = g.visual.vertex_colors[F[:, 0]][:, :3]          # цвет треугольника
        if len(F) > 2000:
            key = np.round(V / 1e-5).astype(np.int64); _, wid, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
            ms = pymeshlab.MeshSet(); ms.add_mesh(pymeshlab.Mesh(V[wid], inv.ravel()[F]))
            ms.meshing_decimation_quadric_edge_collapse(targetfacenum=N, preservenormal=True, preservetopology=True, qualitythr=0.5, planarquadric=True)
            m = ms.current_mesh(); V2, F2 = m.vertex_matrix(), m.face_matrix()
            # цвет нового треугольника — по ближайшим исходным (голос 4 точек)
            tree = cKDTree(V[F].mean(1)); T = V2[F2]
            q = np.concatenate([T.mean(1), T[:, 0] * .6 + T.mean(1) * .4, T[:, 1] * .6 + T.mean(1) * .4, T[:, 2] * .6 + T.mean(1) * .4])
            _, nn = tree.query(q, workers=-1); cc = C[nn].reshape(4, len(F2), 3)
            pal, lab = np.unique(cc.reshape(-1, 3), axis=0, return_inverse=True); lab = lab.reshape(4, -1)
            best = np.array([np.bincount(lab[:, i], minlength=len(pal)).argmax() for i in range(len(F2))]); C2 = pal[best]
        else:
            V2, F2, C2 = V, F, C
        parts.append((V2, F2, C2))
    allv = np.vstack([q[0] for q in parts]); lo, hi = allv.min(0), allv.max(0)       # glTF: Y вверх, ряд по X
    dx = x - lo[0]; dz = -(lo[2] + hi[2]) / 2
    for V2, F2, C2 in parts:
        W = V2 + [dx, -lo[1], dz]
        vv = W[F2].reshape(-1, 3); ff = np.arange(len(vv)).reshape(-1, 3)
        out.add_geometry(trimesh.Trimesh(vv, ff, vertex_colors=np.c_[np.repeat(C2, 3, 0), np.full(len(vv), 255)].astype(np.uint8), process=False),
                         os.path.basename(p)[:-4] + ('' if len(F2) > 2000 else '_пробка'))
        tot += len(F2)
    x += hi[0] - lo[0] + GAP
    print(os.path.basename(p), 'треугольников', len(parts[0][1]), 'ширина %.1f' % (hi[0] - lo[0]))
dst = os.path.join(os.path.dirname(__file__), 'фигурки_5_в_одном_без_поддержек.glb'); out.export(dst)
print('→', dst, os.path.getsize(dst) // 1024 // 1024, 'МБ, всего треугольников', tot, 'длина ряда %.0f мм' % (x - GAP))
