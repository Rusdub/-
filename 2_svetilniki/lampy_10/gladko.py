"""Контуры без полочек (владелец, 28.12.2026): высота шнура между соседними слоями меняется не больше st — вверх, вниз и на косых линиях. Соседняя точка ищется по месту, а не по длине.
PP[k] — точки слоя (или список кусков), H[k] — высота шнура (или список по кускам). Меняет H на месте."""
import numpy as np
from scipy.spatial import cKDTree
def gladko(PP, H, st=.22, krug=3):
    n = len(H); sp = isinstance(H[0], (list, tuple)); T = [np.vstack(q) if sp else np.asarray(q) for q in PP]; h = [np.concatenate(q) if sp else np.array(q, float) for q in H]; D = [cKDTree(q) for q in T]
    V = {(a, b): D[a].query(T[b])[1] for k in range(1, n) for a, b in ((k - 1, k), (k, k - 1))}
    for _ in range(krug):
        for o in (range(n)[::-1], range(n)):
            for a, b in zip(o, o[1:]): q = h[b]; h[b] = np.where(q > 0, np.maximum(np.minimum(q, h[a][V[a, b]] + st), .02), 0)
    for k in range(n): H[k] = np.split(h[k], np.cumsum([len(q) for q in H[k]])[:-1]) if sp else h[k]
