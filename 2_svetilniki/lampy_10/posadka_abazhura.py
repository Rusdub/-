"""Посадка абажура на гнездо корпуса по G-code: python3 -I posadka_abazhura.py корпус.gcode абажур.gcode (корпус с осью X106 Y100, абажур X128 Y128)."""
import re, sys, numpy as np
r = re.compile(r'([XYE])(-?\d*\.?\d+)')
def prof(fn, c, zz):                       # по слоям: точки нитей внутри R30 от оси, шаг .3
    x = y = z = 0.; D = {}
    for l in open(fn):
        if l.startswith(';H') or l.startswith(';Z:'): pass
        if l.startswith(';LAYER:'): z = round((int(l[7:]) + 1) * .3, 2); continue
        if l[:3] != 'G1 ' : 
            if l[:3] == 'G0 ': 
                v = dict(r.findall(l)); x, y = float(v.get('X', x)), float(v.get('Y', y))
            continue
        v = dict(r.findall(l.split(';')[0])); nx, ny = float(v.get('X', x)), float(v.get('Y', y))
        if float(v.get('E', 0)) > 0 and (nx, ny) != (x, y) and zz[0] <= z <= zz[1]:
            n = max(2, int(np.hypot(nx - x, ny - y) / .3)); t = np.linspace(0, 1, n); X = x + (nx - x) * t - c[0]; Y = y + (ny - y) * t - c[1]; R = np.hypot(X, Y); m = R < 32
            if m.any(): D.setdefault(z, []).append(np.c_[R[m], np.degrees(np.arctan2(Y[m], X[m]))])
        x, y = nx, ny
    return {k: np.vstack(v) for k, v in D.items()}
W = .225; K, A = sys.argv[1:3]
b = prof(K, (106., 100.), (0, 999)); a = prof(A, (128., 128.), (0, 13.))
top = max(b); print('верх корпуса', top)
print('КОРПУС: z от верха, нити: наружный R, внутренний R')
for z in sorted(b):
    if z > top - 21: q = b[z][:, 0]; print('  %.1f (−%.1f): %.2f / %.2f' % (z, top - z, q.max() + W, q.min() - W))
print('АБАЖУР: z, внутр. R втулки: лепестки (вокруг 30,150,270) / жёсткие дуги')
for z in sorted(a):
    q = a[z]; d = np.abs((q[:, 1] - 30 + 60) % 120 - 60); s = q[:, 0] < 22; f = lambda m: q[m & s, 0].min() - W if (m & s).any() else float('nan'); print('  %.1f: %.2f / %.2f' % (z, f(d < 14), f(d > 25)))
f = [(z, b[z][:, 0].min() - W) for z in sorted(b)]; print('свободно по оси для провода: самое узкое R %.1f на z %.1f' % min((r_, z) for z, r_ in f if z < top - 25))
