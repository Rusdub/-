"""Проволочная печать (wire printing): сетка из рёбер, которые сопло тянет прямо в воздухе.
Каждый ряд: горизонтальное кольцо (лежит на вершинах рёбер ряда ниже), затем зигзаг рёбер вверх-вниз до следующего
кольца; ряды сдвинуты на полшага — получаются ромбы/шестиугольники. Внизу — сплошное дно 2 слоя + бортик 1,2 мм.
python3 gen.py proba  — цилиндр Ø50, 4 ряда (~10 мин);  python3 gen.py vaza — ваза-бочонок ~90 мм."""
import sys, math
sys.path.insert(0, __file__.rsplit('/', 1)[0] + '/../../3_vazy/vaza_kally')
from gen3 import Out, HEAD, TAIL, FIL
CX = CY = 128.0
EA = math.pi * (FIL / 2) ** 2
def emm(d): return math.pi * (d / 2) ** 2 / EA            # мм нити на мм ребра диаметром d
def K(w, h): return w * h / (0.75 * 0.3)
mode = sys.argv[1] if len(sys.argv) > 1 else 'proba'
if mode == 'proba': H, ROW, prof = 15.0, 3.5, (lambda z: 25.0)
else:
    H, ROW = 90.0, 3.5
    def prof(z):                                          # бочонок: дно 34, живот 52 на 38 мм, горло 40
        t = z / H
        if t < 0.42: return 34 + 18 * math.sin(t / 0.42 * math.pi / 2)
        return 52 - 12 * math.sin((t - 0.42) / 0.58 * math.pi / 2)
R0 = prof(0); N = int(round(2 * math.pi * max(prof(z) for z in [i * 0.5 for i in range(int(H * 2) + 1)]) / 5.0))
o = Out()
def P(r, a): return CX + r * math.cos(a), CY + r * math.sin(a)
# дно: 2 сплошных слоя концентрически + бортик 6 слоёв
z = 0.25; base_top = 1.45
for i, zz in enumerate([0.25, 0.45] + [0.65 + 0.2 * j for j in range(5)]):
    o.layer(zz); k = K(0.45, 0.25 if i == 0 else 0.2) * (1.1 if i == 0 else 1.0)
    rr = [R0 - 0.225 - 0.43 * j for j in range(int(R0 / 0.43))] if i < 2 else [R0 - 0.225, R0 - 0.65]
    for r in rr:
        n = max(12, int(2 * math.pi * r / 1.0)); o.mv(*P(r, 0), zz)
        for q in range(1, n + 1): o.ex(*P(r, 2 * math.pi * q / n), zz, 900 if i == 0 else 1500, k)
    if i == 1: o.b.append("M106 S255")
zs = [base_top + ROW * j for j in range(int((H - base_top) / ROW) + 1)]
E = emm(0.55); EH = emm(0.6)
for j, z0 in enumerate(zs[:-1]):
    z1 = zs[j + 1]; r0, r1 = prof(z0), prof(z1); sh = 0.5 * (j % 2)
    o.layer(z1)
    # зигзаг рёбер: низ (z0, a_i) -> верх (z1, a_i + полшага) -> низ (z0, a_{i+1})
    a = lambda i, s: 2 * math.pi * (i + s) / N
    x, y = P(r0, a(0, sh)); o.b.append("G0 Z%.3f F1200" % (z0 + 1.5)); o.b.append("G0 X%.3f Y%.3f F9000" % (x, y)); o.b.append("G1 Z%.3f F600" % z0)
    for i in range(N):
        xu, yu = P(r1, a(i, sh + 0.5)); d = math.hypot(xu - x, yu - y); L = math.hypot(d, z1 - z0)
        o.b.append("G1 X%.3f Y%.3f Z%.3f E%.5f F240" % (xu, yu, z1, L * E)); o.e += L * E; o.t += L / 4
        o.b.append("G4 P350"); o.t += 0.35                          # ребро застывает в воздухе
        xd, yd = P(r0, a(i + 1, sh)); d = math.hypot(xd - xu, yd - yu); L = math.hypot(d, z1 - z0)
        o.b.append("G1 X%.3f Y%.3f Z%.3f E%.5f F480" % (xd, yd, z0 + 0.15, L * E * 0.8)); o.e += L * E * 0.8; o.t += L / 8
        o.b.append("G1 Z%.3f F600" % z0); o.b.append("G4 P150"); o.t += 0.2   # прижать к кольцу снизу
        x, y = xd, yd
    # горизонтальное кольцо по вершинам: от вершины к вершине
    o.b.append("G1 E-0.8 F2400"); o.b.append("G0 Z%.3f F1200" % (z1 + 1.0))
    xu, yu = P(r1, a(0, sh + 0.5)); o.b.append("G0 X%.3f Y%.3f F9000" % (xu, yu)); o.b.append("G1 Z%.3f F600" % z1); o.b.append("G1 E0.8 F2400")
    for i in range(1, N + 1):
        xn, yn = P(r1, a(i, sh + 0.5)); d = math.hypot(xn - xu, yn - yu)
        o.b.append("G1 X%.3f Y%.3f E%.5f F360" % (xn, yn, d * EH)); o.e += d * EH; o.t += d / 6
        o.b.append("G4 P120"); o.t += 0.12; xu, yu = xn, yn
    o.b.append("G1 E-0.8 F2400"); o.b.append("G0 Z%.3f F1200" % (z1 + 1.0)); o.b.append("G1 E0.8 F2400")
t = int(o.t + 120); g = o.e * EA / 1000 * 1.27
out = __file__.rsplit('/', 1)[0] + ("/proba_provoloka_10min.gcode" if mode == 'proba' else "/vaza_provoloka.gcode")
with open(out, "w") as f:
    f.write(HEAD.replace("star weave (vaza kally)", "wire print").format(hms="%dh %dm %ds" % (t // 3600, t % 3600 // 60, t % 60), slot="1", t=0))
    f.write("\n".join(o.b) + "\n"); f.write(TAIL.format(t=0, g="%.2f" % g, gt=g))
print(out, "%d мин, %.1f г, рёбер в ряду %d, рядов %d" % (t // 60, g, N, len(zs) - 1))
