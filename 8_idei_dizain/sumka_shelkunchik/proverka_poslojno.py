# разложить G-code по высотам и деталям (для proverka.py и opora.py): python3 poslojno.py файл префикс имя:x0,y0,x1,y1 ...
import sys, math
from collections import defaultdict
fn, pre = sys.argv[1:3]; Z = []
for a in sys.argv[3:]: n, b = a.split(':'); Z.append((n, *map(float, b.split(',')), defaultdict(list)))
x = y = z = 0; st = False; nseg = 0; lost = 0
for l in open(fn):
    if 'start_gcode end' in l: st = True; continue
    if ';end_gcode' in l: break
    if not st or l[:2] not in ('G0', 'G1'): continue
    v = {w[0]: float(w[1:]) for w in l.split(';')[0].split()[1:]}; nx, ny, nz = v.get('X', x), v.get('Y', y), v.get('Z', z); e = v.get('E', 0)
    if e > 0 and (nx, ny) != (x, y):
        for q in Z:
            if q[1] <= nx <= q[3] and q[2] <= ny <= q[4]: q[5][round(nz, 3)].append((x, y, nx, ny, e)); nseg += 1; break
        else: lost += 1
    x, y, z = nx, ny, nz
for n, *_, D in Z:
    f = open(pre + n + '.gcode', 'w'); f.write(';start_gcode end\n'); px = py = None
    for i, h in enumerate(sorted(D)):
        f.write(';LAYER:%d\nG0 Z%.3f\n' % (i, h))
        for a, b, c, d, e in D[h]:
            if (a, b) != (px, py): f.write('G0 X%.3f Y%.3f\n' % (a, b))
            f.write('G1 X%.3f Y%.3f E%.5f\n' % (c, d, e)); px, py = c, d
    f.write(';end_gcode\n'); f.close(); print(n, 'слоёв', len(D), 'отрезков', sum(map(len, D.values())))
print('вне зон', lost)
