"""Тотем-спиннер из присланной модели БЕЗ переделки формы и цвета:
палки/ножки между подиумом, телом и головой вырезаны, верх опущен; вся фигурка крутится на оси внутри подиума
(ось печатается сразу внутри, как у ёлки), снизу в ось вдавливается пробка №9 (печатается рядом).
python3 totem2.py имя"""
import sys, os, json, numpy as np, manifold3d as mf, trimesh
from scipy.spatial import cKDTree
HF = 25.0 - 2.2 - 1.0                     # высота фигурки: всего 25 мм вместе с пробкой и бобышкой
CL, RA, RR, Z1, ZA = 0.35, 2.0, 2.7, 0.8, 5.0  # зазор, ось Ø4, держатель Ø5,4, верх оси (фигурки 10–15 мм шириной)
WALL = 1.0
PEG_D, PEG_H = 2.4, 2.6
PAL = np.array([[242, 240, 234], [30, 30, 30], [200, 32, 40], [38, 150, 75]], np.uint8)
WIN = {'котёнок': [], 'олень': [(-41.5, -31)], 'пингвин': [(-41.5, -30.5)], 'пряник': [(-41, -33)],
       'санта': [(-34, -28), (5, 8.5)], 'барашек': [(-36, -29.5), (4.5, 8.5)], 'снеговик': [(-36, -29), (3.5, 8.5)], 'ёлка': [(-30.5, -23.5)]}
FAC = {'ёлка': 2.0, 'барашек': 2.7}
SEG = 96
def rev(pts, n=SEG): return mf.Manifold.revolve(mf.CrossSection([np.array(pts, float)]), n)
def man(V, F): return mf.Manifold(mf.Mesh(vert_properties=np.array(V, np.float32, order="C"), tri_verts=np.array(F, np.uint32, order="C")))
def mesh(m):
    me = m.to_mesh(); return np.asarray(me.vert_properties)[:, :3].astype(float), np.asarray(me.tri_verts)

def thicken(V, F, MIN=0.85):
    """Тонкие места (рога, трава, корона) — до MIN мм: вершины наружу по нормали, плавно."""
    from scipy.sparse import coo_matrix
    m = trimesh.Trimesh(V, F, process=False); N = m.vertex_normals; org = V - N * 1e-3
    loc, ri, _ = m.ray.intersects_location(org, -N, multiple_hits=False)
    t = np.full(len(V), np.inf); t[ri] = np.linalg.norm(loc - org[ri], axis=1)
    push = np.clip((MIN - t) / 2, 0, 0.3)
    e = m.edges_unique; A = coo_matrix((np.ones(len(e) * 2), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), shape=(len(V), len(V))).tocsr()
    deg = np.maximum(np.asarray(A.sum(1)).ravel(), 1); p = push.copy()
    for _ in range(6): p = np.maximum(push, (A @ p) / deg * 0.9)
    r = np.hypot(V[:, 0], V[:, 1]); p[(r < RR + CL + 0.2) & (V[:, 2] < ZA + RA + CL + 0.2)] = 0      # гнездо оси не трогать
    return V + N * p[:, None]

def bands(n):
    d = np.load(f'raw/{n}_vox.npz'); C, lo, H = d['C'], d['lo'], float(d['H'])
    area = (C >= 0).sum((0, 1)) * H * H; zz = lo[2] + (np.arange(len(area)) + 0.5) * H
    out = []
    for a, b in WIN[n]:
        idx = np.where((zz >= a) & (zz <= b))[0]; i0 = idx[np.argmin(area[idx])]; thr = area[i0] * FAC.get(n, 1.5)
        i, j = i0, i0
        while i - 1 in idx and area[i - 1] <= thr: i -= 1
        while j + 1 in idx and area[j + 1] <= thr: j += 1
        out.append((zz[i] - H / 2 + 0.25, zz[j] + H / 2 - 0.25))
    return out, (C, lo, H, area, zz)

