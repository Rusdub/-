"""Узоры клатча №2 (картинка владельца 24.12.2026): 0 — чёрная плетёная стенка, 1 — линии («золото»), 2 — зелёное внутри. Всё не уже 3 мм: тоньше TPU не берёт."""
import sys, os, math, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) + '/../sumka_yurta')
import uzor as uy
from uzor import _do, romb
K = .88; ZB = 21.4                                              # пояс «қошқар мүйіз» с сумки-юрты, уменьшен под клатч; низ пояса
def _karta():
    """Один повтор пояса на сетке 0,1 мм: линии — 2,9 мм от края, глубже — зелёное."""
    from scipy.ndimage import distance_transform_edt as edt
    q = .1; T = uy.T * K; x = np.arange(0, 2 * T, q); h = np.arange(0, uy.HB * K, q); V = uy.poyas((x / T / uy.RAP)[None], (h / K)[:, None]) > 0; V &= (h[:, None] / K > 1.7); D = edt(np.pad(V, ((30, 30), (0, 0))))[30:-30] * q
    s = np.abs((x / T + .5) % 1 - .5) * T; hh = h[:, None] / K; G = (D > 2.9) & (s[None] < 15.) & ((hh < 20) | (hh > 39)); return np.where(V, np.where(G, 2, 1), 0).astype(np.int8), q, T
_KB = None
def poyas(u, z):
    """Пояс: рога и ромбы; серёдка головы и ноги рога зелёная в кайме, снизу тонкая линия по кругу."""
    global _KB
    if _KB is None: _KB = _karta()
    A, q, T = _KB; u, z = np.broadcast_arrays(np.asarray(u, float), np.asarray(z, float)); i = ((u * uy.RAP) % 1 * T / q).astype(int); j = np.floor((z - ZB) / q).astype(int); ok = (j >= 0) & (j < len(A)); return np.where(ok, A[np.clip(j, 0, len(A) - 1), i], 0)
def _sp(c, r0, r1, a0, a1, n=70): t = np.linspace(0, 1, n); a = np.radians(a0 + (a1 - a0) * t); r = r0 + (r1 - r0) * t; return np.c_[c[0] + r * np.cos(a), c[1] + r * np.sin(a)]
def _krivaya(*P):
    """Плавная линия через точки (Катмулл — Ром)."""
    P = np.array(P, float); Q = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]]); r = []
    for i in range(1, len(Q) - 2): t = np.linspace(0, 1, 12, endpoint=False)[:, None]; a, b, c, d = Q[i - 1:i + 3]; r.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    return np.vstack(r + [P[-1:]])
S1 = _sp((29., 10.6), 10.4, 2.6, 25, 25 + 400); S1 = np.vstack([_krivaya((49., 1.6), (43.5, 5.5), S1[0])[:-1], S1]); S2 = _sp((10.6, 12.6), 9.8, 2.6, -132, -132 + 420); S2 = np.vstack([[0., 1.6], S2]); S3 = np.vstack([_krivaya((0., 21.), (2.6, 27.), (7., 33.5), (12.6, 35.4))[:-1], _sp((13., 28.8), 6.6, 2.4, 92, -190)])
def kupol(x, h):
    """Узор на крыше: четыре завитка, лист и шип, вокруг зелёная подложка. x — от середины, h — от низа узора, мм."""
    x, h = np.broadcast_arrays(np.abs(np.asarray(x, float)), np.asarray(h, float)); d = np.minimum(np.minimum(_do(S1, x, h), _do(S2, x, h)), _do(S3, x, h)); tn = np.clip((50.5 - x) / 7, .45, 1.) * 1.65
    sh = np.interp(h, [20, 24, 31, 45], [1.7, 1.9, 4.2, .0]) - x; sh = np.where((h > 20) & (h < 45), sh, -9.); g_ = np.maximum(tn - d, sh); return np.where(g_ > 0, 1, np.where(g_ > -3., 2, 0))
if __name__ == '__main__':
    from PIL import Image
    k = 6; P = 412.; s = np.arange(-104 * k, 104 * k) / k; z = np.arange(0, 60 * k)[::-1] / k + 18; A = poyas((s / P)[None], z[:, None]); B = kupol(s[None], np.arange(-6 * k, 50 * k)[::-1, None] / k); x = np.arange(-30 * k, 30 * k) / k; C = np.where(uy.dver(x[None], np.arange(0, 70 * k)[::-1, None] / k * uy.DH / 70.) < 0, 1, 0)
    c = np.array([(30, 30, 34), (214, 170, 80), (22, 120, 80)], np.uint8); o = np.vstack([c[B], np.full((12, B.shape[1], 3), 255, np.uint8), c[A]]); Image.fromarray(o).save(sys.argv[1]); print(o.shape)
