"""Рога заново: плотные рифлёные завитки вплотную к бокам головы (как на образце) + белые уши под ними (метка 6)."""
import numpy as np, scipy.ndimage as nd
d = np.load('final_p.npz'); L = d['L'].copy(); p = float(d['pitch']); o = d['origin']
FD = np.array([-0.891, 0.454, 0]); SD = np.array([0.454, 0.891, 0]); UP = np.array([0, 0, 1.])
HC = np.array([-35, 0, 0.]) + SD * 12 + UP * 116                           # центр головы
G = (L == 2); G[:, :, :int(86 / p)] = False
lab, n = nd.label(G); sz = np.bincount(lab.ravel()); sz[0] = 0
old = np.isin(lab, np.argsort(-sz)[:2])
L[old] = 0
# белые части старых рогов (пластины над и сбоку головы)
_x = o[0] + np.indices(L.shape[:2])[0][..., None] * p; _y = o[1] + np.indices(L.shape[:2])[1][..., None] * p; _z = np.arange(L.shape[2]) * p
_f = (_x - HC[0]) * FD[0] + (_y - HC[1]) * FD[1]; _s = (_x - HC[0]) * SD[0] + (_y - HC[1]) * SD[1]
_out = (_z > 100) & (_f > -24) & ((np.abs(_s) > 24) | (_z > 138) | ((_z > 128) & (np.abs(_s) > 17)))
rm = (L == 1) & _out
L[rm] = 0
G2 = (L == 2); G2[:, :, :int(86 / p)] = False; lab2, n2 = nd.label(G2); L[(lab2 > 0) & (_z > 95) & (np.abs(_s) > 20)] = 0   # обрывки старого золота
print('убрал белых пластин', int(rm.sum()))
print('убрал старые рога, вокселей', int(old.sum()))
I, J, K = np.indices(L.shape, dtype=np.int16)
def put(c, r, labl, only_empty=False):
    i0 = np.maximum(((c - [o[0], o[1], 0]) - r) / p, 0).astype(int); i1 = (((c - [o[0], o[1], 0]) + r) / p).astype(int) + 2
    sl = tuple(slice(a, b) for a, b in zip(i0, i1))
    x = o[0] + I[sl] * p; y = o[1] + J[sl] * p; z = K[sl] * p
    m = (x - c[0]) ** 2 + (y - c[1]) ** 2 + (z - c[2]) ** 2 <= r * r
    if only_empty: m &= L[sl] == 0
    L[sl][m] = labl
# заделать вмятины от старых рогов: ядро головы белым
x = o[0] + I * p; y = o[1] + J * p; z = K * p
r = np.stack([x - HC[0], y - HC[1], z - HC[2]], -1)
core = ((r @ FD) / 17) ** 2 + ((r @ SD) / 18) ** 2 + ((z - HC[2]) / 17) ** 2 <= 1
L[core & (L == 0)] = 1
del r, x, y, z
for sg in (1, -1):
    t = np.linspace(0, 1, 900)
    ph = np.radians(75 + 400 * t)
    Rc = 13.5 * (1 - 0.68 * t)
    fc, zc = -4.0, 118.0
    off = 12 + sg * (13 + 10 * np.clip(t / 0.2, 0, 1) ** 0.8) - 12       # от макушки к боку головы
    P3 = HC + np.outer(fc + Rc * np.cos(ph), FD) + np.outer(off, SD) + np.outer(zc - HC[2] + Rc * np.sin(ph), UP)
    rt = 6.2 - 2.9 * t                       # кончик не тоньше ~3.3 — не ломается
    sl = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P3, axis=0), axis=1))]
    for i in range(0, 900, 2):
        rib = 0.8 * np.abs(np.sin(sl[i] * np.pi / 3.6)) ** 0.6           # рёбра поперёк рога
        put(P3[i], rt[i] - 0.8 + rib, 2)
    # ухо: белое, торчит вбок из-под завитка, чуть вниз
    for k in np.linspace(0, 1, 40):
        c = HC + FD * (3 - 2 * k) + SD * sg * (17 + 11 * k) + UP * (-7 - 2.5 * k)
        put(c, 4.2 - 1.8 * k, 6, only_empty=True)
import scipy.ndimage as _nd
_lab, _ = _nd.label(L > 0); _sz = np.bincount(_lab.ravel()); _sz[0] = 0; L[(_lab != np.argmax(_sz)) & (L > 0)] = 0   # без оторванных кусков
np.savez_compressed('final_h.npz', L=L, origin=o, pitch=p)
print('метки', np.bincount(L.ravel()))
