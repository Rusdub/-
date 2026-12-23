"""Замер замков и посадки прямо по двум G-code: ширина каждой нити — из выдавленного пластика, детали поставлены на свои места в сумке.
python3 zazory.py a.bin.body  → пересечения и зазоры спинки, крышки, банта"""
import math, sys, numpy as np
from multiprocessing import get_context
from shapely.geometry import LineString, box, Point
from shapely.ops import unary_union
from shapely.strtree import STRtree
from obsh import A0
K, V = 'Sumka_1_korpus.gcode', 'Sumka_2_spinka_verh.gcode'
def read(fn, keep):
    """Нити файла: {(низ, верх): [(x, y, nx, ny, ширина, слот)]} только для keep(x, y)."""
    x = y = z = 0; T = 0; h = .3; D = {}; st = False
    for l in open(fn):
        c = l[0]
        if c == ';':
            if l[1] == 'H' and l[2].isdigit(): h = float(l[2:])
            elif 'start_gcode end' in l: st = True
            continue
        if c == 'T' and l[1].isdigit(): T = int(l[1]); continue
        if l[:2] not in ('G0', 'G1'): continue
        nx, ny, nz, e = x, y, z, 0.
        for w in l.split()[1:]:
            a = w[0]
            if a == 'X': nx = float(w[1:])
            elif a == 'Y': ny = float(w[1:])
            elif a == 'Z': nz = float(w[1:])
            elif a == 'E': e = float(w[1:])
        if st and e > 0 and (nx != x or ny != y) and keep(nx, ny):
            d = math.hypot(nx - x, ny - y); D.setdefault((round(nz - h, 3), round(nz, 3)), []).append((x, y, nx, ny, min(1.3, e * 2.40528 / d / h) if d > .02 else .4, T))
        x, y, z = nx, ny, nz
    return D
def solid(D, z, f=lambda x, y: (x, y)):
    """Сечение на высоте z (объединение нитей)."""
    g = [LineString([f(a, b), f(c, d)]).buffer(w / 2, 6) for (lo, hi), S in D.items() if lo + 1e-4 < z < hi - 1e-4 for a, b, c, d, w, _ in S]
    return unary_union(g) if g else box(0, 0, 0, 0)
def cmp(A, B, near=.35):
    """(пересечение мм², глубина мм, наименьший зазор, где)."""
    i = A.intersection(B); dp = 0.
    if not i.is_empty:
        while not i.buffer(-dp / 2 - .01).is_empty and dp < 3: dp += .02
    return round(i.area, 3), round(dp, 2), round(A.distance(B), 3), [tuple(round(v, 1) for v in q.representative_point().coords[0]) for q in sorted(getattr(i, 'geoms', [i]), key=lambda q: -q.area)[:4] if q.area > .002]
PUT = {'с': lambda x, y: (203.5 - x, y), 'к': lambda x, y: (x - 67.15, y), 'б': lambda x, y: (x - 176 + 107.375, y - 104 + 203)}
def job(a):
    n, zk, zv = a; f = PUT[n[0]]; A = solid(DK, zk); B = solid({'с': DS, 'к': DL, 'б': DB}[n[0]], zv, f); return n, zk, zv, *cmp(A, B), A.bounds, B.bounds
if __name__ == '__main__':
    IN = lambda x, y: x < 195
    # внутреннюю опору (её вынимают) убрать: корпус — самый большой связный кусок имитации (sborka.py сохраняет его в …body)
    G = np.fromfile(sys.argv[1], np.uint8).reshape(250, 1060, 680); vox = lambda x, y, z: G[int((z + 4) / .2 + 1e-6), int((y - 28) / .2), int((x - 60) / .2)] > 0
    DK = {k: [q for q in S if q[5] or vox((q[0] + q[2]) / 2, (q[1] + q[3]) / 2, (k[0] + k[1]) / 2)] for k, S in read(K, IN).items()}
    DS = read(V, lambda x, y: x < 134); DL = read(V, lambda x, y: x > 134 and y > 150); DB = read(V, lambda x, y: 134 < x < 214 and 66 < y < 150)
    J = [('спинка в пазу', z, 2.8 - z) for z in (1.65, 1.95, 2.25, 2.55, 2.75)] + [('спинка под защёлкой (зацеп)', z, .75) for z in (1.35,)] + [('спинка на полке (упор)', z, .15) for z in (3.15, 3.75, 4.35)]
    J += [('крышка', z, z - 3.2) for z in (3.45, 4.35, 6.15, 9.15, 12.15, 15.15, 18.15, 21.15, 24.15, 27.15, 29.85, 30.45)]
    J += [('бант: ножка в пазу', 35.7 + z, z) for z in (.15, .45, .75, 1.05)] + [('бант: шляпка в полости', 35.7 + z, z) for z in (1.35, 1.95, 2.25, 2.55, 2.75)]
    with get_context('fork').Pool(4) as p:
        for r in p.imap(job, J): print('%-28s z корпуса %.2f z детали %.2f: пересечение %.3f мм², глубина %.2f, зазор %.3f %s' % r[:7])
