"""Проба края стола: квадратные рамки 240, 244, 248, 252, 256 мм (по центру 128,128), каждая 2 слоя.
Печатаются от меньшей к большей: если принтер встанет на какой-то, последняя целая — это предел."""
import sys, math
sys.path.insert(0, __file__.rsplit('/', 1)[0] + '/../../3_vazy/vaza_kally')
from gen3 import Out, HEAD, TAIL, FIL
def K(w, h): return w * h / (0.75 * 0.3)
o = Out(); o.layer(0.25)
for S in (240, 244, 248, 252, 256):
    a, b = 128 - S / 2 + 0.25, 128 + S / 2 - 0.25
    pts = [(a, a), (b, a), (b, b), (a, b), (a, a)]
    o.b.append("; рамка %d мм" % S)
    o.mv(o.x, o.y, 2.0); o.mv(a, a, 2.0, lift=False); o.b.append("G0 Z0.25 F600")
    for x, y in pts[1:]: o.ex(x, y, 0.25, 1200, K(0.45, 0.25) * 1.1)
    o.b.append("G0 Z0.45 F600")
    for x, y in pts[1:]: o.ex(x, y, 0.45, 1500, K(0.45, 0.2))
    o.b.append("G1 E-0.8 F2400\nG0 Z2.0 F600\nG1 E0.8 F2400")
t = int(o.t + 120); g = o.e * math.pi * (FIL / 2) ** 2 / 1000 * 1.24
with open("proba_kraya_stola.gcode", "w") as f:
    f.write(HEAD.replace("star weave (vaza kally)", "bed edge test").format(hms="%dh %dm %ds" % (t // 3600, t % 3600 // 60, t % 60), slot="2", t=1))
    f.write("\n".join(o.b) + "\n"); f.write(TAIL.format(t=1, g="0.00,%.2f,0.00,0.00" % g, gt=g))
print(t // 60, "мин", round(g, 1), "г")
