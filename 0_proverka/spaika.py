"""Спайка в каждом слое: сколько отдельных кусков в слое, если считать склеенными только нити, которые перекрываются боками.
Ловит то, что не видит kuski.py: деталь держится за дно, а по высоте стоит рядом со стенкой со щелью (дверь-карман сумки-юрты, 24.12.2026).
Ширина «fakt» — настоящая ширина каждой нити из подачи и высоты слоя (строки ;H в файле): с одной шириной на все толстые нити слипона казались несклеенными.
python3 -I spaika.py файл.gcode [ширина нити, мм = 0.42 или fakt] [кусков должно быть = 1] [не считать x0,x1,y0,y1 — башня]"""
import re, sys, collections
from multiprocessing import get_context
import numpy as np, shapely
fn = sys.argv[1]; FAKT = sys.argv[2:3] == ['fakt']; W = .42 if FAKT or len(sys.argv) < 3 else float(sys.argv[2]); NN = int(sys.argv[3]) if len(sys.argv) > 3 else 1; ZN = [float(q) for q in sys.argv[4].split(',')] if len(sys.argv) > 4 else None
EH = []                                                                      # нить, подача, высота слоя
def chit():
    L = []; x = y = z = 0.; h = .2; st = br = False; r = re.compile(r'([XYZE])(-?\d*\.?\d+)')
    for l in open(fn):
        if l.startswith(';start_gcode end'): st = True
        if l.startswith(';LAYER:'): L.append([]); br = True; continue
        if l.startswith(';H') and l[2:3].isdigit(): h = float(l[2:]); continue
        if l[0] == 'T' and l[1:2].isdigit(): br = True; continue
        if l[:3] not in ('G0 ', 'G1 '): continue
        v = {a: float(b) for a, b in r.findall(l)}; nx, ny = v.get('X', x), v.get('Y', y)
        if L and v.get('E', 0) > 0 and (nx != x or ny != y):
            if br or not L[-1]: L[-1].append([(x, y)]); EH.append([L[-1][-1], 0., h]); br = False
            L[-1][-1].append((nx, ny)); EH[-1][1] += v['E']
        elif nx != x or ny != y: br = True
        x, y = nx, ny
    return L
def odin(k):
    a = [(shapely.LineString(P), SH.get(id(P), W)) for P in LL[k]]
    if ZN: b = shapely.box(ZN[0], ZN[2], ZN[1], ZN[3]); a = [q for q in a if not b.contains(q[0].centroid)]
    if not a: return k, []
    g = shapely.union_all(shapely.buffer(np.array([q for q, w in a], object), np.array([w for q, w in a]) / 2 - .01, quad_segs=3)); p = sorted(getattr(g, 'geoms', [g]), key=lambda q: -q.area); return k, [(q.area, *[round(v, 1) for v in q.centroid.coords[0]]) for q in p]
if __name__ == '__main__':
    LL = chit(); SH = {id(P): min(max(e * 2.40528 / max(shapely.LineString(P).length, .3) / h, .3), 1.) for P, e, h in EH} if FAKT else {}
    with get_context('fork').Pool(4) as p: R = p.map(odin, range(len(LL)), chunksize=6)
    bad = [(k, q) for k, q in R if len(q) > NN]; print('слоёв', len(R), ', где кусков больше %d:' % NN, len(bad)); c = collections.Counter()
    for k, q in bad:
        for a in q[NN:]: c[(round(a[1] / 8) * 8, round(a[2] / 8) * 8)] += 1
    print('места лишних кусков (мм, сколько слоёв):', c.most_common(10))
    for k, q in bad[:12]: print('  слой', k, 'кусков', len(q), 'лишние (мм², место):', [(round(a[0], 1), a[1], a[2]) for a in q[NN:NN + 5]])
