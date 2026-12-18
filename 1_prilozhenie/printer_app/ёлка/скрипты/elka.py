"""Ёлка на подарке — спиннер-топпер: коробка с лентой (неподвижно, пробка №9 снизу), ёлка 3 яруса + звезда крутятся на оси.
Печать стоя, без поддержек; вся фигурка крутится на оси, пробка — отдельно, вдавливается в ось: все нависания ≤ 45° (кроме нижних кромок боковых лучей звезды ~50°).
python3 elka.py [масштаб ёлки]  → outa/ёлка_спиннер.glb"""
import sys, os, numpy as np, manifold3d as mf, trimesh

S = float(sys.argv[1]) if len(sys.argv) > 1 else 1.0       # масштаб ёлки и коробки (ось и пробка — всегда как есть)
SEG = 96
CL, RA, RR = 0.4, 2.8, 3.6                                  # зазор, ось Ø5,6, выступ-держатель Ø7,2
PW, PL, PH = 8.55, 12.8, 2.2                                # пробка №9
RED, GREEN, WHITE = (200, 32, 40), (38, 150, 75), (242, 240, 234)

def oval(w, l, n=96):
    u = np.linspace(0, 2 * np.pi, n, endpoint=False); return mf.CrossSection([np.c_[l / 2 * np.cos(u), w / 2 * np.sin(u)]])
def sq(a, b=None):
    b = a if b is None else b; return mf.CrossSection.square((a, b), True)
def box(x0, y0, z0, x1, y1, z1): return mf.Manifold.cube((x1 - x0, y1 - y0, z1 - z0)).translate((x0, y0, z0))

# ---------------- коробка-подарок (крутится вместе с ёлкой; низ — на столе принтера) ----------------
B = 18.0 * S; BH = 9.0 * S; LH = 2.5 * S; LIP = 0.5 * S; RW = 3.0 * S; RT = 0.5
zb0 = 0.0; zb1 = zb0 + BH; zl1 = zb1 + LH
body = sq(B).extrude(BH)
lid = mf.Manifold.batch_hull([sq(B).extrude(0.01).translate((0, 0, zb1 - 0.01)), sq(B + 2 * LIP).extrude(0.01).translate((0, 0, zb1 + LIP)),
                              sq(B + 2 * LIP).extrude(0.01).translate((0, 0, zl1 - 0.01))])      # крышка шире на 0,5 — снизу фаска 45°
def rib_side(w_out, z0, z1, chamf):
    out = mf.Manifold()
    for rot in (0, 90):
        r1 = box(-RW / 2, -w_out - RT, z0, RW / 2, w_out + RT, z1)
        if chamf:                                            # ступенька ленты под крышкой — фаской
            r1 = mf.Manifold.batch_hull([box(-RW / 2, -B / 2 - RT, z0 - LIP, RW / 2, B / 2 + RT, z0 - LIP + 0.01), r1])
        out = out + r1.rotate((0, 0, rot))
    return out
rib = rib_side(B / 2, 0.0, zb1, False) + rib_side(B / 2 + LIP, zb1 + LIP, zl1, True)
rib = rib + box(-RW / 2, -B / 2 - LIP, zl1 - 0.01, RW / 2, B / 2 + LIP, zl1 + RT) + box(-B / 2 - LIP, -RW / 2, zl1 - 0.01, B / 2 + LIP, RW / 2, zl1 + RT)
gift = body + lid + rib
TR = 2.0 * S                                                # видимый ствол между коробкой и ёлкой
zt = zl1 + RT + TR                                          # низ ёлки
TRK = 4.6 * S                                               # ствол-подставка под ёлкой (на фото — широкий)
trunk = mf.Manifold.cylinder(TR + 0.6, TRK, TRK, SEG).translate((0, 0, zl1 + RT - 0.3))

# ---------------- ось внутри коробки (как у наших спиннеров), снизу гнездо под штырь пробки ----------------
Z1, ZA = 0.8, 7.5                                            # выступ-держатель, верх оси
a = [(0.0, 0.0), (RA - 0.4, 0.0), (RA, 0.4), (RA, Z1), (RR, Z1 + (RR - RA)), (RA, Z1 + 2 * (RR - RA)), (RA, ZA), (0.0, ZA + RA)]
axle = mf.Manifold.revolve(mf.CrossSection([np.array(a)]), SEG)
PEG_D, PEG_H = 3.0, 3.0
sock = mf.Manifold.revolve(mf.CrossSection([np.array([(0, -1), (PEG_D / 2 + 0.05, -1), (PEG_D / 2 + 0.05, PEG_H + 0.3), (0, PEG_H + 0.3 + PEG_D / 2)])]), 48)
axle = axle - sock
bore = mf.Manifold.revolve(mf.CrossSection([np.array([(0.0, -1.0)] + a[1:] + [(0.0, ZA + RA)])]).offset(CL, mf.JoinType.Round, 2.0, 48), SEG)
bore = bore + mf.Manifold.revolve(mf.CrossSection([np.array([(0, -0.5), (RA + 1.0, -0.5), (RA + 1.0, 0.0), (RA + 0.4, 0.6), (0, 0.6)])]), SEG)
gift = gift - bore
stand = axle

# ---------------- пробка №9 (печатается рядом, вдавливается штырём в низ оси) ----------------
BOSS = 0.6                                                   # бобышка под осью: низ коробки не трётся о пробку
plug = mf.Manifold.batch_hull([oval(PW - 0.8, PL - 0.8).extrude(0.01), oval(PW, PL).extrude(0.01).translate((0, 0, 0.4)),
                               oval(PW, PL).extrude(0.01).translate((0, 0, PH - 0.01))])
plug = plug + mf.Manifold.cylinder(BOSS + 0.01, RA - 0.2, RA - 0.2, SEG).translate((0, 0, PH - 0.01))
peg = mf.Manifold.revolve(mf.CrossSection([np.array([(0, 0), (PEG_D / 2 + 0.08, 0), (PEG_D / 2 + 0.08, PEG_H - 0.5), (PEG_D / 2 - 0.3, PEG_H), (0, PEG_H)])]), 48)
plug = plug + peg.translate((0, 0, PH + BOSS - 0.01))       # штырь на 0,16 толще гнезда — сидит натугом

# ---------------- ёлка: 3 гранёных яруса (10 граней) ----------------
k = S
prof = [(TRK, 0), (10.0 * k, (10.0 - 4.6) * k), (5.8 * k, 8.6 * k), (8.4 * k, 11.2 * k), (4.6 * k, 14.2 * k), (6.6 * k, 16.2 * k), (0.0, 16.2 * k + 6.6 * k)]
prof = [(r, zz + zt) for r, zz in prof]
outer = mf.Manifold.revolve(mf.CrossSection([np.array([(0.0, zt)] + prof)]), 10)
tree = outer

# ---------------- звезда: гранёная, в плоскости XZ, нижние лучи упираются в верхний ярус ----------------
Ro, Ri = 8.0 * k, 3.6 * k
t_mid, t_edge = 4.4 * k, 1.2 * k
ang = [np.radians(90 + 36 * i) for i in range(10)]
rad = [Ro if i % 2 == 0 else Ri for i in range(10)]
apex_z = prof[-1][1]
# нижние концы лучей (−54°, −126°) — на поверхности конуса верхнего яруса (наклон 45°), чуть утоплены
tip_x = Ro * np.cos(np.radians(54))
cone_z_at = lambda r: (zt + 16.2 * k) + (6.6 * k - r)
zc = cone_z_at(tip_x) + Ro * np.sin(np.radians(54)) - 0.4
P2 = [(rad[i] * np.cos(ang[i]), zc + rad[i] * np.sin(ang[i])) for i in range(10)]
V = [(0, t_mid / 2, zc), (0, -t_mid / 2, zc)]
for x, zz in P2: V.append((x, t_edge / 2, zz))
for x, zz in P2: V.append((x, -t_edge / 2, zz))
F = []
for i in range(10):
    j = (i + 1) % 10
    F.append((0, 2 + i, 2 + j)); F.append((1, 12 + j, 12 + i))
    F.append((2 + i, 12 + i, 12 + j)); F.append((2 + i, 12 + j, 2 + j))
star_t = trimesh.Trimesh(np.array(V, float), np.array(F), process=True)
if star_t.volume < 0: star_t.invert()
star = mf.Manifold(mf.Mesh(vert_properties=np.asarray(star_t.vertices, np.float32), tri_verts=np.asarray(star_t.faces, np.uint32)))
# цвета звезды: красная кайма ~0,9 мм, внутри лучи пополам белый/красный (сектора между рёбрами)
inner2d = mf.CrossSection([np.array(P2) - np.array([0, zc])]).offset(-0.6 * k, mf.JoinType.Miter)
inner = inner2d.extrude(20).translate((0, 0, -10)).rotate((90, 0, 0)).translate((0, 0, zc))   # из XY (y=z) в XZ
inner_star = star ^ inner
whites, reds = [], []
for i in range(10):
    a0, a1 = ang[i], ang[(i + 1) % 10] + (2 * np.pi if i == 9 else 0)
    wed = np.array([(0, 0), (30 * np.cos(a0), 30 * np.sin(a0)), (30 * np.cos((a0 + a1) / 2) * 1.5, 30 * np.sin((a0 + a1) / 2) * 1.5), (30 * np.cos(a1), 30 * np.sin(a1))])
    w = mf.CrossSection([wed]).extrude(20).translate((0, 0, -10)).rotate((90, 0, 0)).translate((0, 0, zc))
    (whites if i % 2 == 0 else reds).append(inner_star ^ w)
star_white = mf.Manifold.batch_boolean(whites, mf.OpType.Add)
star_red = star - star_white
tree = tree - star                                          # звезда поверх ёлки
rotor = gift + trunk + tree + star_red + star_white

# ---------------- проверки ----------------
def gap(a_, b_):
    return min(a_.rotate((0, 0, float(g))).min_gap(b_, 2.0) for g in range(0, 360, 15))
g = gap(rotor, stand)
held = rotor.translate((0, 0, 1.0)).min_gap(stand, 0.5) < 1e-3
bodies = len([p for p in rotor.decompose() if p.volume() > 0.01])
_m = rotor.to_mesh(); _t = trimesh.Trimesh(np.asarray(_m.vert_properties)[:, :3], np.asarray(_m.tri_verts), process=False)
unbal = float(np.hypot(*_t.center_mass[:2]))
top = rotor.bounding_box()[5]
print(f'зазор {g:.2f}, держится {held}, тел ротора {bodies}, дисбаланс {unbal:.2f} мм, высота {top:.1f} мм, '
      f'объём коробки {stand.volume() / 1000:.2f} см³, ёлки {tree.volume() / 1000:.2f}, звезды {star.volume() / 1000:.2f}')

parts = [('коробка_красный', gift + trunk, RED), ('ёлка_зелёный', tree, GREEN), ('звезда_красный', star_red, RED),
         ('звезда_белый', star_white, WHITE), ('ось_красный', stand, RED)]
sc = trimesh.Scene()
for n, m, col in parts:
    me = m.to_mesh(); v = np.asarray(me.vert_properties)[:, :3].astype(float); f_ = np.asarray(me.tri_verts)
    w = np.c_[v[:, 0], v[:, 2], -v[:, 1]]                   # glTF: Y вверх
    sc.add_geometry(trimesh.Trimesh(w, f_, vertex_colors=np.c_[np.tile(col, (len(v), 1)), np.full(len(v), 255)].astype(np.uint8), process=False), n)
os.makedirs('outa', exist_ok=True)
sc.export('outa/ёлка_спиннер.glb')
sp = trimesh.Scene(); me = plug.to_mesh(); v = np.asarray(me.vert_properties)[:, :3].astype(float)
sp.add_geometry(trimesh.Trimesh(np.c_[v[:, 0], v[:, 2], -v[:, 1]], np.asarray(me.tri_verts), vertex_colors=np.c_[np.tile(RED, (len(v), 1)), np.full(len(v), 255)].astype(np.uint8), process=False), 'пробка_красный')
sp.export('outa/ёлка_пробка.glb')
print('штырь в гнездо: натяг', round(0.08 - 0.05, 2), 'мм на сторону; пробка', plug.bounding_box())
