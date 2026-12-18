"""Тумарша 24,5 см: коробка (чёрный PETG) + крышка (чёрный/зелёный/золото/свет PETG).
Замок: 2 крюка внизу крышки входят в пазы стенки; у вершины — упругая балка коробки
с бугорком 0,4 мм входит в канавку на ребре крышки. Ось печати z вверх, лицо вверх."""
import pickle, numpy as np, trimesh, manifold3d as mf
from shapely.geometry import Polygon, box, Point
from shapely.ops import unary_union
from shapely import affinity
SP = '/tmp/claude-0/s/129253375569/scratchpad/tum/'
P = pickle.load(open(SP + 'proj.pkl', 'rb')); K = 245 / 130 * 1000
def big(g): return max(getattr(g, 'geoms', [g]), key=lambda p: p.area)
BODY = Polygon(big(P['01']).exterior)                       # контур с ушком
LOOPH = Polygon(big(P['01']).interiors[0])                  # отверстие ушка
FR = unary_union([P['02'], P['03']]); LIDO = Polygon(big(FR).exterior)
CL = 0.15                          # зазор
TB, CAV, TL = 1.4, 6.0, 2.0        # дно (0,4 + рёбра), карман, крышка
HB = TB + CAV + TL                 # высота коробки 12
LEDGE = 3.0
def ex(poly, z0, z1):
    out = []
    for p in getattr(poly, 'geoms', [poly]):
        if p.area < 0.05: continue
        rings = [np.array(p.exterior.coords)[:-1]] + [np.array(i.coords)[:-1] for i in p.interiors]
        rings = [r if Polygon(r).exterior.is_ccw == (k == 0) else r[::-1] for k, r in enumerate(rings)]
        out.append(mf.CrossSection([r.astype(float) for r in rings]).extrude(z1 - z0).translate([0, 0, z0]))
    m = out[0]
    for o in out[1:]: m = m + o
    return m
def tm(m):
    g = m.to_mesh(); return trimesh.Trimesh(g.vert_properties[:, :3], g.tri_verts)
REC = LIDO.buffer(CL, join_style=2)          # гнездо
CAVP = LIDO.buffer(-LEDGE)                   # карман
ymin = LIDO.bounds[1]
# ЗАМОК: защёлки по бокам. Крышку вдавливают сверху: бугорки на стенках гнезда (0,35 мм, со скосами)
# заскакивают в канавку по всему ребру крышки. Открыть — поддеть в выемке снизу.
from shapely.geometry import LineString
REC = LIDO.buffer(CL, join_style=2); CAVP = LIDO.buffer(-LEDGE)
BUMPS = []
for yh in (45.0, 100.0, 155.0):
    ln = LineString([(-10, yh), (260, yh)]).intersection(LIDO.exterior)
    xs = sorted(p.x for p in getattr(ln, 'geoms', [ln]))
    for xe in (xs[0], xs[-1]):
        BUMPS.append(REC.difference(REC.buffer(-0.35, join_style=2)).intersection(Point(xe, yh).buffer(6)))
xm = (LIDO.bounds[0] + LIDO.bounds[2]) / 2
for xb in (xm - 55, xm + 55):
    BUMPS.append(REC.difference(REC.buffer(-0.35, join_style=2)).intersection(Point(xb, ymin).buffer(6)))
NOTCH = LIDO.difference(LIDO.buffer(-0.55, join_style=2))
PRY = box(xm - 6, ymin - 1.6, xm + 6, ymin + 0.5)
# ---- коробка ПУСТОТЕЛАЯ: стенки 1,0, дно 0,6, внутри сетка рёбер 0/60/120° шагом 10 (как соты/плетение)
SK, WL, RB, PITCH = 0.4, 0.9, 0.9, 14.0
def grid(reg, pitch=PITCH, w=RB):
    if reg.is_empty: return Polygon()
    x0, y0, x1, y1 = reg.bounds; Rr = max(x1 - x0, y1 - y0) + 20; cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; L_ = []
    for ang in (0, 60, 120):
        t = math.radians(ang); ca, sa = math.cos(t), math.sin(t); k = -Rr
        while k <= Rr:
            L_.append(LineString([(cx - Rr * ca - k * sa, cy - Rr * sa + k * ca), (cx + Rr * ca - k * sa, cy + Rr * sa + k * ca)])); k += pitch
    return unary_union(L_).buffer(w / 2, cap_style=2).intersection(reg)
import math
Z1 = BODY.difference(REC).difference(LOOPH); Z2 = REC.difference(CAVP)
I1 = Z1.buffer(-WL).difference(LOOPH.buffer(WL)); I2 = Z2.buffer(-0.9)
box_m = ex(BODY, 0, HB) - ex(LOOPH, -1, HB + 1)
box_m = box_m - ex(REC, HB - TL, HB + 1) - ex(CAVP, TB, HB)
box_m = box_m - ex(I1.difference(grid(I1)), SK, HB - 0.8) - ex(I2.difference(grid(I2)), SK, HB - TL - 0.8)
box_m = box_m - ex(CAVP.buffer(-0.01).difference(grid(CAVP)), SK, TB + 0.01)      # дно кармана: 0,6 + рёбра
for bp in BUMPS:
    box_m = box_m + ex(bp, HB - TL + 0.95, HB - TL + 1.25)
    box_m = box_m + ex(bp.intersection(REC.difference(REC.buffer(-0.2, join_style=2))), HB - TL + 0.8, HB - TL + 1.4)
box_m = box_m - ex(PRY, HB - 1.0, HB + 1)
# ---- крышка плоская: цвета утоплены вровень с верхом; канавка по ребру
LT = 0.8                                                   # крышка: верх 0,8 сплошной, снизу кромка 1,6 и сетка рёбер
LIN = LIDO.buffer(-1.6)
base = ex(LIDO, 0, TL) - ex(LIN.difference(grid(LIN)).difference(P['04'].buffer(0.6)), -0.01, TL - LT) - ex(NOTCH, 0.7, 1.5)
GOLD = P['03'].difference(P['04']); GREEN = P['02'].difference(P['03']).difference(P['04']); GLOW = P['04']
DG, DL = 0.6, 1.6
parts = {}
parts['kryshka_svet'] = ex(GLOW.buffer(0), TL - DL, TL)
parts['kryshka_zoloto'] = ex(GOLD.buffer(0), TL - DG, TL)
parts['kryshka_zelenyi'] = ex(GREEN.buffer(0), TL - DG, TL)
parts['kryshka_cherny'] = base - parts['kryshka_svet'] - parts['kryshka_zoloto'] - parts['kryshka_zelenyi']
COL = {'korobka': (28, 28, 32), 'kryshka_cherny': (28, 28, 32), 'kryshka_zelenyi': (30, 135, 70), 'kryshka_zoloto': (205, 160, 45), 'kryshka_svet': (215, 232, 205)}
sc = trimesh.Scene(); ok = True
allm = {'korobka': box_m, **parts}
for n, m in allm.items():
    t = tm(m); t.merge_vertices(); print(n, 'объём %.1f см3' % (t.volume / 1000), 'герметичен', t.is_watertight, 'габарит', np.round(t.extents, 1))
    ok &= m.status() == mf.Error.NoError
    t.visual.face_colors = list(COL[n]) + [255]; t.export(n + '.stl')
    if n != 'korobka': t.apply_translation([0, 0, HB - TL])
    sc.add_geometry(t, node_name=n)
sc.export('tumarsha_sobrano.glb')
# проверки посадки
lid_all = parts['kryshka_cherny'].translate([0, 0, HB - TL])
inter = tm(box_m ^ lid_all).volume if hasattr(box_m, '__xor__') else None
print('пересечение коробки и крышки, мм3:', round(tm(mf.Manifold.batch_boolean([box_m, lid_all], mf.OpType.Intersect)).volume, 2))
print('защёлок', len(BUMPS), '; бугорок 0,35 - зазор 0,15 = натяг 0,2 мм; канавка 0,55 > 0,35: в закрытом сидит свободно')
print('бугорки в полосе канавки по высоте: канавка 0,7-1,5, бугорок 0,8-1,4')
print('стенка за гнездом мин, мм:', round(BODY.exterior.distance(REC.exterior), 2), ' ушко до гнезда, мм:', round(LOOPH.distance(REC), 2))
print('всё герметично' if ok else 'ЕСТЬ НЕГЕРМЕТИЧНЫЕ')
