"""Где нить висит: python3 -I visyat.py файл [порог мм]. Висит = дальше 0,6 мм от нитей прошлого слоя.
мост — оба конца куска на опоре; хвост — конец в воздухе. снаружи — ближе 1,3 мм к наружному краю слоя (это видно на готовой вещи)."""
import sys, re, numpy as np
from scipy.spatial import cKDTree
from shapely.geometry import MultiPoint, LineString, Point
from shapely.ops import unary_union, polygonize
import shapely
def sloi(fn):
    L = []; x = y = z = 0; on = False; cur = None
    for l in open(fn):
        if l.startswith(';LAYER:'): on = True; cur = None
        if l[:3] not in ('G0 ', 'G1 '): continue
        d = {w[0]: float(w[1:]) for w in l.split(';')[0].split()[1:] if w[0] in 'XYZE' and len(w) > 1}; nx, ny, z = d.get('X', x), d.get('Y', y), d.get('Z', z)
        if on and (nx, ny) != (x, y):
            if d.get('E', 0) > 0:
                if cur is None or abs(cur[0] - z) > 1e-4: cur = [z, []]; L.append(cur); new = True
                if not cur[1] or cur[1][-1][-1] != (x, y): cur[1].append([(x, y)])
                cur[1][-1].append((nx, ny))
        x, y = nx, ny
    return L
def gust(p, s=.4):
    p = np.array(p); d = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; t = np.linspace(0, d[-1], max(2, int(d[-1] / s) + 1)); return np.c_[np.interp(t, d, p[:, 0]), np.interp(t, d, p[:, 1])]
def analiz(fn, por=2.):
    R = []; pr = None
    for z, P in sloi(fn):
        G = [gust(p) for p in P]; A = np.vstack(G)
        if pr is not None:
            U = None; nar = lambda q: False
            for g in G:
                h = pr.query(g)[0] > .6
                if h.sum() * .4 < por: continue
                i = 0; n = len(g)
                while i < n:
                    if not h[i]: i += 1; continue
                    j = i
                    while j < n and h[j]: j += 1
                    l = (j - i) * .4
                    if l > por:
                        if U is None: U = unary_union([shapely.make_valid(shapely.Polygon(p.exterior)) for p in [q for b in [LineString(p).buffer(.35) for p in P if len(p) > 1] for q in [b]] and (lambda m: list(getattr(m, 'geoms', [m])))(unary_union([LineString(p).buffer(.35) for p in P]))])
                        m = g[(i + j) // 2]; zam = np.hypot(*(g[0] - g[-1])) < .8; hv = (i == 0 or j == n) and not zam
                        R.append((round(l, 1), round(z, 2), tuple(int(v) for v in m), 'хвост' if hv else 'мост', 'СНАРУЖИ' if U.exterior.distance(Point(m)) < 1.3 else 'внутри') if U.geom_type == 'Polygon' else (round(l, 1), round(z, 2), tuple(int(v) for v in m), 'хвост' if hv else 'мост', 'СНАРУЖИ' if U.boundary.distance(Point(m)) < 1.3 else 'внутри'))
                    i = j
        pr = cKDTree(A)
    return R
if __name__ == '__main__':
    por = float(sys.argv[2]) if len(sys.argv) > 2 else 2.; R = analiz(sys.argv[1], por); print('==', sys.argv[1].split('/')[-1], 'кусков длиннее %.0f мм: %d' % (por, len(R)))
    for a in ('СНАРУЖИ', 'внутри'):
        for b in ('хвост', 'мост'):
            q = sorted([r for r in R if r[3:] == (b, a)], reverse=True)
            if q: print('  %s %s: %d, самые длинные: %s' % (a, b, len(q), '; '.join('%s мм z %s %s' % r[:3] for r in q[:9])))
