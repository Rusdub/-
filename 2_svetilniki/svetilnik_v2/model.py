"""Светильник V2, 24 см: подставка (ножки + стойка + замок + гнездо E27 + отсек 2×18650 снизу + вырез под провод) и плафон.
Масштаб модели владельца ×SC. Замок — байонет: на дне плафона 3 язычка внутрь, на воротнике подставки 3 входа и кольцевой паз."""
import math, numpy as np, trimesh, manifold3d as mf
SC = 240 / 225.0
s = trimesh.load('Svetilnik-V2-Sborka.glb')
Rx = trimesh.transformations.rotation_matrix(math.pi / 2, [1, 0, 0])
def part(n):
    T, g = s.graph[n]; m = s.geometry[g].copy(); m.apply_transform(T); m.apply_scale(1000 * SC); m.apply_transform(Rx); return m
legs = [part(n) for n in ('02_Nozhka_1', '03_Nozhka_2', '04_Nozhka_3', '05_Stupitsa')]
pl = part('01_Plafon')
cx, cy = pl.bounds[:, 0].mean(), pl.bounds[:, 1].mean()
def M(t): return mf.Manifold(mf.Mesh(vert_properties=np.asarray(t.vertices, np.float32), tri_verts=np.asarray(t.faces, np.uint32)))
def tm(m): q = m.to_mesh(); return trimesh.Trimesh(q.vert_properties[:, :3], q.tri_verts)
z0 = min(l.bounds[0][2] for l in legs)
st = mf.Manifold()
for l in legs: l.apply_translation([128 - cx, 128 - cy, -z0]); st = st + M(l)
FLAT = 1.6                                                   # стопы срезаны снизу — ровно стоят на столе
st = (st - mf.Manifold.cube([400, 400, FLAT]).translate([-72, -72, 0])).translate([0, 0, -FLAT])
ZS = 240 - (pl.bounds[1][2] - pl.bounds[0][2])            # плечо: на нём лежит дно плафона
def cyl(r, z1, z2, r2=None): return mf.Manifold.cylinder(z2 - z1, r, r if r2 is None else r2, 128).translate([128, 128, z1])
def rev(pts): return mf.Manifold.revolve(mf.CrossSection([pts]), 128).translate([128, 128, 0])
PL_T = 2.4; RC = 32.5; RG = 30.0; ZTOP = ZS + 8.4
st = st + cyl(27, 0, ZS - 13) + cyl(27, ZS - 13, ZS, 40) + cyl(RC, ZS, ZTOP)
# паз замка: дно паза — плечо, потолок под 45° (без нависания)
groove = rev([(RG, ZS), (RC + 1, ZS), (RC + 1, ZS + PL_T + 0.6 + (RC + 1 - RG)), (RG, ZS + PL_T + 0.6)])
st = st - groove
for k in range(3):                                            # 3 входа сверху до паза
    a = k * 120
    st = st - mf.Manifold.cube([RC + 2 - (RG - 0.2), 13.0, ZTOP - ZS + 1]).translate([RG - 0.2, -6.5, ZS]).rotate([0, 0, a]).translate([128, 128, 0])
# гнездо патрона E27 (Ø41,2, 3 ребра-зажима до Ø40,2), глубина 32
ZP = ZTOP - 32
st = st - cyl(20.6, ZP, ZTOP + 1)
for k in range(3):
    st = st + mf.Manifold.cube([1.0, 2.4, ZTOP - ZP]).translate([19.6, -1.2, ZP]).rotate([0, 0, 60 + k * 120]).translate([128, 128, 0])
st = st - cyl(5.2, ZP - 8, ZP + 1)                             # проход провода патрон → батарея
# отсек 2×18650 (держатель ~77×41×21) снизу, открыт вниз
ZB = ZP - 5
st = st - mf.Manifold.cube([42.6, 22.6, ZB]).translate([128 - 21.3, 128 - 11.3, -1])
# вырез под провод/зарядку внизу стойки, наружу между ножками
st = st - mf.Manifold.cube([30, 10, 12]).translate([0, -5, -1]).rotate([0, 0, 60]).translate([128, 128, 0])
print('стойка: плечо z %.1f, верх воротника %.1f, гнездо патрона с %.1f, отсек батарей 0..%.1f' % (ZS, ZTOP, ZP, ZB))
T = tm(st); print('подставка ok' if st.status() == mf.Error.NoError else 'ОШИБКА', 'объём %.0f см3' % (T.volume / 1000), 'габарит', T.extents.round(1))
T.export('podstavka.stl')
# плафон: стенка по модели (масштаб), дно 2,4 мм, отверстие R33 (лампа Ø60 проходит) + 3 язычка внутрь до R30,4 (повёрнуты на 60° от входов)
pl.apply_translation([128 - cx, 128 - cy, -pl.bounds[0][2]])
pl.export('plafon_scaled.stl')
np.save('lock.npy', np.array([ZS, PL_T, RC, RG]))
print('плафон: высота %.1f, Ø%.1f' % (pl.extents[2], pl.extents[0]))
