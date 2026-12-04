"""voxK.npz → out/NN_имя.glb (печать, цвета вершин) и prev/K_hl.glb (кронштейны подсвечены)."""
import sys, os, json
import numpy as np
from scipy import ndimage as nd
from skimage import measure
import pymeshlab, trimesh

K = int(sys.argv[1]); HERE = os.path.dirname(os.path.abspath(__file__))
NAMES = ['козёл', 'кот', 'пингвин', 'снеговик', 'дед_мороз']
PAL = np.array([[200, 32, 40], [38, 150, 75], [242, 240, 234], [28, 28, 32]], np.uint8)
d = np.load(os.path.join(HERE, f'vox{K}.npz')); X, C, A, lo, R = d['X'], d['C'], d['added'], d['lo'], float(d['R'])
X0 = d['X0']; P = d['P'].astype(np.float64); Fs = d['F']
# точная поверхность исходной модели: расстояние до плотных точек поверхности, знак — по заливке
L3 = np.max(np.linalg.norm(P[Fs] - P[Fs][:, [1, 2, 0]], axis=2), 1)
nsub = np.clip(np.ceil(L3 / (R * 0.4)).astype(int), 1, 40); pts = []; pfi = []
for n in np.unique(nsub):
    fi = np.where(nsub == n)[0]; T = P[Fs[fi]]; a, b = np.meshgrid(np.arange(n + 1), np.arange(n + 1)); mm = a + b <= n
    w = np.c_[a[mm], b[mm], n - a[mm] - b[mm]] / n
    for i in range(0, len(T), 20000):
        pts.append(np.einsum('kw,twc->tkc', w, T[i:i + 20000]).reshape(-1, 3)); pfi.append(np.repeat(fi[i:i + 20000], len(w)))
pts = np.concatenate(pts); pfi = np.concatenate(pfi)
Nf = np.cross(P[Fs[:, 1]] - P[Fs[:, 0]], P[Fs[:, 2]] - P[Fs[:, 0]])
vol = np.einsum('ij,ij->i', P[Fs[:, 0]], np.cross(P[Fs[:, 1]], P[Fs[:, 2]])).sum() / 6
if vol < 0: Nf = -Nf                                             # наружу
from scipy.spatial import cKDTree
band = nd.binary_dilation(X0, iterations=3) & ~nd.binary_erosion(X0, iterations=3)
bi = np.argwhere(band); q = lo + bi * R
dist, j = cKDTree(pts).query(q, workers=-1)
sgn = np.sign(np.einsum('ij,ij->i', q - pts[j], Nf[pfi[j]])); sgn[sgn == 0] = 1
Fo = np.where(X0, -3 * R, 3 * R).astype(np.float32)
Fo[tuple(bi.T)] = (sgn * dist).astype(np.float32)
# итоговое тело из гладких полей: исходная поверхность, утолщение — сдвигом поверхности, срез основания — конусом 45°,
# кронштейны и пробка — по вокселям (сглажено), снятое висящее — вычитанием
sd = lambda M: (nd.distance_transform_edt(~M) - nd.distance_transform_edt(M)).astype(np.float32) * R
THIN, PR, plug, kp, dpl = d['THIN'], d['PR'], d['plug'], int(d['kp']), d['dist_pl']
w = nd.gaussian_filter(THIN.astype(np.float32), 2.0); w = np.clip(w * 3, 0, 1)
F = Fo - w * 0.25
F = np.minimum(F, nd.gaussian_filter(sd(A), 0.8))
zz = (np.arange(X.shape[2]) - kp)[None, None, :]
Fcone = ((dpl[:, :, None] - zz) * R / np.sqrt(2)).astype(np.float32)
F = np.maximum(F, Fcone); F[:, :, :kp + 1] = 3 * R
F = np.minimum(F, sd(plug))
if PR.any(): F = np.maximum(F, nd.gaussian_filter(-sd(PR), 0.5))
lab, n = nd.label(F < 0); sz = np.bincount(lab.ravel()); sz[0] = 0
F[(lab != sz.argmax()) & (lab > 0)] = R                            # оторванные крошки (висели бы в воздухе) — убрать
print('убрано крошек', n - 1)
lo2, n2 = nd.label(np.pad(F >= 0, 1, constant_values=True)); lo2 = lo2[1:-1, 1:-1, 1:-1]
F[(lo2 != lo2[0, 0, -1]) & (F >= 0)] = -R                          # пустоты внутри — залить
F[np.abs(F) < 1e-4] = 1e-4                                         # точные нули ломают marching cubes
Fd = np.pad(F, 2, constant_values=3 * R)
# проверка печати без поддержек по итоговому телу
In = F < 0; cross = nd.generate_binary_structure(2, 1); bad = 0
for k in range(kp + 1, In.shape[2]):
    bad += (In[:, :, k] & ~nd.binary_dilation(In[:, :, k - 1], cross)).sum()
print('висящих вокселей в итоговом теле:', bad, f'({bad / In.sum() * 1e6:.0f} на миллион)')
v, f, _, _ = measure.marching_cubes(Fd, 0.0, spacing=(R, R, R))
v = v - 2 * R + lo
v[:, 2] = np.maximum(v[:, 2], 0.0)                                  # низ ровно на столе
ms = pymeshlab.MeshSet(); ms.add_mesh(pymeshlab.Mesh(v.astype(np.float64), f.astype(np.int32)))
ms.meshing_decimation_quadric_edge_collapse(targetfacenum=int(sys.argv[2]) if len(sys.argv) > 2 else 300000, preservenormal=True,
                                            preservetopology=True, qualitythr=0.4, planarquadric=True)
ms.meshing_repair_non_manifold_edges(); ms.meshing_repair_non_manifold_vertices(); ms.meshing_close_holes(maxholesize=30); ms.meshing_remove_connected_component_by_face_number(mincomponentsize=2000)
m = ms.current_mesh(); v, f = m.vertex_matrix(), m.face_matrix()
# цвет вершины: ближайший воксель тела (по нормали внутрь на 1 воксель)
idx = np.argwhere(X)
from scipy.spatial import cKDTree
tr = cKDTree(lo + idx * R); _, nn = tr.query(v, workers=-1)
ci = C[tuple(idx[nn].T)].clip(0, 3); hl = A[tuple(idx[nn].T)]
mesh = trimesh.Trimesh(v, f, process=False)
print(NAMES[K], 'треугольников', len(f), 'замкнуто', mesh.is_watertight, 'объём %.0f мм³' % mesh.volume)

def save(path, cols):
    w = np.c_[v[:, 0], v[:, 2], -v[:, 1]]                         # Z вверх → Y вверх (glTF)
    t = trimesh.Trimesh(w, f, vertex_colors=np.c_[cols, np.full(len(cols), 255)], process=False)
    trimesh.Scene([t]).export(path)

os.makedirs(os.path.join(HERE, 'out'), exist_ok=True); os.makedirs(os.path.join(HERE, 'prev'), exist_ok=True)
save(os.path.join(HERE, 'out', f'{K + 1:02d}_{NAMES[K]}.glb'), PAL[ci])
hc = PAL[ci].copy(); hc[hl] = [255, 0, 200]
save(os.path.join(HERE, 'prev', f'{K}_hl.glb'), hc)
info = json.load(open(os.path.join(HERE, f'info{K}.json'))); info.update(tris=int(len(f)), watertight=bool(mesh.is_watertight))
json.dump(info, open(os.path.join(HERE, f'info{K}.json'), 'w'), ensure_ascii=False)
