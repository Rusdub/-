"""Тотем-спиннер из присланной модели БЕЗ переделки формы и цвета:
палки/ножки между подиумом, телом и головой вырезаны, верх опущен; вся фигурка крутится на оси внутри подиума
(ось печатается сразу внутри, как у ёлки), снизу в ось вдавливается пробка №9 (печатается рядом).
python3 totem2.py имя"""
import sys, os, json, numpy as np, manifold3d as mf, trimesh
from scipy.spatial import cKDTree
HF = 25.0 - 2.2 - 1.0                     # высота фигурки: всего 25 мм вместе с пробкой и бобышкой
CL, RA, RR, Z1, ZA = 0.35, 2.0, 2.7, 0.8, 5.0  # зазор, ось Ø4, держатель Ø5,4, верх оси (фигурки 10–15 мм шириной)
WALL = 1.0
PEG_D, PEG_H = 2.4, 2.6
PAL = np.array([[242, 240, 234], [30, 30, 30], [200, 32, 40], [38, 150, 75]], np.uint8)
WIN = {'котёнок': [], 'олень': [(-41.5, -31)], 'пингвин': [(-41.5, -30.5)], 'пряник': [(-41, -33)],
       'санта': [(-34, -28), (5, 8.5)], 'барашек': [(-36, -29.5), (4.5, 8.5)], 'снеговик': [(-36, -29), (3.5, 8.5)], 'ёлка': [(-30.5, -23.5)]}
FAC = {'ёлка': 2.0, 'барашек': 2.7}
SEG = 96
def rev(pts, n=SEG): return mf.Manifold.revolve(mf.CrossSection([np.array(pts, float)]), n)
def man(V, F): return mf.Manifold(mf.Mesh(vert_properties=np.array(V, np.float32, order="C"), tri_verts=np.array(F, np.uint32, order="C")))
def mesh(m):
    me = m.to_mesh(); return np.asarray(me.vert_properties)[:, :3].astype(float), np.asarray(me.tri_verts)

def thicken(V, F, MIN=0.85):
    """Тонкие места (рога, трава, корона) — до MIN мм: вершины наружу по нормали, плавно."""
    from scipy.sparse import coo_matrix
    m = trimesh.Trimesh(V, F, process=False); N = m.vertex_normals; org = V - N * 1e-3
    loc, ri, _ = m.ray.intersects_location(org, -N, multiple_hits=False)
    t = np.full(len(V), np.inf); t[ri] = np.linalg.norm(loc - org[ri], axis=1)
    push = np.clip((MIN - t) / 2, 0, 0.3)
    e = m.edges_unique; A = coo_matrix((np.ones(len(e) * 2), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), shape=(len(V), len(V))).tocsr()
    deg = np.maximum(np.asarray(A.sum(1)).ravel(), 1); p = push.copy()
    for _ in range(6): p = np.maximum(push, (A @ p) / deg * 0.9)
    r = np.hypot(V[:, 0], V[:, 1]); p[(r < RR + CL + 0.2) & (V[:, 2] < ZA + RA + CL + 0.2)] = 0      # гнездо оси не трогать
    return V + N * p[:, None]

def bands(n):
    d = np.load(f'raw/{n}_vox.npz'); C, lo, H = d['C'], d['lo'], float(d['H'])
    area = (C >= 0).sum((0, 1)) * H * H; zz = lo[2] + (np.arange(len(area)) + 0.5) * H
    out = []
    for a, b in WIN[n]:
        idx = np.where((zz >= a) & (zz <= b))[0]; i0 = idx[np.argmin(area[idx])]; thr = area[i0] * FAC.get(n, 1.5)
        i, j = i0, i0
        while i - 1 in idx and area[i - 1] <= thr: i -= 1
        while j + 1 in idx and area[j + 1] <= thr: j += 1
        out.append((zz[i] - H / 2 + 0.25, zz[j] + H / 2 - 0.25))
    return out, (C, lo, H, area, zz)

def build(n):
    d = np.load(f'raw/{n}_clean.npz'); V, F, Cc = d['V'], d['F'], d['C']
    bs, (C, lo, H, area, zz) = bands(n)
    M = man(V, F)
    # ось: по палке (нижняя полоса) или по низу тела
    if bs:
        a, b = bs[0]; sel = (V[:, 2] > a) & (V[:, 2] < b); ax = V[sel, :2].mean(0)
    else:
        ii = np.argwhere(C[:, :, int((-22 - lo[2]) / H):int((-18 - lo[2]) / H)] >= 0); ax = lo[:2] + (ii[:, :2].mean(0) + 0.5) * H
    # вырезать полосы с палками, верх опустить
    pieces, rest, shift, joints = [], M, 0.0, []
    for a, b in bs:
        up, low = rest.split_by_plane((0, 0, 1), a)
        up2, mid = up.split_by_plane((0, 0, 1), b)
        pieces.append(low.translate((0, 0, -shift))); shift += b - a; joints.append(a - (shift - (b - a))); rest = up2
    pieces.append(rest.translate((0, 0, -shift)))
    fig = mf.Manifold.batch_boolean(pieces, mf.OpType.Add)
    bb = fig.bounding_box(); z0 = bb[2]; s = HF / (bb[5] - bb[2])
    T = lambda m: m.translate((-ax[0], -ax[1], -z0)).scale((s, s, s))
    fig = T(fig); joints = [(j - z0) * s for j in joints]
    _m = fig.to_mesh(); com = trimesh.Trimesh(np.asarray(_m.vert_properties)[:, :3], np.asarray(_m.tri_verts), process=False).center_mass
    fig = fig.translate((-com[0], -com[1], 0)); ax = ax + com[:2] / s        # ось — через центр тяжести (не виляет)
    # исходные треугольники в новом положении — для цвета
    cen = V[F].mean(1); keep = np.ones(len(cen), bool); dz = np.zeros(len(cen)); acc = 0
    for a, b in bs:
        keep &= ~((cen[:, 2] > a) & (cen[:, 2] < b)); acc += b - a; dz[cen[:, 2] >= b] = acc
    cen2 = (np.c_[cen[:, 0] - ax[0], cen[:, 1] - ax[1], cen[:, 2] - dz - z0] * s)[keep]; col2 = Cc[keep]
    # шейки на стыках (заполняют только щель под опущенной частью) + стенка вокруг оси
    def neck(zj, r):
        circ = mf.CrossSection.circle(r, 64); full = np.pi * r * r * 0.97
        inside = lambda z: (fig.slice(z) ^ circ).area() >= full
        zl = zj
        while zl > max(0.05, zj - 3) and not inside(zl): zl -= 0.1
        zu = zj
        while zu < min(HF - 0.05, zj + 3) and not inside(zu): zu += 0.1
        return mf.Manifold.cylinder(zu - zl + 0.2, r, r, 64).translate((0, 0, zl - 0.1)), (round(zl, 2), round(zu, 2))
    add = []
    info = {'name': n, 'scale': round(s, 4), 'joints': []}
    for k, zj in enumerate(joints):
        if k == 0 and zj < ZA + RA: info['joints'].append('ось'); continue          # нижний стык держит стенка вокруг оси
        c, rng = neck(zj, 2.2); add.append(c); info['joints'].append(rng)
    a = [(0.0, 0.0), (RA - 0.4, 0.0), (RA, 0.4), (RA, Z1), (RR, Z1 + (RR - RA)), (RA, Z1 + 2 * (RR - RA)), (RA, ZA), (0.0, ZA + RA)]
    bore_cs = mf.CrossSection([np.array([(0.0, -1.0)] + a[1:] + [(0.0, ZA + RA)])])
    hub = mf.Manifold.revolve(bore_cs.offset(CL + WALL, mf.JoinType.Round, 2.0, 48), SEG) ^ mf.Manifold.cube((40, 40, 40), True).translate((0, 0, 20))
    before = fig.volume()
    fig = mf.Manifold.batch_boolean([fig, hub] + add, mf.OpType.Add)
    info['added_mm3'] = round(fig.volume() - before, 1)
    ps = sorted(fig.decompose(), key=lambda p: -p.volume())       # крошки, не связанные с фигуркой, — убрать
    info['dropped_mm3'] = round(sum(p.volume() for p in ps[1:]), 2); fig = ps[0]
    struts, prev = [], None
    tmf0 = None
    for z in np.arange(0.3, fig.bounding_box()[5], 0.2):
        cs = fig.slice(z)
        if prev is not None:
            for c in cs.decompose():
                if c.area() > 0.005 and (c ^ prev.offset(0.2, mf.JoinType.Round)).area() < 0.01:
                    if tmf0 is None:
                        _m = fig.to_mesh(); tmf0 = trimesh.Trimesh(np.asarray(_m.vert_properties)[:, :3], np.asarray(_m.tri_verts), process=False)
                    b = c.bounds(); x, y = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
                    top = np.array([x, y, z + 0.35]); r0 = np.hypot(x, y) + 1e-9
                    best = None
                    for dv in ([0, 0, -1], [-x / r0 / 1.4142, -y / r0 / 1.4142, -1 / 1.4142]):   # вниз или под 45° к фигурке — что короче
                        loc, _, _ = tmf0.ray.intersects_location([top - [0, 0, 0.5]], [dv], multiple_hits=False)
                        L = np.linalg.norm(loc[0] - (top - [0, 0, 0.5])) if len(loc) else (z if dv[2] == -1 else 1e9)
                        if best is None or L < best[0]: best = (L, np.array(dv, float))
                    L, dv = best; bot = top - [0, 0, 0.5] + dv * (L + 0.5); bot[2] = max(bot[2], 0.0)
                    if L + 0.5 > 1.6:                                   # длинная подпорка видна как палка — не ставим
                        info.setdefault('tips', []).append((round(float(x), 1), round(float(y), 1), round(float(z), 1), round(c.area(), 2))); continue
                    sp = lambda p, r: mf.Manifold.sphere(r, 16).translate(tuple(p))
                    struts.append(mf.Manifold.batch_hull([sp(top, 0.5), sp(bot, 0.75)]))
                    info.setdefault('struts', []).append((round(float(x), 1), round(float(y), 1), round(float(bot[2]), 1), round(float(z), 1), round(float(L + 0.5), 1)))
        prev = cs
    if struts: fig = mf.Manifold.batch_boolean([fig] + struts, mf.OpType.Add) ^ mf.Manifold.cube((60, 60, 60), True).translate((0, 0, 30))   # ниже стола — ничего
    bore = mf.Manifold.revolve(bore_cs.offset(CL, mf.JoinType.Round, 2.0, 48), SEG)
    bore = bore + rev([(0, -0.5), (RA + 1.0, -0.5), (RA + 1.0, 0.0), (RA + 0.4, 0.6), (0, 0.6)])
    fig = fig - bore
    axle = rev(a) - rev([(0, -1), (PEG_D / 2 + 0.05, -1), (PEG_D / 2 + 0.05, PEG_H + 0.3), (0, PEG_H + 0.3 + PEG_D / 2)], 48)
    # проверки
    gap = min(fig.rotate((0, 0, float(g))).min_gap(axle, 2.0) for g in range(0, 360, 30))
    held = fig.translate((0, 0, 1.0)).min_gap(axle, 0.5) < 1e-3
    fm = fig.to_mesh(); tmf = trimesh.Trimesh(np.asarray(fm.vert_properties)[:, :3], np.asarray(fm.tri_verts), process=False)
    unbal = float(np.hypot(*tmf.center_mass[:2]))
    info.update(gap=round(gap, 2), held=held, unbalance_mm=round(unbal, 2), height=round(fig.bounding_box()[5], 2),
                width=round(max(fig.bounding_box()[3] - fig.bounding_box()[0], fig.bounding_box()[4] - fig.bounding_box()[1]), 1),
                bodies=len(fig.decompose()), bands=[(round(a_, 1), round(b_, 1)) for a_, b_ in bs])
    # цвет треугольников — от ближайшего исходного
    Vf, Ff = mesh(fig); tree = cKDTree(cen2); dd, nn = tree.query(Vf[Ff].mean(1), workers=-1); Cf = col2[nn]
    zb = joints[0] if joints else 1.0
    rr = RA + CL + WALL + 1.5; ang = np.linspace(0, 2 * np.pi, 24, endpoint=False)
    _, nr = tree.query(np.c_[rr * np.cos(ang), rr * np.sin(ang), np.full(24, max(zb - 0.3, 0.2))])
    basec = np.bincount(col2[nr], minlength=4).argmax()
    far = dd > 0.12; cc = Vf[Ff].mean(1); zf = cc[:, 2]; rf = np.hypot(cc[:, 0], cc[:, 1])
    Cf[far & (rf < RR + CL + WALL + 0.4) & (zf < ZA + RA + CL + WALL + 0.5)] = basec          # стенка вокруг оси — цвет подиума
    for k, zj in enumerate(joints):
        if k == 0: continue
        _, nk = tree.query(np.c_[3.0 * np.cos(ang), 3.0 * np.sin(ang), np.full(24, zj + 0.8)])
        Cf[far & (rf < 2.6) & (np.abs(zf - zj) < 3.5)] = np.bincount(col2[nk], minlength=4).argmax()   # шейка — цвет низа головы
    for (x, y, zb_, zt, _L) in info.get('struts', []):                                              # подпорка — цвет детали над ней
        _, nt = tree.query([[x, y, zt + 0.3]]); m_ = far & (np.hypot(cc[:, 0] - x, cc[:, 1] - y) < 1.0 + (zt - zf).clip(0)) & (zf > zb_ - 0.8) & (zf < zt + 0.5) & (rf > RR + CL + WALL + 0.4)
        Cf[m_] = col2[nt[0]]
    Vf = thicken(Vf, Ff)
    Va, Fa = mesh(axle); _, nn = tree.query(np.array([[0, 0, 0.3]])); ca = int(col2[nn[0]])
    print(json.dumps(info, ensure_ascii=False))
    return (Vf, Ff, Cf), (Va, Fa, ca), info

def plug():
    PW, PL, PH, BOSS = 8.55, 12.8, 2.2, 1.0      # бобышка 1 мм: севшая на ось фигурка не трётся о пробку
    u = np.linspace(0, 2 * np.pi, 96, endpoint=False)
    oval = lambda w, l: mf.CrossSection([np.c_[l / 2 * np.cos(u), w / 2 * np.sin(u)]])
    p = mf.Manifold.batch_hull([oval(PW - 0.8, PL - 0.8).extrude(0.01), oval(PW, PL).extrude(0.01).translate((0, 0, 0.4)), oval(PW, PL).extrude(0.01).translate((0, 0, PH - 0.01))])
    p = p + mf.Manifold.cylinder(BOSS + 0.01, RA - 0.1, RA - 0.1, SEG).translate((0, 0, PH - 0.01))
    p = p + rev([(0, 0), (PEG_D / 2 + 0.08, 0), (PEG_D / 2 + 0.08, PEG_H - 0.5), (PEG_D / 2 - 0.3, PEG_H), (0, PEG_H)], 48).translate((0, 0, PH + BOSS - 0.01))
    return mesh(p)

if __name__ == '__main__':
    import pickle
    os.makedirs('out2', exist_ok=True)
    for n in sys.argv[1:]:
        f, a, info = build(n)
        pickle.dump(dict(fig=f, axle=a, info=info), open(f'out2/{n}.pkl', 'wb'))
