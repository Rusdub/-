"""Рендер без «ступенек»: точки поверхности — вершины marching cubes по сглаженному объёму, нормали оттуда же."""
import numpy as np, scipy.ndimage as nd, sys
from skimage.measure import marching_cubes
from PIL import Image
d = np.load(sys.argv[3] if len(sys.argv) > 3 else 'ram3.npz'); L = d['L']
occ = nd.gaussian_filter((L > 0).astype(np.float32), 1.15)
V, F, N, _ = marching_cubes(occ, 0.5)
# цвет вершины — метка ближайшего занятого вокселя
idx = np.round(V - N * 0.8).astype(int); idx = np.clip(idx, 0, np.array(L.shape) - 1)
lab = L[idx[:, 0], idx[:, 1], idx[:, 2]]
miss = lab == 0
if miss.any():
    _, ind = nd.distance_transform_edt(L == 0, return_indices=True)
    j = idx[miss]; k = ind[:, j[:, 0], j[:, 1], j[:, 2]]; lab[miss] = L[k[0], k[1], k[2]]
ao = nd.gaussian_filter((L > 0).astype(np.float32), 3.0)[idx[:, 0], idx[:, 1], idx[:, 2]]
n = N.copy()
# плотнее: середины рёбер треугольников
M = (V[F[:, 0]] + V[F[:, 1]] + V[F[:, 2]]) / 3
V = np.vstack([V, M]); n = np.vstack([n, (n[F[:, 0]] + n[F[:, 1]] + n[F[:, 2]]) / 3]); lab = np.r_[lab, lab[F[:, 0]]]; ao = np.r_[ao, ao[F[:, 0]]]
n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9
P = V * 0.5; P -= P.mean(0)
pal = np.array([[0, 0, 0], [0.95, 0.93, 0.88], [0.86, 0.66, 0.24], [0.78, 0.12, 0.14], [0.10, 0.42, 0.22], [0.97, 0.96, 0.93]])
spec = np.array([0, 0.15, 0.95, 0.3, 0.3, 0.5]); shin = np.array([1, 8, 28, 18, 18, 40])
def view(yaw, pitch, size, out, zoom=1.0):
    c, sn = np.cos(yaw), np.sin(yaw)
    Xs = P[:, 1] * c + P[:, 0] * sn; D = -P[:, 1] * sn + P[:, 0] * c; Zz = P[:, 2]
    NX = n[:, 1] * c + n[:, 0] * sn; ND = -n[:, 1] * sn + n[:, 0] * c; NZ = n[:, 2]
    cp, sp = np.cos(pitch), np.sin(pitch)
    Y2 = Zz * cp - D * sp; D2 = Zz * sp + D * cp; NY = NZ * cp - ND * sp; NDv = NZ * sp + ND * cp
    Ld = np.array([-0.45, 0.65, 0.65]); Ld /= np.linalg.norm(Ld)
    lam = np.clip(NX * Ld[0] + NY * Ld[1] + NDv * Ld[2], 0, 1)
    Hh = Ld + np.array([0, 0, 1]); Hh /= np.linalg.norm(Hh)
    sp_ = np.clip(NX * Hh[0] + NY * Hh[1] + NDv * Hh[2], 0, 1)
    rim = np.clip(1 - np.abs(NDv), 0, 1) ** 3
    col = pal[lab] * ((0.42 + 0.68 * lam) * np.clip(1.6 - 1.2 * ao, 0.6, 1.05))[:, None] + (spec[lab] * sp_ ** shin[lab])[:, None] + 0.1 * rim[:, None] * np.array([0.6, 0.7, 1])
    sc = size / 190 * zoom; px = (Xs * sc + size / 2).astype(int); py = (size * 0.56 - Y2 * sc).astype(int)
    img = np.zeros((size, size, 3)); yy = np.linspace(0, 1, size)[:, None]
    img[:] = (np.array([0.05, 0.09, 0.2]) * (1 - yy) + np.array([0.09, 0.13, 0.25]) * yy)[:, None, :]
    img = img.reshape(-1, 3)
    r = max(0, int(np.ceil(sc * 0.3)))
    ks, ds, cs = [], [], []
    for dx in range(-r, r + 1):
        for dy in range(-r, r + 1):
            ok = (px + dx >= 0) & (px + dx < size) & (py + dy >= 0) & (py + dy < size)
            ks.append(((py + dy) * size + px + dx)[ok]); ds.append(D2[ok] - 0.05 * (abs(dx) + abs(dy))); cs.append(col[ok])
    k = np.concatenate(ks); dd = np.concatenate(ds); cc = np.concatenate(cs)
    o = np.lexsort((-dd, k)); k, cc = k[o], cc[o]; first = np.r_[True, k[1:] != k[:-1]]
    img[k[first]] = cc[first]
    Image.fromarray((np.clip(img.reshape(size, size, 3), 0, 1) * 255).astype(np.uint8)).save(out)
view(float(sys.argv[1]), 0.2, 1000, sys.argv[2])
