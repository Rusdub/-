"""Проба «бампер + крышка паутинкой» (без опор и длинных мостов): рамка 60×60×8 мм, PETG, слот 1.
1) Бампер: стенка 1,8 мм (3 нити), слои 0,25. Внизу губка внутрь 2 мм (как у экрана).
2) Крышка, слой 1 — углы: в каждом углу косынка из диагональных нитей, каждая следующая на 0,4 мм дальше от угла
   (опирается на предыдущую), до катета 12 мм. Потом паутинка: кольца по контуру проёма внутрь, шаг 0,4 мм при нити 0,6 —
   каждое кольцо лежит наполовину на предыдущем, поэтому печатается в воздухе. 6 мм/с, обдув 100 %.
3) Слой 2 — нити поперёк, слой 3 — вдоль (жёсткость). 4) Сверху рельеф (ромашка + рамка) 1 мм.
Запуск: python3 gen.py"""
import math, sys
from shapely.geometry import Polygon, LineString, box
sys.path.insert(0, __file__.rsplit('/', 1)[0] + '/../../3_vazy/vaza_kally')
from gen3 import Out, HEAD, TAIL, FIL
BX = BY = 128.0
S, WALL, HB, LH = 60.0, 1.8, 8.0, 0.25
def K(w, h): return w * h / (0.75 * 0.3)

def ring(o, poly, z, f, k):
    c = list(poly.exterior.coords)
    o.mv(BX + c[0][0], BY + c[0][1], z)
    for x, y in c[1:]: o.ex(BX + x, BY + y, z, f, k)
    for h in poly.interiors:
        c = list(h.coords); o.mv(BX + c[0][0], BY + c[0][1], z)
        for x, y in c[1:]: o.ex(BX + x, BY + y, z, f, k)

def fill_lines(o, reg, z, ang, step, f, k):
    """зигзаг-заливка области reg нитями под углом ang (0 — вдоль X)"""
    ca, sa = math.cos(ang), math.sin(ang); R = 60; n = 0; t = -R
    while t <= R:
        a = (-R * ca - t * sa, -R * sa + t * ca); b = (R * ca - t * sa, R * sa + t * ca)
        seg = reg.intersection(LineString([a, b]))
        for g in (seg.geoms if hasattr(seg, 'geoms') else [seg]):
            if g.is_empty or g.length < 0.6: continue
            p = list(g.coords)
            if n % 2: p = p[::-1]
            o.mv(BX + p[0][0], BY + p[0][1], z, lift=math.hypot(BX + p[0][0] - o.x, BY + p[0][1] - o.y) > 3)
            o.ex(BX + p[-1][0], BY + p[-1][1], z, f, k); n += 1
        t += step

def main():
    o = Out(); o.b.append("M104 S240 T0")
    h = S / 2; outer = box(-h, -h, h, h); inner = box(-h + WALL, -h + WALL, h - WALL, h - WALL)
    z = 0.25; L = 0
    while z <= HB + 1e-6:                                   # бампер
        o.layer(z); k = K(0.6, 0.25) * (1.15 if L == 0 else 1.0); f = 1200 if L < 2 else 2400
        for i in range(3):
            ring(o, outer.buffer(-0.3 - 0.55 * i, join_style=2), z, f, k)
        if z <= 1.0:                                         # губка внутрь
            for i in range(4): ring(o, inner.buffer(-0.25 - 0.55 * i, join_style=2), z, f, k)
        if L == 1: o.b.append("M106 S200")
        z = round(z + LH, 3); L += 1
    # ---- крышка, слой 1: косынки по углам + паутинка ----
    zl = round(HB + 0.3, 3); o.layer(zl); o.b.append("M106 S255")
    kw = K(0.6, 0.3); fw = 360                               # 6 мм/с
    a = h - WALL + 0.3                                       # нить чуть заходит на стенку
    for sx, sy in ((1, 1), (-1, 1), (-1, -1), (1, -1)):      # углы по очереди
        d = 0.8
        while d <= 12.0:
            p0 = (sx * a, sy * (a - d)); p1 = (sx * (a - d), sy * a)
            o.mv(BX + p0[0], BY + p0[1], zl, lift=math.hypot(BX + p0[0] - o.x, BY + p0[1] - o.y) > 3)
            o.ex(BX + p1[0], BY + p1[1], zl, fw, kw * 0.8)        # косынка — мост: нить на 20 % тоньше, быстрее застывает
            d += 0.4
    hole = inner.buffer(0.3, join_style=2)
    c = 12.0 - 0.4
    open_ = Polygon([(a - c, a), (-(a - c), a), (-a, a - c), (-a, -(a - c)), (-(a - c), -a), (a - c, -a), (a, -(a - c)), (a, a - c)])
    dd = 0.3
    while True:                                              # паутинка: кольца внутрь, шаг 0,4
        g = open_.buffer(-dd, join_style=1)
        if g.is_empty or g.area < 0.5: break
        for q in (g.geoms if hasattr(g, 'geoms') else [g]): ring(o, q, zl, fw if dd < 4 else 480, kw)   # первые 4 мм — 6 мм/с, дальше 8
        dd += 0.4
    # ---- слой 2 поперёк, слой 3 вдоль ----
    lid = box(-h + 0.3, -h + 0.3, h - 0.3, h - 0.3)
    for i, ang in enumerate((0.0, math.pi / 2)):
        zl = round(zl + 0.25, 3); o.layer(zl)
        fill_lines(o, lid, zl, ang, 0.5, 1500, K(0.6, 0.25))
    # ---- рельеф: ромашка-волны, 6 слоёв по 0,2 ----
    for j in range(4):
        zl = round(zl + 0.25, 3); o.layer(zl); lev = (j + 0.5) / 4
        pts = []
        for i in range(361):
            t = math.radians(i); r = (24 * (1 - lev * 0.85)) * (0.75 + 0.25 * math.cos(6 * t))
            pts.append((r * math.cos(t), r * math.sin(t)))
        petal = Polygon(pts).buffer(0)
        frame = lid.difference(lid.buffer(-2.5 + 0 * j, join_style=2)) if j < 3 else Polygon()
        reg = petal.union(frame) if not frame.is_empty else petal
        dd = 0.3                                                 # кольцами внутрь — гладкий рельеф
        while True:
            g = reg.buffer(-dd, join_style=1)
            if g.is_empty or g.area < 0.5: break
            for q in (g.geoms if hasattr(g, 'geoms') else [g]): ring(o, q, zl, 1800, K(0.6, 0.25))
            dd += 0.55
    t = int(o.t + 180); g = o.e * math.pi * (FIL / 2) ** 2 / 1000 * 1.27
    out = __file__.rsplit('/', 1)[0] + "/proba_chehol_pautinka_60.gcode"
    with open(out, "w") as fh:
        fh.write(HEAD.format(hms="%dh %dm %ds" % (t // 3600, t % 3600 // 60, t % 60), slot="1", t=0))
        fh.write("\n".join(o.b) + "\n"); fh.write(TAIL.format(t=0, g="%.2f" % g, gt=g))
    print("%s: %d мин, %.1f г, слоёв %d" % (out, t // 60, g, o.L))
main()
