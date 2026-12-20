"""Заплатки дыр первого слоя (как их ищет proverka.py): каждая дыра заливается цветом соседних нитей,
вставка — сразу после последней нити этой головки в слое 0. Запуск: zaplatki.py in.gcode out.gcode"""
import re, sys, numpy as np
from shapely.geometry import LineString
from shapely.ops import unary_union
F, OUT = sys.argv[1], sys.argv[2]
L = open(F).read().split('\n')
lay = -1; t = None; x = y = 0; segs = []; last = {}; ek = []
for i, l in enumerate(L):
    if l.startswith(';LAYER:'): lay = int(l[7:])
    if lay > 0: break
    if re.match(r'^T\d$', l): t = int(l[1])
    m = re.match(r'G([01]) (?:F\d+ )?X([\d.]+) Y([\d.]+)(.*)', l)
    if m:
        nx, ny = float(m[2]), float(m[3]); me = re.search(r' E([-\d.]+)', m[4])
        if lay == 0 and m[1] == '1' and me and (nx, ny) != (x, y):
            s = LineString([(x, y), (nx, ny)]); segs.append((s, t)); last[t] = (i, nx, ny)
            if s.length > 2: ek.append(float(me[1]) / s.length)
        x, y = nx, ny
EPM = float(np.median(ek))
cov = unary_union([s.buffer(0.23, cap_style=2) for s, _ in segs])
outer = cov.buffer(0.5).buffer(-0.5)
holes = [p for p in getattr(outer.difference(cov), 'geoms', []) if p.geom_type == 'Polygon' and p.area > 0.5 and not p.buffer(-0.25).is_empty]
ins = {}
for h in holes:
    near = h.buffer(0.8); sc = {}
    for s, tt in segs:
        if s.distance(h) < 0.8: sc[tt] = sc.get(tt, 0) + s.intersection(near).length
    tt = max(sc, key=sc.get)
    P = []; j = 0
    while True:
        q = h.buffer(0.12 - 0.42 * j, join_style=1)
        if q.is_empty: break
        for g in getattr(q, 'geoms', [q]):
            if g.geom_type == 'Polygon' and g.exterior.length > 0.4: P.append(list(g.exterior.coords))
        j += 1
    if not P: continue
    b = ['G1 E-0.8 F2400']
    for c in P:
        b.append('G0 X%.3f Y%.3f F6000' % c[0]); b.append('G1 E0.8 F2400')
        for a, c2 in zip(c, c[1:]):
            d = np.hypot(c2[0] - a[0], c2[1] - a[1]); b.append('G1 X%.3f Y%.3f E%.5f F900' % (c2[0], c2[1], d * EPM * 1.1))
        b.append('G1 E-0.8 F2400')
    i0, lx, ly = last[tt]
    b.append('G0 X%.3f Y%.3f F6000' % (lx, ly)); b.append('G1 E0.8 F2400')
    ins.setdefault(i0, []).extend(b)
out = []
for i, l in enumerate(L):
    out.append(l)
    if i in ins: out.extend(ins[i])
open(OUT, 'w').write('\n'.join(out))
print('дыр', len(holes), 'заплаток строк', sum(len(v) for v in ins.values()), 'E/мм', round(EPM, 4))
