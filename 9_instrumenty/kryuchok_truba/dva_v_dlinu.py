"""Вешалка на трубу душа 19 мм: два крючка друг под другом, одна полоса без опор (картинка владельца 25.12.2026).
Верх примерки с одним бугорком подошёл; защёлка удлинена вровень с другой ножкой. Печать на боку. python3 dva_v_dlinu.py выход.stl"""
import sys, numpy as np, trimesh
from shapely.geometry import Polygon, Point, box
from shapely.geometry.polygon import orient
from shapely.affinity import translate
from shapely.ops import unary_union
from proba import profil
P0, K = profil(19); CU, CZ = 36.83 * K, 151.5 * K; T, F0, SHIR, FAS = 5., 3.73, 20., 1.2      # середина трубы; толщина полосы, её задняя сторона, ширина, фаска
def zahvat():
    zr = 147 * K; pr = box(40 * K, 0, 99, zr); dn = 10.4 * K
    a = P0.intersection(box(-9, 122 * K, 99, 999)); c = a.intersection(pr); a = a.difference(pr)
    return unary_union([a, translate(c, 0, -dn), box(63.5 * K, zr - dn - .05, 73.66 * K, zr + .05)]).buffer(.02).buffer(-.02)
def kryuk(dno, zev, kon, t):                            # низ снаружи (от середины трубы вниз), просвет, высота кончика над дном внутри, толщина
    r = zev / 2; x, z = F0 - T - r, CZ - dno + t + r; k = Point(x, z).buffer(r + t, 96).difference(Point(x, z).buffer(r, 96)).intersection(box(-99, -199, F0, z)); zt = z - r + kon - t / 2
    return unary_union([k, box(x - r - t, z - .05, x - r, zt), Point(x - r - t / 2, zt).buffer(t / 2, 48)])
def profil2():
    N = 105.; r2 = 6.5; sp = Polygon([(0, CZ - 2), (F0 - T, CZ - 20), (F0 - T, CZ - N + 5 + r2 - .1), (F0, CZ - N + 5 + r2 - .1), (F0, CZ - 2)])
    A = unary_union([sp, kryuk(62., 20., 22., 5.), kryuk(N, 13., 14., 5.)]); A = A.buffer(3.5, 32).buffer(-3.5, 32)                    # скруглить внутренние углы
    return unary_union([A, zahvat()]).buffer(.02).buffer(-.02)
P = profil2()
if __name__ == '__main__':
    assert P.geom_type == 'Polygon' and not P.interiors, (P.geom_type, len(getattr(P, 'interiors', [])))
    import manifold3d as mf
    L = []; h = .2; n = int(SHIR / h)
    for i in range(n):
        d = min(i, n - 1 - i) * h; p = P.buffer(-max(0., FAS - d), join_style=2); p = orient(max(getattr(p, 'geoms', [p]), key=lambda q: q.area)); L.append(mf.Manifold.extrude(mf.CrossSection([np.array(p.exterior.coords)[:-1]]), h + .001).translate([0, 0, i * h]))
    g = mf.Manifold.batch_boolean(L, mf.OpType.Add).to_mesh(); m = trimesh.Trimesh(g.vert_properties[:, :3], g.tri_verts); b = m.bounds.mean(0); m.apply_translation([128 - b[0], 128 - b[1], -m.bounds[0][2]]); m.export(sys.argv[1])
    print('размер', m.extents.round(1), 'вес %.1f г' % (m.volume * 1.27e-3), 'замкнут', m.is_watertight, '| до пластика от середины трубы %.2f (труба 9,5)' % P.boundary.distance(Point(CU, CZ)))
