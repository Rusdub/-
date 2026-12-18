"""Проба: купол колпака большими бусинами. Кольцо, стенка наружу под 62° от вертикали (самое пологое место купола),
бусина Ø3 мм на слой 0,3 мм — каждая на ~80 % лежит на бусинах под ней. Слот 4."""
import sys, math
sys.path.insert(0, '/home/user/-/6_figurki_dekor/dala')
from common import newout, write, CX, CY
o = newout(3)
TAN = math.tan(math.radians(62)); R0 = 30.0; H = 0.3; Z0 = 0.25
BEAD_V = math.pi / 4 * 3.0 ** 2 * H; BEAD_E = BEAD_V / (math.pi * 0.875 ** 2); PITCH = 2.5
o.b.append("M106 S255")
o.layer(Z0)                                            # основа: плоское кольцо 6 мм
r = R0 - 3
first = True
while r <= R0 + 3:
    n = max(24, int(2 * math.pi * r / 1.0))
    for i in range(n + 1):
        a = 2 * math.pi * i / n; x, y = CX + r * math.cos(a), CY + r * math.sin(a)
        if first: o.mv(x, y, Z0); first = False
        else: o.ex(x, y, Z0, 1500, 1.0)
    r += 0.45
for L in range(1, 34):                                  # 10 мм бусинами
    z = Z0 + L * H; r = R0 + (z - Z0) * TAN
    o.layer(z)
    n = int(2 * math.pi * r / PITCH); sh = 0.5 if L % 2 else 0.0
    for i in range(n):
        a = 2 * math.pi * (i + sh) / n
        o.mv(CX + r * math.cos(a), CY + r * math.sin(a), z, 3000, lift=False)
        o.b.append("G1 E%.4f F200" % BEAD_E); o.e += BEAD_E; o.t += BEAD_E / (200 / 60)
print(write(o, '/home/user/-/2_svetilniki/shanyrak/proba_kolpak_busy.gcode', '4', [3]))
print('радиус от %.1f до %.1f мм' % (R0, R0 + 33 * H * TAN))
