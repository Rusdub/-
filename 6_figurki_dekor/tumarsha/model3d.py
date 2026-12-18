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
TB, CAV, TL = 1.6, 8.0, 2.4        # дно, карман, толщина крышки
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
# крюки сверху на боковых кромках (смотрят к вершине), защёлка снизу по прямой кромке
from shapely.geometry import LineString
HOOKS, SLOTS = [], []
for side in (-1, 1):
    yh = 165.0; ln = LineString([(-10, yh), (260, yh)]).intersection(LIDO.exterior)
    xs = sorted(p.x for p in getattr(ln, 'geoms', [ln])); xe = xs[0] if side < 0 else xs[-1]
    xc = xe + 4.0 * (1 if side < 0 else -1)
    tab = box(xc - 6, yh - 2, xc + 6, yh + 4).intersection(LIDO.buffer(1.6, join_style=2)).difference(LIDO).union(
          box(xc - 6, yh - 2, xc + 6, yh + 4).intersection(LIDO))
    HOOKS.append(tab); SLOTS.append(tab.buffer(0.25, join_style=2).difference(LIDO.buffer(-2)))
xm = (LIDO.bounds[0] + LIDO.bounds[2]) / 2
bot = box(0, ymin - 10, 250, ymin + 1.5)
BEAM = REC.buffer(1.5).difference(REC).intersection(bot).intersection(box(xm - 26, -20, xm + 26, 300))
SLIT = REC.buffer(2.3, join_style=2).difference(REC.buffer(1.5, join_style=2)).intersection(bot).intersection(box(xm - 22, -20, xm + 22, 300))
BUMP = REC.difference(REC.buffer(-0.4)).intersection(bot).intersection(box(xm - 10, -20, xm + 10, 300))
NOTCH = LIDO.difference(LIDO.buffer(-0.55)).intersection(bot).intersection(box(xm - 13, -20, xm + 13, 300))
PRY = box(xm + 30, ymin - 1.4, xm + 40, ymin + 0.3)
# ---- коробка
box_m = ex(BODY, 0, HB) - ex(LOOPH, -1, HB + 1)
box_m = box_m - ex(REC, HB - TL, HB + 1) - ex(CAVP, TB, HB)
for s in SLOTS: box_m = box_m - ex(s, HB - TL - 0.05, HB - TL + 1.45)
box_m = box_m - ex(SLIT, TB + 2, HB + 1)
box_m = box_m + ex(BUMP, HB - TL + 0.75, HB - TL + 1.25)
box_m = box_m - ex(PRY, HB - 1.0, HB + 1)
# ---- крышка (z от 0, потом ставим на место)
lid0 = LIDO
base = ex(lid0, 0, TL)
for h in HOOKS: base = base + ex(h, 0, 1.2)
base = base - ex(NOTCH, 0.6, 1.4)
parts = {'kryshka_cherny': base}
def deco(key, name):
    g = None
for key, name in (('02', 'kryshka_zelenyi'), ('03', 'kryshka_zoloto'), ('04', 'kryshka_svet')):
    import trimesh as T
    sc = T.load(SP + 'm.glb'); m = [v for k, v in sc.geometry.items() if k.startswith(key)][0].copy()
    m.apply_scale(K); v = m.vertices.copy()
    m.vertices = np.c_[v[:, 0], -v[:, 2], v[:, 1] - 8.8 / 1000 * K + TL]
    m.fix_normals()
    parts[name] = mf.Manifold(mf.Mesh(np.asarray(m.vertices, np.float32), np.asarray(m.faces, np.uint32)))
# разделить пересечения: свет > золото > зелёный > чёрный
parts['kryshka_zoloto'] = parts['kryshka_zoloto'] - parts['kryshka_svet']
parts['kryshka_zelenyi'] = parts['kryshka_zelenyi'] - parts['kryshka_svet'] - parts['kryshka_zoloto']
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
print('крюк в пазу:', all(sl.contains(h.difference(LIDO)) for h, sl in zip(HOOKS, SLOTS)), ' вылет крюка за кромку, мм:', [round(h.difference(LIDO).area / 12, 2) for h in HOOKS])
print('стенка за пазами, мм:', [round(BODY.exterior.distance(sl), 2) for sl in SLOTS])
print('стенка за щелью балки, мм:', round(BODY.exterior.distance(SLIT), 2), ' длина щели', round(SLIT.bounds[2] - SLIT.bounds[0], 1))
print('ушко до гнезда, мм:', round(LOOPH.distance(REC), 2))
print('бугорок в канавке: глубина канавки 0.55 > 0.4-0.15 =', 0.55 > 0.25, ' по высоте: канавка 0.6-1.4, бугорок 0.75-1.25')
for n, m in allm.items(): print(n, 'manifold status', m.status(), 'genus', m.genus())
print('всё герметично' if ok else 'ЕСТЬ НЕГЕРМЕТИЧНЫЕ')
