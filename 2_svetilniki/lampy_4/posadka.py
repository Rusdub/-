"""Абажур на стаканчике, по G-code: python3 posadka.py низ.gcode абажур.gcode"""
import sys, re, math
r = re.compile(r'([XYE])(-?\d*\.?\d+)')
def kr(f, cx, cy, a, b, zz):
    k = -1; x = y = 0; o = {}
    for l in open(f):
        if l.startswith(';LAYER:'): k += 1
        elif l[:3] in ('G0 ', 'G1 '):
            v = dict(r.findall(l)); nx, ny = float(v.get('X', x)), float(v.get('Y', y)); z = (k + 1) * .3; e = float(v.get('E', 0)); d = math.hypot(nx - x, ny - y)
            if e > 0 and d > .3 and zz[0] < z < zz[1]:
                q = math.hypot((x + nx) / 2 - cx, (y + ny) / 2 - cy); w = min(.6, e * 2.40528 / d / .3) / 2
                if a < q < b: o.setdefault(round(z, 1), []).append((q - w, q + w))
            x, y = nx, ny
    return {z: (min(p[0] for p in v), max(p[1] for p in v)) for z, v in o.items()}
N = kr(sys.argv[1], 86, 92, 10, 25, (236, 251)); A = kr(sys.argv[2], 128, 128, 17, 21, (0, 12)); SED = 238.2
for z, (a, b) in A.items():
    n = min(N, key=lambda t: abs(t - z - SED)); print('втулка %.1f: внутри Ø%.2f | стаканчик %.1f: снаружи Ø%.2f | зазор %.2f' % (z, 2 * a, n, 2 * N[n][1], a - N[n][1])) if abs(n - z - SED) < .2 else None
print('уступ под втулку: стаканчик ниже Ø%.1f' % (2 * N[min(N)][1]))
