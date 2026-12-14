"""Jaryq 240: одна деталь в 4 цвета (без дерева) + дерево отдельно.
Электрика: канал Ø3,5 под провод — от фонаря вниз по столбу, через плиту в основание и пазом по дну к батарейкам;
отсек 2×AAA снизу (крышка отдельно); отверстие Ø5,2 под светодиод в фонаре со стороны человека."""
import sys, zipfile, numpy as np, trimesh
GLB = sys.argv[1]; OUT = sys.argv[2]
s = trimesh.load(GLB)
R = np.array([[1, 0, 0, 0], [0, 0, -1, 0], [0, 1, 0, 0], [0, 0, 0, 1]], float)
YEL, BRN, WHT, GRN = 1, 2, 3, 4
def colour(n):
    l = n.lower()
    if l.startswith('tree'): return None
    if 'ivory' in l: return WHT
    if 'jade' in l: return GRN
    if any(k in l for k in ['rug', 'needlework', 'binding', 'rosette', 'brass', 'metal cap', 'window']): return YEL
    return BRN
LX, LY = 100.0, 4.0                       # ось фонаря
BX, BY, BW, BL, BH = 55.0, 4.0, 25.0, 51.0, 11.0    # отсек 2×AAA (10,5×44,5 + пружины), снизу
def cyl(r, z0, z1, x=LX, y=LY):
    c = trimesh.creation.cylinder(radius=r, height=z1 - z0, sections=40); c.apply_translation([x, y, (z0 + z1) / 2]); return c
def boxc(x0, x1, y0, y1, z0, z1):
    b = trimesh.creation.box(extents=[x1 - x0, y1 - y0, z1 - z0]); b.apply_translation([(x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2]); return b
wire = trimesh.util.concatenate([cyl(1.75, -1, 109.0)])                                 # вертикальный канал
groove = boxc(BX + BL / 2 - 1, LX + 1.75, LY - 1.75, LY + 1.75, -1, 3.0)                 # паз по дну к отсеку
batt = boxc(BX - BL / 2, BX + BL / 2, BY - BW / 2, BY + BW / 2, -1, BH)                  # отсек
lidstep = boxc(BX - BL / 2 - 2, BX + BL / 2 + 2, BY - BW / 2 - 2, BY + BW / 2 + 2, -1, 1.6)   # уступ под крышку
led = trimesh.creation.cylinder(radius=2.6, height=12, sections=40)
led.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2, [0, 1, 0])); led.apply_translation([LX - 6, LY, 108.0])  # к человеку (−X)
ledpit = boxc(LX - 2.6, LX + 2.6, LY - 2.6, LY + 2.6, 104.0, 110.6)                     # место для ножек светодиода
cuts = {'Walnut | drilled pedestal': [wire, batt, lidstep], 'Jade | removable top with sockets': [wire],
        'Lantern | mounting pin': [wire], 'Lantern | turned walnut post': [wire], 'Lantern | high collar': [wire],
        'Lantern | decorative rings': [wire], 'Lantern | lower brass shoe': [wire], 'Lantern | warm inset window body': [wire, led, ledpit]}
parts, tree = [], []
for n in s.graph.nodes_geometry:
    T, g = s.graph[n]; m = s.geometry[g].copy(); m.apply_transform(T); m.apply_scale(1000); m.apply_transform(R)
    m = trimesh.Trimesh(m.vertices, m.faces, process=True); m.merge_vertices(merge_tex=True, merge_norm=True)
    c = colour(n)
    if c is None: tree.append(m); continue
    if n in cuts:
        assert m.is_watertight, n
        m = trimesh.boolean.difference([m] + cuts[n], engine='manifold')
    parts.append((n, c, m))
# ---- основание пустое снизу (~75 %): стенка 2,4, потолок 2, рёбра сеткой через 30 мм (потолок — мостами), колонны под штифты
from shapely.geometry import Polygon as _P, box as _box, Point as _Pt
from shapely.ops import unary_union as _uu
ip = [i for i, (n, c, m) in enumerate(parts) if 'pedestal' in n][0]
import os
HOLLOW = os.environ.get("NOHOLLOW") is None
ped = parts[ip][2]
sc6 = ped.section(plane_origin=[0, 0, 6], plane_normal=[0, 0, 1])
outer = max([_P(d[:, :2]).buffer(0) for d in sc6.discrete], key=lambda p: p.area)
outer = _P(outer.exterior)
cav = outer.buffer(-2.4, join_style=1)
ribs = []
for x in np.arange(-120 + 30, 120, 30): ribs.append(_box(x - 0.6, -80, x + 0.6, 80))
for y in np.arange(-75 + 30, 75, 30): ribs.append(_box(-130, y - 0.6, 130, y + 0.6))
posts = [_Pt(x, y).buffer(5.0) for x, y in ((-79, 8), (-66, 8), (35, 0), (52, 0), (LX, LY))]         # колонны под гнёзда
bwall = _box(BX - BL / 2 - 3, BY - BW / 2 - 3, BX + BL / 2 + 3, BY + BW / 2 + 3)                    # стенки отсека батареек
cavp = cav.difference(_uu(ribs + posts + [bwall])).buffer(0)
CH = 11.0
cavm = [trimesh.creation.extrude_polygon(p, CH + 1) for p in (cavp.geoms if hasattr(cavp, 'geoms') else [cavp]) if p.area > 4]
for c in cavm: c.apply_translation([0, 0, -1])
v0 = ped.volume
ped = trimesh.boolean.difference([ped] + cavm, engine='manifold') if HOLLOW else ped
ped = trimesh.boolean.difference([ped, batt, lidstep, wire], engine='manifold')
parts[ip] = (parts[ip][0], parts[ip][1], ped)
print('основание: пустота %.0f %%' % (100 * (1 - ped.volume / v0)))
# ---- фигура без опор: под руками, подбородком и полями шапочки — заливка 45° (вниз до тела или коврика)
from shapely.geometry import Polygon
from shapely.ops import unary_union
from PIL import Image, ImageDraw
from skimage import measure
FIG = ('Tunic', 'kneeling tunic', 'open palm', 'sleeve cuff', 'featureless head', 'Neck', 'skullcap', 'Skullcap rim')
fig = [m for n, c, m in parts if any(k.lower() in n.lower() for k in FIG)]
U = trimesh.boolean.union(fig, engine='manifold')
z0 = 19.7; z1 = U.bounds[1][2]; DZ = 0.2; PXS = 0.2
def secz(z):
    sc = U.section(plane_origin=[0, 0, z], plane_normal=[0, 0, 1]); g = Polygon()
    if sc is None: return g
    for d in sc.discrete:
        if len(d) > 3: g = g.symmetric_difference(Polygon(d[:, :2]).buffer(0))
    return g.buffer(0)
zs = np.arange(z0 + DZ / 2, z1, DZ); F = None; add = {}
for z in zs[::-1]:
    S = secz(z)
    F = S if F is None else unary_union([S, F.buffer(-DZ * 1.0, join_style=1)])
    A = F.difference(S.buffer(-0.3)).difference(S) if not S.is_empty else F
    A = F.difference(S)
    if A.area > 0.05: add[z] = A
bx0, by0, bx1, by1 = U.bounds[0][0] - 2, U.bounds[0][1] - 2, U.bounds[1][0] + 2, U.bounds[1][1] + 2
W, H = int((bx1 - bx0) / PXS) + 1, int((by1 - by0) / PXS) + 1
vol = np.zeros((W, H, len(zs) + 2), bool)
for k, z in enumerate(zs):
    if z not in add: continue
    im = Image.new('1', (W, H), 0); d = ImageDraw.Draw(im)
    for p in (add[z].geoms if hasattr(add[z], 'geoms') else [add[z]]):
        if p.geom_type != 'Polygon' or p.area < 0.04: continue
        d.polygon([((x - bx0) / PXS, (y - by0) / PXS) for x, y in p.buffer(0.15).exterior.coords], fill=1)   # нахлёст 0,15 в тело
        for h in p.interiors: d.polygon([((x - bx0) / PXS, (y - by0) / PXS) for x, y in h.coords], fill=0)
    vol[:, :, k + 1] = np.array(im).T
if vol.any():
    vv, ff, _, _ = measure.marching_cubes(vol.astype(np.float32), 0.5)
    vv = vv * [PXS, PXS, DZ] + [bx0, by0, z0 - DZ / 2 - DZ / 2]
    fillm = trimesh.Trimesh(vv, ff[:, ::-1], process=True)
    print('заливка под фигурой: %.0f мм³' % abs(fillm.volume))
    parts.append(('Figure | no-support fill 45', BRN, fillm))
lid = boxc(BX - BL / 2 - 1.9, BX + BL / 2 + 1.9, BY - BW / 2 - 1.9, BY + BW / 2 + 1.9, 0, 1.5)   # крышка: зазор 0,1 — на посадку
notch = boxc(BX + BL / 2 - 2, BX + BL / 2 + 3, BY - 4, BY + 4, 0.8, 2)
lid = trimesh.boolean.difference([lid, notch], engine='manifold'); lid.apply_translation([-BX, -BY, 0])
def objxml(i, name, m):
    v = ''.join('<vertex x="%.4f" y="%.4f" z="%.4f"/>' % tuple(p) for p in m.vertices)
    t = ''.join('<triangle v1="%d" v2="%d" v3="%d"/>' % tuple(f) for f in m.faces)
    return '<object id="%d" type="model" name="%s"><mesh><vertices>%s</vertices><triangles>%s</triangles></mesh></object>\n' % (i, name.replace('&', 'and').replace('"', ''), v, t)
def write(path, plist, title):
    N = len(plist); body = ''.join(objxml(i + 1, n, m) for i, (n, c, m) in enumerate(plist))
    body += '<object id="%d" type="model" name="%s"><components>%s</components></object>\n' % (N + 1, title, ''.join('<component objectid="%d"/>' % (i + 1) for i in range(N)))
    model = ('<?xml version="1.0" encoding="UTF-8"?>\n<model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02"><resources>\n'
             + body + '</resources><build><item objectid="%d"/></build></model>' % (N + 1))
    cfg = ('<?xml version="1.0" encoding="UTF-8"?>\n<config><object id="%d"><metadata key="name" value="%s"/>\n' % (N + 1, title)
           + ''.join('<part id="%d" subtype="normal_part"><metadata key="name" value="%s"/><metadata key="extruder" value="%d"/></part>\n' % (i + 1, n.replace('&', 'and').replace('"', ''), c) for i, (n, c, m) in enumerate(plist)) + '</object></config>')
    ct = ('<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
          '<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/><Default Extension="config" ContentType="text/xml"/></Types>')
    rel = ('<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="rel0" '
           'Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('[Content_Types].xml', ct); z.writestr('_rels/.rels', rel); z.writestr('3D/3dmodel.model', model)
        z.writestr('Metadata/model_settings.config', cfg); z.writestr('Metadata/project_settings.config', '{"filament_colour": ["#E8B52A", "#6B3E22", "#EDEDE8", "#2F8F3A"]}')
write(OUT + '/Jaryq_240_odnoy_detalyu_4cveta.3mf', parts, 'Jaryq 240')
tm = trimesh.util.concatenate(tree); b = tm.bounds; tm.apply_translation([-(b[0][0] + b[1][0]) / 2, -(b[0][1] + b[1][1]) / 2, -b[0][2]])
write(OUT + '/Jaryq_derevo_otdelno.3mf', [('Tree', YEL, tm)], 'Tree')
write(OUT + '/Jaryq_kryshka_batarei.3mf', [('Battery lid', BRN, lid)], 'Battery lid')
ped = [m for n, c, m in parts if 'pedestal' in n][0]; win = [m for n, c, m in parts if 'window' in n][0]
print('основание wt', ped.is_watertight, 'объём %.0f' % ped.volume, '| окно wt', win.is_watertight, '| крышка %.1f×%.1f×%.1f' % tuple(lid.extents))
