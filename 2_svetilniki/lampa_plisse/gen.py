"""Лампа-плиссе (как на видео): ножка-конус и абажур — звезда-плиссе (острые складки, одна стенка).
Медный шёлк PLA, слот 2 (T1), 225°/стол 60. Две детали: абажур снимается и лежит кольцом верха на горловине ножки.
Ножка: Ø77 внизу → Ø34 у края абажура (179), внутри абажура плавно расширяется до Ø50 (200) и горловина до 240; дно с 20 прорезями, кромка 2 мм,
вырез «домиком» под провод; в горловине трубка Ø44 и 6 рёбрами до Ø40,8 — держат патрон E27.
Абажур: печать вверх ногами — кольцо верха (отверстие Ø46) на столе, складки расходятся конусом 39° до Ø211, высота 61,
по краю зубцы складок 7 мм (как на видео)."""
import math, sys
sys.path.insert(0, '/home/user/-/3_vazy/vaza_kally')
import gen3
FIL = 1.75; AF = math.pi * (FIL / 2) ** 2; CX = CY = 128.0; T = 1

class O:
    def __init__(s): s.b = []; s.e = 0; s.t = 0; s.x = s.y = 0; s.z = 0; s.L = 0
    def layer(s, z): s.b.append(";LAYER:%d" % s.L); s.b.append(";TIME_ELAPSED:%.1f" % s.t); s.b.append("G0 Z%.3f F1200" % z); s.z = z; s.L += 1
    def mv(s, x, y):
        d = math.hypot(x - s.x, y - s.y)
        if d < 0.01: return
        if d > 10:
            s.b.append("G1 E-0.8 F2400"); s.b.append("G0 Z%.3f F1200" % (s.z + 0.4))
            s.b.append("G0 X%.3f Y%.3f F9000" % (x, y)); s.b.append("G0 Z%.3f F1200" % s.z); s.b.append("G1 E0.8 F2400"); s.t += 1.2
        elif d > 2:
            s.b.append("G1 E-0.8 F2400"); s.b.append("G0 X%.3f Y%.3f F9000" % (x, y)); s.b.append("G1 E0.8 F2400"); s.t += 0.4
        else: s.b.append("G0 X%.3f Y%.3f F9000" % (x, y))
        s.t += d / 150; s.x, s.y = x, y
    def ex(s, x, y, w, h, v):
        d = math.hypot(x - s.x, y - s.y)
        if d < 0.01: return
        e = d * w * h / AF * 1.02
        s.b.append("G1 X%.3f Y%.3f E%.5f F%d" % (x, y, e, v * 60)); s.e += e; s.t += d / v; s.x, s.y = x, y
    def run(s, pts, w, h, v):
        if not pts: return
        s.mv(*pts[0])
        for p in pts[1:]: s.ex(p[0], p[1], w, h, v)

def P(r, a): return (CX + r * math.cos(a), CY + r * math.sin(a))
def circle(r, a0=0.0):
    n = max(60, int(2 * math.pi * r / 0.8)); return [P(r, a0 + 2 * math.pi * k / n) for k in range(n + 1)]
def pleat(r, D, N, a0=0.0):
    """Зигзаг-плиссе: наружные вершины на r, внутренние на r-D. Отрезки делим по 0,8 мм (для выреза)."""
    v = [P(r if k % 2 == 0 else r - D, a0 + math.pi * k / N) for k in range(2 * N + 1)]
    out = [v[0]]
    for a, b in zip(v, v[1:]):
        n = max(1, int(math.hypot(b[0] - a[0], b[1] - a[1]) / 0.8))
        out += [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(1, n + 1)]
    return out
def cut(pts, bad):
    runs, cur = [], []
    for p in pts:
        if bad(p):
            if len(cur) > 1: runs.append(cur)
            cur = []
        else: cur.append(p)
    if len(cur) > 1: runs.append(cur)
    return runs

def write(o, out, name):
    tt = int(o.t + 240); g = o.e * AF / 1000 * 1.27
    head = gen3.HEAD.replace(";C5MODE:slow", ";C5MODE:normal").replace("S236", "S225").replace("M140 S85", "M140 S60").replace("M190 S85", "M190 S60").replace("star weave (vaza kally)", name)
    gs = ["0.00"] * 4; gs[T] = "%.2f" % g
    with open(out, "w") as fh:
        fh.write(head.format(hms="%dh %dm %ds" % (tt // 3600, tt % 3600 // 60, tt % 60), slot=T + 1, t=T))
        fh.write("\n".join(o.b) + "\n"); fh.write(gen3.TAIL.format(t=T, g=",".join(gs), gt=g).replace("PETG", "PLA"))
    print("%s: %d ч %d мин, %.1f г, слоёв %d, верх %.2f" % (out, tt // 3600, tt % 3600 // 60, g, o.L, o.z))

from shapely.geometry import Point, LineString, Polygon
from shapely.ops import unary_union
from shapely import affinity
def dno(rin, i):
    disc = Point(CX, CY).buffer(rin, 256).difference(Point(CX, CY).buffer(4.0, 64))
    sl = []
    for k in range(20):
        e = affinity.scale(Point(0, 0).buffer(1, 32), 0.42 * (rin - 14) , 2.0)          # овальная прорезь вдоль радиуса
        e = affinity.translate(e, 9 + 0.5 * (rin - 9), 0)
        sl.append(affinity.translate(affinity.rotate(e, 360 * k / 20 + 9, origin=(0, 0)), CX, CY))
    reg = disc.difference(unary_union(sl)).buffer(-0.28)
    ang = math.radians(45 if i % 2 == 0 else -45); ca, sa = math.cos(ang), math.sin(ang)
    runs = []; j = 0; t = -rin
    while t <= rin:
        a = (CX + t * -sa - 60 * ca, CY + t * ca - 60 * sa); b = (CX + t * -sa + 60 * ca, CY + t * ca + 60 * sa)
        g = LineString([a, b]).intersection(reg)
        segs = [list(q.coords) for q in getattr(g, 'geoms', [g]) if q.geom_type == 'LineString' and q.length > 0.3]
        if j % 2: segs = [q[::-1] for q in segs[::-1]]
        runs += segs; t += 0.55; j += 1
    return runs

# ================= НОЖКА =================
def nozhka():
    o = O(); HS, ZN, R0, R1, N = 240.0, 205.0, 38.5, 25.0, 72; ZR, RR, ZF = 179.0, 17.0, 200.0
    W, H = 0.55, 0.25
    def Rz(z):                                            # конус до края абажура, внутри абажура — расширение под E27
        if z <= ZR: return R0 + (RR - R0) * z / ZR
        if z >= ZF: return R1
        t = (z - ZR) / (ZF - ZR); return RR + (R1 - RR) * t * t * (3 - 2 * t)
    z = 0.3; i = 0
    while z <= HS + 1e-6:
        o.layer(z); h = 0.3 if i == 0 else H
        if i == 2: o.b.append("M106 S255")
        r = Rz(z); D = 0.09 * r; v = 15 if i == 0 else 50
        hw = 4.0 * (1 - z / 14) if z < 14 else 0           # вырез под провод сзади (a = -90°), «домик» 8×14 мм
        def bad(p, hw=hw): return hw > 0 and p[1] < CY and abs(p[0] - CX) < hw + 0.3
        for run in cut(pleat(r, D, N, -math.pi / 2 + math.pi / N), bad): o.run(run, W, h, v)
        if z <= 1.06:                                        # дно с 20 радиальными прорезями (как на видео), Ø8 по центру
            for run in dno(r - D - 0.05, i): o.run(run, W, h, 15 if i == 0 else 30)
        if z <= 2.0 + 1e-6:                                  # кромка низа: кольца снаружи и изнутри складок
            for rr in (r + W / 2 + 0.05, r - D - W / 2 - 0.05):
                for run in cut(circle(rr, -math.pi / 2 + 0.2), bad): o.run(run, W, h, v)
        if z >= HS - 2.0 - 1e-6:                             # кромка верха: кольцо по вершинам складок
            o.run(circle(r + W / 2 + 0.05), W, h, 30)
        if z >= ZN:                                          # трубка гнезда E27 с 6 рёбрами
            rt = R1 - 0.09 * R1 - W / 2 - 0.1; dep = min(1.0, (z - ZN) / 8) * (rt - 20.4 - W / 2)
            n = 360; pts = []
            for k in range(n + 1):
                a = 2 * math.pi * k / n; q = (a * 6 / (2 * math.pi)) % 1.0
                bump = max(0.0, 1 - abs(q - 0.5) / 0.06)       # ребро шириной ~4 мм
                pts.append(P(rt - dep * bump, a))   # ребро: внутренняя грань на Ø40,8
            o.run(pts, W, h, 30)
        z = round(z + H, 4); i += 1
    o.b.append("G1 E-0.8 F2400"); o.b.append("G0 Z%.3f F1200" % (o.z + 10))
    write(o, "Lampa_plisse_nozhka.gcode", "Lampa plisse nozhka")

# ================= АБАЖУР (вверх ногами) =================
def abazhur():
    o = O(); HB, RH, RA, RB, N, ZT = 61.0, 23.0, 30.0, 105.5, 140, 7.0
    W, H = 0.5, 0.2
    def Rz(z): return RA + (RB - RA) * z / HB
    z = 0.25; i = 0
    while z <= HB + 1e-6:
        o.layer(z); h = 0.25 if i == 0 else H
        if i == 2: o.b.append("M106 S255")
        r = Rz(z); D = 0.08 * r; v = 15 if i == 0 else 45
        if z <= 1.25 + 1e-6:                                  # кольцо верха абажура (лежит на столе): отверстие Ø46
            rr = RH + W / 2; rings = []
            while rr < Rz(1.3) + 0.01: rings.append(rr); rr += W * 0.95     # кольцо шире вершин складок над ним
            for k, rr in enumerate(rings if i % 2 == 0 else rings[::-1]): o.run(circle(rr, k * 0.3), W, h, v if i else 15)
            if i < 2: z = round(z + H, 4); i += 1; continue
        a0 = math.pi / N
        if z <= HB - ZT:
            o.run(pleat(r, D, N, a0), W, h, v)
        else:                                                 # зубцы: остаётся наружная часть складки
            qc = min(0.92, (z - (HB - ZT)) / ZT)
            for k in range(N):
                ac = a0 + 2 * math.pi * k / N; dA = math.pi / N
                rc = r - D * (1 - qc)
                pts = [P(rc, ac - dA * (1 - qc)), P(r, ac), P(rc, ac + dA * (1 - qc))]
                o.run(pts, W, h, 30)
        z = round(z + H, 4); i += 1
    o.b.append("G1 E-0.8 F2400"); o.b.append("G0 Z%.3f F1200" % (o.z + 10))
    write(o, "Lampa_plisse_abazhur.gcode", "Lampa plisse abazhur")

if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else "both"
    if what in ("n", "both"): nozhka()
    if what in ("a", "both"): abazhur()
