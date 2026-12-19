"""Светильник V2 «как на фото», 24 см. Подставка: тонкая стойка Ø30 с раструбом под плафон, 3 ноги-капсулы Ø34 под 33°.
Ноги 1 и 2: по батарее 18650 (гнездо Ø19,2 ×70 вдоль ноги, вставлять снизу через стопу). Нога 3: отсек 26×12×48 под модуль
зарядки + вырез под провод в стопе. Провода — каналы Ø6 по ногам к стойке и Ø8 по стойке к патрону.
Наверху воротник Ø65 с гнездом патрона E27 (внутри плафона) и байонетный паз; плафон — дно 2,4 мм с отверстием R33 и 3 язычками."""
import math, numpy as np, trimesh, manifold3d as mf
SC = 240 / 225.0
s = trimesh.load('Svetilnik-V2-Sborka.glb')
T, g = s.graph['01_Plafon']; pl = s.geometry[g].copy(); pl.apply_transform(T); pl.apply_scale(1000 * SC)
pl.apply_transform(trimesh.transformations.rotation_matrix(math.pi / 2, [1, 0, 0]))
pl.apply_translation([128 - pl.bounds[:, 0].mean(), 128 - pl.bounds[:, 1].mean(), -pl.bounds[0][2]])
ZS = 240 - pl.extents[2]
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
RL, CUT = 18.0, 5.0                                          # радиус ноги; стопа срезана на 5 мм — наклон низа ≤45°
J = 72.0; FR = 46.0                                          # где ноги сходятся; радиус стоп
st = mf.Manifold()
legs = []
for k in range(3):
    a = math.radians(90 + 120 * k)
    F = (128 + FR * math.cos(a), 128 + FR * math.sin(a), RL); Jp = (128 + 6 * math.cos(a), 128 + 6 * math.sin(a), J)
    legs.append((F, Jp)); st = st + seg(F, Jp, RL)
st = (st - mf.Manifold.cube([400, 400, CUT]).translate([-72, -72, 0])).translate([0, 0, -CUT])
legs = [((F[0], F[1], F[2] - CUT), (Jp[0], Jp[1], Jp[2] - CUT)) for F, Jp in legs]
st = st + cyl(15, J - 6 - CUT, ZS - 18) + cyl(15, ZS - 18, ZS, 33.6)   # стойка от схода ног + раструб 45° под плечо
PL_T = 2.4; RC = 32.5; RG = 30.0; ZTOP = ZS + 30
st = st + cyl(RC, ZS, ZTOP)
st = st - rev([(RG, ZS), (RC + 1, ZS), (RC + 1, ZS + PL_T + 0.6 + (RC + 1 - RG)), (RG, ZS + PL_T + 0.6)])
for k in range(3):
    st = st - mf.Manifold.cube([RC + 2 - (RG - 0.2), 13.0, ZTOP - ZS + 1]).translate([RG - 0.2, -6.5, ZS]).rotate([0, 0, k * 120]).translate([128, 128, 0])
ZP = ZS - 2
st = st - cyl(20.6, ZP, ZTOP + 1)
for k in range(3):
    st = st + mf.Manifold.cube([1.0, 2.4, ZTOP - ZP]).translate([19.6, -1.2, ZP]).rotate([0, 0, 60 + k * 120]).translate([128, 128, 0])
st = st - cyl(4.0, J - 14 - CUT, ZP + 1)                     # канал провода по стойке
for k, (F, Jp) in enumerate(legs):
    F = np.array(F); Jp = np.array(Jp); v = (Jp - F) / np.linalg.norm(Jp - F)
    B0 = F - v * (RL + 2)                                     # ниже стола — гнездо открыто снизу
    if k < 2:   # 18650: Ø19,2, глубина 70 от стопы + конус в конце
        st = st - seg(B0, F + v * 52, 9.6, cap=False) - seg(F + v * 52, F + v * 60, 9.6, 3.0, cap=False)
        st = st - seg(F + v * 58, Jp + np.array([0, 0, -2]), 3.0, cap=False)
        for q in range(3):                                    # 3 ребра-зажима
            ang = math.radians(q * 120); w = np.cross(v, [0, 0, 1.0]); w /= np.linalg.norm(w); u = np.cross(v, w)
            off = (math.cos(ang) * w + math.sin(ang) * u) * 9.3
            st = st + seg(F + off, F + v * 50 + off, 0.7, cap=False)
    else:       # модуль зарядки 26×12×48 + вырез под провод в стопе наружу
        st = st - seg(B0, F + v * 34, 8.0, cap=False) - seg(F + v * 34, F + v * 40, 8.0, 3.0, cap=False)
        st = st - seg(F + v * 38, Jp + np.array([0, 0, -2]), 3.0, cap=False)
        a = math.atan2(F[1] - 128, F[0] - 128)
        st = st - mf.Manifold.cube([30, 9, 6.5]).translate([0, -4.5, -1]).rotate([0, 0, math.degrees(a)]).translate([F[0], F[1], 0])
print('плечо %.1f, верх воротника %.1f, ok=%s' % (ZS, ZTOP, st.status() == mf.Error.NoError))
T = tm(st); print('объём %.0f см3, габарит %s' % (T.volume / 1000, T.extents.round(1)))
T.export('podstavka2.stl'); pl.export('plafon_scaled.stl'); np.save('lock2.npy', np.array([ZS, PL_T, RC, RG]))
