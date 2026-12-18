import numpy as np, scipy.ndimage as nd, sys
from PIL import Image
d = np.load(sys.argv[3] if len(sys.argv) > 3 else 'ram3.npz'); L = d['L']
occ = L > 0; s = occ & ~nd.binary_erosion(occ)
idx = np.argwhere(s); lab = L[s]
g = nd.gaussian_filter(occ.astype(np.float32), 1.3); gx, gy, gz = np.gradient(g)
ao = nd.gaussian_filter(occ.astype(np.float32), 3.0)[s]
n = -np.stack([gx[s], gy[s], gz[s]], 1); n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-6
P = idx.astype(np.float32) * 0.5; P -= P.mean(0)
pal = np.array([[0, 0, 0], [0.95, 0.93, 0.88], [0.86, 0.66, 0.24], [0.78, 0.12, 0.14], [0.10, 0.42, 0.22], [0.97, 0.96, 0.93]])
spec = np.array([0, 0.18, 0.95, 0.3, 0.3, 0.6]); shin = np.array([1, 8, 28, 18, 18, 40])
eye = lab == 4
def view(yaw, pitch, size, out):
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
    col = pal[lab] * ((0.34 + 0.74 * lam) * np.clip(1.55 - 1.3 * ao, 0.45, 1.05))[:, None] + (spec[lab] * sp_ ** shin[lab])[:, None] + 0.12 * rim[:, None] * np.array([0.6, 0.7, 1])
    sc = size / 190; px = (Xs * sc + size / 2).astype(int); py = (size * 0.56 - Y2 * sc).astype(int)
    img = np.zeros((size, size, 3)); yy = np.linspace(0, 1, size)[:, None]
    img[:] = (np.array([0.05, 0.09, 0.2]) * (1 - yy) + np.array([0.09, 0.13, 0.25]) * yy)[:, None, :]
    img = img.reshape(-1, 3); zb = np.full(size * size, -1e9)
    r = int(np.ceil(sc * 0.55))
    ks, ds, cs = [], [], []
    for dx in range(-r, r + 1):
        for dy in range(-r, r + 1):
            ok = (px + dx >= 0) & (px + dx < size) & (py + dy >= 0) & (py + dy < size)
            ks.append(((py + dy) * size + px + dx)[ok]); ds.append(D2[ok]); cs.append(col[ok])
    k = np.concatenate(ks); dd = np.concatenate(ds); cc = np.concatenate(cs)
    o = np.lexsort((-dd, k)); k, cc = k[o], cc[o]; first = np.r_[True, k[1:] != k[:-1]]
    img[k[first]] = cc[first]
    im = Image.fromarray((np.clip(img.reshape(size, size, 3), 0, 1) * 255).astype(np.uint8))
    im.save(out)
view(float(sys.argv[1]), 0.2, 1000, sys.argv[2])
