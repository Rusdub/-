"""Светильник V2 — плафон «волна»: форма и замок как у зелёного 191. Техника: звёздное плетение с глубокими складками
(до 8 мм, шаг ~6 мм), складки плавно гуляют волной по высоте (сдвиг <= 0,25 мм за слой). Дно 3,9 мм и 3 упора байонета — сплошные
(механика внутри, без них плафон не держится). Один цвет: PLA 225°, стол 60°, слот SLOT."""
import math, sys, numpy as np, trimesh
from shapely.geometry import Polygon, Point, LineString, box
from shapely.ops import unary_union
sys.path.insert(0, '/home/user/-/3_vazy/vaza_kally')
from gen3 import Out, HEAD, TAIL, FIL
SLOT = int(sys.argv[1]) if len(sys.argv) > 1 else 0
W = 0.45; TPU = -1; BAND = 3.0; H = 0.3; WS = 0.75; DEP = 8.0; PITCH = 6.0
def K(w, h): return w * h / (0.75 * 0.3)
P = trimesh.load('plafon_scaled.stl')
SX, SZ = 156 / 124.5, 156 / 124.5   # как напечатан: 191×191×156 (×1,253), отверстие Ø83;                       # размер, который владелец поставил вручную: 236×236×156
P.apply_translation([-128, -128, 0]); P.apply_scale([SX, SX, SZ]); P.apply_translation([128, 128, 0])
HT = P.bounds[1][2]
def sec(z):
    q = P.section([0, 0, 1], [0, 0, z])
    if q is None: return Polygon(), 0
    pl, M = q.to_planar(); polys = []
    for p in pl.polygons_full:
        c = np.c_[np.array(p.exterior.coords), np.zeros(len(p.exterior.coords)), np.ones(len(p.exterior.coords))] @ M.T
        hs = [(np.c_[np.array(h.coords), np.zeros(len(h.coords)), np.ones(len(h.coords))] @ M.T)[:, :2] for h in p.interiors]
        polys.append(Polygon(c[:, :2], hs))
    g = unary_union(polys).buffer(0)
    return g, float(np.hypot(q.vertices[:, 0] - 128, q.vertices[:, 1] - 128).max())
# профиль, с пределом наклона как в приложении (0,14 мм на 0,1 мм высоты)
zs = [round(H * (i + 1), 3) for i in range(int((HT - 0.2) / H))]
prof = np.array([sec(z - H / 2)[1] for z in zs])
for i in range(1, len(prof)): prof[i] = min(prof[i], prof[i - 1] + 0.42)
for i in range(len(prof) - 2, -1, -1): prof[i] = min(prof[i], prof[i + 1] + 0.42)
ZS_, PL_T, RC, RG = np.load('lock2.npy'); PL_T, RC, RG = PL_T * SX, RC * SX, RG * SX   # замок как у напечатанного (×1,253): отверстие Ø83
TABS = unary_union([Polygon([(RG + 0.4, -5.5 * SX), (RC + 6, -5.5 * SX), (RC + 6, 5.5 * SX), (RG + 0.4, 5.5 * SX)]) for _ in range(1)])
from shapely import affinity as _af
TABS = unary_union([_af.translate(_af.rotate(TABS, 60 + 120 * k, origin=(0, 0)), 128, 128) for k in range(3)])
KEY = Point(128, 128).buffer(RC + 0.5, 256).difference(TABS)      # отверстие Ø66 (лампа проходит) + 3 язычка замка
BASE_TOP = PL_T + 0.01; LUG_TOP = BASE_TOP
print('высота %.1f, дно до %.1f, упоры до %.1f, отверстие %.0f мм2, Rmax %.1f' % (HT, BASE_TOP, LUG_TOP, KEY.area, prof.max()))
o = Out(); o.tool = SLOT; o.ch = 0; o.et = [0.0] * 4; o.e0 = 0.0
exec('\n'.join(open('/home/user/-/5_chehly/s23_ayat/gen_shit.py').read().split('\n')[163:219]).replace('c = reg.centroid; R = 100;', 'c = reg.centroid; R = math.hypot(reg.bounds[2] - reg.bounds[0], reg.bounds[3] - reg.bounds[1]) / 2 + 2;'))
def geoms(g):
    if g.is_empty: return []
    return [x for x in (g.geoms if hasattr(g, 'geoms') else [g]) if not x.is_empty]
def fill(reg, z, f, k, ang):
    rest = concentric(reg, z, f, k, n=1); lines(rest.buffer(-W * 0.3), z, ang, f, k)
Rm = prof.max(); N = 2 * max(12, round(math.pi * Rm / PITCH)); SEG = N * 10
for i, z in enumerate(zs):
    o.layer(z); o.L = i + 1
    if i == 1: o.b.append("M106 S200")   # PLA — обдув сильнее
    r0 = prof[i]; zin = z; band = int((zin - 1e-6) / BAND); ph = 0.0
    f = 600 if i == 0 else (1800 if i < 4 else 3300)   # PLA — быстрее, чтобы уложиться в 5 ч
    # опасные места — медленнее: наклон стенки (100 % до 0,5 мм/мм, 50 % от 1,2), 3 слоя над дном, кромка
    sl = max(abs(prof[i] - prof[i - 1]) if i > 0 else 0, abs(prof[min(i + 1, len(prof) - 1)] - prof[i])) / H
    kf = 1.0 if sl <= 0.5 else (0.5 if sl >= 1.2 else 1.0 - 0.5 * (sl - 0.5) / 0.7)
    if BASE_TOP < z <= BASE_TOP + 0.9 + 1e-6: kf = min(kf, 0.5)
    if i > 0: f = int(f * kf)
    if z <= BASE_TOP + 1e-6:
        dno = Point(128, 128).buffer(r0 - DEP - WS * 0.6, 256) if z <= 1.5 + 1e-6 else Point(128, 128).buffer(RC + 4, 256)   # дно 1,5 мм (5 слоёв), толстое только узким кольцом у замка
        fill(dno.difference(KEY), z, 1200 if i == 0 else 3600, K(W, H), math.radians(45 + 90 * i))
    elif z <= LUG_TOP + 1e-6:
        g, _ = sec(z - 0.15)
        lug = unary_union([p for p in geoms(g) if Point(128, 128).distance(p) < 30])
        if not lug.is_empty: fill(lug, z, 3000, K(W, H), math.radians(45 + 90 * i))
    j = len(zs) - 1 - i
    if j < 3:                                   # кромка: 3 слоя гладких колец поверх зубцов, сужаются — скруглённый верх
        m0 = j; nr = int((DEP + WS) / W) + 1
        for m in range(m0, nr - m0):
            rr = prof[len(zs) - 3] - W / 2 - m * W + 0.05    # все 3 слоя кромки на одном радиусе
            pts = [(128 + rr * math.cos(2 * math.pi * k / 720), 128 + rr * math.sin(2 * math.pi * k / 720)) for k in range(721)]
            path(pts, z, 1350, K(W, H))
        continue
    pts = []
    for k in range(SEG + 1):
        u = k / SEG; a = 2 * math.pi * u
        sh = 6.5 * math.sin(2 * math.pi * z / 90 + 3 * a) + 2.5 * math.sin(2 * math.pi * z / 50 - 5 * a + 1.3)   # мм вбок
        qq = N * u + sh / (2 * math.pi * r0 / N); fr = qq - math.floor(qq)
        dd = DEP * (0.62 + 0.38 * math.sin(2 * math.pi * z / 40 + 2 * a + 4 * math.sin(a)))     # глубина складки 5-8 мм
        rr = r0 - WS / 2 - dd * (1 - abs(2 * fr - 1))
        pts.append((128 + rr * math.cos(a), 128 + rr * math.sin(a)))
    path(pts, z, f, K(WS, H))
import re as _re
DY = 4.5                         # сдвиг по Y: иначе приложение не примет (X>206 при Y<14)
o.b = [_re.sub(r'Y(-?[\d.]+)', lambda m_: 'Y%.3f' % (float(m_.group(1)) + DY), l) if l.startswith(('G0', 'G1')) else l for l in o.b]
tt = int(o.t + 300); kk = math.pi * (FIL / 2) ** 2 / 1000 * 1.27; g = o.e * kk
head = HEAD.replace(";C5MODE:slow", ";C5MODE:normal").replace("S236", "S225").replace("M140 S85", "M140 S60").replace("M190 S85", "M190 S60").replace("star weave (vaza kally)", "Svetilnik V2 plafon volna, star weave")
out = "Svetilnik_V2_plafon_191_volna.gcode"
with open(out, "w") as fh:
    fh.write(head.format(hms="%dh %dm %ds" % (tt // 3600, tt % 3600 // 60, tt % 60), slot=str(SLOT + 1), t=SLOT))
    fh.write("\n".join(o.b) + "\n"); fh.write(TAIL.format(t=o.tool, g="%.2f" % g, gt=g).replace("PETG", "PLA"))
print("%s: %d ч %d мин, %.1f г, слоёв %d, зубцов %d" % (out, tt // 3600, tt % 3600 // 60, g, o.L, N))
