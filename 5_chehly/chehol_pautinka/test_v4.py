"""Чехол Tecno Pova 6 под размер 163 × 72 (полость), снаружи 165,8 × 74,8 × 11,6. Наш способ, без опор:
губка к экрану на столе, спинка сверху. Борта — основа зелёный PETG (слот 3, 0,9 мм), снаружи кожа TPU (слот 2, чёрный) 0,5 мм.
Спинка: паутинка, 2 слоя креста, PETG. Сверху 0,6 мм ровно (без рельефа) — картинка korona_shahmaty.jpg без надписи
в 4 цвета: жёлтый (1), чёрный TPU (2), красный (3), зелёный (4); вокруг картинки — зелёный фон. Основа борта и спинки — зелёный PETG (слот 4)."""
import math, pickle, sys, numpy as np, trimesh
from shapely.geometry import Polygon, LineString, MultiLineString, Point
from shapely.ops import unary_union
D = __file__.rsplit('/', 1)[0]
sys.path.insert(0, D + '/../../3_vazy/vaza_kally')
from gen3 import Out, HEAD, TAIL, FIL
from PIL import Image, ImageFilter
PETG, TPU, GREEN, RED, YEL = 1, 1, 1, 0, 0          # v2: всё TPU зелёный (слот 2), светлое — белый светящийся PETG (слот 1)
SK = lambda z: 0 if 4.0 <= z <= 7.6 else 1         # полоса по бортам — PETG          # основа — зелёный PETG (слот 4), красный — слот 3
TEMP = {0: 240, 1: 230, 2: 240, 3: 240}
W = 0.45
def K(w, h): return w * h / (0.75 * 0.3)

TOPZ = 0
def sec(m, z):
    s = m.section(plane_origin=[0, 0, z], plane_normal=[0, 0, 1])
    if s is None: return Polygon()
    g = Polygon()
    for d in s.discrete:
        if len(d) > 3: g = g.symmetric_difference(Polygon(d[:, :2]).buffer(0))
    return g.buffer(0)
def geoms(g):
    if g.is_empty: return []
    return [x for x in (g.geoms if hasattr(g, 'geoms') else [g]) if not x.is_empty]

o = Out(); o.tool = 1; o.tool0 = 1; o.ch = 0; o.et = [0.0] * 4; o.e0 = 0.0
def tool(t, z):
    if t == o.tool: return
    o.et[o.tool] += o.e - o.e0; o.e0 = o.e
    n = o.ch; px = 182 + (n % 6) * 5.5; py = 70 + (n // 6 % 20) * 5.5          # мусор справа от чехла, внутри стола (не у края)
    o.b.append('G1 E-2 F1800\nG1 Z%.3f F1500\nM104 S%d T%d\nT%d\nM109 S%d T%d' % (z + 3, 180 if o.tool == TPU else 190, o.tool, t, TEMP[t], t))
    o.b.append('G0 X%.3f Y%.3f F9000\nG1 E3.5 F%d\nG1 E2.5 F300\nG4 P500\nG1 E-1.2 F2400\nG0 X%.3f Y%.3f F12000\nG0 X%.3f Y%.3f F12000' %
               (px, py, 400 if t == TPU else 1200, px + 4, py, px - 2, py))
    o.b.append('G1 E1.1 F1800'); o.t += 40; o.x, o.y, o.z = px - 2, py, z + 3; o.tool = t; o.ch += 1

CURS = None
def path(coords, z, f, k):
    c = list(coords)
    if len(c) < 2: return
    d = math.hypot(c[0][0] - o.x, c[0][1] - o.y)
    cross = CURS is not None and d > 0.8 and not LineString([(o.x, o.y), c[0]]).within(CURS.buffer(0.4))
    if d > 15 or cross: o.mv(c[0][0], c[0][1], z)                     # через вырез — с отводом, без нитей
    else:                                                    # короткий переезд по слою — без подъёма
        o.b.append("G0 X%.3f Y%.3f F12000" % (c[0][0], c[0][1])); o.t += d / 200 + 0.05; o.x, o.y = c[0][0], c[0][1]
    for x, y in c[1:]: o.ex(x, y, z, f, k)
def rings(g, z, f, k):
    for p in geoms(g):
        if p.geom_type != 'Polygon': continue
        path(p.exterior.coords, z, f, k)
        for h in p.interiors: path(h.coords, z, f, k)
def concentric(reg, z, f, k):
    d = W / 2
    while True:
        g = reg.buffer(-d, join_style=1)
        if g.is_empty or g.area < 0.3: break
        rings(g, z, f, k); d += W * 0.95
def lines(reg, z, ang, f, k, colour=None, step=W):
    """нити под углом ang; colour(x,y) -> bool режет нить на куски своего цвета"""
    if reg.is_empty: return
    ca, sa = math.cos(ang), math.sin(ang); c = reg.centroid; R = 110; t = -R; n = 0
    while t <= R:
        a = (c.x - R * ca - t * sa, c.y - R * sa + t * ca); b = (c.x + R * ca - t * sa, c.y + R * sa + t * ca)
        fr = [list(g.coords) for g in geoms(reg.intersection(LineString([a, b]))) if g.geom_type == 'LineString' and g.length >= 0.5]
        if fr:
            proj = lambda p: (p[0] - a[0]) * ca + (p[1] - a[1]) * sa
            fr = [f if proj(f[0]) <= proj(f[-1]) else f[::-1] for f in fr]; fr.sort(key=lambda f: proj(f[0]))
            if n % 2: fr = [f[::-1] for f in fr[::-1]]         # змейкой: соседние нити без длинных переездов
            for p in fr:
                if colour is None: path(p, z, f, k); continue
                (x0, y0), (x1, y1) = p[0], p[-1]; Lg = math.hypot(x1 - x0, y1 - y0); m = max(2, int(Lg / 0.25)); run = []
                for i in range(m + 1):
                    x = x0 + (x1 - x0) * i / m; y = y0 + (y1 - y0) * i / m
                    if colour(x, y): run.append((x, y))
                    else:
                        if len(run) > 1: path(run, z, f, k)
                        run = []
                if len(run) > 1: path(run, z, f, k)
            n += 1
        t += step
def web(N, P, z, k):
    """паутинка: фронт от опоры P внутрь области N, шаг 0,4 — каждая нить наполовину на предыдущей"""
    d = 0.25
    while d < 60:
        G = P.buffer(d, join_style=1)
        if N.difference(G.buffer(0.2)).area < 0.3: break
        f = 360 if d < 4 else (480 if d < 10 else 720)
        cut = G.boundary.intersection(N)
        for g in geoms(cut):
            for q in (g.geoms if hasattr(g, 'geoms') else [g]):
                if q.geom_type == 'LineString' and q.length > 0.4: path(q.coords, z, f, k)
        d += 0.4

def twill(x, y):                                   # карбон-саржа 2×2, клетка 2 мм под 45°
    u = (x + y) / 1.4142; v = (x - y) / 1.4142
    return (math.floor(u / 3.0) + math.floor(v / 6.0)) % 2 == 0


# ===== ТЕСТ v4 (~30 мин): кусок чехла 30×30 — губка на столе, борт TPU с вырезом (скос 45°) и полосой света «замком»,
# паутинка PETG слот 4 с «гвоздиками», шахматка 2×2 (белые — свет слот 1, чёрные — TPU) и полые купола TPU =====
from shapely.geometry import box
GL, TP, WB = 0, 1, 3
C = 128.0
def rbox(w, l, r): return box(C - w / 2 + r, C - l / 2 + r, C + w / 2 - r, C + l / 2 - r).buffer(r, resolution=12)
O = rbox(30.4, 30.4, 4); CAV = rbox(27.2, 27.2, 3.2); LIP = rbox(24, 24, 2)
HW = 3.0; BACK = 1.7; TOP = HW + BACK
SLOT = box(C + 11, C - 5, C + 18, C + 5)                               # вырез в правом борту, z 1,0–2,4 (как под кнопки)
zs = [0.25]
while zs[-1] + 0.2 <= TOP + 0.01: zs.append(round(zs[-1] + 0.2, 3))
SL = []
for z in zs:
    zm = z - 0.1
    if zm < 0.7: S = O.difference(LIP)
    elif zm < HW: S = O.difference(CAV)
    else: S = O
    if 1.0 <= zm <= 2.4: S = S.difference(SLOT)
    SL.append(S.buffer(0))
for i in range(len(SL) - 2, -1, -1):                                  # скос 45° над вырезом
    if zs[i] > HW: continue
    SL[i] = SL[i].union(SL[i + 1].buffer(-0.2, join_style=2).intersection(O).difference(CAV.buffer(0.05))).buffer(0)
STRAIGHT = unary_union([box(C - 30, C - 8, C + 30, C + 8), box(C - 8, C - 30, C + 8, C + 30)])
CELL = 11.7; bx0 = C - CELL; by0 = C - CELL
WHITE = []; DOMES = []
for r in range(2):
    for c in range(2):
        x0 = bx0 + c * CELL; y0 = by0 + r * CELL
        if (r + c) % 2 == 0: WHITE.append(box(x0 + 0.5, y0 + 0.5, x0 + CELL - 0.5, y0 + CELL - 0.5))
        else: DOMES.append((x0 + CELL / 2, y0 + CELL / 2))
WHITE = unary_union(WHITE)
RD = CELL / 2 - 0.9; HD = 2.6; RS = (RD * RD + HD * HD) / (2 * HD)
DOT = unary_union([Point(x, y).buffer(0.7, 12) for x, y in DOMES])
o.tool = TP; o.tool0 = TP
prev = Polygon(); webreg = Polygon(); wl = 0; L = 0
for i, z in enumerate(zs):
    h = 0.25 if i == 0 else 0.2
    o.layer(z); k = K(W, h) * (1.1 if i == 0 else 1.0)
    fT = 900 if i == 0 else 1300; fTi = 900 if i == 0 else 1500; fP = 900 if i == 0 else 1800
    if i == 1: o.b.append("M106 S110")
    S = SL[i]; CURS = S
    N = S.difference(prev.buffer(0.35)).buffer(-0.3).buffer(0.3) if not prev.is_empty else Polygon()
    if N.area > 200 and wl == 0: webreg = N; wl = 1
    if wl == 1:
        tool(TP, z); concentric(S.difference(webreg), z, fT, k)
        tool(WB, z); o.b.append("M106 S255"); web(webreg, prev, z, k); o.b.append("M106 S110")
        wl = 2; prev = S; L += 1; continue
    if wl == 2:
        tool(TP, z); concentric(S.difference(webreg), z, fT, k)
        for d in geoms(DOT): rings(d.buffer(-0.2), z, 900, k)
        tool(WB, z); lines(webreg.difference(DOT.buffer(0.25)), z, math.pi / 2, 2400, K(0.5, h), step=0.5)
        wl = 3; prev = S; L += 1; continue
    if wl == 3:
        Wt = S.intersection(WHITE).buffer(0); Tg = S.difference(WHITE.buffer(0.02)).buffer(0)
        ang = math.pi / 4 * (1 if L % 2 else -1)
        for t in ([o.tool, GL if o.tool == TP else TP] if o.tool in (GL, TP) else [TP, GL]):
            if t == GL and Wt.area > 0.2:
                tool(GL, z); rings(Wt.buffer(-0.22, join_style=2), z, fP, K(0.45, h)); lines(Wt.buffer(-0.5, join_style=2), z, ang, 2400, k)
            if t == TP and Tg.area > 0.2:
                tool(TP, z); rings(Tg.buffer(-0.25, join_style=1), z, fT, k); lines(Tg.buffer(-0.6, join_style=1), z, -ang, fTi, k)
        prev = S; L += 1; continue
    ST = Polygon()
    if 1.25 <= z <= 1.85:                                             # полоса светом «замком»: 0,5 / 1,0 мм вглубь через слой
        dep = 1.0 if L % 2 else 0.5
        ST = S.difference(O.buffer(-dep, join_style=1)).intersection(STRAIGHT).buffer(0)
    core = S.difference(ST).buffer(0)
    for t in ([o.tool, TP if o.tool == GL else GL] if o.tool in (GL, TP) else [TP, GL]):
        if t == GL and ST.area > 0.3:
            tool(GL, z)
            for p in geoms(ST):
                if p.geom_type != 'Polygon' or p.area < 0.3: continue
                q = p.buffer(-0.22, join_style=1)
                path((q.exterior.coords if (not q.is_empty and q.geom_type == 'Polygon') else p.exterior.coords), z, fP, K(0.45, h))
        if t == TP: tool(TP, z); concentric(core, z, fT, k)
    prev = S; L += 1
ztop = zs[-1]; z = ztop
while True:
    z = round(z + 0.2, 3); t_ = z - ztop
    if t_ > HD - 0.05: break
    r = math.sqrt(max(0, RS * RS - (t_ + RS - HD) ** 2))
    o.layer(z); tool(TP, z); CURS = None
    for x, y in DOMES:
        P = Point(x, y).buffer(r, 48)
        if r > 1.6: rings(P.buffer(-0.25), z, 900, K(W, 0.2)); rings(P.buffer(-0.68), z, 900, K(W, 0.2))
        else: concentric(P, z, 600, K(W, 0.2))
o.et[o.tool] += o.e - o.e0
t = int(o.t + 240); kk = math.pi * (FIL / 2) ** 2 / 1000 * 1.24; g = (o.e + 6 * o.ch) * kk
gs = ",".join("%.2f" % (e * kk) for e in o.et)
head_ = HEAD.replace("M140 S85", "M140 S55").replace("M190 S85", "M190 S55").replace("star weave (vaza kally)", "TEST Pova6 v4 piece 30x30")
out = D + "/TEST_v4_kusok_chehla_30x30.gcode"
with open(out, "w") as fh:
    fh.write(head_.format(hms="%dh %dm %ds" % (t // 3600, t % 3600 // 60, t % 60), slot="1,2,4", t=1).replace("S236 T1", "S230 T1"))
    fh.write("M104 S225 T0\nM104 S225 T3\n")
    fh.write("\n".join(o.b) + "\n"); fh.write(TAIL.format(t=o.tool, g=gs, gt=g).replace("PETG;PETG;PETG;PETG", "PETG;TPU;PETG;PETG"))
print("%s: %d ч %d мин, %.1f г (%s), смен %d" % (out, t // 3600, t % 3600 // 60, g, gs, o.ch))
