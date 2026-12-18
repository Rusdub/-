"""Проба «спектр бусинами»: кольцо Ø40 из бусин Ø3, 5 поясов по 8 рядов: чистый A, A:B 2:1, 1:1, 1:2, чистый B.
Ряды разных цветов по 0,3 мм — издалека глаз смешивает. A — слот 1 (T0), B — слот 2 (T1). Сброс при смене — внутрь кольца."""
import sys, math
sys.path.insert(0, '/home/user/-/6_figurki_dekor/dala')
from common import newout, write, tool_change, CX, CY
o = newout(0)
HOT = {0: (236, 200), 1: (236, 200)}
R = 20.0; H = 0.3; Z0 = 0.25; TAN = math.tan(math.radians(20))
BEAD_E = math.pi / 4 * 9 * H / (math.pi * 0.875 ** 2); PITCH = 2.5
PAT = [[0], [0, 0, 1], [0, 1], [0, 1, 1], [1]]
def change(to, z):
    if to == o.tool: return
    o.et[o.tool] += o.e - o.e0; o.e0 = o.e
    tool_change(o, o.tool, to, z, CX, CY, HOT); o.tool = to; o.ch += 1
o.b.append("M104 S236 T1")
o.layer(Z0)
r = R - 3; first = True
while r <= R + 3:
    n = max(24, int(2 * math.pi * r))
    for i in range(n + 1):
        a = 2 * math.pi * i / n; x, y = CX + r * math.cos(a), CY + r * math.sin(a)
        if first: o.mv(x, y, Z0); first = False
        else: o.ex(x, y, Z0, 1500, 1.0)
    r += 0.45
o.b.append("M106 S255")
L = 1
for pat in PAT:
    for k in range(8):
        z = Z0 + L * H; rr = R + (z - Z0) * TAN
        o.layer(z); change(pat[k % len(pat)], z)
        n = int(2 * math.pi * rr / PITCH); sh = 0.5 if L % 2 else 0.0
        for i in range(n):
            a = 2 * math.pi * (i + sh) / n
            x, y = CX + rr * math.cos(a), CY + rr * math.sin(a)
            o.mv(x, y, z, 3000, lift=math.hypot(x - o.x, y - o.y) > 6)
            o.b.append("G1 E%.4f F200" % BEAD_E); o.e += BEAD_E; o.t += BEAD_E / (200 / 60)
        L += 1
print(write(o, '/home/user/-/2_svetilniki/shanyrak/proba_spektr_busy.gcode', '1,2', [0, 1]))
