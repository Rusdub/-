"""Игрушки по нитям самого файла: python3 vid_gcode.py файл выход.png x0 x1 y0 y1 [путей] [ширина]"""
import sys, os, re, math, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE + '/../podstavki', HERE + '/..']
import podstavki as p
fn, out = sys.argv[1:3]; X0, X1, Y0, Y1 = map(float, sys.argv[3:7]); spp = int(sys.argv[7]) if len(sys.argv) > 7 else 20; W = int(sys.argv[8]) if len(sys.argv) > 8 else 900
r = re.compile(r'([XYZE])(-?\d*\.?\d+)'); x = y = z = 0.; t = 2; S = []; cx, cy = (X0 + X1) / 2, Y0; kap = False; C = {0: 'zelpetg', 2: 'zheltyi'}; e0 = z0 = 0.
for l in open(fn):
    if l.startswith(';kapli'): kap = True
    if re.match(r'T\d$', l): t = int(l[1])
    if l[:3] not in ('G0 ', 'G1 '): continue
    v = {a: float(b) for a, b in r.findall(l)}; nx, ny, z = v.get('X', x), v.get('Y', y), v.get('Z', z); e = v.get('E', 0); d = math.hypot(nx - x, ny - y)
    if e > 0 and d > .004 and X0 <= nx <= X1 and Y0 <= ny <= Y1: w = e * 2.40528 / d / .2; S.append((x - cx, y - cy, z - .1, nx - cx, ny - cy, w / 2 + .025, .125, p.IDX[C[t]] + 100))
    if kap and d < .01 and 'X' not in v:
        if e > 1.5 and 'Z' not in v: e0 = e; z0 = z - .3
        elif 'Z' in v and e > 0 and X0 <= x <= X1 and Y0 <= y <= Y1: q = (e0 + e) * 2.40528; R = (q / (math.pi * 1.8 / 6 * (3 + .5184))) ** (1 / 3); R = 2.5 if e > 3 else 1.875; S.append((x - cx - .005, y - cy, z0, x - cx + .005, y - cy, R, R * .72, p.IDX[C[t]] + 100))
    x, y = nx, ny
S = np.array(S, np.float32); H = int(W * (Y1 - Y0 + 8) / (X1 - X0 + 8)); hc = (Y1 - Y0) / 2; D = 900.; p.snimok(S, (-150, -D, hc + 260), (0, 0, hc), W * math.sqrt(D * D + 150 ** 2 + 260 ** 2) / (X1 - X0 + 8), W, H, spp, bg=(.30, .29, .28), tab=(.17, .16, .15)).save(out); print(W, H, len(S))
