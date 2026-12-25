"""Кусков в каждом слое по настоящей ширине нитей: python3 kuski_sl.py файл.gcode x0,x1,y0,y1(башня) [зазор=.02]"""
import sys, re, math
from shapely.geometry import LineString
from shapely.ops import unary_union
from multiprocessing import Pool
def sl(a):
    k, L, g = a; u = unary_union([LineString([p, q]).buffer(w / 2 + g, cap_style=2 if math.hypot(q[0] - p[0], q[1] - p[1]) > .4 else 1, quad_segs=2) for p, q, w in L]).buffer(0); P = sorted(getattr(u, 'geoms', [u]), key=lambda p: -p.area); return k, [(round(p.area, 1), round(p.centroid.x, 1), round(p.centroid.y, 1)) for p in P]
fn = sys.argv[1]; bx = [float(v) for v in sys.argv[2].split(',')]; g = float(sys.argv[3]) if len(sys.argv) > 3 else .02; D = {}; x = y = 0.; z = 0; h = .3; w = .46
for l in open(fn):
    if l[:3] not in ('G1 ', 'G0 '): continue
    a = dict(re.findall(r'([XYZE])(-?[\d.]+)', l)); nx, ny = float(a.get('X', x)), float(a.get('Y', y)); z = float(a.get('Z', z)); e = float(a.get('E', 0)); d = math.hypot(nx - x, ny - y)
    if e > 0 and d > 1e-3 and not (bx[0] < nx < bx[1] and bx[2] < ny < bx[3]):
        if d > .03: w = min(1.3, e * 2.405 / (d * h))
        D.setdefault(round(z / h) - 1, []).append(((x, y), (nx, ny), w))
    x, y = nx, ny
with Pool(4) as p: R = sorted(p.imap_unordered(sl, [(k, L, g) for k, L in D.items()]))
from collections import Counter
print(Counter(len(r) for _, r in R)); [print(k, len(r), r[:7]) for k, r in R if len(r) != 2]
