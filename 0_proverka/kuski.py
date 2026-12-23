"""Цельность: сколько отдельных кусков выйдет из файла. Нити склеены, если перекрываются в слое или лежат на нитях прошлого слоя.
python3 -I kuski.py файл.gcode [зазор, мм = 0.02]
Печатает каждый кусок: место, вес, высоту. Кусков больше, чем деталей, — что-то не приклеено (кольцо из двух дужек, вставка без стенки)."""
import sys, os, numpy as np
from scipy import ndimage as nd
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from shcheli import niti
def kuski(A, k=20, zaz=.02, pot=1.03, opor=.06):
    x0, y0 = A[:, [0, 2]].min() - 1, A[:, [1, 3]].min() - 1; W, H = int((A[:, [0, 2]].max() + 1 - x0) * k), int((A[:, [1, 3]].max() + 1 - y0) * k); pr = None; N = 0; E = []; S = []; Zs = []
    for L in np.unique(A[:, 6]):
        a = A[A[:, 6] == L]; im = Image.new('L', (W, H)); d = ImageDraw.Draw(im)
        for p in a:
            X0, Y0, X1, Y1 = (p[0] - x0) * k, (p[1] - y0) * k, (p[2] - x0) * k, (p[3] - y0) * k; r = (min(p[5] / pot, 1.2) / 2 + zaz) * k; q = np.hypot(X1 - X0, Y1 - Y0); ux, uy = (X1 - X0) / q * r, (Y1 - Y0) / q * r
            d.polygon([(X0 - uy, Y0 + ux), (X1 - uy, Y1 + ux), (X1 + uy, Y1 - ux), (X0 + uy, Y0 - ux)], fill=1); d.ellipse((X1 - r, Y1 - r, X1 + r, Y1 + r), fill=1); d.ellipse((X0 - r, Y0 - r, X0 + r, Y0 + r), fill=1)
        lab, n = nd.label(np.asarray(im)); lab = np.where(lab, lab + N, 0); c = np.clip(((a[:, 0] + a[:, 2]) / 2 - x0) * k, 0, W - 1).astype(int), np.clip(((a[:, 1] + a[:, 3]) / 2 - y0) * k, 0, H - 1).astype(int); S.append(np.c_[lab[c[1], c[0]], a]); N += n
        if pr is not None:                                  # лежит на прошлом слое
            m = (lab > 0) & (pr > 0); u, q = np.unique(lab[m].astype(np.int64) * (1 << 32) + pr[m], return_counts=True); g = q / k / k > opor; E.append(np.c_[u[g] >> 32, u[g] & 0xffffffff])
        pr = lab
    E = np.vstack(E) if E else np.zeros((0, 2), int); n, c = connected_components(coo_matrix((np.ones(len(E)), (E[:, 0], E[:, 1])), shape=(N + 1, N + 1)), directed=False); S = np.vstack(S); K = c[S[:, 0].astype(int)]; R = []
    for i in np.unique(K):
        a = S[K == i][:, 1:]; dl = np.hypot(a[:, 2] - a[:, 0], a[:, 3] - a[:, 1]); h = .3; R.append((dl @ a[:, 5] * h * 1.27e-3, a[:, [0, 2]].min(), a[:, [0, 2]].max(), a[:, [1, 3]].min(), a[:, [1, 3]].max(), a[:, 4].min(), a[:, 4].max()))
    return sorted(R, reverse=True)
if __name__ == '__main__':
    A = niti(sys.argv[1]); R = kuski(A, zaz=float(sys.argv[2]) if len(sys.argv) > 2 else .02); print('отдельных кусков:', len(R))
    for r in R[:24]: print('  %.2f г  x %.0f…%.0f  y %.0f…%.0f  z %.1f…%.1f' % r)
