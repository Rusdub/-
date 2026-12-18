import sys, pickle, numpy as np, manifold3d as mf, trimesh
from totem2 import plug
def man(V, F): return mf.Manifold(mf.Mesh(vert_properties=np.array(V, np.float32, order="C"), tri_verts=np.array(F, np.uint32, order="C")))
Vp, Fp = plug(); P = man(Vp, Fp); ptop = P.bounding_box()[5]
for n in sys.argv[1:]:
    d = pickle.load(open(f'out2/{n}.pkl', 'rb')); fig = man(*d['fig'][:2]); ax = man(*d['axle'][:2])
    # посадка: фигурка опускается на ось до касания
    lo, hi = 0.0, 2.0
    for _ in range(25):
        m = (lo + hi) / 2
        if fig.translate((0, 0, -m)).min_gap(ax, 0.01) < 1e-4: hi = m
        else: lo = m
    drop = hi
    # пробка под осью: верх штырька/бобышки = низ оси; низ фигурки после посадки над верхом овала
    boss_top = 2.2 + 1.0
    clear = (0 - drop) - (2.2 - boss_top)      # низ фигурки относительно верха овала пробки
    tm = trimesh.Trimesh(*d['fig'][:2], process=False); com = tm.center_mass
    # острова и тонкое по слоям 0,2
    isl, thin, prev = [], 0.0, None; tot = 0.0
    for z in np.arange(0.3, fig.bounding_box()[5], 0.2):
        cs = fig.slice(z); tot += cs.area()
        th = cs.area() - cs.offset(-0.2, mf.JoinType.Round).offset(0.2, mf.JoinType.Round).area(); thin += th
        if prev is not None:
            for c in cs.decompose():
                if (c ^ prev.offset(0.2, mf.JoinType.Round)).area() < 0.01 and c.area() > 0.005:
                    b = c.bounds(); isl.append((round(z, 1), round((b[0] + b[2]) / 2, 1), round((b[1] + b[3]) / 2, 1), round(c.area(), 3)))
        prev = cs
    print(n, f'опускается на ось {drop:.2f} мм; зазор низ фигурки—пробка {clear:.2f} мм; центр масс от оси {np.hypot(*com[:2]):.2f} мм;',
          f'тоньше 0,4: {thin * 0.2:.1f} мм³ из {tot * 0.2:.0f}; островов {len(isl)}', isl[:8])
