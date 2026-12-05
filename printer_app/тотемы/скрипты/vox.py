import sys, numpy as np
from scipy import ndimage as nd
from load import rgb
H = 0.4
PAL = np.array([[242, 240, 234], [30, 30, 30], [200, 32, 40], [38, 150, 75]])   # W B R G
def quant(c, name=''):
    c = c.astype(float); mx = c.max(1); mn = c.min(1); s = (mx - mn) / np.maximum(mx, 1)
    hue = np.zeros(len(c)); r, g, b = c.T
    d = np.maximum(mx - mn, 1e-6)
    hue = np.where(mx == r, ((g - b) / d) % 6, np.where(mx == g, (b - r) / d + 2, (r - g) / d + 4)) * 60
    lab = np.zeros(len(c), int)                         # белый
    lab[(mx < 70) | ((s < 0.25) & (mx < 125))] = 1      # чёрный (и блики на чёрном — тоже чёрный)
    col = (s > 0.35) & (mx >= 70) & ~((s < 0.6) & (mx > 170) & (hue > 15) & (hue < 60))   # бежевый/кожа/глазурь — белым
    lab[col & ((hue < 40) | (hue > 300))] = 2           # красный (и бордовый, оранжевый)
    lab[col & (hue >= 70) & (hue < 180)] = 3            # зелёный
    if name == 'пряник':                                # печенье: коричневое — белой глазурью, тёмно-коричневое — чёрным; бант остаётся красным
        brown = (hue >= 12) & (hue < 50) & (s > 0.2)
        lab[brown & (mx > 80)] = 0; lab[brown & (mx <= 80)] = 1
        lab[(lab == 2) & (mx < 115)] = 1                # тёмно-бордовая обводка глаз — чёрным, красный только бант и тарелка
    return lab
def run(name):
    d = np.load(f'raw/{name}.npz'); v, t, tc = d['v'], d['t'], d['tc']
    lab = quant(rgb(tc))
    P = v[t]                                             # tris
    pts = [P.mean(1), P[:, 0], P[:, 1], P[:, 2], (P[:, 0] + P[:, 1]) / 2, (P[:, 1] + P[:, 2]) / 2, (P[:, 0] + P[:, 2]) / 2]
    labs = np.tile(lab, 7)
    e = np.linalg.norm(P[:, [1, 2, 0]] - P, axis=2).max(1)
    big = np.where(e > H * 0.9)[0]
    nn = np.ceil(e[big] / (H * 0.45)).astype(int) + 1
    for n in np.unique(nn):
        ids = big[nn == n]
        a, b = np.meshgrid(np.linspace(0, 1, n), np.linspace(0, 1, n)); m = a + b <= 1; a, b = a[m], b[m]
        Q = P[ids, 0][:, None] + a[None, :, None] * (P[ids, 1] - P[ids, 0])[:, None] + b[None, :, None] * (P[ids, 2] - P[ids, 0])[:, None]
        pts.append(Q.reshape(-1, 3)); labs = np.r_[labs, np.repeat(lab[ids], len(a))]
    pts = np.concatenate(pts)
    lo = v.min(0) - 2 * H
    ijk = np.floor((pts - lo) / H).astype(int); shape = ijk.max(0) + 3
    shell = np.zeros(shape, bool); shell[tuple(ijk.T)] = True
    cl = np.full(shape, -1, np.int8)
    order = np.argsort(labs == 0)                        # цветные поверх белого не затираем: белый пишем первым
    cl[tuple(ijk[order][::-1].T)] = labs[order][::-1]
    sh = nd.binary_closing(shell, iterations=1)
    sol = nd.binary_fill_holes(sh)
    if sol.sum() < 2 * shell.sum():                      # сетка дырявая — заливка по срезам трёх осей, большинством
        f = np.zeros(sh.shape, np.int8)
        for a in range(3):
            g = np.moveaxis(sh, a, 0); r = np.zeros_like(g)
            for i in range(g.shape[0]): r[i] = nd.binary_fill_holes(g[i])
            f += np.moveaxis(r, 0, a)
        sol = (f >= 2) | sh
    # цвет внутри — по ближайшей поверхности
    idx = nd.distance_transform_edt(cl < 0, return_distances=False, return_indices=True)
    C = cl[tuple(idx)]; C[~sol] = -1
    np.savez_compressed(f'raw/{name}_vox.npz', C=C, lo=lo, H=H)
    occ = (C >= 0).sum((0, 1))
    print(name, shape, 'fill', round(sol.sum() / shell.sum(), 2), 'big', len(big))
    zz = lo[2] + (np.arange(len(occ)) + 0.5) * H
    print('  ', ' '.join(f'{z:.0f}:{o * H * H:.0f}' for z, o in list(zip(zz, occ))[::5]))
if __name__ == "__main__":
    for n in sys.argv[1:]: run(n)
