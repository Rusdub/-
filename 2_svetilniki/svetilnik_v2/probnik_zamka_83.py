"""Пробник замка под плафон 236×236×156 (отверстие Ø102, 3 язычка). Плотная заливка, коричневый (слот 2), слой 0,3."""
import math, sys, numpy as np
from shapely.geometry import Point, Polygon, box, LineString
from shapely.ops import unary_union
from shapely import affinity
sys.path.insert(0, '/home/user/-/3_vazy/vaza_kally')
from gen3 import Out, HEAD, TAIL, FIL
SX = 156 / 124.5; _z, PL_T, RC, RG = np.load('lock2.npy'); PL_T, RC, RG = PL_T * SX, RC * SX, RG * SX   # плафон увеличен ровно ×1,253
W = 0.45; TPU = -1; H = 0.3; SLOT = 1
def K(w, h): return w * h / (0.75 * 0.3)
def geoms(g):
    if g.is_empty: return []
    return [x for x in (g.geoms if hasattr(g, "geoms") else [g]) if not x.is_empty]
C = (128, 128)
def ring(a, b): return Point(C).buffer(b, 256).difference(Point(C).buffer(a, 256))
RI = RG - 1.2; SH = 0.6                                  # внутренний край; площадка 0,9 мм
ENT = unary_union([affinity.rotate(box(C[0] + RG - 0.2, C[1] - 6.5 * SX, C[0] + RC + 3, C[1] + 6.5 * SX), k * 120, origin=C) for k in range(3)])
GT = PL_T + 0.6                                          # высота паза
def region(zc):
    pass
def region(zc):
    if zc < SH: return ring(RI, RC + 3.2)
    z = zc - SH
    if z < GT: return ring(RI, RG)
    ro = min(RC, RG + (z - GT))                          # потолок паза 45°
    return ring(RI, ro).difference(ENT).union(ring(RI, RG))
TOP = SH + GT + (RC - RG) + 0.6
o = Out(); o.tool = SLOT; o.L = 0
exec('\n'.join(open('/home/user/-/5_chehly/s23_ayat/gen_shit.py').read().split('\n')[163:219]).replace('c = reg.centroid; R = 100;', 'c = reg.centroid; R = math.hypot(reg.bounds[2] - reg.bounds[0], reg.bounds[3] - reg.bounds[1]) / 2 + 2;'))
zs = [round(H * (i + 1), 3) for i in range(int(TOP / H + 0.5))]
for i, z in enumerate(zs):
    o.layer(z); o.L = i + 1
    if i == 1: o.b.append("M106 S120")
    R_ = region(z - H / 2); f = 1800 if i == 0 else 5400
    rest = concentric(R_, z, f, K(W, H)); lines(rest.buffer(-W * 0.3), z, math.radians(45 + 90 * i), f, K(W, H))
tt = int(o.t + 120); kk = math.pi * (FIL / 2) ** 2 / 1000 * 1.27; g = o.e * kk
head = HEAD.replace(";C5MODE:slow", ";C5MODE:normal").replace("S236", "S240").replace("M140 S85", "M140 S80").replace("M190 S85", "M190 S80").replace("star weave (vaza kally)", "lock test 83")
out = "Probnik_zamka_83.gcode"
with open(out, "w") as fh:
    fh.write(head.format(hms="%dh %dm %ds" % (tt // 3600, tt % 3600 // 60, tt % 60), slot=str(SLOT + 1), t=SLOT))
    fh.write("\n".join(o.b) + "\n"); fh.write(TAIL.format(t=o.tool, g="%.2f" % g, gt=g))
print("%s: %d мин, %.1f г, высота %.1f, Ø воротника %.1f, паз %.1f мм, заход %.1f мм" % (out, tt // 60, g, zs[-1], 2 * RC, GT, 13 * SX))
