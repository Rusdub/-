"""Модель b: фигуры стоят на ребре вдоль ряда. Вид сбоку (лицом) → разрез на фигуры → top_b_K.npz как у a."""
import numpy as np
from PIL import Image
from scipy import ndimage as nd
it = np.load('items_b.npy', allow_pickle=True)
P = np.concatenate([i['pts'] for i in it]).astype(np.float64); C = np.concatenate([i['cols'] for i in it])
row = np.array([-0.42, 0.0, -0.907]); row /= np.linalg.norm(row); up = np.array([0.0, 1.0, 0.0]); nrm = np.cross(row, up)
c0 = P.mean(0); Q = P - c0
u, v, h = Q @ row, Q @ up, Q @ nrm
s = 0.0008
iu = ((u - u.min()) / s).astype(int); iv = ((v.max() - v) / s).astype(int); W, H = iu.max() + 1, iv.max() + 1
occ = np.zeros((H, W), bool); occ[iv, iu] = True
prof = nd.uniform_filter1d(occ.sum(0).astype(float), 9)
# границы фигур: 5 самых глубоких провалов, не ближе 110 px друг к другу (6 фигур)
p2 = nd.uniform_filter1d(occ.sum(0).astype(float), 15)
loc = [i for i in range(40, W - 40) if p2[i] == p2[i - 15:i + 16].min()]
loc.sort(key=lambda i: p2[i]); cuts = []
for i in loc:
    if all(abs(i - c) > 110 for c in cuts): cuts.append(i)
    if len(cuts) == 5: break
cuts = [0] + sorted(cuts) + [W]
print('фигур', len(cuts) - 1, 'границы', cuts)
N = 600; sheet = []; k = 0
# центры фигур (по отрезкам), затем каждая точка — к ближайшему центру с учётом размера фигуры
cen = []
for a, b in zip(cuts[:-1], cuts[1:]):
    m = (iu >= a) & (iu < b); uu_, vv_ = u[m], v[m]
    cen.append(((np.percentile(uu_, 3) + np.percentile(uu_, 97)) / 2, (np.percentile(vv_, 3) + np.percentile(vv_, 97)) / 2,
                max(np.ptp(np.percentile(uu_, [3, 97])), np.ptp(np.percentile(vv_, [3, 97]))) / 2))
cen = np.array(cen)
dd = np.stack([np.hypot(u - cu, v - cv) / R for cu, cv, R in cen], 1); own = dd.argmin(1)
for kk in range(len(cen)):
    sel = own == kk
    if sel.sum() < 1000: continue
    Qs = Q[sel]; Cc = C[sel]
    # только одно цельное тело (куски соседей — отдельными кусками — убрать)
    vx = np.floor((Qs - Qs.min(0)) / 0.003).astype(int); grid = np.zeros(vx.max(0) + 1, bool); grid[tuple(vx.T)] = True
    lb, nl = nd.label(nd.binary_dilation(grid)); szs = np.bincount(lb.ravel()); szs[0] = 0
    keep = lb[tuple(vx.T)] == szs.argmax(); Qs, Cc = Qs[keep], Cc[keep]
    if kk == 1:                                            # кристалл: красный кончик сюрикена-соседа — не его
        red = (Cc[:, 0] > Cc[:, 1] * 1.6) & (Cc[:, 0] > Cc[:, 2] * 1.4); Qs, Cc = Qs[~red], Cc[~red]
    cc = Qs.mean(0)
    _, _, Vt = np.linalg.svd((Qs[::40] - cc), full_matrices=False); n3 = Vt[2]
    e1 = up - n3 * (up @ n3); e1 /= np.linalg.norm(e1); e0 = np.cross(e1, n3)
    Pu, Pv, Ph = (Qs - cc) @ e0, (Qs - cc) @ e1, (Qs - cc) @ n3
    cu, cv = (Pu.min() + Pu.max()) / 2, (Pv.min() + Pv.max()) / 2
    Pu, Pv = Pu - cu, Pv - cv
    r = np.hypot(Pu, Pv); R = r.max()
    def look(fr):
        hh = (Ph - np.median(Ph)) * fr; sc_ = 2 * R * 1.04 / N
        ju = np.clip((Pu * fr / sc_ + N / 2).astype(int), 0, N - 1); jv = np.clip((N / 2 - Pv / sc_).astype(int), 0, N - 1)
        o = np.argsort(hh); im = np.zeros((N, N, 3), np.uint8); im[jv[o], ju[o]] = Cc[o]; return im
    va = [look(1), look(-1)]; sd = [im[im.sum(-1) > 0].std(0).sum() for im in va]
    front = 1 if sd[0] >= sd[1] else -1                      # лицо — где рисунок богаче
    hh = (Ph - np.median(Ph)) * front
    uu = Pu * front                                        # смотреть с лицевой стороны
    sc = 2 * R * 1.04 / N
    ju = np.clip((uu / sc + N / 2).astype(int), 0, N - 1); jv = np.clip((N / 2 - Pv / sc).astype(int), 0, N - 1)
    o = np.argsort(hh); img = np.zeros((N, N, 3), np.uint8); Hm = np.full((N, N), -np.inf)
    img[jv[o], ju[o]] = Cc[o]; Hm[jv[o], ju[o]] = hh[o]
    np.savez_compressed(f'top_b_{k}.npz', img=img, H=Hm, Hb=Hm, s=sc, front=front)
    sheet.append(Image.fromarray(img).resize((300, 300))); print(k, 'лицо', front, 'точек', sel.sum()); k += 1
Wd = Image.new('RGB', (300 * len(sheet), 300)); [Wd.paste(im, (300 * i, 0)) for i, im in enumerate(sheet)]; Wd.save('top_b.png')
