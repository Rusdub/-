import pickle, numpy as np, manifold3d as mf, trimesh, mech, sys
from totem2 import man
NAMES = sys.argv[1:] or 'котёнок олень пингвин пряник санта барашек снеговик ёлка'.split()
PN = ['белый', 'чёрный', 'красный', 'зелёный']
ins = mech.insert(); Z = mech.ZSEAT; rb = mech.RP + mech.CLR
for n in NAMES:
    d = pickle.load(open(f'out3/{n}.pkl', 'rb')); V, F, C = d['fig']; f = man(V, F); bb = f.bounding_box()
    tm = trimesh.Trimesh(V, F, process=False)
    # стенка вокруг гнезда: по слоям, минимальная толщина кольца
    wall = []
    for z in np.arange(0.2, mech.LP + 0.25, 0.3):
        s = f.slice(float(z)); circ = mf.CrossSection.circle(rb + 0.05, 64)
        for w in np.arange(0.1, 3.0, 0.1):
            if (mf.CrossSection.circle(rb + w, 64) - s - circ).area() > 0.05: wall.append(round(w - 0.1, 1)); break
    # острова (начинаются в воздухе) — с цветом
    isl, prev = [], None; cen = V[F].mean(1)
    for z in np.arange(0.3, bb[5], 0.2):
        cs = f.slice(float(z))
        if prev is not None:
            for c in cs.decompose():
                if c.area() > 0.02 and (c ^ prev.offset(0.25, mf.JoinType.Round)).area() < 0.01:
                    b = c.bounds(); x, y = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
                    k = np.argmin(np.linalg.norm(cen - [x, y, z], axis=1))
                    isl.append((round(float(z), 1), round(x, 1), round(y, 1), round(c.area(), 2), PN[C[k]]))
        prev = cs
    # нависания положе 45° без опоры (площадь проекции)
    nrm = tm.face_normals; down = (nrm[:, 2] < -0.72) & (cen[:, 2] > 0.3)
    ov = tm.area_faces[down].sum()
    # тонкое (< 0,8)
    thin = 0; tot = 0
    for z in np.arange(0.3, bb[5], 0.3):
        s = f.slice(float(z)); tot += s.area(); thin += s.area() - s.offset(-0.4, mf.JoinType.Round).offset(0.4, mf.JoinType.Round).area()
    # люфт и наклон на оси
    fz = V[F][:, :, 2].max(1) < 0.01; contact = tm.area_faces[fz].sum()
    tilt = np.degrees(np.arctan(2 * mech.CLR / mech.LP))
    com = tm.center_mass
    print(f'{n}: высота {bb[5]:.1f}, на столе {contact:.0f} мм², низ z={V[:,2].min():.2f}, тел {len(f.decompose())}, центр тяжести от оси {np.hypot(*com[:2]):.2f} мм на высоте {com[2]:.1f}')
    print(f'   стенка гнезда мин {min(wall) if wall else "?"} мм (по слоям {wall}); тоньше 0,8: {thin/tot*100:.1f}% площади; нависания >45°: {ov:.1f} мм²')
    print(f'   острова в воздухе: {isl}')
print(f'вставка: зазор на сторону {mech.CLR}, глубина {mech.LP}, наклон в люфте до {np.degrees(np.arctan(2*mech.CLR/mech.LP)):.1f}° (если толкнуть), сдвиг оси {mech.CLR} мм')
