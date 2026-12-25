"""Плоская карта узора: перёд, зад, бок — быстро сверить с картинкой. python3 karta.py выход.png"""
import sys, numpy as np, forma as f, uzor_zv as u
from PIL import Image
P = 4; CV = np.array([[26, 26, 30], [35, 95, 215], [205, 25, 45], [25, 125, 90], [70, 70, 76], [250, 250, 250]], np.uint8); W = 262
def storona(zad):
    o = np.full((int(f.H * P), W * P), 5, int); X = (np.arange(W * P) + .5) / P - W / 2
    for r in range(0, o.shape[0]):
        z = f.H - (r + .5) / P; a = f.ab(z)[0]; L = np.zeros(len(X), int); m = np.abs(X) < a - 9.; Z = np.full(len(X), z); u.verh_uz(L, X, Z, m); (u.per_uz if zad else u.per_uz)(L, X, Z, m)
        d, _ = f.kant_xy(X, z); L[np.abs(d) < 3.6] = 4; k, s = f.karm_xy(X, z); q = f.kaima(k, s, z) if False else u.kaima(k, s, z); L = np.where(k > 0, np.where((k > 4) & (k < 4.7), 5, q), L); L[(k > 0) & (f.zvezda(X, z)[0] > 0)] = 1; L[(np.abs(X) > a + 3) | (np.hypot(X, z - f.PZ) < f.PR)] = 5; b = np.abs(np.hypot(X, z - f.PZ) - f.PR - 4.5) < .3; L[b & (L == 0)] = 4; o[r] = L
    return CV[o]
def bok():
    X = (np.arange(90 * P) + .5) / P - 45; o = np.full((int(f.H * P), len(X)), 5, int)
    for r in range(o.shape[0]): z = f.H - (r + .5) / P; b = f.ab(z)[1]; L = np.zeros(len(X), int); u.bok_uz(L, X, np.full(len(X), z), np.abs(X) < b - 7); L[np.abs(np.abs(X) - b) < 3.6] = 4; L[np.abs(X) > b + 3] = 5; o[r] = L
    return CV[o]
if __name__ == '__main__': Image.fromarray(np.hstack([storona(0), bok(), storona(1)])).save(sys.argv[1])
