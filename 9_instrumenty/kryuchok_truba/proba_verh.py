"""Примерка: только верхние части крючка под трубу 19 / 20 / 22 мм, метка 1 / 2 / 3 бугорка. python3 proba_verh.py выход.stl"""
import sys, trimesh
from shapely.geometry import Point, box
from shapely.affinity import translate
from shapely.ops import unary_union
from proba import profil, SHIR
L = []; x = 0
for n, d in enumerate((19, 20, 22), 1):
    P, k = profil(d); P = P.intersection(box(-5, 122 * k, 99, 999)); P = unary_union([P] + [Point(-.1, 126 * k + 1 + 3.2 * i).buffer(1.) for i in range(n)]); assert P.geom_type == 'Polygon'
    m = trimesh.creation.extrude_polygon(translate(P, x, -122 * k), SHIR); L.append(m); x += P.bounds[2] + 9; print('труба %d: %.1f г, высота %.0f мм, замкнут %s' % (d, m.volume * 1.27e-3, P.bounds[3] - P.bounds[1], m.is_watertight))
a = trimesh.util.concatenate(L); b = a.bounds.mean(0); a.apply_translation([128 - b[0], 128 - b[1], 0]); a.export(sys.argv[1])
