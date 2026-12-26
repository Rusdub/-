"""Замок двух деталей по нитям из их файлов. Каждый слой — сплошная фигура из нитей; считается, где детали мешают друг другу.
python3 zamok.py podstavka подставка.gcode низ.gcode"""
import sys, re, math, numpy as np
from shapely.geometry import LineString, Point, box
from shapely.ops import unary_union
from shapely import affinity, set_precision, union_all
r = re.compile(r'([XYZE])(-?\d*\.?\d+)')
def sloi(f, lo, hi, rmin=0., rmax=999., cx=128., cy=128.):
    """{верх слоя: фигура} для высот lo < z <= hi, начало координат в середине детали."""
    x = y = z = 0.; Q = {}; go = False
    for l in open(f):
        if l.startswith(';LAYER:'): go = True
        if l[:3] not in ('G0 ', 'G1 ') or not go: continue
        v = dict(r.findall(l.split(';')[0])); nx, ny, z = float(v.get('X', x)), float(v.get('Y', y)), float(v.get('Z', z)); e = float(v.get('E', 0)); d = math.hypot(nx - x, ny - y)
        if e > 0 and d > .02 and lo + 1e-6 < z < hi + 1e-6:
            a, b = (x - cx, y - cy), (nx - cx, ny - cy)
            if max(math.hypot(*a), math.hypot(*b)) > rmin and min(math.hypot(*a), math.hypot(*b)) < rmax: Q.setdefault(round(z, 2), []).append(LineString([a, b]).buffer(min(.8, e * 2.40528 / d / .3) / 2 - .005, quad_segs=2))
        x, y = nx, ny
        if z > hi + 5: break
    return {k: union_all(q) for k, q in Q.items()}
def mesh(A, B, h, f=0.):
    """Насколько B, поднятая на h и повёрнутая на f градусов, залезает в A: площадь и самая большая глубина."""
    s = 0.; g = 0.; gde = []
    for z, q in B.items():
        p = A.get(round(z + h, 2))
        if p is None: continue
        c = p.intersection(affinity.rotate(q, f, origin=(0, 0)))
        if c.is_empty: continue
        for k in getattr(c, 'geoms', [c]):
            if k.geom_type != 'Polygon' or k.area < .002: continue
            s += k.area; t = 0.; u = k
            while not u.is_empty and t < 2: t += .02; u = k.buffer(-t)
            g = max(g, 2 * t - .02); gde.append((round(z + h, 2), round(math.hypot(k.centroid.x, k.centroid.y), 1), round(k.area, 2)))
    return s, g, gde
if __name__ == '__main__' and sys.argv[1] == 'podstavka':
    HF = 54.; A = sloi(sys.argv[2], HF, HF + 9); B0 = sloi(sys.argv[3], 0, 12.); B = {round(z + HF, 2): q for z, q in B0.items()}; PL = 3.3
    print('подставка над полом: слоёв %d; ёлка: %d' % (len(A), len(B)))
    print('опускаем (повёрнута на +%.1f°): ' % PL + ', '.join('%.1f мм: %.2f мм²/%.2f' % ((h,) + mesh(A, B, h, PL)[:2]) for h in (6., 4.5, 3., 1.5, .9, .6, .3, 0.)))
    print('поворачиваем на полу: ' + ', '.join('%.1f°: %.2f мм²/%.2f' % ((f,) + mesh(A, B, 0., f)[:2]) for f in (3.3, 2.6, 2., 1.3, .6, .3, 0., -.3, -.6)))
    for h in (.3, .6, .9, 1.2, 1.5, 3.): s, g, w = mesh(A, B, h, 0.); print('  заперта, тянем вверх на %.1f: мешает %.2f мм², глубина %.2f; где: %s' % (h, s, g, w[:3]))
if __name__ == '__main__' and sys.argv[1] == 'kolco':
    ZS, HU = 249., 6.; C = sloi(sys.argv[2], 0, 30.); C = {round(HU - z + .3, 2): affinity.scale(q, 1, -1, origin=(0, 0)) for z, q in C.items()}; N = {round(z - ZS, 2): q for z, q in sloi(sys.argv[3], ZS - 9, ZS + 9).items()}; V = sloi(sys.argv[4], 0, 9.); V = {round(z, 2): q for z, q in V.items()}
    s, g, w = mesh(N, C, 0.); print('кольцо на месте: с низом мешает %.2f мм² (%.2f мм) %s' % (s, g, w[:4])); s, g, w = mesh(V, C, 0.); print('кольцо на месте: с верхом мешает %.2f мм² (%.2f мм) %s' % (s, g, w[:4]))
    print('вставляем кольцо в низ: ' + ', '.join('%.1f: %.2f' % (h, mesh(N, C, h)[1]) for h in (6., 4.5, 3.6, 3., 2.4, 1.8, 1.2, .6, .3)))
    print('тянем кольцо из низа вверх: ' + ', '.join('%.1f: %.1f мм² (%.2f мм)' % ((h,) + mesh(N, C, h)[:2]) for h in (.3, .6, .9))); print('давим кольцо вниз: ' + ', '.join('%.1f: %.1f мм² (%.2f мм)' % ((h,) + mesh(N, C, h)[:2]) for h in (-.3, -.6)))
    print('надеваем верх (кольцо в него): ' + ', '.join('%.1f: %.2f' % (-h, mesh(V, C, h)[1]) for h in (-6., -4.5, -3.6, -3., -2.4, -1.8, -1.2, -.6, -.3)))
    print('тянем верх с кольца: ' + ', '.join('%.1f: %.1f мм² (%.2f мм)' % ((-h,) + mesh(V, C, h)[:2]) for h in (-.3, -.6, -.9)))
