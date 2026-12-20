"""Пробник «Волна + петли» Ø60 × ~37 мм, PETG, один цвет (слот 1).
Дно — 3 круговых слоя (как у всех художественных режимов приложения).
Стенка — чередование поясов: «тканьё волной» (режим 5: виток 1 мм, волна по высоте в противофазе)
и ряд стоячих петель (циклоида как в режиме 13, но крупнее: высота 3 мм, шаг 3,6 мм, ажур без стенки).
Сверху — кромка: 5 гладких колец."""
import math, sys
sys.path.insert(0, '/home/user/-/3_vazy/vaza_kally')
import gen3
FIL = 1.75; AF = math.pi * (FIL / 2) ** 2
R = 30.0; CX = CY = 128.0
SLOT = 0

class O:
    def __init__(s): s.b = []; s.e = 0; s.t = 0; s.x = s.y = 0; s.z = 0; s.L = 0; s.pts = []
    def layer(s): s.b.append(";LAYER:%d" % s.L); s.b.append(";TIME_ELAPSED:%.1f" % s.t); s.L += 1
    def mv(s, x, y, z):
        d = math.hypot(x - s.x, y - s.y)
        s.b.append("G1 E-0.8 F2400"); s.b.append("G0 Z%.3f F1200" % (max(z, s.z) + 0.6))
        s.b.append("G0 X%.3f Y%.3f F9000" % (x, y)); s.b.append("G0 Z%.3f F1200" % z); s.b.append("G1 E0.8 F2400")
        s.t += d / 150 + 1.5; s.x, s.y, s.z = x, y, z
    def ex(s, x, y, z, w, lh, v, k=1.0):     # v — мм/с
        d = math.sqrt((x - s.x) ** 2 + (y - s.y) ** 2 + (z - s.z) ** 2)
        e = math.hypot(x - s.x, y - s.y) * w * lh / AF * 1.05 * k if d > 0 else 0
        if abs(z - s.z) > 1e-4: s.b.append("G1 X%.3f Y%.3f Z%.3f E%.5f F%d" % (x, y, z, e, v * 60))
        else: s.b.append("G1 X%.3f Y%.3f E%.5f F%d" % (x, y, e, v * 60))
        s.e += e; s.t += d / v; s.pts.append((x, y, z)); s.x, s.y, s.z = x, y, z

def P(r, a): return CX + r * math.cos(a), CY + r * math.sin(a)

o = O()
# ---- дно: 3 слоя концентрических колец
for i, z in enumerate((0.3, 0.6, 0.9)):
    o.layer()
    if i == 1: o.b.append("M106 S120")
    rs = [R - 0.375 - 0.7 * j for j in range(int((R - 1.5) / 0.7))]
    if i % 2: rs = rs[::-1]
    for rr in rs:
        x, y = P(rr, 0); o.mv(x, y, z) if rr == rs[0] else o.ex(x, y, z, 0.7, 0.3, 15, 0)
        n = max(24, int(2 * math.pi * rr / 0.8))
        for k in range(1, n + 1):
            x, y = P(rr, 2 * math.pi * k / n); o.ex(x, y, z, 0.7, 0.3, 20 if i else 12)
o.b.append("M106 S180")

zb = 0.9
def wave(turns):
    global zb
    w, lh = 0.75, 0.6; N = round(2 * math.pi * R / 4.5); seg = int((N + 0.5) * 10)
    for tn in range(turns):
        o.layer()
        for k in range(1, seg + 1):
            f = k / seg; a = 2 * math.pi * f
            F = tn + f; ramp = max(0, min(1, F, turns - F))      # волна плавно входит и выходит в ноль
            z = zb + 0.6 + F - 0.4 * min(1, F) + 0.32 * ramp * (1 + math.sin((N + 0.5) * 2 * math.pi * F))
            x, y = P(R - w / 2, a); o.ex(x, y, z, w, lh, 18)
    zb += turns + 0.2

HL, PL, BK = 3.0, 3.6, 1.4          # петля: высота, шаг, откат назад
def loops():
    """Один ряд стоячих петель (циклоида: подъём на HL с откатом назад), ажур — без стенки сзади."""
    global zb
    w, lh = 0.7, 0.5; N = round(2 * math.pi * R / PL); seg = N * 24
    z0 = zb + 0.5
    for k in range(0, seg + 1):
        u = k / seg; a = 2 * math.pi * u; sL = 2 * math.pi * N * u
        a2 = a - BK * math.sin(sL) / R
        z = z0 + HL * (1 - math.cos(sL)) / 2
        rr = R - 0.375                                               # петля в линии волны: низ на волне, верх под следующей
        v = 7 * (0.6 + 0.4 * math.cos(sL / 2) ** 2)
        x, y = P(rr, a2)
        if k == 0: o.ex(x, y, z, w, lh, 9, 0); continue
        o.ex(x, y, z, w, lh, v, 1.1)
    zb = z0 + HL

for i in range(3):
    wave(6); o.layer(); loops()
wave(4)
# ---- кромка: 5 гладких колец
for j in range(5):
    o.layer(); z = zb + 0.3 * (j + 1)
    n = int(2 * math.pi * R / 0.8)
    for k in range(1, n + 1):
        x, y = P(R - 0.375, 2 * math.pi * k / n); o.ex(x, y, z, 0.75, 0.3, 15)
o.b.append("G1 E-0.8 F2400"); o.b.append("G0 Z%.3f F1200" % (o.z + 5))

out = "Proba_volna_petli_60.gcode"
t = int(o.t + 180); g = o.e * AF / 1000 * 1.27
gs = ["0.00"] * 4; gs[SLOT] = "%.2f" % g
with open(out, "w") as fh:
    fh.write(gen3.HEAD.format(hms="%dh %dm %ds" % (t // 3600, t % 3600 // 60, t % 60), slot=SLOT + 1, t=SLOT))
    fh.write("\n".join(o.b) + "\n"); fh.write(gen3.TAIL.format(t=SLOT, g=",".join(gs), gt=g))
print(out, "%d мин, %.1f г, слоёв %d, верх %.1f" % (t // 60, g, o.L, o.z))
