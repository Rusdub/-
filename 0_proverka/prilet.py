"""Куда сопло прилетает с башни: там у TPU собираются волоски. Место должно быть сзади или на торце, не на лице.
python3 -I prilet.py файл.gcode x0,x1,y0,y1 (место башни)"""
import re, sys, collections
fn = sys.argv[1]; x0, x1, y0, y1 = map(float, sys.argv[2].split(',')); r = re.compile(r'([XYZE])(-?\d*\.?\d+)'); x = y = 0.; B = lambda x, y: x0 <= x <= x1 and y0 <= y <= y1; bash = False; L = -1; c = collections.Counter(); P = [1e9, -1e9, 1e9, -1e9]
for l in open(fn, errors='ignore'):
    if l.startswith(';LAYER:'): L += 1; continue
    if l[:3] not in ('G0 ', 'G1 '): continue
    v = {a: float(b) for a, b in r.findall(l.split(';')[0])}; nx, ny = v.get('X', x), v.get('Y', y)
    if v.get('E', 0) > 0 and (nx, ny) != (x, y) and L > 0:
        b = B(x, y)
        if bash and not b: c[(round(x / 10) * 10, round(y / 10) * 10)] += 1
        if not b: P = [min(P[0], x), max(P[1], x), min(P[2], y), max(P[3], y)]
        bash = b
    x, y = nx, ny
n = sum(c.values()); print('деталь: X %.0f…%.0f, Y %.0f…%.0f; прилётов с башни %d' % (*P, n))
for (a, b), k in c.most_common(8): print('  место X %d Y %d: %d (%d %%)' % (a, b, k, 100 * k / n))
