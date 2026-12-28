"""Резьба по готовым файлам: python3 -I posadka_rezba.py корпус.gcode абажур.gcode. Край нитей горлышка и втулки по углам, проворот по ходу резьбы."""
import re, sys, math, numpy as np
RX = re.compile(r'([XYZE])(-?\d*\.?\d+)'); NA = 720
def krai(fn, cx, cy, z0, z1, vnut):
    x = y = z = 0.; D = {}; sh = 1 if vnut else -1
    for l in open(fn):
        if l[:3] not in ('G0 ', 'G1 '): continue
        v = dict(RX.findall(l)); nx = float(v.get('X', x)); ny = float(v.get('Y', y)); z = float(v.get('Z', z)); e = float(v.get('E', 0)); d = math.hypot(nx - x, ny - y)
        if e > 0 and d > .01 and z0 < z < z1 and math.hypot(nx - cx, ny - cy) < 24:
            w = min(.7, e * 2.40528 / d / .3); a = D.setdefault(round(z - z0, 1), np.full(NA, 99. if vnut else 0.))
            for q in np.linspace(0, 1, max(2, int(d / .06))):
                X, Y = x + (nx - x) * q - cx, y + (ny - y) * q - cy; r = math.hypot(X, Y)
                if r < 15: continue
                i = int(math.atan2(Y, X) / 2 / math.pi * NA) % NA; a[i] = min(a[i], r - w / 2) if vnut else max(a[i], r + w / 2)
        x, y = nx, ny
    k = sorted(D); return np.array(k), np.array([D[q] for q in k])
V = float(sys.argv[3]) if len(sys.argv) > 3 else 0.      # на сколько корпус выше обычных 225
CX, CY = [float(q) for q in sys.argv[4].split(",")] if len(sys.argv) > 4 else (106., 100.)      # центр горлышка на столе: арка 1.3 114.5,100; lampy_4 86,92
zb, B = krai(sys.argv[1], CX, CY, 213.31 + V, 225.2 + V, False); zs, H = krai(sys.argv[2], 128., 128., .01, 11.75, True); print('слоёв: горлышко %d, втулка %d; горлышко R %.2f…%.2f, втулка R %.2f…%.2f' % (len(zb), len(zs), np.percentile(B[3:-6], 1), np.percentile(B[3:-6], 99), np.percentile(H[5:], 1), np.percentile(H[5:], 99)))
def zazor(dz, a):          # абажур поднят на dz и повёрнут на a (в долях оборота)
    G = np.roll(H, int(round(a * NA)), 1); o = [G[i] - B[j] for i, z in enumerate(zs) for j in (int(round((z + dz) / .3)) - 1,) if 0 <= j < len(zb)]; return np.concatenate(o)
def ideal(dz): return max(((np.percentile(zazor(dz, a), 1)), a) for a in np.linspace(-.5, .5, 121))
for dz in (0., .9, 2.1, 3., 4.5, 6., 7.5, 9.): g, a = ideal(dz); print('поднят на %.1f мм: лучший поворот %+.2f оборота, зазор: самый узкий %.2f, средний %.2f' % (dz, a, g, zazor(dz, a).mean()))
a0 = ideal(0.)[1]
for dz in (.3, .6, .9, 1.2, 1.5, 2.1): q = zazor(dz, a0); print('тянем вверх БЕЗ поворота на %.1f: задевает %.0f %% края, глубина до %.2f мм' % (dz, (q < 0).mean() * 100, max(0., -np.percentile(q, 1))))
