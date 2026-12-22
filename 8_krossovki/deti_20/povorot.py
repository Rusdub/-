"""Поворот петли по нитям файла: сечения звеньев (гребень-ось) поворачиваем на угол и смотрим, врежутся ли; и держит ли кольцо ось."""
import numpy as np, sys
from scipy import ndimage
V = np.load('/tmp/claude-0/s/129253375569/scratchpad/mul/V.npy'); q, n = ndimage.label(V); s = ndimage.sum(V, q, range(1, n + 1)); ids = [i + 1 for i in np.argsort(-s)[:11]]
cen = sorted(ids, key=lambda i: np.nonzero((q == i).any((0, 1)))[0].mean()); G = (122.0 - 55) * 10; PP = 78.43
for a, b in zip(cen[4:6], cen[5:7]):
    A, B = q == a, q == b; xa = np.nonzero(A.any((0, 1)))[0]; 
    gx = G + (round((np.nonzero(A[2].any(0))[0].mean() + np.nonzero(B[2].any(0))[0].mean()) / 2 - G) // PP + .5) * PP if 0 else (np.nonzero(A[1].any(0))[0].mean() + np.nonzero(B[1].any(0))[0].mean()) / 2
    ys = np.nonzero((A.any(0)[:, int(gx) - 8:int(gx) + 8]).any(1) | (B.any(0)[:, int(gx) - 8:int(gx) + 8]).any(1))[0]
    def cloud(M): z, y, x = np.nonzero(M[:, ys.min():ys.max() + 1, int(gx) - 70:int(gx) + 70]); return x - 70 + int(gx) - gx, y, z * 2. + 1 - 26
    xb, yb, zb = cloud(B); r = []
    Av = A[:, ys.min():ys.max() + 1]
    for g in (0, 8, 15, 20, 30, 45, "t0.3", "t1", "t2"):
        sh = float(g[1:]) * 10 if isinstance(g, str) else 0; t = 0 if sh else np.radians(g); hit = 0
        for dz in (-.4, .4):
            zz = zb + dz; X = xb * np.cos(t) + zz * np.sin(t); Z = -xb * np.sin(t) + zz * np.cos(t); i = np.floor((Z + 26) / 2).astype(int); j = np.round(X + gx + sh).astype(int); ok = (i >= 0) & (i < V.shape[0]); hit += int(Av[i[ok], yb[ok], j[ok]].sum())
        r.append((g, round(hit * .01 * .1, 2)))
    print('поворот, врезание мм3:', r)
