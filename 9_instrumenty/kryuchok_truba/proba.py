"""Примерка крючка на трубу душа: форма владельца (ishodnik.stl), уменьшена под трубу 19 / 20 / 22 мм; метка — 1 / 2 / 3 бугорка сбоку. python3 proba.py выход.stl"""
import sys, trimesh, numpy as np
from shapely.geometry import Polygon, Point
from shapely.affinity import scale, translate
from shapely.ops import unary_union
VN, ZAZ, SHIR = 53.34, .6, 10.                 # внутри верхней дуги у исходника, запас на диаметр, ширина примерки
def profil(d):
    s = trimesh.load('ishodnik.stl').section(plane_origin=[0, 25.4, 0], plane_normal=[0, 1, 0])
    P = max((Polygon(e[:, [0, 2]]) for e in s.discrete), key=lambda p: p.area).simplify(.02); k = (d + ZAZ) / VN
    return scale(P, k, k, origin=(0, 0)), k
if __name__ == '__main__':
    L = []; x = 0
    for n, d in enumerate((19, 20, 22), 1):
        P, k = profil(d); P = unary_union([P] + [Point(67.31 * k + .1, (34 + 3 * 0) * k + 3.2 * i - 1.6) .buffer(1.) for i in range(n)]); assert P.geom_type == 'Polygon'
        w = P.bounds[2]; m = trimesh.creation.extrude_polygon(translate(P, x, 0), SHIR); L.append(m); x += w + 8
        print('труба %d: масштаб %.3f, внутри Ø%.1f, вход %.1f мм, полоса %.1f мм, высота %.0f мм, нижний крюк внутри %.1f мм, вес %.1f г, замкнут %s' % (d, k, VN * k, 45.5 * k, 10.16 * k, 188.4 * k, 40.6 * k, m.volume * 1.27e-3, m.is_watertight))
    a = trimesh.util.concatenate(L); b = a.bounds.mean(0); a.apply_translation([128 - b[0], 128 - b[1], 0]); a.export(sys.argv[1]); print(a.bounds.round(1).tolist())
