"""Паровоз Санты — топпер: труба (увеличена) над питьевой дыркой, пар по шахте; кабина сплошная; ножка №9 отдельно."""
import sys, json, numpy as np, manifold3d as mf
sys.path.insert(0, '../tot')
from mech import PW, PL, STOP
S = 0.248; HOLE = np.array([0.0, 26.0]); PLUG = np.array([0.0, 9.2]); RIM = 33.3; SH = 3.0
CH0 = np.array([17.2, -22.6]); CAB = np.array([-20.0, 35.0])
info = {}
d = np.load('vox.npz'); M = mf.Manifold(mf.Mesh(vert_properties=d['V'].astype(np.float32), tri_verts=d['F'].astype(np.uint32)))
def poly(pts): c = mf.CrossSection([np.asarray(pts, float)]); return c if c.area() > 0 else mf.CrossSection([np.asarray(pts, float)[::-1]])
# 1. кабина сплошная (исходно пустая коробка с окнами — потолок висел бы в воздухе)
a = np.array([0.473, -0.881]); b = np.array([0.881, 0.473])
rect = poly([CAB + a * s + b * t for s, t in ((-22, -24), (22, -24), (22, 24), (-22, 24))])
fill = [(M.slice(float(z)) ^ rect).hull().extrude(0.6).translate((0, 0, float(z) - 0.3)) for z in np.arange(-20.0, 21.5, 0.5)]
M = M + mf.Manifold.batch_boolean(fill, mf.OpType.Add)
# 2. труба крупнее (тонкая — дым не пройдёт): ×2,2 по ширине вокруг своей оси, высота та же
K = 2.2
cyl = mf.Manifold.cylinder(40, 11.0, 11.0, 96).translate((CH0[0], CH0[1], 6.0))
old = M ^ cyl
new = old.translate((-CH0[0], -CH0[1], 0)).scale((K, K, 1)).translate((CH0[0], CH0[1], 0))
M = (M - cyl) + new + (M ^ mf.Manifold.cylinder(6.5, 11.0, 11.0, 96).translate((CH0[0], CH0[1], 0.0)))
# 3. в рамку крышки: масштаб, поворот (труба -> кабина = к центру крышки), труба над дыркой со сдвигом SH
u = (CAB - CH0) / np.linalg.norm(CAB - CH0); ang = np.degrees(np.arctan2(-1, 0) - np.arctan2(u[1], u[0]))
flue_c = HOLE - np.array([0, SH])
M = M.translate((-CH0[0], -CH0[1], 50.0)).scale((S, S, S)).rotate((0, 0, float(ang))).translate((flue_c[0], flue_c[1], 0))
bb = M.bounding_box(); M = M.translate((0, 0, -bb[2])); info['h'] = round(bb[5] - bb[2], 2)
# шахта: радиус по узкому месту трубы
zs = np.arange(4.0, M.bounding_box()[5], 0.25); rin = []
for z in zs:
    cs = M.slice(float(z)); best = None
    for p in cs.to_polygons():
        p = np.asarray(p); ar = 0.5 * np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1])
        if ar < 0 and np.hypot(*(p.mean(0) - flue_c)) < 3: best = np.sqrt(-ar / np.pi)
    rin.append(best)
ztop_hole = min([z for z, r in zip(zs, rin) if r is not None], default=None)
outer = [np.sqrt(sum(c.area() for c in M.slice(float(z)).decompose() if np.hypot(*(np.asarray(c.to_polygons()[0]).mean(0) - flue_c)) < 4) / np.pi) for z in (ztop_hole - 1.0, ztop_hole - 3.0)]
FR = 2.0
info.update(chimney_hole_z=round(float(ztop_hole), 2), chimney_outer_r=[round(x, 2) for x in outer], flue_r=round(FR, 2))
inlet = mf.CrossSection.circle(5.6, 96).translate(tuple(HOLE)) ^ mf.CrossSection.circle(RIM - 0.6, 256)
flue = mf.CrossSection.circle(FR, 64).translate(tuple(flue_c))
travel = 5.6 + SH - FR; hf = travel + 0.4
funnel = mf.Manifold.batch_hull([inlet.extrude(1).translate((0, 0, -1)), flue.extrude(0.01).translate((0, 0, hf))])
shaft = flue.extrude(30).translate((0, 0, hf - 0.3))
info['funnel_h'] = round(hf, 2)
def oval(w, l): t = np.linspace(0, 2 * np.pi, 96, endpoint=False); return mf.CrossSection([np.c_[w / 2 * np.cos(t), l / 2 * np.sin(t)]]).translate(tuple(PLUG))
sock = oval(PW + 2 * STOP + 0.3, PL + 2 * STOP + 0.3).extrude(2.25).translate((0, 0, -1)) + oval(PW + 0.2, PL + 0.2).extrude(3.2).translate((0, 0, -0.1))
# стенки вокруг воронки и гнезда (под паровозом между колёс бывает пусто)
shell = mf.Manifold.batch_hull([inlet.offset(1.0, mf.JoinType.Round).extrude(0.01), flue.offset(1.0, mf.JoinType.Round).extrude(0.01).translate((0, 0, hf + 0.8))])
collar = mf.Manifold.cylinder(15.0 - hf, FR + 1.1, FR + 1.1, 64).translate((flue_c[0], flue_c[1], hf))
sblk = oval(PW + 2 * STOP + 2.3, PL + 2 * STOP + 2.3).extrude(4.0)
clip = mf.Manifold.cylinder(80, RIM, RIM, 256).translate((0, 0, -5))
M = ((M + shell + sblk + collar) ^ clip) - funnel - shaft - sock
parts = sorted(M.decompose(), key=lambda p: -p.volume()); info['parts'] = [round(p.volume(), 1) for p in parts[:4]]
M = parts[0]
# проверка стенок шахты/воронки ≥0,8
path = funnel + shaft; opn = []
for z in np.arange(0.3, ztop_hole - 0.5, 0.4):
    ps = path.slice(float(z)); ring = ps.offset(0.8, mf.JoinType.Round) - ps
    if (ring - M.slice(float(z))).area() > 0.05: opn.append(round(float(z), 1))
info['flue_open_z'] = opn
info['bbox'] = [round(x, 1) for x in M.bounding_box()]
shq = shell.to_mesh(); np.savez('shell.npz', V=np.asarray(shq.vert_properties)[:, :3], F=np.asarray(shq.tri_verts))
vq = (funnel + shaft + sock).to_mesh(); np.savez('voids.npz', V=np.asarray(vq.vert_properties)[:, :3], F=np.asarray(vq.tri_verts))
q = M.to_mesh(); np.savez('body0.npz', V=np.asarray(q.vert_properties)[:, :3], F=np.asarray(q.tri_verts))
json.dump(dict(ang=float(ang), flue_c=flue_c.tolist(), K=K, S=S), open('xf.json', 'w'))
print(json.dumps(info, ensure_ascii=False))
