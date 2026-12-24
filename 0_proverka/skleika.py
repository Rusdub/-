"""Где вещь порвётся по слою: сколько мм² каждый слой лежит на предыдущем (на 1 мм длины стенки), смена цвета и обдув.
python3 -I skleika.py файл.gcode x0,x1,y0,y1 (место башни) [сколько худших = 14] [все] [свой]
свой — считать только тот же цвет на том же цвете: разные цвета между собой держатся слабо (проба порвалась по каждой смене цвета 24.12.2026)"""
import sys, re, math, numpy as np
from multiprocessing import Pool
import shapely
from shapely.geometry import LineString
fn = sys.argv[1]; bx = tuple(map(float, sys.argv[2].split(','))); nw = int(sys.argv[3]) if len(sys.argv) > 3 else 14
def chit():
    r = re.compile(r'([XYZE])(-?\d*\.?\d+)'); x = y = z = 0.; h = .3; L = -1; t = 0; fan = 0; R = []
    for l in open(fn, errors='ignore'):
        if l.startswith(';LAYER:'): L += 1; R.append([z, set(), fan, [], [], []]); continue
        if l.startswith(';H') and l[2:3].isdigit(): h = float(l[2:]); continue
        if l[0] == 'T' and l[1:2].isdigit(): t = int(l[1]); continue
        if l.startswith('M106 S'): fan = int(float(l[6:])); 
        if l[:3] not in ('G0 ', 'G1 '): continue
        v = {a: float(b) for a, b in r.findall(l.split(';')[0])}; nx, ny, z = v.get('X', x), v.get('Y', y), v.get('Z', z); d = math.hypot(nx - x, ny - y); e = v.get('E', 0.)
        if L >= 0 and e > 0 and d > 1e-3 and not (bx[0] <= nx <= bx[1] and bx[2] <= ny <= bx[3]) and not (L == 0 and ny < 31): q = R[-1]; q[0] = z; q[1].add(t); q[2] = fan; q[3].append((x, y, nx, ny)); q[4].append(min(e * 2.40528 / h / d / 1.02, 1.1)); q[5].append(t)
        x, y = nx, ny
    return R
def pole(q):
    S = np.array(q[3]); w = np.array(q[4]) * .84      # нить скруглена: приклеена только плоская часть
    B = shapely.buffer(shapely.linestrings(S.reshape(-1, 2, 2)), w / 2, quad_segs=2)
    if 'свой' in sys.argv: T = np.array(q[5]); return {int(t): shapely.union_all(B[T == t]) for t in set(q[5])}
    return shapely.union_all(B)
if __name__ == '__main__':
    R = [q for q in chit() if q[3]]
    with Pool(3) as p: G = p.map(pole, R, chunksize=4)
    if 'свой' in sys.argv:
        r = []
        for k in range(1, len(R)): c = {t: g.intersection(G[k - 1][t]).area for t, g in G[k].items() if t in G[k - 1]}; r.append((sum(c.values()), k, R[k][0], c, sorted(G[k]), R[k][2]))
        print('свой цвет на своём: медиана %.0f мм², слоёв %d' % (np.median([q[0] for q in r]), len(R)))
        for q in (r if 'все' in sys.argv else sorted(r, key=lambda q: q[0])[:nw]): print('слой %d z %.1f: %.0f мм² %s, головки %s, обдув %d' % (q[1], q[2], q[0], {t: round(v) for t, v in q[3].items()}, q[4], q[5]))
        sys.exit()
    r = []
    for k in range(1, len(R)):
        i = G[k].intersection(G[k - 1]).area; r.append((i, i / G[k].area, k, R[k][0], R[k][1], R[k][1] != R[k - 1][1], R[k][2]))
    m = np.median([q[0] for q in r]); print('медиана опоры %.0f мм², слоёв %d' % (m, len(R)))
    for q in (r if 'все' in sys.argv else sorted(r)[:nw]): print('слой %d z %.1f: лежит на прошлом %.0f мм² (%.0f %% своей площади), головки %s%s, обдув %d' % (q[2], q[3], q[0], 100 * q[1], sorted(q[4]), ' СМЕНА' if q[5] else '', q[6]))
