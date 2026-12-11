"""Баран 2027 в 3MF: тело с бусинами (каплями), чаша для конфет, крышка на петлях (отдельно, плоско на столе),
опоры с отламывающимися верхушками, раскраска треугольников paint_color (1 белый, 2 золото, 3 красный, 4 зелёный).
python3 build3mf.py ВЫСОТА_мм out.3mf"""
import sys, io, zipfile, numpy as np, scipy.ndimage as nd, trimesh, manifold3d as mf
from skimage.measure import marching_cubes
from scipy.spatial import cKDTree

import os
FAST = os.environ.get('FAST') == '1'
H = float(sys.argv[1]); OUT = sys.argv[2]
d = np.load('final_h.npz'); L = d['L']; p = float(d['pitch']); o = d['origin']
w = np.load('whole.npz')['L']
B = np.load('beads.npz')
if H < 0:                                         # отрицательное = максимальная ширина по столу, мм
    ij = np.argwhere(S0 := (L > 0).any(2)); ext = np.ptp(ij, 0).max() * p
    H = -H / ext * 140.0 * 0.985; print('высота под ширину', round(H, 1))
s = H / 140.0
ZCUT, XLID = 72.0, 22.0
GAP = 0.3
S0 = L > 0
pil = (L == 2) & (w == 0)
pil[:, :, int(40 / p):] = False                  # опоры только под пузом, новые рога — не опоры
S = S0 & ~pil
# --- чаша для конфет под крышкой: сверху вниз сужается на 45°, стенка WALL мм
WALL = 1.6 if H < 150 else 2.4
wv = max(2, int(np.ceil(WALL / (p * s))))
kc = int(ZCUT / p)
I = np.arange(S.shape[0])[:, None]
cav = np.zeros_like(S)
cur = None
KFL = int((17.0 + 3.0) / p)                       # подставка и дно цельные, полость только в теле
for k in range(kc - 1, KFL, -1):
    inner = nd.binary_erosion(S[:, :, k], iterations=wv)
    # вся полость тела: от проёма вниз расширяется не больше чем на 1 воксель за слой (свод 45° — печать без опор)
    cur = (inner & ((o[0] + I * p) > XLID + WALL / s)) if cur is None else (nd.binary_dilation(cur) & inner)
    if cur.sum() < 4: break
    cav[:, :, k] = cur
print('полость: слоёв', int(cav.any((0, 1)).sum()), 'объём см3 %.1f' % (cav.sum() * (p * s) ** 3 / 1000))
top = cav[:, :, kc - 1].copy()
for k in range(kc, kc + 4): cav[:, :, k] = top          # чаша выходит сквозь плоскость реза — проём открыт
S = S & ~cav
# --- поверхность
V, F, _, _ = marching_cubes(np.pad(S, 1).astype(np.float32), 0.5)
V = (V - 1) * p; V[:, 0] += o[0]; V[:, 1] += o[1]
V *= s
M = trimesh.Trimesh(V, F[:, ::-1], process=True)
if M.volume < 0: M.invert()
trimesh.smoothing.filter_taubin(M, iterations=8)
print('тело: треуг', len(M.faces), 'герметично', M.is_watertight)
def tom(m):
    return mf.Manifold(mf.Mesh(vert_properties=np.asarray(m.vertices, np.float32), tri_verts=np.asarray(m.faces, np.uint32)))
def totm(x):
    mm = x.to_mesh(); return trimesh.Trimesh(np.asarray(mm.vert_properties)[:, :3], np.asarray(mm.tri_verts), process=False)
body = tom(M)
# --- бусины-капли (снизу конус 45°, печатаются без опор)
PAL = np.array([(0.97, 0.95, 0.9), (0.98, 0.74, 0.16), (0.86, 0.08, 0.1), (0.1, 0.62, 0.25)])
bc = B['bc'] * s; bid = np.argmin(((B['bcol'][:, None, :] - PAL[None]) ** 2).sum(-1), 1) + 1
Rb = max(1.5 * s, 1.25)
P140 = B['P']; Nn = B['N']
_, ni = cKDTree(P140).query(B['bc'])
okb = Nn[ni, 2] > -0.45                       # на нижней стороне пуза бусин нет
bc, bid = bc[okb], bid[okb]
# прореживание, если бусины мельче сетки
keep = []; tr = cKDTree(bc); taken = np.zeros(len(bc), bool)
order = np.argsort(bid != 1)[::-1]            # цветные важнее
for i in order:
    if taken[i]: continue
    keep.append(i); taken[tr.query_ball_point(bc[i], 2.05 * Rb)] = True
keep = np.array(keep); bc, bid = bc[keep], bid[keep]
NOB = os.environ.get('NOBEADS') == '1'          # гладкое тело: бисер и вязку делает движок узором стенки
if NOB: bc, bid = bc[:0], bid[:0]
print('бусин', len(bc), 'диаметр мм %.1f' % (2 * Rb))
ico = trimesh.creation.icosphere(2, 1.0)
tear = trimesh.convex.convex_hull(np.vstack([ico.vertices, [[0, 0, -1.414]]]))
def bead(c, r):
    t = tear.copy(); t.apply_scale(r); t.apply_translation(c); return tom(t)
beads = [bead(c, Rb) for c in bc]
extra = []   # (центр, радиус, цвет)
FD = B['FD']
for e in B['eyes']: extra.append(((e + FD * 1.6) * s, max(4.2 * s, 2.0), 2))
extra.append(((B['nose'] + FD * 1.5) * s, max(3.2 * s, 1.6), 2))
extra.append((B['knob'] * s, max(3.2 * s, 2.0), 2))
beads += [bead(c, r) for c, r, _ in extra]
body = mf.Manifold.batch_boolean([body] + beads, mf.OpType.Add)
# --- опоры: от основания до пуза, верхушка-конус до Ø1 мм, зазор 0.2 мм — отламываются
lab, n = nd.label(pil.any(2))
pills = []
for q in range(1, n + 1):
    ij = np.argwhere(lab == q); ci, cj = ij.mean(0)
    col = pil[int(round(ci)), int(round(cj))]
    ks = np.nonzero(col)[0]
    if len(ks) == 0: continue
    z0 = ks.min() * p * s - 1.0; z1 = (ks.max() + 1) * p * s - 0.2
    x, y = (o[0] + ci * p) * s, (o[1] + cj * p) * s
    r = max(1.5 * s, 1.4); tip = min(3.0, (z1 - z0) * 0.4)
    cyl = mf.Manifold.cylinder(z1 - tip - z0, r, r, 24).translate((x, y, z0))
    cone = mf.Manifold.cylinder(tip, r, 0.5, 24).translate((x, y, z1 - tip))
    pills.append(cyl + cone)
print('опор', len(pills))
body = mf.Manifold.batch_boolean([body] + pills, mf.OpType.Add)
# --- разрез на тело и крышку
big = 1000.0
zc, xl = ZCUT * s, XLID * s
lidbox = mf.Manifold.cube((big, big, big)).translate((xl, -big / 2, zc + GAP))
cutbox = mf.Manifold.cube((big, big, big)).translate((xl - GAP, -big / 2, zc))
lid = body ^ lidbox
body = body - cutbox
# --- петли (размер не масштабируется: мельче не будут держать)
Mb = totm(body)
vv = Mb.vertices; sel = (np.abs(vv[:, 2] - zc) < 1.5) & (np.abs(vv[:, 1]) < 6)
XA = vv[sel, 0].max() - 1.0; ZA = zc + GAP + 3.0
RK, RP, RH, SLOT = 3.0, 1.2, 1.5, 2.0
def ycyl(r, y0, y1):
    return mf.Manifold.cylinder(y1 - y0, r, r, 32).rotate((-90, 0, 0)).translate((XA, y0, ZA))
kn_b = ycyl(RK, -10, -5) + ycyl(RK, 5, 10) + ycyl(RP, -10, 10)
leg = mf.Manifold.cube((6, 5, ZA - zc + 4)).translate((XA - 5, -10, zc - 4)) + mf.Manifold.cube((6, 5, ZA - zc + 4)).translate((XA - 5, 5, zc - 4))
kn_b = kn_b + (leg - ycyl(RK + 0.01, -4.6, 4.6))
kn_l = ycyl(RK, -4.6, 4.6) + mf.Manifold.cube((7, 9.2, 2 * RK)).translate((XA - 8, -4.6, zc + GAP))
kn_l = kn_l - ycyl(RH, -6, 6) - mf.Manifold.cube((SLOT, 12, RK + 1)).translate((XA - SLOT / 2, -6, ZA - RK - 1))
clear_b = ycyl(RK + 0.4, -10.4, -4.8) + ycyl(RK + 0.4, 4.8, 10.4)
lid = (lid - clear_b) + kn_l
body = (body - (ycyl(RK + 0.4, -5.0, 5.0) - ycyl(RP, -6, 6))) + kn_b
Mb, Ml = totm(body), totm(lid)
print('тело герм.', Mb.is_watertight, 'объём см3 %.1f' % (Mb.volume / 1000), '| крышка герм.', Ml.is_watertight, 'объём см3 %.1f' % (Ml.volume / 1000))
# --- раскраска треугольников
bead_c = np.vstack([bc] + [np.array([c]) for c, _, _ in extra]); bead_r = np.r_[np.full(len(bc), Rb), [r for _, r, _ in extra]]
bead_k = np.r_[bid, [k for _, _, k in extra]]
LB = B['LB'].copy()
bodym = ~(B['face'] | B['horn'] | B['scarf'] | B['hoof'] | B['pillar'] | B['base'])
if not NOB: LB[bodym] = 1
LB[(LB < 1) | (LB > 4)] = 1
if FAST: LB[(LB == 2) & (B['P'][:, 2] < 39)] = 1; bead_k[bead_k == 2] = 1
trP = cKDTree(P140); trB = cKDTree(bead_c)
def paint(m, lidpart):
    c = m.triangles_center
    st = np.zeros(len(c), int)
    _, ip = trP.query(c / s); st[:] = LB[ip]
    db, ib = trB.query(c, k=4)
    for j in range(4):
        cc = bead_c[ib[:, j]]; rr = bead_r[ib[:, j]]
        rel = c - cc
        inb = (np.linalg.norm(rel, axis=1) < rr * 1.08) | ((rel[:, 2] < 0) & (rel[:, 2] > -1.45 * rr) & (np.linalg.norm(rel[:, :2], axis=1) < rr + rel[:, 2] / 1.414 + 0.1))
        st[inb & (st >= 0)] = np.where(inb, bead_k[ib[:, j]], st)[inb & (st >= 0)]
    # опоры и петли — золото
    zz = c[:, 2]
    near_hinge = (np.abs(c[:, 0] - XA) < RK + 1.2) & (np.abs(c[:, 2] - ZA) < RK + 1.2) & (np.abs(c[:, 1]) < 10.5)
    st[near_hinge] = 2
    pil_xy = np.array([[(o[0] + ij.mean(0)[0] * p) * s, (o[1] + ij.mean(0)[1] * p) * s] for ij in [np.argwhere(lab == q) for q in range(1, n + 1)]]) if n else np.zeros((0, 2))
    if len(pil_xy):
        dp, _ = cKDTree(pil_xy).query(c[:, :2])
        st[(dp < max(1.5 * s, 1.4) + 0.3) & (zz > 17 * s) & (zz < 40 * s) & (LB[ip] != 1) | ((dp < 1.9) & (zz > 17 * s) & (zz < 40 * s))] = 2
    if lidpart:
        inside = (m.face_normals[:, 2] < -0.9) & (np.abs(zz - (zc + GAP)) < 0.3)
        st[inside] = 1
    return st
def clean(m):                                    # без висящих в воздухе крошек и бусин
    c = m.split(only_watertight=False); big = max(c, key=lambda x: len(x.faces))
    keep = [x for x in c if x is big or (x.bounds[0, 2] < m.bounds[0, 2] + 0.5 and abs(x.volume) > 1)]
    print('убрано висящих кусков', len(c) - len(keep)); return trimesh.util.concatenate(keep)
Mb, Ml = clean(Mb), clean(Ml)
stB, stL = paint(Mb, False), paint(Ml, True)
if FAST: stL[:] = 1; stB[stB == 4] = 3
for nm, st in (('тело', stB), ('крышка', stL)):
    print(nm, 'треуг по цветам', np.bincount(st, minlength=5)[1:])
# крышку кладём на стол рядом (плоской стороной вниз)
Ml.apply_translation((0, 0, -(zc + GAP)))
bb = Mb.bounds; lb = Ml.bounds
Ml.apply_translation((bb[1, 0] + 8 - lb[0, 0], -(lb[0, 1] + lb[1, 1]) / 2, 0))
Mb.apply_translation((0, 0, -bb[0, 2]))
# центрируем всё на столе 256
allb = np.vstack([Mb.bounds, Ml.bounds]); sh = np.array([128, 128]) - (allb.min(0)[:2] + allb.max(0)[:2]) / 2
for m in (Mb, Ml): m.apply_translation((sh[0], sh[1], 0))
print('габарит на столе мм', np.round(np.ptp(np.vstack([Mb.bounds, Ml.bounds]), 0), 1), 'высота', round(Mb.bounds[1, 2], 1))
def write3mf(parts, OUT):
    CODE = {1: '4', 2: '8', 3: '0C', 4: '1C'}
    obj = io.StringIO()
    obj.write('<?xml version="1.0" encoding="UTF-8"?>\n<model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" xmlns:slic3rpe="http://schemas.slic3r.org/3mf/2017/06">\n <resources>\n')
    n_ = len(parts)
    for k, (m, st, _) in enumerate(parts):
        obj.write('  <object id="%d" type="model">\n<mesh>\n<vertices>\n' % (k + 1))
        obj.write(''.join('<vertex x="%.3f" y="%.3f" z="%.3f"/>\n' % tuple(v) for v in m.vertices))
        obj.write('</vertices>\n<triangles>\n')
        obj.write(''.join('<triangle v1="%d" v2="%d" v3="%d" paint_color="%s"/>\n' % (f[0], f[1], f[2], CODE[int(t)]) for f, t in zip(m.faces, st)))
        obj.write('</triangles>\n</mesh>\n  </object>\n')
    obj.write(' </resources>\n</model>\n')
    top = '<?xml version="1.0" encoding="UTF-8"?>\n<model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" xmlns:BambuStudio="http://schemas.bambulab.com/package/2021" xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06" requiredextensions="p">\n <metadata name="Application">BambuStudio-02.08.01.55</metadata>\n <metadata name="BambuStudio:3mfVersion">1</metadata>\n <metadata name="Title">Qoshqar 2027</metadata>\n <resources>\n'
    for k in range(n_):
        top += '  <object id="%d" type="model">\n   <components>\n    <component p:path="/3D/Objects/qoshqar.model" objectid="%d" transform="1 0 0 0 1 0 0 0 1 0 0 0"/>\n   </components>\n  </object>\n' % (k + 3, k + 1)
    top += ' </resources>\n <build>\n' + ''.join('  <item objectid="%d" transform="1 0 0 0 1 0 0 0 1 0 0 0" printable="1"/>\n' % (k + 3) for k in range(n_)) + ' </build>\n</model>\n'
    ms = '<?xml version="1.0" encoding="UTF-8"?>\n<config>\n'
    for k, nm in ((k + 3, pp[2]) for k, pp in enumerate(parts)):
        ms += '  <object id="%d">\n    <metadata key="name" value="%s"/>\n    <metadata key="extruder" value="1"/>\n    <part id="%d" subtype="normal_part">\n      <metadata key="name" value="%s"/>\n      <metadata key="extruder" value="1"/>\n    </part>\n  </object>\n' % (k, nm, k - 2, nm)
    ms += '  <plate>\n    <metadata key="plater_id" value="1"/>\n' + ''.join('    <model_instance>\n      <metadata key="object_id" value="%d"/>\n      <metadata key="instance_id" value="0"/>\n    </model_instance>\n' % (k + 3) for k in range(n_)) + '  </plate>\n</config>\n'
    cols = ["#F4F1EA", "#E8B020", "#C62828", "#1F7A43"]
    with zipfile.ZipFile(OUT, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('[Content_Types].xml', '<?xml version="1.0" encoding="UTF-8"?>\n<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">\n <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>\n <Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>\n</Types>\n')
        z.writestr('_rels/.rels', '<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n <Relationship Target="/3D/3dmodel.model" Id="rel-1" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>\n</Relationships>\n')
        z.writestr('3D/_rels/3dmodel.model.rels', '<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n <Relationship Target="/3D/Objects/qoshqar.model" Id="rel-1" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>\n</Relationships>\n')
        z.writestr('3D/3dmodel.model', top); z.writestr('3D/Objects/qoshqar.model', obj.getvalue())
        z.writestr('Metadata/model_settings.config', ms)
        z.writestr('Metadata/project_settings.config', '{\n "filament_colour": %s,\n "filament_type": ["PETG", "PETG", "PETG", "PETG"]\n}\n' % str(cols).replace("'", '"'))

tot = np.ptp(np.vstack([Mb.bounds, Ml.bounds]), 0)
if max(tot[:2]) <= 250: write3mf([(Mb, stB, 'Баран тело'), (Ml, stL, 'Крышка спины')], OUT)
else:                                                        # 24 см: крышка вторым столом
    for m in (Mb, Ml):
        c = (m.bounds[0, :2] + m.bounds[1, :2]) / 2; m.apply_translation((128 - c[0], 128 - c[1], 0))
    write3mf([(Mb, stB, 'Баран тело')], OUT); write3mf([(Ml, stL, 'Крышка спины')], OUT.replace('.3mf', '_kryshka.3mf'))
    print('крышка — отдельным столом')
np.savez_compressed(OUT + '.npz', VB=Mb.vertices, FB=Mb.faces, SB=stB, VL=Ml.vertices, FL=Ml.faces, SL=stL)
print('готово', OUT)
