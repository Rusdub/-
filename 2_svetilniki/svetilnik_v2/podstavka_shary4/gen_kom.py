"""Подставка «гроздь шаров» (вариант 3): 2 яруса по 4 шара, между ярусами розовый пояс, сверху воротник под замок.
Стенка — звёздное плетение по контуру шаров (коричневый PETG, слот 2), пояс — розовый PETG (слот 1).
Низ/верх шаров — конусы 45° (иначе плетение висит). Внутри общий цилиндр (ядро), чтобы контур был цельным."""
import math, sys, numpy as np
from shapely.geometry import Point, LineString, Polygon, box
from shapely.ops import unary_union
from shapely import affinity
sys.path.insert(0, '/home/user/-/3_vazy/vaza_kally')
from gen3 import Out, HEAD, TAIL, FIL
PINK, BROWN = 0, 1
W = 0.45; WS = 0.75; H = 0.3; PITCH, DEPTH, BAND = 3.9, 2.2, 3.0
def K(w, h): return w * h / (0.75 * 0.3)
CX, CY = 128.0, 128.0
RB, DB = 45.0, 45.0                       # радиус шара, расстояние центра шара от оси
TIERS = [(45.0, 0.0), (135.0, 0.0)]       # (z центра, поворот яруса, град)
ZW = 90.0                                 # талия между ярусами
RING = (84.0, 96.0)
ZN0, ZN1, ZTOP = 168.0, 196.0, 201.0      # воротник: от верха шаров до 196, губа до 201
RN, RLIP = 47.0, 52.5
def ball_r(z, zc):                        # шар с конусами 45° сверху и снизу
    dz = abs(z - zc); a = RB / math.sqrt(2)
    if dz <= a: return math.sqrt(RB * RB - dz * dz)
    return a - (dz - a)
def core_r(z):
    if z < ZN0 - 20: return 32.0
    return 32.0 + (z - (ZN0 - 20))        # ядро расширяется 45° к воротнику
def section(z):
    parts = [Point(CX, CY).buffer(min(core_r(z), RN if z < ZN1 else RLIP), 128)]
    for zc, rot in TIERS:
        r = ball_r(z, zc)
        if r > 0.5:
            for k in range(4):
                a = math.radians(rot + 90 * k + 45)
                parts.append(Point(CX + DB * math.cos(a), CY + DB * math.sin(a)).buffer(r, 128))
    if z >= ZN0:
        rr = RN if z < ZN1 else min(RLIP, RN + (z - ZN1))
        parts.append(Point(CX, CY).buffer(rr, 256))
    S = unary_union(parts).buffer(4, join_style=1).buffer(-4, join_style=1)   # скруглить впадины между шарами
    if S.geom_type != 'Polygon': S = max(S.geoms, key=lambda g: g.area)
    return Polygon(S.exterior)
def resample(ring, step):
    L = ring.length; n = max(16, int(L / step)); return np.array([ring.interpolate(L * i / n).coords[0] for i in range(n)])
def star_poly(P, band):
    ring = LineString(list(P.exterior.coords)); L = ring.length; N = max(8, round(L / PITCH))
    Q = resample(ring, PITCH / 16); n = len(Q)
    if Polygon(Q).exterior.is_ccw is False: Q = Q[::-1]
    T = np.roll(Q, -1, 0) - np.roll(Q, 1, 0); T /= np.linalg.norm(T, axis=1)[:, None]
    Nin = np.c_[-T[:, 1], T[:, 0]]                   # для ccw внутрь — влево
    u = np.arange(n) / n * N + 0.5 * (band % 2); q = u - np.floor(u); d = DEPTH * (1 - np.abs(2 * q - 1)) + WS / 2
    R = Q + Nin * d[:, None]; return np.vstack([R, R[:1]])
o = Out(); o.tool = BROWN; o.ch = 0
def tool(t, z):
    if t == o.tool: return
    n = o.ch; px = 224 + (n % 5) * 5.5; py = 28
    o.b.append('G1 E-2 F1800\nG1 Z%.3f F1500\nM104 S200 T%d\nT%d\nM109 S240 T%d' % (z + 3, o.tool, t, t))
    o.b.append('G0 X%.3f Y%.3f F9000\nG1 E4.0 F1200\nG1 E3.0 F300\nG4 P500\nG1 E-1.2 F2400\nG0 X%.3f Y%.3f F12000\nG0 X%.3f Y%.3f F12000' % (px, py, px + 4, py, px - 2, py))
    o.b.append('G1 E1.1 F1800'); o.t += 45; o.x, o.y, o.z = px - 2, py, z + 3; o.tool = t; o.ch += 1
def draw(pts, z, f, k, cut=None):
    ls = LineString(pts); g = ls if cut is None else ls.difference(cut)
    for q in getattr(g, 'geoms', [g]):
        if q.is_empty or q.length < 0.5: continue
        c = list(q.coords)
        if math.hypot(c[0][0] - o.x, c[0][1] - o.y) > 2: o.mv(c[0][0], c[0][1], z)
        for x, y in c[1:]: o.ex(x, y, z, f, k)
def notch_hw(zc):
    if zc >= 9.0: return 0.0
    return 5.0 if zc < 4.0 else max(0.0, 5.0 - (zc - 4.0))
zs = [round(H * (i + 1), 3) for i in range(int(ZTOP / H))]
prev = None; maxjump = 0
for i, z in enumerate(zs):
    o.layer(z); o.L = i + 1
    if i == 1: o.b.append("M106 S120")
    zc = z - H / 2; S = section(zc); band = int(zc // BAND)
    if prev is not None:      # не круче 45°: не выходить дальше H от прошлого слоя и не отступать больше H внутрь
        S = S.intersection(prev.buffer(H * 0.97, 64)).union(prev.buffer(-H * 0.97, 64))
        S = S.buffer(0.05).buffer(-0.05)
        if S.geom_type != 'Polygon': S = max(S.geoms, key=lambda g: g.area)
        S = Polygon(S.exterior).simplify(0.03)
        maxjump = max(maxjump, S.hausdorff_distance(prev) / H)
    prev = S
    tool(PINK if RING[0] <= zc < RING[1] else BROWN, z)
    hw = notch_hw(zc); cut = None
    if hw > 0.2:   # вырез под провод сзади (−Y), между шарами
        cut = box(CX - hw, 0, CX + hw, CY)
    fw = 600 if i == 0 else 1440
    draw(star_poly(S, band), z, fw, K(WS, H), cut)
    inner = S.buffer(-(DEPTH + WS * 0.5 + W * 0.45), join_style=1)
    for g in getattr(inner, 'geoms', [inner]):
        if not g.is_empty: draw(list(g.exterior.coords), z, 900 if i == 0 else 2400, K(W, H), cut)
    if cut is not None:
        for s_ in (-1, 1):
            xx = CX + s_ * (hw + W / 2); seg = LineString([(xx, CY - 120), (xx, CY)]).intersection(S.difference(inner))
            for q in getattr(seg, 'geoms', [seg]):
                if not q.is_empty and q.length > 0.3: draw(list(q.coords), z, 1200, K(W, H))
print('макс. сдвиг контура за слой %.2f (1.0 = 45°)' % maxjump)
tt = int(o.t + 240); kk = math.pi * (FIL / 2) ** 2 / 1000 * 1.27; g = o.e * kk
head = HEAD.replace(";C5MODE:slow", ";C5MODE:normal").replace("S236", "S240").replace("M140 S85", "M140 S80").replace("M190 S85", "M190 S80").replace("star weave (vaza kally)", "Svetilnik V2 stand grozd")
head = head.replace("M104 S240 T{t}", "M104 S240 T{t}\nM104 S200 T0")
out = "Podstavka_grozd_bez_zamka.gcode"
with open(out, "w") as fh:
    fh.write(head.format(hms="%dh %dm %ds" % (tt // 3600, tt % 3600 // 60, tt % 60), slot="1,2", t=BROWN))
    fh.write("\n".join(o.b) + "\n"); fh.write(TAIL.format(t=o.tool, g="%.2f" % g, gt=g).replace("M140 S0", "M104 S0 T0\nM104 S0 T1\nM140 S0"))
print("%s: %d ч %d мин, %.1f г, высота %.1f, слоёв %d, смен %d" % (out, tt // 3600, tt % 3600 // 60, g, ZTOP, o.L, o.ch))
