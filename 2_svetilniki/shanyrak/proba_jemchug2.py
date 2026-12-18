"""Проба «жемчуг»: кольцо Ø40 из бусин Ø3 (слот 1), в нём три пояса жемчужин Ø4, Ø5, Ø6 (слот 2).
Жемчужина: капля растёт, пока сопло медленно поднимается, — выходит шар. Пояс жемчуга — часть стенки:
следующие ряды бусин ложатся на жемчужины сверху. Обдув на жемчужине слабый (круглится), потом сильный."""
import sys, math
sys.path.insert(0, '/home/user/-/6_figurki_dekor/dala')
from common import newout, write, tool_change, CX, CY
o = newout(3)
HOT = {t: (240, 200) for t in range(4)}         # 1 золото, 2 белый, 3 серый, 4 прозрачный
# пояса: (стенка, жемчуг, Ø) — сочетания, что идут друг к другу
BANDS = [(3, 1, 4), (3, 1, 5), (3, 1, 6), (2, 1, 5), (3, 0, 5), (1, 0, 5)]
R = 20.0; H = 0.3; Z0 = 0.25; FA = 1 / (math.pi * 0.875 ** 2)
def change(to, z):
    if to == o.tool: return
    o.et[o.tool] += o.e - o.e0; o.e0 = o.e
    tool_change(o, o.tool, to, z, CX, CY, HOT); o.tool = to; o.ch += 1
def bead_row(z, L):
    e = math.pi / 4 * 9 * H * FA; n = int(2 * math.pi * R / 2.5); sh = 0.5 if L % 2 else 0.0
    for i in range(n):
        a = 2 * math.pi * (i + sh) / n; x, y = CX + R * math.cos(a), CY + R * math.sin(a)
        o.mv(x, y, z, 3000, lift=math.hypot(x - o.x, y - o.y) > 6)
        o.b.append("G1 E%.4f F200" % e); o.e += e; o.t += e / (200 / 60)
def pearl_row(z, d):
    n = int(2 * math.pi * R / (d * 1.05)); e = math.pi / 6 * d ** 3 * 0.8 * FA; hz = 0.7 * d
    o.b.append("M106 S80")
    for i in range(n):
        a = 2 * math.pi * i / n; x, y = CX + R * math.cos(a), CY + R * math.sin(a)
        o.b.append("G0 Z%.3f F1200" % (z + hz + 1.5)); o.b.append("G0 X%.3f Y%.3f F6000" % (x, y))
        o.b.append("G0 Z%.3f F1200" % z)
        o.b.append("G1 Z%.3f E%.4f F%.0f" % (z + hz * 0.6, e, hz * 0.6 / (e / 3.0) * 60))   # растёт шар (~7 мм³/с)
        o.b.append("G4 P400"); o.b.append("G0 Z%.3f F600" % (z + hz + 1.5))
        o.e += e; o.t += e / 3.0 + 1.5; o.x, o.y = x, y
    o.b.append("M106 S255")
    return z + hz
o.b.append("M104 S240 T0\nM104 S240 T1\nM104 S240 T2")
o.layer(Z0)                                            # основа: плоское кольцо (прозрачный)
r = R - 3; first = True
while r <= R + 3:
    n = max(24, int(2 * math.pi * r))
    for i in range(n + 1):
        a = 2 * math.pi * i / n; x, y = CX + r * math.cos(a), CY + r * math.sin(a)
        if first: o.mv(x, y, Z0); first = False
        else: o.ex(x, y, Z0, 1500, 1.0)
    r += 0.45
o.b.append("M106 S255")
z = Z0; L = 1
for w, pt, d in BANDS:
    for k in range(4):
        z += H; o.layer(z); change(w, z); bead_row(z, L); L += 1
    o.layer(z + H); change(pt, z + H); z = pearl_row(z + H, d) - H * 0.5
for k in range(3):
    z += H; o.layer(z); change(1, z); bead_row(z, L); L += 1
print(write(o, '/home/user/-/2_svetilniki/shanyrak/proba_jemchug_sochetaniya.gcode', '1,2,3,4', [3, 0, 1, 2]))
