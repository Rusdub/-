"""Колпачок на гнезде переходника, по G-code: python3 posadka_kol.py переходник.gcode колпачок.gcode"""
import sys, os; a, b = sys.argv[1:3]; HERE = os.path.dirname(os.path.abspath(__file__)); sys.argv = ['x']; sys.path.insert(0, HERE + '/..')
import zamok, math
from shapely.geometry import Point
P = {round(z, 2): g for z, g in zamok.sloi(a, 9.1, 28).items()}; K = {round(z, 2): g for z, g in zamok.sloi(b, 0, 70).items()}; r = []
vn = lambda g: Point(0, 0).distance(g)
for z, g in P.items():
    k = min(K, key=lambda t: abs(t + 9 - z)); c = g.intersection(Point(0, 0).buffer(40)); r.append((round(z - 9, 1), round(c.intersection(K[k]).area, 2), round(c.distance(K[k]), 2)))
print('высота над спицами, наезд мм², зазор:', r[:24]); print('внутри колпачка: горлышко Ø%.1f, на высоте лампы (20–45) Ø%.1f' % (2 * min(vn(g) for z, g in K.items() if z < 8), 2 * min(vn(g) for z, g in K.items() if 20 < z < 45)))
print('бугорки наружу до Ø%.1f' % (2 * max(math.hypot(*c) for z, g in P.items() if z < 15.5 for h in getattr(g.intersection(Point(0, 0).buffer(40)), 'geoms', [g.intersection(Point(0, 0).buffer(40))]) for c in h.exterior.coords)))
