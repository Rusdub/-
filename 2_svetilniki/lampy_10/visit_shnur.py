"""Наружная нить контуров: насколько она выступает над тем, что лежит под ней слоем ниже (мм, внутрь-наружу), до и после опоры (gen.py: opora_). python3 visit_shnur.py номер [v255 kaima]"""
import sys; A = sys.argv; sys.argv = ['x', 'y'] + [q for q in A if q in ('v255', 'kaima')]; import gen as g, numpy as np
from scipy import ndimage as nd
from shapely.geometry import LineString
g.G.na_pla(); F = g.sdelat(int(A[1])); W, LH = g.W, g.LH
def ryad(H):      # H — высота наружной грани шнура
    o = []; ko = []; pr = None
    for k in sorted(F.rel):
        P, N, c, u, S = F.kont[k]; pol = F.rel[k] > 0; gl = nd.gaussian_filter1d(np.where(F.cv[k] == F.d['melko'], g.GLM, g.GLB), 6, mode='wrap'); tr = 1 - np.abs(2 * ((u / S * F.NZub + .5 * ((k // g.POL) % 2)) % 1) - 1); f = u / S
        top = np.where(pol, H[k], (-gl + .13) * (1 - tr)) if k >= g.KD else np.zeros(len(P))
        if pr is not None and k > g.KD:
            P0, S0, f0 = pr; q = np.c_[np.interp(f, f0, P0[:, 0], period=1), np.interp(f, f0, P0[:, 1], period=1)]; a = H[k] + ((P - q) * N).sum(1) - nd.maximum_filter1d(np.interp(f, f0, S0, period=1), 3, mode='wrap'); o.append(a[pol])
            e = np.flatnonzero(pol & ~(np.roll(pol, 1) & np.roll(pol, -1))); ko.append(a[e])      # концы
        pr = (P, top, f)
    return np.concatenate(o), np.concatenate(ko)
for n, H in (('было ', F.rel), ('стало', F.nar)):
    a, e = ryad(H); print(n, '| наружная нить: выступ больше 0,45 мм %.1f %%, больше 1 мм %.1f %% | концы нитей: больше 0,45 мм %.0f %%, больше 1 мм %.0f %%, средний %.2f' % (100 * (a > .45).mean(), 100 * (a > 1).mean(), 100 * (e > .45).mean(), 100 * (e > 1).mean(), e.mean()))
