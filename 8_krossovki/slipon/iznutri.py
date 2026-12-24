"""Стенка со стороны ноги: где вдоль внутреннего контура слоя нет нити рядом или она не чёрная. python3 iznutri.py слои.pkl файл.gcode"""
import sys, os, pickle, numpy as np; sys.path.insert(0, '/home/user/-/8_krossovki/slipon'); pk, fn = sys.argv[1:3]; sys.argv = ['x']; os.environ['VID'] = '/tmp/claude-0/s/129253375569/scratchpad/slip/g/'
import vid_gcode as vg, shapely
from shapely.geometry import Polygon
from shapely.strtree import STRtree
Z, H, L = pickle.load(open(pk, 'rb')); A = vg.niti(fn); ox, oy = vg.sdvig(L); A[:, [0, 2]] += ox; A[:, [1, 3]] += oy; zi = np.searchsorted(Z, A[:, 4] - .01)
tot = 0; R = []
for k in range(60, len(L)):
    P = max(getattr(L[k]['A'], 'geoms', [L[k]['A']]), key=lambda p: p.area); hs = [r for r in P.interiors if Polygon(r).area > 1500]
    if not hs: continue
    a = A[zi == k]; T = STRtree(shapely.linestrings(np.stack([a[:, :2], a[:, 2:4]], 1))); r = max(hs, key=lambda r: r.length); s = shapely.line_interpolate_point(r, np.arange(0, r.length, .4)); i, d = T.query_nearest(s, return_distance=True, all_matches=False); w = a[i[1], 6] / 2; g = d - w; c = a[i[1], 7]
    m = (g > .12); n = (c != 2) & (Z[k] < 70)
    if m.sum() > 2: j = int(g.argmax()); R.append((round(float(Z[k]), 2), k, round(m.sum() * .4, 1), round(float(g.max()), 2), [round(s[j].x), round(s[j].y)]))
print('слоёв с щелью у ноги:', len(R), 'общая длина %.0f мм' % sum(r[2] for r in R)); [print(r) for r in sorted(R, key=lambda r: -r[2])[:14]]
