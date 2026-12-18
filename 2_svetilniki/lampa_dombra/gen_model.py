"""Лампа «Домбра» по картинке владельца: модель для сохранения (не для печати).
Сборная: опора в середине, на неё сверху надеваются коричневый конус и две кремовые накидки;
абажур отдельно; домбра — накладка спереди. Единицы — мм, Z вверх, лицевая сторона — к -Y.
Выход: lampa_dombra.glb (всё в цвете, собрано) и STL каждой детали."""
import math, numpy as np, trimesh
from trimesh.creation import cylinder
from shapely.geometry import Polygon, Point
from shapely.ops import unary_union

D = __file__.rsplit('/', 1)[0]
CREAM = [236, 222, 196, 255]; BROWN = [150, 98, 52, 255]; DARK = [96, 60, 32, 255]
NT = 256                                    # точек по кругу


def oct_r(th, rc):
    """радиус восьмигранника (вершина спереди) по углу th от направления вперёд"""
    a = (th + math.pi / 8) % (math.pi / 4) - math.pi / 8
    return rc * math.cos(math.pi / 8) / np.cos(a)


def xy(th, r): return np.stack([r * np.sin(th), -r * np.cos(th)], -1)


def shell(ths, zlo, zhi, R, t, closed, nz=60):
    """оболочка толщиной t: внешняя поверхность R(th,z), внутренняя R-t; по высоте от zlo(th) до zhi(th)"""
    n = len(ths); V = []; F = []
    for side, dr in ((0, 0.0), (1, -t)):
        for i, th in enumerate(ths):
            for j in range(nz):
                u = j / (nz - 1); z = zlo(th) + (zhi(th) - zlo(th)) * u
                p = xy(th, R(th, z) + dr); V.append([p[0], p[1], z])
    def idx(s, i, j): return s * n * nz + i * nz + j
    ni = n if closed else n - 1
    for i in range(ni):
        i2 = (i + 1) % n
        for j in range(nz - 1):
            a, b, c, d = idx(0, i, j), idx(0, i2, j), idx(0, i2, j + 1), idx(0, i, j + 1)
            F += [[a, b, c], [a, c, d]]
            a, b, c, d = idx(1, i, j), idx(1, i2, j), idx(1, i2, j + 1), idx(1, i, j + 1)
            F += [[a, c, b], [a, d, c]]
        for j in (0, nz - 1):                          # торцы низ/верх
            a, b, c, d = idx(0, i, j), idx(0, i2, j), idx(1, i2, j), idx(1, i, j)
            F += ([[a, c, b], [a, d, c]] if j == 0 else [[a, b, c], [a, c, d]])
    if not closed:                                     # торцы разреза
        for i in (0, n - 1):
            for j in range(nz - 1):
                a, b, c, d = idx(0, i, j), idx(0, i, j + 1), idx(1, i, j + 1), idx(1, i, j)
                F += ([[a, b, c], [a, c, d]] if i == 0 else [[a, c, b], [a, d, c]])
    m = trimesh.Trimesh(np.array(V), np.array(F), process=True)
    m.fix_normals()
    return m


# ---------- размеры (по картинке, высота 240) ----------
ZTOP_BODY = 160.0                                       # верх конуса и накидок (под абажуром)
def r_body(z): return 63.0 - (63.0 - 27.0) * z / ZTOP_BODY      # описанный радиус коричневого конуса
SLIT = math.radians(13)                                 # спереди между накидками — щель под домбру

def hem(th, zp, zs):
    """подол накидки: острый угол спереди и сзади (zp), выше по бокам (zs)"""
    a = abs(((th + math.pi / 2) % math.pi) - math.pi / 2)     # угол от ближайшего «вперёд/назад»
    return zp + (zs - zp) * min(1.0, a / (math.pi / 2)) ** 0.9

parts = {}
th_all = np.linspace(0, 2 * math.pi, NT, endpoint=False)
th_open = np.linspace(SLIT, 2 * math.pi - SLIT, NT)

# 1. опора: диск-основание + трубка (внутри провод), сверху гнездо под патрон E14
base = cylinder(radius=56, height=3, sections=8); base.apply_translation([0, 0, 1.5])
base.apply_transform(trimesh.transformations.rotation_matrix(math.pi / 8, [0, 0, 1]))
tube = cylinder(radius=13, height=182, sections=96); tube.apply_translation([0, 0, 3 + 91])
hole = cylinder(radius=10.2, height=200, sections=96); hole.apply_translation([0, 0, 100])
cab = trimesh.creation.box([30, 14, 10]); cab.apply_translation([0, 40, 5])   # канал провода к краю
op = trimesh.boolean.union([base, tube]); op = trimesh.boolean.difference([op, hole, cab])
parts['1_opora'] = (op, DARK)

# 2. коричневый конус (надевается на опору, верх — воротник по трубке)
kon = shell(th_all, lambda th: 0.0, lambda th: ZTOP_BODY, lambda th, z: oct_r(th, r_body(z)), 2.2, True)
col = cylinder(radius=17, height=6, sections=96); col.apply_translation([0, 0, ZTOP_BODY - 3])
colh = cylinder(radius=13.3, height=10, sections=96); colh.apply_translation([0, 0, ZTOP_BODY - 3])
kon = trimesh.boolean.difference([trimesh.boolean.union([kon, col]), colh])
parts['2_konus'] = (kon, BROWN)

# 3–4. накидки: нижняя и верхняя, с острым подолом, щель спереди
for name, dr, zp, zs in (('3_nakidka_niz', 3.0, 8.0, 78.0), ('4_nakidka_verh', 6.0, 46.0, 112.0)):
    m = shell(th_open, lambda th, zp=zp, zs=zs: hem(th, zp, zs), lambda th: ZTOP_BODY + dr * 0.6,
              lambda th, z, dr=dr: oct_r(th, r_body(min(z, ZTOP_BODY)) + dr), 2.0, False)
    parts[name] = (m, CREAM)

# 5. абажур: обод Ø217 (h 28), конус до шапочки, 12 щелей-лучей для света, шапочка сверху
RR = 108.5; ZR0, ZR1, ZC = 158.0, 186.0, 234.0
band = shell(th_all, lambda th: ZR0, lambda th: ZR1, lambda th, z: RR, 2.6, True, nz=8)
def r_cone(z): return RR - (RR - 17.0) * (z - ZR1) / (ZC - ZR1)
cone = shell(th_all, lambda th: ZR1, lambda th: ZC, lambda th, z: r_cone(z) + 0.0, 2.6, True, nz=40)
cap = cylinder(radius=17, height=6, sections=96); cap.apply_translation([0, 0, ZC + 3])
sh = trimesh.boolean.union([band, cone, cap])
slots = []
for k in range(12):
    a = 2 * math.pi * k / 12 + math.pi / 12
    L = 72.0; s = trimesh.creation.box([7.0, L, 80.0])
    s.apply_translation([0, -(28 + L / 2), ZR1 + 24])
    s.apply_transform(trimesh.transformations.rotation_matrix(a, [0, 0, 1])); slots.append(s)
sh = trimesh.boolean.difference([sh] + slots)
inner = cylinder(radius=13.6, height=8, sections=96); inner.apply_translation([0, 0, ZC - 2])
sleeve = cylinder(radius=16.5, height=10, sections=96); sleeve.apply_translation([0, 0, ZC - 3])
sh = trimesh.boolean.difference([trimesh.boolean.union([sh, sleeve]), inner])   # втулка — надевается на опору
parts['5_abazhur'] = (sh, CREAM)

# 6. домбра-накладка спереди (в щели между накидками)
neck = Polygon([(-4.5, 88), (4.5, 88), (3.8, 150), (-3.8, 150)])
head_ = Polygon([(0, 146), (7, 152), (0, 158), (-7, 152)])
body_ = unary_union([Point(0, 52).buffer(22, 64), Polygon([(-21, 58), (21, 58), (0, 98)]),
                     Polygon([(-20, 40), (20, 40), (0, 14)]).buffer(3, join_style=1)]).buffer(0)
dom2d = unary_union([neck, head_, body_]).buffer(0.6).buffer(-0.6)
if dom2d.geom_type != "Polygon": dom2d = max(dom2d.geoms, key=lambda g: g.area)
def place(m, dy):
    """плоскую деталь (x, z) ставит на фасад: прилегает к наклонному переду"""
    m.apply_transform(trimesh.transformations.rotation_matrix(math.pi / 2, [1, 0, 0]))
    V = m.vertices.copy(); V[:, 1] = V[:, 1] - np.array([front_r(z) for z in V[:, 2]]) - dy; m.vertices = V; return m
def front_r(z): return r_body(min(max(z, 0), ZTOP_BODY)) + 8.0
dom = place(trimesh.creation.extrude_polygon(dom2d, 3.0), 0)
deco = []                                                       # коричневое: струны, кобылка, узор на корпусе
for x in (-1.4, 1.4): deco.append(Polygon([(x - 0.45, 40), (x + 0.45, 40), (x + 0.45, 150), (x - 0.45, 150)]))
deco.append(Polygon([(-7, 38), (7, 38), (7, 41), (-7, 41)]))
o = Point(0, 26).buffer(6, 4).difference(Point(0, 26).buffer(3.6, 4)); deco.append(o)
deco.append(Polygon([(0, 152 + 3), (3, 152), (0, 152 - 3), (-3, 152)]).difference(Point(0, 152).buffer(1.2)))
dd = place(trimesh.creation.extrude_polygon(unary_union(deco), 0.8), 3.0)
parts['6_dombra'] = (dom, CREAM); parts['6_dombra_uzor'] = (dd, DARK)

# 7. орнамент-меандр на ободе абажура (коричневый, накладка 0,8 мм)
def meander(L, h, step=14.0):
    P = []
    x = 0.0
    while x < L - step:
        P.append(Polygon([(x, 0), (x + step, 0), (x + step, 2), (x, 2)]))          # нижняя линия
        P.append(Polygon([(x + 2, 0), (x + 4, 0), (x + 4, h - 2), (x + 2, h - 2)]))
        P.append(Polygon([(x + 2, h - 4), (x + 11, h - 4), (x + 11, h - 2), (x + 2, h - 2)]))
        P.append(Polygon([(x + 9, 4), (x + 11, 4), (x + 11, h - 2), (x + 9, h - 2)]))
        P.append(Polygon([(x + 6, 4), (x + 11, 4), (x + 11, 6), (x + 6, 6)]))
        P.append(Polygon([(x + 6, 4), (x + 8, 4), (x + 8, h - 7), (x + 6, h - 7)]))
        x += step
    return unary_union(P)
L = 2 * math.pi * RR; mz = meander(L, 16.0)
mm = trimesh.creation.extrude_polygon(mz, 0.8)
mm = mm.subdivide_to_size(2.0)
V = mm.vertices.copy(); th = V[:, 0] / RR; r = RR + V[:, 2]
mm.vertices = np.stack([r * np.sin(th), -r * np.cos(th), ZR0 + 6 + V[:, 1]], 1)
parts['7_ornament'] = (mm, DARK)

sc = trimesh.Scene()
for n, (m, c) in parts.items():
    m = m.copy(); m.visual.face_colors = c
    m.export(f'{D}/{n}.stl'); sc.add_geometry(m, node_name=n, geom_name=n)
sc.export(f'{D}/lampa_dombra.glb')
for n, (m, c) in parts.items():
    print(n, m.extents.round(1), 'замкнута' if m.is_watertight else 'НЕ замкнута')
