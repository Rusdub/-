"""Мелкие отдельные куски в слоях (не сварены боками ни с чем): python3 melkie.py n.f32 шаг"""
import sys, numpy as np, shapely
from multiprocessing import Pool
A = np.fromfile(sys.argv[1], np.float32).reshape(-1, 8); Z = np.unique(A[:, 4]); C = {1: 'ч', 2: 'к', 4: 'с', 5: 'з'}
def f(z):
    q = A[A[:, 4] == z]; g = shapely.buffer(shapely.linestrings(q[:, :4].reshape(-1, 2, 2)), q[:, 6] / 2 - .01, quad_segs=2); u = shapely.union_all(g); p = sorted(shapely.get_parts(u), key=lambda a: -a.area); r = []
    if len(p) > 1:
        t = shapely.STRtree(g)
        for a in p[1:]: i = t.query(a, predicate='intersects'); m = np.bincount(q[i, 7].astype(int), minlength=6).argmax(); c = a.centroid; r.append((round(float(z), 2), C.get(int(m), '?'), round(a.area, 2), round(c.x, 1), round(c.y, 1), round(a.distance(p[0]), 2)))
    return r
if __name__ == '__main__':
    with Pool(2) as p: R = [b for a in p.map(f, Z[::int(sys.argv[2])], chunksize=4) for b in a]
    import collections; c = collections.Counter((b[1], 'крышка' if b[2] > 40 else 'мелкий') for b in R); print(len(Z[::int(sys.argv[2])]), 'слоёв; куски:', dict(c)); m = [b for b in R if b[2] <= 40]; print('щель до детали у мелких:', np.histogram([b[5] for b in m], [0, .05, .1, .2, .3, .5, 1, 3, 20])[0] if m else ''); [print(b) for b in m[:: max(1, len(m) // 34)]]
