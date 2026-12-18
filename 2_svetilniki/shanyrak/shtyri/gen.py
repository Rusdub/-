"""Штыри под домбру, обычная печать (мелочь, разрешено): гладкие цилиндры Ø4,4 × 12 мм, PETG прозрачный (слот 4).
Дырки в спинке домбры Ø4,8 → зазор 0,2 мм на сторону. Печатаются 4 шт (2 запасных) на одном столе, по очереди каждый слой."""
import sys, math
sys.path.insert(0, '/home/user/-/3_vazy/vaza_kally')
from gen3 import Out, HEAD, TAIL, FIL
def K(w, h): return w * h / (0.75 * 0.3)
W = 0.45; D = 4.4; H = 12.0; HL = 0.2
CEN = [(116 + 7.5 * i, 128) for i in range(4)]
DS = [4.5, 4.5, 4.5, 4.5]               # низ (в домбру, дырка Ø4,8)
DT = 3.3; ZT = 6.0                      # верх с 6 мм — Ø3,3 (в опору, дырка Ø3,56 по модели)
o = Out()
z = 0.25; li = 0
while z < H + 1e-6:
    o.layer(z); o.b.append("G0 Z%.3f F600" % z)
    h = 0.25 if li == 0 else HL
    for (cx, cy), dd in zip(CEN, DS):
        if z > ZT: dd = DT
        r = dd / 2 - W / 2
        while r > 0.15:
            a = 2 * math.pi
            n = max(16, int(2 * math.pi * r / 0.8))
            o.mv(cx + r, cy, z, lift=False)
            for j in range(1, n + 1): o.ex(cx + r * math.cos(a * j / n), cy + r * math.sin(a * j / n), z, 1100 if li < 2 else 1500, K(W, h) * (1.08 if li == 0 else 1.0))
            r -= W
    o.b.append("M106 S%d" % (0 if li < 3 else 160))
    z = round(z + HL, 3); li += 1
t = int(o.t + 120); g = o.e * math.pi * (FIL / 2) ** 2 / 1000 * 1.27
s = HEAD.replace("star weave (vaza kally)", "dombra pins").format(hms="%dh %dm %ds" % (t // 3600, t % 3600 // 60, t % 60), slot="4", t=3)
tail = TAIL.format(t=3, g="0.00,0.00,0.00,%.2f" % g, gt=g)
open("Shanyrak_shtyri_dombra_stupenchatye_4.5-3.3.gcode", "w").write(s + "\n".join(o.b) + "\n" + tail)
print(t // 60, "мин", round(g, 2), "г")
