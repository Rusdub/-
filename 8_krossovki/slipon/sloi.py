"""Слои слипона: многоугольники каждого цвета. python3 sloi.py [выход.pkl]; размер — STOPA, левый — LEV=1."""
import sys, os, math, pickle, numpy as np, shapely
from multiprocessing import get_context
from skimage.measure import find_contours
from scipy.ndimage import gaussian_filter as GF
from shapely.geometry import Polygon
from shapely.ops import unary_union
import uzor as f
K = f.K; ST = .3 / K; LIM = .43                             # шаг сетки; край слоя не дальше 0,43 мм от предыдущего
def heights():
    """Слой по уклону свода: сдвиг нити не больше ~0,38 мм."""
    z = [.3]
    while z[-1] < (101 - f.DZ) * K: a = z[-1] / K + f.DZ; z.append(z[-1] + (.28 if a < 35.5 else .2 if a < 40 else .15 if a < 76 else .17 if a < 84 else .18))
    return np.array(z), np.r_[z[0], np.diff(z)]
Z, H = heights(); g = f.Grid(ST)
def parts(q): return [] if q is None or q.is_empty else [p for p in getattr(q, 'geoms', [q]) if p.geom_type == 'Polygon' and p.area > 1e-3]
def polys(F, lev=0., tol=.012):
    """Поле -> многоугольник детали в мм."""
    L = []
    for c in find_contours(np.pad(F, 1, constant_values=-1.), lev):
        if len(c) < 4: continue
        P = np.c_[g.x[0] + (c[:, 1] - 1) * ST, g.y[0] + (c[:, 0] - 1) * ST] * K; a = .5 * float((P[:-1, 0] * P[1:, 1] - P[1:, 0] * P[:-1, 1]).sum()); q = Polygon(P).buffer(0)
        if q.area > .02: L.append((abs(a), a, q))
    if not L: return Polygon()
    L.sort(key=lambda t: -t[0]); s = np.sign(L[0][1]); R = Polygon()
    for _, a, q in L: R = R.union(q) if a * s > 0 else R.difference(q)
    return R.simplify(tol)
def opn(q, r): return q.buffer(-r).buffer(r + .01).intersection(q) if not q.is_empty else q
pol = lambda q: q if q.is_empty or q.geom_type in ('Polygon', 'MultiPolygon') else unary_union(parts(q))      # после пересечений остаются линии и точки — выбросить
big = lambda q, a: unary_union([p for p in parts(q) if p.area > a]) if not q.is_empty else q
def one(k):
    """Слой k: A — всё, S — подошва, C — косы, шнур, молнии, петля; остальное — верх."""
    z = (Z[k] - H[k] / 2) / K + f.DZ; F, C = f.layer(g, z); O = {'A': opn(polys(F), .2)}
    if O['A'].is_empty: return {}
    for n, c in (('S', (f.SOLE,)), ('C', (f.ACC, f.WHT))):
        M = np.isin(C, c) & (F > -1.0)
        if M.any(): O[n] = polys(GF(M.astype(np.float32), .8), .5)
    return O
def cveta(O, A):
    """Цвета внутри A: S — подошва, R — верх, C — цветное; крошки и щели отдать соседу."""
    r = {n: O.get(n, Polygon()).intersection(A) for n in 'CS'}; C = {'C': big(opn(r['C'], .2), .6)}; C['S'] = big(opn(r['S'].difference(C['C']), .24), .6); C['R'] = opn(A.difference(unary_union([C['C'], C['S']])), .24)
    if len(parts(A)) and r['C'].is_empty and C['R'].is_empty and A.difference(C['S']).area < .02: return C
    for p in parts(C['R']):                                 # красный обрывок там, где задуман другой цвет, — вернуть
        sh = {n: p.intersection(q).area / p.area for n, q in r.items()}; n = max(sh, key=sh.get); q = p.buffer(.06); a = {m: q.intersection(C[m]).area for m in 'CS'}
        if sh[n] < .5: n = max(a, key=a.get) if p.area < 1. and max(a.values()) > .02 else None
        if n: C['R'] = C['R'].difference(p.buffer(.02)); C[n] = C[n].union(p.buffer(.015)).intersection(A)
    for p in parts(A.difference(unary_union(list(C.values()))).buffer(0)):
        if p.area < .02: continue
        q = p.buffer(.06); a = {n: q.intersection(C[n]).area for n in C}; n = max(a, key=a.get)
        if a[n] > .01: C[n] = C[n].union(p.buffer(.015)).intersection(A)
    C['S'] = C['S'].difference(C['C']); C['R'] = C['R'].difference(unary_union([C['C'], C['S']])); return C
def every(sl=slice(None)):
    with get_context('fork').Pool(4) as p: L = p.map(one, range(len(Z))[sl], chunksize=3)
    while L and not L[-1]: L.pop()
    sl = Polygon(f.C0 * K).buffer(1.)
    for k in range(int(np.searchsorted(Z, f.GLUB * K)) + 1):   # протектор: тонкие острые кончики зубьев и крошечные островки убрать — оторвутся
        A = L[k]['A']; t = unary_union([p for p in parts(A.difference(opn(A, .8)).intersection(sl)) if p.area > .8] or [Polygon()]).buffer(.02)
        for n in ('A', 'S'): L[k][n] = big(L[k][n].difference(t), 12.)
    return L
def podrezat(L):
    """Ни один край не висит: слой не дальше LIM от предыдущего (внизу — фаска борта)."""
    cut = []
    for k in range(1, len(L)):
        q = L[k]['A'].intersection(L[k - 1]['A'].buffer(max(LIM, .92 * H[k]))); q = opn(q, .2); cut.append(L[k]['A'].area - q.area); L[k]['A'] = q
    return cut
def makushki(L, a=1.4):
    """Самые верхушки бугорков мельче a мм² не печатать: точка другого цвета на косе заметнее, чем 0,15 мм высоты."""
    n = 0
    for k in range(len(L) - 1, 60, -1):
        A = L[k]['A']; P = parts(A); up = L[k + 1]['A'] if k + 1 < len(L) else Polygon(); bad = [p for p in P if p.area < a and up.intersection(p.buffer(.15)).area < .02]
        if bad: L[k]['A'] = unary_union([p for p in P if not any(p is b for b in bad)]); n += len(bad)
    return n
def _c(o): c = cveta(o, o['A']); c = {n: pol(q) for n, q in c.items()}; c['A'] = pol(o['A']); c['G'] = pol(c['S'].union(c['R'])); return c
def gotovo():
    L = every(); cut = podrezat(L); makushki(L)
    with get_context('fork').Pool(4) as p: L = p.map(_c, L, chunksize=4)
    return L, cut
if __name__ == '__main__':
    import time; t = time.time(); L, cut = gotovo(); pickle.dump((Z[:len(L)], H[:len(L)], L), open(sys.argv[1] if len(sys.argv) > 1 else 'sloi.pkl', 'wb')); b = [l['A'].bounds for l in L]
    print('слоёв', len(L), 'верх %.2f' % Z[len(L) - 1], 'габарит %.1f × %.1f' % (max(q[2] for q in b) - min(q[0] for q in b), max(q[3] for q in b) - min(q[1] for q in b)), 'см³', {n: round(sum(l[n].area * h for l, h in zip(L, H)) / 1000, 1) for n in 'SRC'}, '%.0f с' % (time.time() - t))
    i = np.argsort(cut)[::-1][:12]; print('срезано висящего больше всего: ' + '; '.join('z %.1f %.1f мм²' % (Z[j + 1], cut[j]) for j in i)); n = [sum(not l[c].is_empty for c in 'SRC') for l in L]; print('цветов в слое', {a: n.count(a) for a in (1, 2, 3)}, 'мелких цветных кусков <2 мм²:', sum(1 for l in L for c in 'RC' for p in parts(l[c]) if p.area < 2), 'из', sum(len(parts(l[c])) for l in L for c in 'RC'))
