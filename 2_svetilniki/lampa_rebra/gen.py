"""Лампа «рёбра» из двух деталей. python3 gen.py podst | plafon
Подставка — чёрный PETG, слот 2 (T1): рёбра звёздным плетением, внутри гнездо под мини-патрон E14 (Ø26–30), вырез под провод.
Плафон — медный шёлк PLA, слот 1 (T0): 48 волнистых рёбер, пустой внутри, надевается на поясок подставки; шип-ключ ставит рёбра в линию."""
import math, sys, numpy as np
from shapely.geometry import Point, LineString, Polygon, box
sys.path.insert(0, '/home/user/-/3_vazy/vaza_kally')
from gen3 import Out, HEAD, TAIL, FIL
def geoms(g):
    if g.is_empty: return []
    return [x for x in (g.geoms if hasattr(g, "geoms") else [g]) if not x.is_empty]
PART = sys.argv[1]; SLOT = 1 if PART == 'podst' else 0; TPU = -1
W = 0.45; WS = 0.7; H = 0.3; N = 48; RB = 50.0; TOP = 219.9; COLLAR = 30.0; HW = 0.4; CX = CY = 128.0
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
        kr = RB
        if PART == 'plafon' and i == N - 1: kr = RB - max(0.0, min(1.8, 8.5 - (z - COLLAR)))   # ключ, угол 0
        pts += [(CX + kr * math.cos(a + da / 2), CY + kr * math.sin(a + da / 2))]
    return pts + [pts[0]]
o = Out(); o.tool = SLOT; o.ch = 0
exec('\n'.join(open('/home/user/-/5_chehly/s23_ayat/gen_shit.py').read().split('\n')[163:219]).replace('c = reg.centroid; R = 100;', 'c = reg.centroid; R = 70;'))

def circ(r, z, f, cut=None, w=W):
    l = LineString([(CX + r * math.cos(t), CY + r * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 361)])
    if cut is None: path(list(l.coords), z, f, K(w, H)); return
    for g in geoms(l.difference(cut)):
        if g.length > 0.5: path(list(g.coords), z, f, K(w, H))
def notch(z): return 0.0 if z >= 10.0 else (4.5 if z < 5.5 else 10.0 - z)
RT, RIB, RH = 15.5, 12.7, 5.25          # гнездо: внутри Ø31, рёбра до Ø25,4, отверстие Ø10,5 (провод / ниппель M10)
ZC = 10.5; ZL = ZC + RT - RH + 0.9; ZT = ZL + 16.0; SPT = COLLAR + 7.0      # полка патрона ZL, верх гнезда, верх пояска
SP = [49.075, 48.625, 48.175]
z0 = 0.0 if PART == 'podst' else COLLAR
ZMAX = SPT if PART == 'podst' else TOP - 0.0
prev = None; step = 0.0; zstep = 0; z = 0.3; i = 0
while z + z0 <= max(ZMAX, ZT if PART == 'podst' else 0) + 1e-6:
    zm = z + z0; o.layer(z); o.L = i + 1
    if i == 1: o.b.append("M106 S%d" % (130 if PART == 'podst' else 200))
    f = 600 if i == 0 else (1500 if i < 4 else (2100 if PART == 'podst' else 2700)); k = 1.08 if i == 0 else 1.0
    hw = notch(z) if PART == 'podst' else 0.0
    cut = box(CX - hw, 0, CX + hw, CY) if hw > 0 else None
    if zm <= COLLAR + 1e-6 or PART == 'plafon':
        pts = loop(zm)
        if prev is not None:
            ls = LineString(prev); dm = max(ls.distance(Point(p)) for p in pts)
            if dm > step: step, zstep = dm, z
        prev = pts
        if i == 0:                                              # кайма в 2 нити, снимается руками
            pg = Polygon(pts).buffer(0)
            for d_ in (1.12, 0.68):
                e = LineString(pg.buffer(d_, join_style=1).exterior.coords)
                for g in geoms(e if cut is None else e.difference(cut)): path(list(g.coords), z, f, K(W, H))
        if cut is None: path(pts, z, f, K(WS, H) * k)
        else:
            for g in geoms(LineString(pts).difference(cut)):
                if g.length > 1: path(list(g.coords), z, f, K(WS, H) * k)
    if PART == 'podst':
        if i < 4:                                               # дно 1,2 мм кольцом
            reg = Point(CX, CY).buffer(RB - 0.15, 256).difference(Point(CX, CY).buffer(RT + 1.2, 256))
            if cut is not None: reg = reg.difference(cut)
            ff = 1200 if i == 0 else 2700
            rest = concentric(reg, z, ff, K(W, H), n=2); lines(rest.buffer(-W * 0.3), z, math.radians(45 + 90 * i), ff, K(W, H))
        if COLLAR - 3.0 < z <= COLLAR + 1e-6:                    # опора пояска растёт от стенки внутрь под 45°
            for q in range(5):
                if z - COLLAR + 3.0 >= 0.3 + 0.55 * q: circ(49.6 - 0.4 * q, z, 1500)
        if COLLAR < z <= SPT + 1e-6:                            # поясок, щель под ключ
            gap = box(CX + 40, CY - 3.2, CX + 60, CY + 3.2)
            for r in (SP if z < SPT - 0.5 else [x - 0.25 for x in SP]): circ(r, z, 1500, gap)
        if z <= ZT + 1e-6:
            for m in range(3): circ(RT + W / 2 + m * W, z, 1200 if i == 0 else 2400, cut)
            if ZC < z <= ZL + 1e-6:                             # полка патрона: воронка 45°, сверху плоская
                r = RT - W / 2 + 0.03; rin = max(RH + W / 2, RT - (z - ZC))
                while r >= rin - 0.01: circ(r, z, 900); r -= 0.43
            if z > ZL:                                          # 6 пружинящих рёбер
                for q in range(6):
                    a0 = math.pi / 3 * q; a1 = a0 + 0.30
                    path([(CX + (RT + 0.1) * math.cos(a0), CY + (RT + 0.1) * math.sin(a0)), (CX + RIB * math.cos(a1), CY + RIB * math.sin(a1))], z, 1200, K(W, H))
    z = round(z + H, 3); i += 1
if PART == 'plafon':
    for _ in range(3):
        o.layer(z); o.L = i + 1
        for r in (RB - 0.45, RB, RB + 0.45): circ(r, z, 1500, w=0.5)
        z = round(z + H, 3); i += 1
tt = int(o.t + 300); g = o.e * math.pi * (FIL / 2) ** 2 / 1000 * 1.27
head = HEAD.replace(";C5MODE:slow", ";C5MODE:normal").replace("star weave (vaza kally)", "lamp rebra " + PART)
tail = TAIL
if PART == 'plafon':
    head = head.replace("S236", "S225").replace("M140 S85", "M140 S60").replace("M190 S85", "M190 S60"); tail = TAIL.replace("PETG", "PLA")
OUTF = "Lampa_podstavka_E14_cherny_PETG_slot2.gcode" if PART == 'podst' else "Lampa_plafon_med_PLA_slot1.gcode"
gs = ["0.00"] * 4; gs[SLOT] = "%.2f" % g
with open(OUTF, "w") as fh:
    fh.write(head.format(hms="%dh %dm %ds" % (tt // 3600, tt % 3600 // 60, tt % 60), slot=str(SLOT + 1), t=SLOT))
    fh.write("\n".join(o.b) + "\n"); fh.write(tail.format(t=SLOT, g=",".join(gs), gt=g))
print("%s: %d ч %d мин, %.0f г, высота %.1f, сдвиг %.2f на z=%.1f; полка патрона %.1f" % (OUTF, tt // 3600, tt % 3600 // 60, g, z - H, step, zstep, ZL))
