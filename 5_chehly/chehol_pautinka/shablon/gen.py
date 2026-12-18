"""Шаблоны размера чехла Pova 6 (TPU, слот 2): 3 рамки на одном столе.
Внутри (место под телефон): 71×162, 72×163 (как в чехле), 73×164 мм, углы R8.
Рамка: стенка 3 линии (1,35 мм), высота 2,5 мм; снизу 2 слоя полки внутрь 5 мм — телефон лежит, края видно.
Метка размера — бугорки снаружи на длинной стороне: 1 = 71×162, 2 = 72×163, 3 = 73×164."""
import sys, math
sys.path.insert(0, '/home/user/-/3_vazy/vaza_kally')
from gen3 import Out, HEAD, TAIL, FIL
from shapely.geometry import box
def K(w, h): return w * h / (0.75 * 0.3)
W = 0.45; H0 = 0.25; HL = 0.3; TOP = 1.6; R = 8.0
SIZES = [(71, 162), (72, 163), (73, 164)]
GAP = 8
outer = [w + 2 * 3 * W for w, l in SIZES]
x = 128 - (sum(outer) + GAP * 2) / 2
CEN = []
for (w, l), ow in zip(SIZES, outer): CEN.append(x + ow / 2); x += ow + GAP

def rr(cx, cy, w, l, off):
    return box(cx - w / 2 + R, cy - l / 2 + R, cx + w / 2 - R, cy + l / 2 - R).buffer(R + off, resolution=24)
def ring(o, poly, z, f, k, first=True):
    c = list(poly.exterior.coords)
    o.b.append("G0 X%.3f Y%.3f F6000" % c[0]) 
    o.x, o.y = c[0]
    for p in c[1:]: o.ex(p[0], p[1], z, f, k)

o = Out()
zs = [H0]
while zs[-1] < TOP - 1e-6: zs.append(round(zs[-1] + HL, 3))
o.b.append("M106 S120")
for li, z in enumerate(zs):
    h = H0 if li == 0 else HL
    o.layer(z); o.b.append("G0 Z%.3f F600" % z)
    f = 900 if li == 0 else 1300                          # TPU медленно
    for i, ((w, l), cx) in enumerate(zip(SIZES, CEN)):
        o.b.append("; рамка %d×%d" % (w, l))
        for k in range(2):                                 # стенка изнутри наружу
            ring(o, rr(cx, 128, w, l, W / 2 + k * W), z, f, K(W, h) * (1.08 if li == 0 else 1))
        if li < 0:                                         # полка внутрь 5 мм
            for k in range(11):
                g = rr(cx, 128, w, l, -W / 2 - k * W)
                if g.is_empty: break
                ring(o, g, z, f, K(W, h) * (1.08 if li == 0 else 1))
        if li < 5:                                         # метки: бугорки снаружи
            for j in range(i + 1):
                yy = 128 - 8 * i / 2 + 8 * j
                xo = cx + w / 2 + 3 * W
                ring(o, box(xo, yy - 1.5, xo + 2.5, yy + 1.5).buffer(0.01), z, f, K(W, h))
t = int(o.t + 240); g = o.e * math.pi * (FIL / 2) ** 2 / 1000 * 1.21
s = HEAD.replace("star weave (vaza kally)", "Pova 6 case size templates (TPU)").format(hms="%dh %dm %ds" % (t // 3600, t % 3600 // 60, t % 60), slot="2", t=1)
s = s.replace("M140 S85", "M140 S50").replace("M190 S85", "M190 S50").replace("S236", "S230").replace("ADVANCE=0.0325", "ADVANCE=0").replace("G1 E5 F250\nG1 X216 E10 F250", "G1 E5 F150\nG1 X216 E10 F150")
tail = TAIL.format(t=1, g="0.00,%.2f,0.00,0.00" % g, gt=g).replace("filament_type = PETG;PETG;PETG;PETG", "filament_type = PETG;TPU;PETG;PETG")
with open("shablon_pova6_3razmera_TPU.gcode", "w") as fo: fo.write(s + "\n".join(o.b) + "\n" + tail)
print(t // 60, "мин", round(g, 1), "г", "центры", [round(c, 1) for c in CEN], "края X", round(CEN[0] - outer[0] / 2, 1), round(CEN[-1] + outer[-1] / 2 + 2.5, 1))
