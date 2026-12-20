"""Тумарша двусторонняя: две половинки на защёлках + подставка. Масштаб 0,97 (влезает на стол).
Сборка: z=0 — лицо спинки, z=T — лицо передней половинки. Обе половинки печатаются лицом вниз."""
import math, pickle, sys, numpy as np, trimesh, manifold3d as mf
from shapely.geometry import Polygon, Point, LineString, box
from shapely.ops import unary_union
from shapely import affinity
sys.path.insert(0, '.'); import head
SP = '/tmp/claude-0/s/129253375569/scratchpad/tum/'
P0 = pickle.load(open(SP + 'proj.pkl', 'rb'))
def big(g): return max(getattr(g, 'geoms', [g]), key=lambda p: p.area)
FR0 = unary_union([P0['02'], P0['03']]); L0 = Polygon(big(FR0).exterior)
CX = L0.centroid.x; S = 1.0
sc = lambda g: affinity.scale(g, S, S, origin=(CX, 0))
P = {k: sc(v).buffer(0) for k, v in P0.items()}
LID = sc(L0); YT = LID.bounds[3]
# петля для подвеса: встроенный полукруг на вершине, чёрный (цвет борта)
_yc = YT + 5.0; _loop = Point(CX, _yc).buffer(8.0, 96).intersection(box(CX - 20, _yc - 3.0, CX + 20, _yc + 20))
H = {'all': _loop, 'hole': Point(CX, _yc).buffer(3.2, 64), 'moon': Polygon(), 'star': Polygon(), 'green': Polygon()}
H = {k: sc(affinity.translate(v, 0, 0)) if False else v for k, v in H.items()}
OUT = unary_union([LID.buffer(3.0), H['all']]).buffer(2.5, join_style=1).buffer(-2.5, join_style=1).difference(H['hole'])
OUT = Polygon(OUT.exterior, [i for i in OUT.interiors])                 # отверстие звезды остаётся
T, PL, ZC = 8.0, 1.4, 4.0                  # толщина, пластина, плоскость стыка
SKIN, RB, PITCH = 0.6, 0.9, 16.0
RIM = 2.6
POCKET = OUT.buffer(-RIM).intersection(LID.buffer(0.8))
HZ = Polygon()                                                       # (луны/звезды нет)                 # карман только в треугольнике
def ex(poly, z0, z1):
    out = []
    for p in getattr(poly, 'geoms', [poly]):
        if p.geom_type != 'Polygon' or p.area < 0.05: continue
        rings = [np.array(p.exterior.coords)[:-1]] + [np.array(i.coords)[:-1] for i in p.interiors]
        rings = [r if Polygon(r).exterior.is_ccw == (k == 0) else r[::-1] for k, r in enumerate(rings)]
        out.append(mf.CrossSection([r.astype(float) for r in rings]).extrude(z1 - z0).translate([0, 0, z0]))
    if not out: return mf.Manifold()
    m = out[0]
    for o in out[1:]: m = m + o
    return m
def tm(m):
    g = m.to_mesh(); return trimesh.Trimesh(g.vert_properties[:, :3], g.tri_verts)
def grid(reg):
    if reg.is_empty: return Polygon()
    x0, y0, x1, y1 = reg.bounds; R = max(x1 - x0, y1 - y0) + 20; cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; L_ = []
    for ang in (0, 60, 120):
        t = math.radians(ang); ca, sa = math.cos(t), math.sin(t); k = -R
        while k <= R:
            L_.append(LineString([(cx - R * ca - k * sa, cy - R * sa + k * ca), (cx + R * ca - k * sa, cy + R * sa + k * ca)])); k += PITCH
    return unary_union(L_).buffer(RB / 2, cap_style=2).intersection(reg)
mir = lambda g: affinity.scale(g, -1, 1, origin=(CX, 0))
# --- рисунок лица (для спинки — зеркально, чтобы надпись читалась сзади)
def decor(m):
    f = (lambda g: mir(g).intersection(LID.buffer(-0.2))) if m else (lambda g: g)
    glow = f(P['04']); gold = f(P['03']).difference(glow); green = f(P['02']).difference(f(P['03'])).difference(glow)
    pad = glow                                   # буквы на 2,4 мм вглубь (без отдельной подложки — не висит над карманом)
    gold = gold.union(H['moon'].difference(H['moon'].buffer(-1.6))).union(H['star'].difference(H['star'].buffer(-1.2)).difference(H['hole'].buffer(0.01)))
    green = green.union(H['green'])
    glow_h = H['star'].buffer(-1.2).difference(H['hole'].buffer(0.6))
    return glow, pad, gold.difference(glow_h), green, glow_h
# --- замок по всему контуру: у передней половинки гребень вниз, у спинки паз; 10 бугорков-защёлок
TG = OUT.buffer(-0.95).difference(OUT.buffer(-1.75))          # гребень 0,8
GR = OUT.buffer(-0.6).difference(OUT.buffer(-2.1))            # паз под гребень: зазор ~0,35 с каждой стороны (старый 0,1 не заходил)
TGH = 1.4
pts = [OUT.exterior.interpolate(i / 10, normalized=True) for i in range(10)]
SNAP = [Point(p.x, p.y).buffer(3.5).intersection(OUT.buffer(-0.7).difference(OUT.buffer(-0.96))) for p in pts]   # бугорок 0,25 наружу на гребне
SNAPH = [Point(p.x, p.y).buffer(4.0).intersection(OUT.buffer(-0.45).difference(OUT.buffer(-0.85))) for p in pts]  # ямка в стенке паза
def half(front):
    glow, pad, gold, green, glow_h = decor(not front)
    if front: zf, sgn = T, -1          # лицо сверху, внутрь — вниз
    else: zf, sgn = 0.0, 1
    Z = lambda a, b: (zf + sgn * a, zf + sgn * b) if sgn > 0 else (zf + sgn * b, zf + sgn * a)
    body = ex(OUT, *Z(0, ZC if not front else T - ZC))
    body = body - ex(POCKET, *Z(PL, 99))                                   # карман
    body = body - ex(POCKET.buffer(-0.01).difference(grid(POCKET)).difference(unary_union([glow, pad]).buffer(0.6)), *Z(SKIN, PL))  # рёбра под кожей
    if front:
        body = body + ex(TG, T - ZC - TGH, T - ZC)
        for s in SNAP: body = body + ex(s, T - ZC - TGH + 0.35, T - ZC - TGH + 0.85)
    else:
        body = body - ex(GR, ZC - TGH - 0.2, ZC + 0.1)
        for s in SNAPH: body = body - ex(s, ZC - TGH + 0.25, ZC - TGH + 0.95)
    body = body - ex(H['hole'], -1, T + 1)
    cG = ex(glow, *Z(0, 2.0)) + ex(pad, *Z(2.0, 2.4)) + ex(glow_h, *Z(0, PL))
    cY = ex(gold, *Z(0, SKIN)); cN = ex(green, *Z(0, SKIN))
    body = body + ex(glow, *Z(PL, 2.0)) + ex(pad, *Z(2.0, 2.4))
    black = body - cG - cY - cN
    hz = ex(HZ, -1, T + 1)
    hzg = mf.Manifold.batch_boolean([black + cY + cN, hz], mf.OpType.Intersect)
    cG = cG + hzg; black = black - hz; cY = cY - hz; cN = cN - hz
    return {'cherny': black, 'svet': cG, 'zoloto': cY - cG, 'zelenyi': cN - cG - cY}
# --- подставка: опора с пазом под низ тумарши, ножки вперёд-назад
yb = OUT.bounds[1]
def stand():
    """две лапки с пазом, соединены планкой; паз чуть уже толщины — держит плотно"""
    m = mf.Manifold()
    for dx in (-42, 42):
        foot = box(CX + dx - 11, -30, CX + dx + 11, 30).buffer(3, join_style=1)
        m = m + ex(foot.difference(foot.buffer(-2.2)).union(grid(foot.buffer(-1.5))), 0, 2.4)
        blk = box(CX + dx - 14, -T / 2 - 2.4, CX + dx + 14, T / 2 + 2.4)
        m = m + ex(blk, 0, 12) - ex(box(CX + dx - 15, -T / 2 + 0.1, CX + dx + 15, T / 2 - 0.1), 2.4, 13)
    m = m + ex(box(CX - 42, -3, CX + 42, 3), 0, 2.4)
    return m
COL = {'cherny': (35, 35, 40), 'svet': (215, 232, 205), 'zoloto': (215, 170, 50), 'zelenyi': (30, 135, 70)}
sc3 = trimesh.Scene(); ok = True; tot = 0
F = half(True); B = half(False)
for nm, parts in (('lico', F), ('spinka', B)):
    for c, m in parts.items():
        t = tm(m); st = m.status() == mf.Error.NoError; ok &= st; v = t.volume / 1000; tot += v
        print('%-7s %-8s %5.1f см3 ~%4.1f г  ok=%s' % (nm, c, v, v * 1.27, st))
        t.visual.face_colors = list(COL[c]) + [255]; t.export('%s_%s.stl' % (nm, c)); sc3.add_geometry(t, node_name='%s_%s' % (nm, c))
stm = stand(); t = tm(stm); print('podstavka cherny %5.1f см3 ~%4.1f г' % (t.volume / 1000, t.volume / 1000 * 1.27)); tot += t.volume / 1000
t.export('podstavka.stl')
st_t = t.copy(); Mx = np.eye(4); Mx[:3, :3] = [[1, 0, 0], [0, 0, 1], [0, -1, 0]]; Mx[:3, 3] = [0, yb - 2.4, T / 2]; st_t.apply_transform(Mx)
st_t.visual.face_colors = list(COL['cherny']) + [255]; sc3.add_geometry(st_t, node_name='podstavka')
sc3.export('tumarsha_v2_sobrano.glb')
FA = F['cherny'] + F['svet'] + F['zoloto'] + F['zelenyi']; BA = B['cherny'] + B['svet'] + B['zoloto'] + B['zelenyi']
print('пересечение половинок, мм3:', round(tm(mf.Manifold.batch_boolean([FA, BA], mf.OpType.Intersect)).volume, 2), '(бугорки защёлок дают натяг)')
print('габарит', np.round(np.array(OUT.bounds), 1), 'ширина %.1f высота %.1f' % (OUT.bounds[2] - OUT.bounds[0], OUT.bounds[3] - OUT.bounds[1]))
print('всего ~%.0f г' % (tot * 1.27), 'всё ok' if ok else 'ОШИБКА СЕТКИ')
