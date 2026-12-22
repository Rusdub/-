"""Лампа «рёбра»: тело и нижний пояс — звёздное плетение (48 тонких волнистых рёбер, соседние в противофазе),
дно с отверстием Ø40,5 под патрон E27 и кромка сверху — кольца. PLA: T1 медный шёлк, T0 серый шёлк (пояс)."""
import math, sys, numpy as np
from shapely.geometry import Point, LineString, Polygon, box
sys.path.insert(0, '/home/user/-/3_vazy/vaza_kally')
from gen3 import Out, HEAD, TAIL, FIL
def geoms(g):
    if g.is_empty: return []
    return [x for x in (g.geoms if hasattr(g, "geoms") else [g]) if not x.is_empty]
GREY, COPPER, TPU = 0, 1, -1
W = 0.45; WS = 0.7; H = 0.3; N = 48; RB = 50.0; TOP = 219.9; COLLAR = 27.0; HW = 0.4; CX = CY = 128.0
def K(w, h): return w * h / (0.75 * 0.3)
def ss(t): t = min(1.0, max(0.0, t)); return t * t * (3 - 2 * t)
def fin_len(z, i):
    p = math.pi * (i % 2)
    sil = 4.5 * math.sin(2 * math.pi * z / 76 - 1.2) + 1.0 * math.sin(2 * math.pi * z / 41 + 0.7)    # силуэт: неровные волны
    rip = 2.6 * math.sin(2 * math.pi * z / 34 + p + 0.5 * math.sin(2 * math.pi * i / N * 3))
    L = 11.5 + sil + rip
    return L + (1.3 - L) * ss((z - (TOP - 9)) / 8.5)                         # к верху рёбра сходят под кромку
def sway(z, i):
    p = math.pi * (i % 2); t = ss((z - COLLAR + 5) / 10)                     # пояс мельче, переход плавный
    return (1 - t) * 1.2 * math.sin(2 * math.pi * z / 16 + p) + t * 2.3 * math.sin(2 * math.pi * z / 34 + p)
def loop(z):
    pts = []; da = 2 * math.pi / N
    for i in range(N):
        a = i * da + da / 2; L = fin_len(z, i); s = sway(z, i)
        def P(r, off):
            w = max(0.0, (r - RB) / L); th = a + (off + s * w) / r
            return (CX + r * math.cos(th), CY + r * math.sin(th))
        pts += [P(RB, -1.6), P(RB + 1.2, -HW)]
        pts += [P(RB + 1.2 + (L - 1.2) * k / 5, -HW) for k in range(1, 6)]
        pts += [P(RB + L + 0.35, 0.0)]
        pts += [P(RB + 1.2 + (L - 1.2) * k / 5, HW) for k in range(5, 0, -1)]
        pts += [P(RB + 1.2, HW), P(RB, 1.6)]
        pts += [(CX + RB * math.cos(a + da / 2), CY + RB * math.sin(a + da / 2))]
    return pts + [pts[0]]
o = Out(); o.tool = GREY; o.ch = 0
exec('\n'.join(open('/home/user/-/5_chehly/s23_ayat/gen_shit.py').read().split('\n')[163:219]).replace('c = reg.centroid; R = 100;', 'c = reg.centroid; R = 70;'))
def tool(t, z):
    n = o.ch; px = 224; py = 28
    o.b.append('G1 E-2 F1800\nG1 Z%.3f F1500\nM104 S180 T%d\nT%d\nM109 S225 T%d' % (z + 3, o.tool, t, t))
    o.b.append('G0 X%.3f Y%.3f F9000\nG1 E4.0 F1200\nG1 E3.0 F300\nG4 P500\nG1 E-1.2 F2400\nG0 X%.3f Y%.3f F12000\nG0 X%.3f Y%.3f F12000' % (px, py, px + 4, py, px - 2, py))
    o.b.append('G1 E1.1 F1800'); o.t += 45; o.x, o.y, o.z = px - 2, py, z + 3; o.tool = t; o.ch += 1
def notch(z): return 0.0 if z >= 10.0 else (5.0 if z < 5.0 else 10.0 - z)    # провод: сзади, верх «домиком»
prev = None; step = 0.0
z = 0.3; i = 0
while z <= TOP + 1e-6:
    o.layer(z); o.L = i + 1
    if o.tool == GREY and z > COLLAR: tool(COPPER, z); o.b.append("G0 Z%.3f F1500" % z)
    if i == 1: o.b.append("M106 S200")
    f = 600 if i == 0 else (1500 if i < 4 else 2700); k = 1.08 if i == 0 else 1.0
    cut = box(CX - notch(z), 0, CX + notch(z), CY) if notch(z) > 0 else None
    if i < 5:                                                   # дно 1,5 мм, отверстие под патрон
        reg = Point(CX, CY).buffer(RB - 0.5, 256).difference(Point(CX, CY).buffer(20.25, 256))
        if cut is not None: reg = reg.difference(cut)
        rest = concentric(reg, z, 1200 if i == 0 else 3000, K(W, H), n=3)
        lines(rest.buffer(-W * 0.3), z, math.radians(45 + 90 * i), 1200 if i == 0 else 3600, K(W, H))
    pts = loop(z)
    if prev is not None:
        a, b = np.array(prev), np.array(pts)
        ls = LineString(prev); dmax = max(ls.distance(Point(p)) for p in b)
        if dmax > step: step = dmax; zstep = z
    prev = pts
    if cut is None: path(pts, z, f, K(WS, H) * k)
    else:
        d = LineString(pts).difference(cut)
        for g in geoms(d):
            if g.length > 1: path(list(g.coords), z, f, K(WS, H) * k)
    z = round(z + H, 3); i += 1
for _ in range(3):                                              # кромка: гладкие кольца поверх корней рёбер
    o.layer(z); o.L = i + 1
    for r in (RB - 0.45, RB, RB + 0.45):
        path([(CX + r * math.cos(t), CY + r * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 721)], z, 1500, K(0.5, H))
    z = round(z + H, 3); i += 1
tt = int(o.t + 300); g = o.e * math.pi * (FIL / 2) ** 2 / 1000 * 1.27
head = HEAD.replace(";C5MODE:slow", ";C5MODE:normal").replace("S236", "S225").replace("M140 S85", "M140 S60").replace("M190 S85", "M190 S60").replace("star weave (vaza kally)", "lamp rebra, star weave")
with open("Lampa_rebra.gcode", "w") as fh:
    fh.write(head.format(hms="%dh %dm %ds" % (tt // 3600, tt % 3600 // 60, tt % 60), slot=str(GREY + 1), t=GREY))
    fh.write("\n".join(o.b) + "\n"); fh.write(TAIL.format(t=o.tool, g="%.2f" % g, gt=g).replace("PETG", "PLA"))
print("%d ч %d мин, %.0f г, высота %.1f, макс. сдвиг за слой %.2f мм на z=%.1f" % (tt // 3600, tt % 3600 // 60, g, z - H, step, zstep))
