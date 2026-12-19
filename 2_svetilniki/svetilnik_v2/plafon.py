"""Светильник V2 — плафон. Техника: звёздное плетение плоскими слоями (как режим 12 приложения: зубцы ~3,9 мм,
полосы через 3 мм со сдвигом на пол-зубца — ромбики, как на фото). Дно 3,9 мм и 3 упора байонета — сплошные
(механика внутри, без них плафон не держится). Один цвет: розовый PETG, слот SLOT."""
import math, sys, numpy as np, trimesh
from shapely.geometry import Polygon, Point, LineString, box
from shapely.ops import unary_union
sys.path.insert(0, '/home/user/-/3_vazy/vaza_kally')
from gen3 import Out, HEAD, TAIL, FIL
SLOT = int(sys.argv[1]) if len(sys.argv) > 1 else 0
W = 0.45; TPU = -1; BAND = 3.0; H = 0.3; WS = 0.75; DEP = 2.2; PITCH = 3.9
def K(w, h): return w * h / (0.75 * 0.3)
s = trimesh.load('Svetilnik-V2-Sborka.glb')
T_, g_ = s.graph['01_Plafon']; P = s.geometry[g_].copy(); P.apply_transform(T_); P.apply_scale(1000)
P.apply_transform(trimesh.transformations.rotation_matrix(math.pi / 2, [1, 0, 0]))   # Y вверх → Z вверх
P.apply_translation([128 - P.bounds[:, 0].mean(), 128 - P.bounds[:, 1].mean(), -P.bounds[0][2]])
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
g2, _ = sec(2.0)
KEY = unary_union([Polygon(h) for p in getattr(g2, 'geoms', [g2]) for h in p.interiors if Polygon(h).area < 3000])   # отверстие с 3 вырезами
BASE_TOP = 3.9
LUGZ = [z for z in zs if z > BASE_TOP and sum(1 for p in getattr(sec(z - 0.15)[0], 'geoms', [sec(z - 0.15)[0]]) if p.area > 1 and Point(128, 128).distance(p) < 30) > 0]
LUG_TOP = max(LUGZ) if LUGZ else BASE_TOP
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
    if i == 1: o.b.append("M106 S120")
    r0 = prof[i]; zin = z; band = int((zin - 1e-6) / BAND); ph = 0.5 * (band & 1)
    if band > 0 and zin - band * BAND < H * 0.99: ph = 0.25
    f = 600 if i == 0 else 1440
    if z <= BASE_TOP + 1e-6:
        fill(Point(128, 128).buffer(r0 - DEP - WS * 0.6, 256).difference(KEY), z, 1200 if i == 0 else 2400, K(W, H), math.radians(45 + 90 * i))
    elif z <= LUG_TOP + 1e-6:
        g, _ = sec(z - 0.15)
        lug = unary_union([p for p in geoms(g) if Point(128, 128).distance(p) < 30])
        if not lug.is_empty: fill(lug, z, 1800, K(W, H), math.radians(45 + 90 * i))
    pts = []
    for k in range(SEG + 1):
        u = k / SEG; a = 2 * math.pi * u; qq = N * u + ph; fr = qq - math.floor(qq)
        rr = r0 - WS / 2 - DEP * (1 - abs(2 * fr - 1))
        pts.append((128 + rr * math.cos(a), 128 + rr * math.sin(a)))
    path(pts, z, f, K(WS, H))
tt = int(o.t + 300); kk = math.pi * (FIL / 2) ** 2 / 1000 * 1.27; g = o.e * kk
head = HEAD.replace(";C5MODE:slow", ";C5MODE:normal").replace("S236", "S240").replace("M140 S85", "M140 S80").replace("M190 S85", "M190 S80").replace("star weave (vaza kally)", "Svetilnik V2 plafon, star weave planar")
out = "Svetilnik_V2_plafon_zvezda.gcode"
with open(out, "w") as fh:
    fh.write(head.format(hms="%dh %dm %ds" % (tt // 3600, tt % 3600 // 60, tt % 60), slot=str(SLOT + 1), t=SLOT))
    fh.write("\n".join(o.b) + "\n"); fh.write(TAIL.format(t=o.tool, g="%.2f" % g, gt=g))
print("%s: %d ч %d мин, %.1f г, слоёв %d, зубцов %d" % (out, tt // 3600, tt % 3600 // 60, g, o.L, N))
