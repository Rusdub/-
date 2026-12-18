"""мелкие цветные пятна (< AMIN мм²) -> цвет фона вокруг"""
import numpy as np, sys, trimesh
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
AMIN = float(sys.argv[1]) if len(sys.argv) > 1 else 3.0
for k in range(5):
    d = np.load(f'f{k}.npz'); V, F, C = d['V'], d['F'], d['C'].copy()
    tm = trimesh.Trimesh(V, F, process=False); A = tm.area_faces; adj = tm.face_adjacency
    # сначала мажоритарный фильтр шума по соседям (2 прохода)
    for _ in range(2):
        cnt = np.zeros((len(F), 4)); np.add.at(cnt, (adj[:, 0], C[adj[:, 1]]), 1); np.add.at(cnt, (adj[:, 1], C[adj[:, 0]]), 1)
        flip = cnt.max(1) >= 2.5
        C = np.where(flip & (cnt[np.arange(len(F)), C] <= 0.5), cnt.argmax(1), C)
    for it in range(6):
        same = C[adj[:, 0]] == C[adj[:, 1]]; e = adj[same]
        n, lab = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(len(F), len(F))), directed=False)
        area = np.bincount(lab, A, n); small = area[lab] < AMIN
        if not small.any(): break
        # цвет соседей по границе (по длине общих рёбер ~ число)
        b = adj[~same]; votes = np.zeros((n, 4))
        np.add.at(votes, (lab[b[:, 0]], C[b[:, 1]]), 1); np.add.at(votes, (lab[b[:, 1]], C[b[:, 0]]), 1)
        sm = np.where(area < AMIN)[0]; order = sm[np.argsort(area[sm])]
        newc = votes.argmax(1); C = np.where(small, newc[lab], C)
    same = C[adj[:, 0]] == C[adj[:, 1]]; e = adj[same]
    n, lab = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(len(F), len(F))), directed=False)
    print(d['name'], 'пятен', n, 'цвета', np.bincount(C, minlength=4))
    np.savez_compressed(f'g{k}.npz', V=V, F=F, C=C, name=d['name'])
