"""Проба «ровный жемчуг» (Silk/матовый PLA, все 215°).
Слоты: 1 — Silk чёрно-серый (стенка), 2 — Silk трёхцветный (жемчуг), 3 — матовый трёхцветный (жемчуг), 4 — Silk золото/зелёный (бусины).
Новое: гнездо под жемчугом шире шарика; сопло стоит внутри растущей капли; одинаковый отвод/подача перед каждой;
отрыв вбок без хвостика; второй ряд — в ямках между шариками первого (как в бисерной сумке); обдув сразу.
Для сравнения сверху один пояс по-старому (капля растёт, пока сопло поднимается)."""
import sys, math
sys.path.insert(0, '/home/user/-/6_figurki_dekor/dala')
from common import newout, write, tool_change, CX, CY
o = newout(0)
HOT = {t: (215, 175) for t in range(4)}
R = 14.0; H = 0.3; Z0 = 0.25; FA = 1 / (math.pi * 0.875 ** 2)
def change(to, z):
    if to == o.tool: return
    o.et[o.tool] += o.e - o.e0; o.e0 = o.e
    tool_change(o, o.tool, to, z, CX + 40, CY, HOT); o.tool = to; o.ch += 1
def bead_row(z, L):                                     # стенка: ряд мелкого бисера Ø3
    e = math.pi / 4 * 9 * H * FA; n = int(2 * math.pi * R / 2.5); sh = 0.5 if L % 2 else 0.0
    for i in range(n):
        a = 2 * math.pi * (i + sh) / n; x, y = CX + R * math.cos(a), CY + R * math.sin(a)
        o.mv(x, y, z, 3000, lift=math.hypot(x - o.x, y - o.y) > 6)
        o.b.append("G1 E%.4f F200" % e); o.e += e; o.t += e / (200 / 60)
def seat(z, w):                                         # гнездо: сплошное кольцо шириной w — шарик лежит целиком
    r = R - w / 2; first = True
    while r <= R + w / 2 + 1e-6:
        n = max(48, int(2 * math.pi * r))
        for i in range(n + 1):
            a = 2 * math.pi * i / n; x, y = CX + r * math.cos(a), CY + r * math.sin(a)
            if first: o.mv(x, y, z); first = False
            else: o.ex(x, y, z, 1500, 1.0)
        r += 0.45
def pearl_row(z, d, shift, vol=0.85):                   # новый жемчуг
    n = int(2 * math.pi * R / (d * 1.04)); e = math.pi / 6 * d ** 3 * vol * FA; up = z + d + 1.5
    o.b.append("M106 S170")
    for i in range(n):
        a = 2 * math.pi * (i + shift) / n; x, y = CX + R * math.cos(a), CY + R * math.sin(a)
        tx, ty = -math.sin(a), math.cos(a)
        o.b.append("G0 Z%.3f F1500\nG0 X%.3f Y%.3f F6000\nG0 Z%.3f F1500" % (up, x, y, z + 0.3))
        o.b.append("G1 E1.2 F1800")                                            # одинаковая подача перед каждой
        o.b.append("G1 E%.4f F%.0f" % (e * 0.45, 7.0 / 2.405 * 60 * 0.8))      # капля растёт вокруг неподвижного сопла
        o.b.append("G1 Z%.3f E%.4f F%.0f" % (z + 0.42 * d, e * 0.55, (0.42 * d - 0.3) / (e * 0.55 / (7.0 / 2.405)) * 60))
        o.b.append("G4 P250\nG1 E-1.2 F3000")                                  # отвод
        o.b.append("G1 X%.3f Y%.3f Z%.3f F3000" % (x + tx * 1.2, y + ty * 1.2, z + 0.42 * d + 1.0))   # отрыв вбок — без хвостика
        o.e += e; o.t += e / 2.405 / 7.0 * 1.2 + 1.4; o.x, o.y = x + tx * 1.2, y + ty * 1.2
    o.b.append("M106 S255")
def pearl_old(z, d):                                    # как было в прошлой пробе
    n = int(2 * math.pi * R / (d * 1.05)); e = math.pi / 6 * d ** 3 * 0.8 * FA; hz = 0.7 * d
    o.b.append("M106 S80")
    for i in range(n):
        a = 2 * math.pi * i / n; x, y = CX + R * math.cos(a), CY + R * math.sin(a)
        o.b.append("G0 Z%.3f F1200" % (z + hz + 1.5)); o.b.append("G0 X%.3f Y%.3f F6000" % (x, y))
        o.b.append("G0 Z%.3f F1200" % z)
        o.b.append("G1 Z%.3f E%.4f F%.0f" % (z + hz * 0.6, e, hz * 0.6 / (e / 3.0) * 60))
        o.b.append("G4 P400"); o.b.append("G0 Z%.3f F600" % (z + hz + 1.5))
        o.e += e; o.t += e / 3.0 + 1.5; o.x, o.y = x, y
    o.b.append("M106 S255")
    return z + hz
o.layer(Z0); seat(Z0, 8.0); o.b.append("M106 S255")    # дно-кольцо
z = Z0; L = 1
def wall(k):
    global z, L
    for _ in range(k):
        z += H; o.layer(z); change(0, z); bead_row(z, L); L += 1
def band(t, d, rows):                                   # гнездо + ряды жемчуга
    global z
    for _ in range(2): z += H; o.layer(z); change(0, z); seat(z, 0.8 * d)
    z += H; o.layer(z); change(t, z)
    pearl_row(z, d, 0.0)
    if rows == 2: o.layer(z + 0.55 * d); pearl_row(z + 0.55 * d, d, 0.5); z += 0.55 * d
    z += 0.8 * d - H
for t, d, rows in [(1, 5, 2), (2, 5, 2), (3, 4, 2), (1, 6, 1)]:
    wall(2); band(t, d, rows)
wall(2)
for _ in range(2): z += H; o.layer(z); change(0, z); seat(z, 4.0)
z += H; o.layer(z); change(1, z); z = pearl_old(z, 5) - H * 0.5     # старый способ — для сравнения
wall(3)
print(write(o, '/home/user/-/2_svetilniki/shanyrak/proba_jemchug_rovnyi.gcode', '1,2,3,4', [0, 1, 2, 3]))
import re; F = '/home/user/-/2_svetilniki/shanyrak/proba_jemchug_rovnyi.gcode'; s = open(F).read().replace('PETG', 'PLA').replace('M140 S85', 'M140 S60').replace('M190 S85', 'M190 S60').replace('S236 T0', 'S215 T0').replace(';LAYER:0\n', 'M104 S175 T1\nM104 S175 T2\nM104 S175 T3\n;LAYER:0\n', 1); open(F, 'w').write(s)
