"""Замки по готовому G-code: зазор язычка в пазу по слоям, защёлка, шерсть на пути рога и ушка, кнопка резинки и дырка маски. python3 zamki.py"""
import os, sys, math, numpy as np, shapely
from shapely.geometry import Polygon, LineString, Point, box
from shapely.ops import unary_union
from multiprocessing import Pool
from scena import niti
from forma import *
import obodok as OB, roga as RG
def telo(A): return unary_union(shapely.buffer(shapely.linestrings(np.stack([A[:, 1:3], A[:, 3:5]], 1)), A[:, 6])) if len(A) else Polygon()
def blizko(A, c, r): m = np.hypot((A[:, 1] + A[:, 3]) / 2 - c[0], (A[:, 2] + A[:, 4]) / 2 - c[1]) < r; return A[m]
def raz(a):
    """Один слой: паз ободка против язычка. -> (z, зазор сбоку, зазор до дна, нахлёст мм²)"""
    P, Y, f, z = a
    if len(P) == 0 or len(Y) == 0: return z, None, None, 0.
    p, y = telo(P), telo(Y); w = f.poly([(-9.5, -ZD - 1.2), (9.5, -ZD - 1.2), (9.5, -.25), (-9.5, -.25)]); y = y.intersection(w)
    if y.is_empty: return z, None, None, 0.
    sb = p.intersection(unary_union([f.poly([(ZN - 1, -ZD + .6), (12, -ZD + .6), (12, -.4), (ZN - 1, -.4)]), f.poly([(-ZN + 1, -ZD + .6), (-12, -ZD + .6), (-12, -.4), (-ZN + 1, -.4)])])); dn = p.intersection(f.poly([(-5, -ZD - 1.4), (5, -ZD - 1.4), (5, -ZD + .7), (-5, -ZD + .7)]))
    return z, y.distance(sb) if not sb.is_empty else None, y.distance(dn) if not dn.is_empty else None, y.intersection(p).area
def pole_(A, d=.25):
    m = np.zeros((1100, 1100), bool); n = np.maximum(1, np.ceil(np.hypot(A[:, 3] - A[:, 1], A[:, 4] - A[:, 2]) / .15)).astype(int)
    for t in range(int(n.max()) + 1): q = np.minimum(t, n) / n; m[np.clip(((A[:, 2] + (A[:, 4] - A[:, 2]) * q + 137) / d).astype(int), 0, 1099), np.clip(((A[:, 1] + (A[:, 3] - A[:, 1]) * q + 137) / d).astype(int), 0, 1099)] = True
    return m
def prohod(A1, A, d, name, z0):
    """Деталь вдвигается сзади вперёд: в плане шерсть ободка и деталь не должны пересекаться (кроме самого замка)."""
    from scipy.ndimage import distance_transform_edt as E
    a = A1[~((np.abs(A1[:, 1] - 128) < 71) & (np.abs(A1[:, 2] - 128) < 71) & (np.hypot(A1[:, 1] - 128, A1[:, 2] - 128) < 66))].copy(); a[:, 1:5] -= 128; f = d.f; L = f.loc(np.c_[(a[:, 1] + a[:, 3]) / 2, (a[:, 2] + a[:, 4]) / 2]); a = a[~((np.abs(L[:, 0]) < PLW + .2) & (L[:, 1] < .3) & (L[:, 1] > -13))]; a = a[a[:, 1] < 100]
    b = A.copy(); b[:, [1, 3]] -= d.sdv[0]; b[:, [2, 4]] -= d.sdv[1]; g = unary_union([d.kon, d.tab]).buffer(1.) if hasattr(d, 'kon') else unary_union([p for z in (.3, 8., 16.) for p in d.sech(z)]).buffer(1.); m = np.c_[(b[:, 1] + b[:, 3]) / 2, (b[:, 2] + b[:, 4]) / 2]; b = b[shapely.contains_xy(g, m[:, 0], m[:, 1])]; L = f.loc(np.c_[b[:, 1], b[:, 2]]); b = b[L[:, 1] > .3]
    e = E(~pole_(a)) * .25; q = pole_(b); w = np.where(q, e, 99.); i = np.unravel_index(w.argmin(), w.shape); print('     место', f.loc(np.array([[i[1] * .25 - 137, i[0] * .25 - 137]])).round(1).tolist(), 'точек ближе 0,6 мм:', int((w < .6).sum())); print('   путь', name, 'до шерсти по осям нитей: ближе всего %.2f мм (нить 0,45: зазор %.2f)' % (e[q].min(), e[q].min() - .45))
if __name__ == '__main__':
    A1 = niti(os.environ.get('OBODOK', 'Barashek_1_obodok_ushki_belyi_rozovyi_PETG.gcode')); A2 = niti('Barashek_2_roga_zoloto_PETG_v2.gcode'); uh = [OB.Uho(-1), OB.Uho(1)]; uh[0].sdv = np.array(OB.MESTO[0]) - uh[0].f.c; uh[1].sdv = np.array(OB.MESTO[1]) - uh[1].f.c; ro = RG.sobrat()[:2]; L1 = np.unique(A1[:, 5]); L2 = np.unique(np.round(A2[:, 5], 3)); J = []; nm = []
    for name, d, A, zs, z0, Hz in (('рог лев', ro[0], A2, L2, Z0R, HRO), ('рог прав', ro[1], A2, L2, Z0R, HRO), ('ушко лев', uh[0], A1, L1, E0, HUA), ('ушко прав', uh[1], A1, L1, E0, HUA)):
        f = d.f
        for z in np.arange(z0 + .3, z0 + Hz + .3, .6):
            a = A1[np.abs(A1[:, 5] - L1[np.argmin(np.abs(L1 - .15 - z + .15))]) < 1e-3]; b = A[np.abs(A[:, 5] - zs[np.argmin(np.abs(zs - (z - z0)))]) < 2e-3]; a = blizko(a, f.c + 128, 16).copy(); a[:, 1:5] -= 128; b = b.copy(); b[:, [1, 3]] -= d.sdv[0]; b[:, [2, 4]] -= d.sdv[1]; J.append((a, blizko(b, f.c, 16), f, z)); nm.append(name)
    for name, d, A, z0 in (('рог лев', ro[0], A2, 0), ('рог прав', ro[1], A2, 0), ('ушко лев', uh[0], A1, E0), ('ушко прав', uh[1], A1, E0)): prohod(A1, A, d, name, z0)
    with Pool(4) as p: r = p.map(raz, J, chunksize=4)
    for x, m in zip(r, nm):
        if x[3] > .001 or (x[1] is not None and x[1] < .12): print('   узко', m, 'z %.1f' % x[0], x[1:])
    for n in dict.fromkeys(nm):
        q = [x for x, m in zip(r, nm) if m == n and x[1] is not None]; print(n, 'сбоку %.2f…%.2f мм' % (min(x[1] for x in q), max(x[1] for x in q)), '| до дна паза', ' '.join('%.1f:%.2f' % (x[0], x[2]) for x in q if x[2] is not None)[:150], '| нахлёст %.3f мм²' % max(x[3] for x in q))
    import maska as MK                                      # кнопка резинки и дырка маски
    A3 = niti('Barashek_3_maska_rezinka_belyi_TPU_v2.gcode', 1.02); m, r3 = MK.sobrat(); K = r3.K; kr = lambda A, c: (np.hypot(A[:, [1, 3]] - c[0], A[:, [2, 4]] - c[1]), A[:, 6])
    for sg, q in ((1, K.L - r3.KN[0]), (-1, r3.KN[0])):
        c = np.array([MK.DYR[0] * MK.KG * sg, MK.DYR[1] * MK.KG]) + m.sdv; b = K(np.array([q]), np.zeros(1))[0]; dy = []; kn = []; tk = 0
        for k in range(int(A3[:, 0].max()) + 1):
            a = A3[A3[:, 0] == k]; d, w = kr(a, c); n = d.min(1) < 5.
            if n.any(): dy.append(2 * float((d.min(1) - w)[n].min())); tk = k + 1
            d, w = kr(a, b); n = d.max(1) < 5.
            if n.any() and k >= 5: kn.append(2 * float((d.max(1) + w)[n].max()))
        print('кнопка', 'справа' if sg > 0 else 'слева', '| дырка Ø по слоям', np.round(dy, 1).tolist(), 'толщина края %.1f' % (tk * .3), '| кнопка Ø по слоям над лентой', np.round(kn, 1).tolist())
