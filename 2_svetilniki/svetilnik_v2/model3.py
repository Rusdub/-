"""Светильник V2 под плафон, увеличенный владельцем до 236×236×156 (×1,547 по ширине, ×1,253 по высоте).
Замок ×1,547 под отверстие плафона, ноги ×1,35 (тоньше — меньше пластика), стойка удлинена.
Было: 24 см. Подставка: тонкая стойка Ø30 с раструбом под плафон, 3 ноги-капсулы Ø34 под 33°.
Без батареи: провод 220 В идёт от патрона по стойке (Ø8) и по 3-й ноге (Ø8), выходит в вырез стопы.
Наверху воротник Ø65 с гнездом патрона E27 (внутри плафона) и байонетный паз; плафон — дно 2,4 мм с отверстием R33 и 3 язычками."""
import math, numpy as np, trimesh, manifold3d as mf
SC = 240 / 225.0
s = trimesh.load('Svetilnik-V2-Sborka.glb')
T, g = s.graph['01_Plafon']; pl = s.geometry[g].copy(); pl.apply_transform(T); pl.apply_scale(1000 * SC)
pl.apply_transform(trimesh.transformations.rotation_matrix(math.pi / 2, [1, 0, 0]))
pl.apply_translation([128 - pl.bounds[:, 0].mean(), 128 - pl.bounds[:, 1].mean(), -pl.bounds[0][2]])
SX, SZ, SL = 236 / 152.6, 156 / 124.5, 1.35
ZS = (240 - pl.extents[2]) / pl.extents[2] * 156.0
def tm(m): q = m.to_mesh(); return trimesh.Trimesh(q.vert_properties[:, :3], q.tri_verts)
def cyl(r, z1, z2, r2=None): return mf.Manifold.cylinder(z2 - z1, r, r if r2 is None else r2, 96).translate([128, 128, z1])
def rev(pts): return mf.Manifold.revolve(mf.CrossSection([pts]), 128).translate([128, 128, 0])
def seg(p, q, r1, r2=None, cap=True):                       # капсула / цилиндр по оси p→q
    p, q = np.array(p, float), np.array(q, float); d = q - p; L = np.linalg.norm(d)
    c = mf.Manifold.cylinder(L, r1, r1 if r2 is None else r2, 64)
    if cap: c = c + mf.Manifold.sphere(r1, 64) + mf.Manifold.sphere(r1 if r2 is None else r2, 64).translate([0, 0, L])
    z = np.array([0, 0, 1.0]); v = d / L; ax = np.cross(z, v); s_ = np.linalg.norm(ax)
    ang = math.degrees(math.atan2(s_, v @ z))
    if s_ > 1e-9:
        ax /= s_; Rm = trimesh.transformations.rotation_matrix(math.radians(ang), ax)[:3]
        c = c.transform(np.asarray(Rm, np.float64)[:, :4] if Rm.shape[1] == 4 else Rm)
    return c.translate(p.tolist())
RL, CUT = 18.0 * SL, 5.0                                          # радиус ноги; стопа срезана на 5 мм — наклон низа ≤45°
J = 72.0 * SL; FR = 46.0 * SL                                          # где ноги сходятся; радиус стоп
st = mf.Manifold()
legs = []
for k in range(3):
    a = math.radians(90 + 120 * k)
    F = (128 + FR * math.cos(a), 128 + FR * math.sin(a), RL); Jp = (128 + 6 * SL * math.cos(a), 128 + 6 * SL * math.sin(a), J)
    legs.append((F, Jp)); st = st + seg(F, Jp, RL)
st = (st - mf.Manifold.cube([400, 400, CUT]).translate([-72, -72, 0])).translate([0, 0, -CUT])
legs = [((F[0], F[1], F[2] - CUT), (Jp[0], Jp[1], Jp[2] - CUT)) for F, Jp in legs]
RS = 15 * SL; RF = 33.6 * SX
st = st + cyl(RS, J - 6 - CUT, ZS - (RF - RS)) + cyl(RS, ZS - (RF - RS), ZS, RF)   # стойка от схода ног + раструб 45° под плечо
PL_T = 2.4 * SZ; RC = 32.5 * SX; RG = 30.0 * SX; ZTOP = ZS + 30 * SZ
st = st + cyl(RC, ZS, ZTOP)
st = st - rev([(RG, ZS), (RC + 1, ZS), (RC + 1, ZS + PL_T + 0.6 + (RC + 1 - RG)), (RG, ZS + PL_T + 0.6)])
for k in range(3):
    st = st - mf.Manifold.cube([RC + 2 - (RG - 0.2), 13.0 * SX, ZTOP - ZS + 1]).translate([RG - 0.2, -6.5 * SX, ZS]).rotate([0, 0, k * 120]).translate([128, 128, 0])
ZP = ZS - 2
st = st - cyl(20.6, ZP, ZTOP + 1)
for k in range(3):
    st = st + mf.Manifold.cube([1.0, 2.4, ZTOP - ZP]).translate([19.6, -1.2, ZP]).rotate([0, 0, 60 + k * 120]).translate([128, 128, 0])
st = st - cyl(4.0, J - 14 - CUT, ZP + 1)                     # канал провода по стойке
for k, (F, Jp) in enumerate(legs):
    F = np.array(F); Jp = np.array(Jp); v = (Jp - F) / np.linalg.norm(Jp - F)
    B0 = F - v * (RL + 2)                                     # ниже стола — гнездо открыто снизу
    if k == 2:  # провод 220 В: канал Ø8 от стопы по ноге к стойке + вырез наружу в стопе
        st = st - seg(B0, Jp + np.array([0, 0, -2]), 4.0, cap=False)
        a = math.atan2(F[1] - 128, F[0] - 128)
        notch = mf.Manifold.cube([30, 9, 4.0]).translate([0, -4.5, -1]) + mf.Manifold.cube([30, 6.364, 6.364]).translate([0, -3.182, -3.182]).rotate([45, 0, 0]).translate([0, 0, 3.0])
        st = st - notch.rotate([0, 0, math.degrees(a)]).translate([F[0], F[1], 0])   # вырез с потолком «домиком» 45°
print('плечо %.1f, верх воротника %.1f, ok=%s' % (ZS, ZTOP, st.status() == mf.Error.NoError))
T = tm(st); print('объём %.0f см3, габарит %s' % (T.volume / 1000, T.extents.round(1)))
T.export('podstavka3.stl'); np.save('lock3.npy', np.array([ZS, PL_T, RC, RG]))
