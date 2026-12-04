"""orig/NN.glb (текстура в 4 цвета) → clean/NN.glb: цвет на треугольник, пятна меньше AMIN мм² влиты в соседний цвет.
python3 recolor.py orig/04_снеговик.glb clean/04_снеговик.glb [AMIN]"""
import sys, os, numpy as np, trimesh
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
src, dst = sys.argv[1], sys.argv[2]; AMIN = float(sys.argv[3]) if len(sys.argv) > 3 else 0.5
PAL4 = np.array([[200, 32, 40], [38, 150, 75], [242, 240, 234], [28, 28, 32]])
sc = trimesh.load(src)
out = trimesh.Scene()
for name, g in sc.geometry.items():
    v, f = g.vertices, g.faces
    mat = g.visual.material
    tex = getattr(mat, 'baseColorTexture', None)
    if tex is None:                                          # пробка — один цвет
        c = np.array(mat.baseColorFactor[:3]); lab = np.full(len(f), np.argmin(((PAL4 - c) ** 2).sum(1)))
    else:
        T = np.asarray(tex.convert('RGB')).astype(int); th, tw = T.shape[:2]; uv = g.visual.uv
        # 7 точек на треугольник: вершины, середины рёбер, центр — голосование
        W = np.array([[1, 0, 0], [0, 1, 0], [0, 0, 1], [.5, .5, 0], [0, .5, .5], [.5, 0, .5], [1 / 3, 1 / 3, 1 / 3]])
        U = np.einsum('kw,fwc->fkc', W, uv[f])
        px = T[np.clip(((1 - U[..., 1]) % 1 * th).astype(int), 0, th - 1), np.clip((U[..., 0] % 1 * tw).astype(int), 0, tw - 1)]
        li = np.argmin(((px[..., None, :] - PAL4[None, None]) ** 2).sum(-1), -1)
        lab = np.array([np.bincount(r, minlength=4).argmax() for r in li])
    # соседство треугольников по общим рёбрам (вершины склеены по позиции)
    m = trimesh.Trimesh(v, f, process=False); m.merge_vertices(merge_tex=True, merge_norm=True)
    adj = m.face_adjacency; area = m.area_faces
    before = np.bincount(lab, minlength=4)
    la = np.bincount(lab, weights=area, minlength=4); rare = la < 0.01 * la.sum()      # цвет почти не используется — шум
    for it in range(40):
        same = lab[adj[:, 0]] == lab[adj[:, 1]]; a = adj[same]
        G = coo_matrix((np.ones(len(a)), (a[:, 0], a[:, 1])), shape=(len(f), len(f)))
        n, comp = connected_components(G, directed=False)
        carea = np.bincount(comp, weights=area, minlength=n)
        small = (carea[comp] < AMIN) | rare[lab]
        if not small.any(): break
        # маленькое пятно → цвет соседей по границе (по длине общей границы ≈ число рёбер)
        diff = ~same; e = adj[diff]
        votes = np.zeros((n, 4))
        for x, y in ((e[:, 0], e[:, 1]), (e[:, 1], e[:, 0])):
            sm = small[x]
            np.add.at(votes, (comp[x[sm]], lab[y[sm]]), 1)
        newc = votes.argmax(1); has = votes.sum(1) > 0
        upd = small & has[comp]
        if not upd.any(): break
        lab[upd] = newc[comp[upd]]
    print(name, 'треугольников', len(f), 'цвета до', before.tolist(), 'после', np.bincount(lab, minlength=4).tolist())
    # экспорт: вершины на каждый треугольник, цвет вершины = цвет треугольника
    vv = v[f].reshape(-1, 3); ff = np.arange(len(vv)).reshape(-1, 3)
    cc = np.repeat(np.c_[PAL4[lab], np.full(len(lab), 255)], 3, 0).astype(np.uint8)
    out.add_geometry(trimesh.Trimesh(vv, ff, vertex_colors=cc, process=False), name)
os.makedirs(os.path.dirname(dst), exist_ok=True); out.export(dst); print('→', dst, os.path.getsize(dst) // 1024, 'КБ')
