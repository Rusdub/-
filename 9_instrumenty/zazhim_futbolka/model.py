"""Зажим для футболки на стол принтера: скоба-пружина, печатается лёжа на боку, нити идут вдоль всей скобы. python3 model.py выход.stl
u — внутрь стола от края, v — вверх от низа стола. STOL — толщина стола с пластиной по линейке владельца (25.12.2026)."""
import sys, numpy as np, trimesh
from shapely.geometry import Polygon, LineString, box
from shapely.ops import unary_union
STOL, TKAN = 26., .5                 # стол, ткань (сверху и снизу по слою)
SHIR, T = 22., 4.0                   # ширина зажима, толщина спинки
ZEV = 24.6                           # в свободном виде между зубцами и нижней губой; на столе раскрывается до STOL + TKAN * 2
VERH, NIZ, ZUB, SHAG = 25., 14., 1.2, 2.5
def profil():
    vt = ZEV - 1.0                                                   # низ: губа наклонена вверх на 1 мм к концу
    u = np.linspace(-.2, VERH, 200)
    niz_v = 1.0 + ZEV + ZUB + np.where(u < 12, (12 - u) / 12 * 2.6, ((u - 12) / 13) ** 2 * 1.0)      # верхняя губа снизу: ближе всего к ткани в 12 мм от края, к концу отходит — заход
    tol = np.interp(u, [-.2, 12, VERH], [T, 3.6, 2.4])
    verh = Polygon(np.r_[np.c_[u, niz_v], np.c_[u, niz_v + tol][::-1]]).union(Polygon([(-.2, niz_v[0]), (-.2, niz_v[0] + T), (-T, niz_v[0] + T), (-T, niz_v[0])]))
    zub = [Polygon([(a - .95, np.interp(a - .95, u, niz_v) + .3), (a - .3, np.interp(a, u, niz_v) - ZUB), (a + .3, np.interp(a, u, niz_v) - ZUB), (a + .95, np.interp(a + .95, u, niz_v) + .3)]) for a in np.arange(3.5, VERH - 1.2, SHAG)]
    un = np.linspace(-.2, NIZ, 60); a = np.where(un < 10, un / 10 * 1.0, 1.0 - ((un - 10) / 4) ** 2 * 1.2)
    nizh = Polygon(np.r_[np.c_[un, a], np.c_[un, a * 0 - np.interp(un, [-.2, NIZ], [T, 2.8])][::-1]])
    sp = box(-T - .8, -T, -.8, niz_v[0] + T)                                   # спинка; 0,8 мм до стола — на ткань сбоку
    p = unary_union([verh, nizh, sp, box(-T - .8, -T, 0, 0), box(-T - .8, niz_v[0], 0, niz_v[0] + T)])
    p = p.buffer(-1.4, join_style=1).buffer(1.4, join_style=1).union(unary_union(zub)) if False else p
    p = p.buffer(1.5).buffer(-3.0).buffer(1.5).union(p.intersection(box(2, 0, 40, 60)))      # скруглить углы снаружи и внутри (внутри — чтобы не треснуло)
    return unary_union([p] + zub).buffer(.05).buffer(-.05), niz_v[0]
P, _ = profil()
if __name__ == '__main__':
    assert P.geom_type == 'Polygon' and not P.interiors
    m = trimesh.creation.extrude_polygon(P, SHIR); L = []
    x0, y0, x1, y1 = P.bounds; w, h = x1 - x0, y1 - y0
    for i in range(4):
        q = m.copy(); q.apply_translation([-x0, -y0, 0]); q.apply_translation([128 - w - 5 + (i % 2) * (w + 10), 128 - h - 5 + (i // 2) * (h + 10), 0]); L.append(q)
    a = trimesh.util.concatenate(L); a.export(sys.argv[1]); print('размер %.1f × %.1f × %.0f мм, объём одного %.1f см³, сплошной вес %.1f г, замкнут %s' % (w, h, SHIR, m.volume / 1e3, m.volume * 1.27 / 1e3, m.is_watertight), a.bounds.round(1).tolist())
    # пружина: изогнутая балка по средней линии, сила в 12 мм от края
    E = 1900.
    for s in (STOL - 1, STOL, STOL + 1):
        d = s + 2 * TKAN - ZEV; I = SHIR * T ** 3 / 12; H = 34.; Lh = 14.8; k = Lh ** 2 * H / (E * I) + 2 * Lh ** 3 / (3 * E * I); F = d / k
        print('стол %.0f мм: раскрыт на %.1f мм, сила %.0f Н, напряжение %.0f МПа' % (s, d, F, F * Lh / (SHIR * T * T / 6)))
