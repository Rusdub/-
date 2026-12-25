"""Измерить по G-code сумки «Земля»: просвет между крышкой и корпусом, замок, петли, вход и место внутри.  python3 zazory.py файл.gcode"""
import sys, os, re, math, numpy as np
Z_ = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [Z_, Z_ + '/../sumka_yurta']
from shapely.geometry import LineString, Polygon, Point, box
from shapely.ops import unary_union
import shapely, forma as f, relief as rl
from gen_zemlya import BX, BY, RO, proem
from multiprocessing import Pool
def sloi(fn):
    x = y = 0.; h = .3; k = -1; R = []; r = re.compile(r'([XYE])(-?\d*\.?\d+)')
    for l in open(fn):
        if l.startswith(';LAYER:'): k += 1; R.append([]); continue
        if l.startswith(';H') and l[2:3].isdigit(): h = float(l[2:]); continue
        if l[:3] not in ('G0 ', 'G1 '): continue
        v = {a: float(b) for a, b in r.findall(l)}; nx, ny = v.get('X', x), v.get('Y', y); d = math.hypot(nx - x, ny - y)
        if v.get('E', 0) > 0 and d > 1e-3 and k >= 0 and 205.9 > max(x, nx) and min(y, ny) > BY - 50 and max(y, ny) < BY + 50: R[-1].append((x - BX, y - BY, nx - BX, ny - BY, v['E'] * 2.40528 / h / d / 1.02))
        x, y = nx, ny
    return R
C, N, KR = None, None, None
def odin(a):
    """Слой k: нити крышки (по месту: не глубже 0,72 мм от поверхности в зоне крышки) и корпуса; наименьший просвет."""
    k, R = a; o = np.nonzero(KR[k])[0]; o = np.arange(o[0], o[-1] + 1) if len(o) else o
    if not len(o) or not R: return None
    P, Nn = C[k, o], N[k, o]; A = np.array(R); m = (A[:, :2] + A[:, 2:4]) / 2; z = f.ZM[k]; st = unary_union([Polygon([P[a] - Nn[a] * .78, P[b] - Nn[b] * .78, P[b] + Nn[b] * 7, P[a] + Nn[a] * 7]).buffer(.3, join_style=2) for a, b in zip(range(0, len(o) - 1, 6), list(range(6, len(o) - 1, 6)) + [len(o) - 1])])
    kr = shapely.contains_xy(st, m[:, 0], m[:, 1]); G = lambda q: [LineString([(a[0], a[1]), (a[2], a[3])]).buffer(a[4] / 2, 4) for a in A[q]]; L = np.hypot(A[:, 2] - A[:, 0], A[:, 3] - A[:, 1]); per = (L < 1.05) & (L > .7) & (A[:, 4] < .345)
    K, B = unary_union(G(kr & ~per)), unary_union(G(~kr & ~per)); 
    if K.is_empty or B.is_empty: return None
    g = K.distance(B); c = shapely.shortest_line(K, B); return k, float(z), float(g), tuple(float(q) for q in np.round(c.coords[0], 1)), int(per.sum()), K.intersection(B).area
if __name__ == '__main__':
    fn = sys.argv[1]; R = sloi(fn); D = rl.soberi(); C, N, KR = D['C'][:, RO], D['N'][:, RO], D['KR'][:, RO]
    with Pool(4) as p: Q = [q for q in p.map(odin, [(k, R[k]) for k in range(len(R))], chunksize=8) if q]
    zv = [q for q in Q if q[1] < f.ZV - 3 - .8 and q[1] > 64.6]; g = np.array([q[2] for q in zv]); print('крышка–корпус: слоёв %d, просвет мм: наименьший %.2f, обычный %.2f' % (len(g), g.min(), np.median(g))); print('  теснее 0,3 мм:', [(round(q[1], 1), round(q[2], 2), q[3]) for q in zv if q[2] < .3][:14], sum(q[2] < .3 for q in zv)); print('  перемычек всего', sum(q[4] for q in Q))
    U = lambda k: unary_union([LineString([(a[0], a[1]), (a[2], a[3])]).buffer(a[4] / 2, 4) for a in R[k]]); K = lambda z: int(np.searchsorted(f.ZB, z))
    def otr(k, x0, y0, x1, y1):
        """Пустые отрезки вдоль линии: [от, до]"""
        l = LineString([(x0, y0), (x1, y1)]); d = l.difference(U(k)); return [(round(l.project(Point(s.coords[0])), 2), round(l.project(Point(s.coords[-1])), 2)) for s in getattr(d, 'geoms', [d]) if s.length > .12]
    for z in (52., 55., 58., 61.): print('замок z %.0f: вглубь по середине пусто' % z, otr(K(z), 0, -42.5, 0, -30), 'поперёк', otr(K(z), -15, -37.1, 15, -37.1))
    for z in (84 + 9, 110 + 9): print('петля z %.0f: от стенки наружу пусто' % z, otr(K(z), 86, 0, 104, 0), 'поперёк', otr(K(z), 94.5 if z < 100 else 91.5, -16, 94.5 if z < 100 else 91.5, 16))
    for z in (3, 10, 20, 40, 60, 80, 98, 110, 118, 126):
        P = max((Polygon(i) for q in getattr(U(K(z)), 'geoms', [U(K(z))]) for i in q.interiors), key=lambda p: p.area, default=None)
        if P is not None: b = P.bounds; s_ = [P.intersection(LineString([(x, -50), (x, 50)])).length for x in (-75, 0, 75)]; print('внутри z %3d: ширина %.0f, глубина у краёв и посередине %.0f %.0f %.0f' % (z, b[2] - b[0], *s_))
