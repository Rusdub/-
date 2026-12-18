"""Тотем-спиннер из присланной модели: палки между подиумом/телом/головой вырезаны, верх опущен с утапливанием,
ось — отдельная вставка (пробка №9 + штырь с защёлкой, mech.py). Подпорок нет.  python3 totem3.py имя"""
import sys, os, json, numpy as np, manifold3d as mf, trimesh
from scipy.spatial import cKDTree
import mech, mech2
from totem2 import WIN, FAC, PAL, man, mesh, bands
HF = 20.6                 # фигурка 22 мм + вставка = 25
SINK = 0.7
SINKN = {'олень': 1.8, 'пряник': 1.8, 'барашек': 1.3}   # тонкая шея над подиумом — опустить глубже, чтобы не было видно гнезда
HUB_R = mech.RP + mech.CLR + mech.CH + mech.WALLH
HUB_Z = mech.LP + mech.ROOF + mech.WALLH
def thicken(V, F, MIN=0.85):
    from scipy.sparse import coo_matrix
    m = trimesh.Trimesh(V, F, process=False); N = m.vertex_normals; org = V - N * 1e-3
    loc, ri, _ = m.ray.intersects_location(org, -N, multiple_hits=False)
    t = np.full(len(V), np.inf); t[ri] = np.linalg.norm(loc - org[ri], axis=1)
    push = np.clip((MIN - t) / 2, 0, 0.3)
    e = m.edges_unique; A = coo_matrix((np.ones(len(e) * 2), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), shape=(len(V), len(V))).tocsr()
    deg = np.maximum(np.asarray(A.sum(1)).ravel(), 1); p = push.copy()
    for _ in range(6): p = np.maximum(push, (A @ p) / deg * 0.9)
    r = np.hypot(V[:, 0], V[:, 1]); p[(r < mech2.RS + 0.6) & (V[:, 2] < 1.0)] = 0      # ось не трогать
    return V + N * p[:, None]

def build(n):
    d = np.load(f'raw/{n}_clean.npz'); V, F, Cc = d['V'], d['F'], d['C']
    bs, (C, lo, H, area, zz) = bands(n)
    M = man(V, F)
    if bs:
        a, b = bs[0]; sel = (V[:, 2] > a) & (V[:, 2] < b); ax = V[sel, :2].mean(0)
    else:
        ii = np.argwhere(C[:, :, int((-22 - lo[2]) / H):int((-18 - lo[2]) / H)] >= 0); ax = lo[:2] + (ii[:, :2].mean(0) + 0.5) * H
    pieces, rest, shift, joints = [], M, 0.0, []
    for a, b in bs:
        up, low = rest.split_by_plane((0, 0, 1), a)
        up2, mid = up.split_by_plane((0, 0, 1), b)
        pieces.append(low.translate((0, 0, -shift))); joints.append(a - shift)
        shift += b - a + SINKN.get(n, SINK); rest = up2
    pieces.append(rest.translate((0, 0, -shift)))
    fig = mf.Manifold.batch_boolean(pieces, mf.OpType.Add)
    bb = fig.bounding_box(); z0 = bb[2]; s = HF / (bb[5] - bb[2])
    fig = fig.translate((-ax[0], -ax[1], -z0)).scale((s, s, s)); joints = [(j - z0) * s for j in joints]
    _m = fig.to_mesh(); com = trimesh.Trimesh(np.asarray(_m.vert_properties)[:, :3], np.asarray(_m.tri_verts), process=False).center_mass
    fig = fig.translate((-com[0], -com[1], 0)); ax = ax + com[:2] / s
    info = {}
    # гнездо должно целиком сидеть в подиуме: если подиум тоньше — подиум продлеваю вниз по его же контуру
    def cover(f):
        hb = mech.hub()
        for z in np.arange(0.15, 8, 0.1):
            circ = hb.slice(float(z))                                  # сечение стенки гнезда на этой высоте
            sl = f.slice(z); outer = [p for p in sl.to_polygons() if mf.CrossSection([p]).area() > 0]   # внутренние полости (канал от палки) не в счёт — гнездо их заполнит
            dfc = (circ - mf.CrossSection(outer, mf.FillRule.Positive)).area()
            if os.environ.get("DBG"): print("cover", round(z, 2), round(dfc, 2), round(sl.area(), 1))
            if dfc > 0.6: return z          # гнездо высовывается наружу
        return 8.0
    k, dext = 1.0, 0.0
    def foot(f):
        sl = f.slice(0.1); fl = sl.hull() if n in ('ёлка', 'котёнок') else sl
        return max(float(np.hypot(*np.asarray(p).T).max()) for p in fl.to_polygons())
    for _ in range(3):                           # полка под всё дно подиума; высота всего тотема 25
        R = max(5.1, foot(fig.scale((k, k, k))) + 0.15); Zb, cc = mech2.zb(R); k = (25.0 - Zb) / HF
    info.update(shelf_R=round(R, 2), Zb=round(Zb, 2), cone=round(cc, 2))
    fig = fig.scale((k, k, k))
    if dext > 0:
        ztop = (joints[0] * k - 0.4) if joints else 1.0              # контур подиума целиком (тарелка пряника — по краю, а не по ножке)
        prj = mf.CrossSection.batch_boolean([fig.slice(float(z)) for z in np.arange(0.15, max(ztop, 0.3), 0.15)], mf.OpType.Add)
        zfull = next((float(z) for z in np.arange(0.15, max(ztop, 0.3), 0.1) if fig.slice(float(z)).hull().area() >= 0.97 * prj.hull().area()), 0.15)
        ext = prj.offset(-0.05, mf.JoinType.Round).simplify(0.01).extrude(dext + zfull + 0.1)   # под краем подиума без щели и навесов
        info['ext_fill_mm'] = round(zfull, 2)
        fig = fig.translate((0, 0, dext)) + ext
    info['podium_ext_mm'] = round(dext, 2); joints = [j * k + dext for j in joints]
    cen = V[F].mean(1); keep = np.ones(len(cen), bool); dz = np.zeros(len(cen)); acc = 0
    for a, b in bs:
        keep &= ~((cen[:, 2] > a) & (cen[:, 2] < b)); acc += b - a + SINKN.get(n, SINK); dz[cen[:, 2] >= b] = acc
    cen2 = (np.c_[cen[:, 0] - ax[0], cen[:, 1] - ax[1], cen[:, 2] - dz - z0] * s)[keep] * k + [0, 0, dext]; col2 = Cc[keep]
    info.update(name=n, scale=round(s * k, 4), joints=[round(j, 2) for j in joints])
    # гнездо: где фигурка тоньше стенки — стенка цилиндром (только там)
    sl0 = fig.slice(0.1); outer0 = [p for p in sl0.to_polygons() if mf.CrossSection([p]).area() > 0]
    fl0 = mf.CrossSection(outer0, mf.FillRule.Positive)
    if n in ('ёлка', 'котёнок'): fl0 = sl0.hull()                    # коробка и камин стоят на ножках/рамке — дно сплошное по габариту
    fig = fig + fl0.offset(-0.05, mf.JoinType.Round).extrude(0.8)   # сплошное дно: полость снизу (коробка ёлки, камин) — не опора
    fig = fig + mech2.pin(Zb).translate((0, 0, -Zb))
    ps = sorted(fig.decompose(), key=lambda p: -p.volume())
    info['parts'] = [round(p.volume(), 1) for p in ps[:4]]
    necks = []
    while len(ps) > 1 and ps[1].volume() > 0.5:      # разъединилось — минимальная шейка у стыка
        top = ps[1]; tb = top.bounding_box(); zc = tb[2]; r = 1.2
        while r < 3.0:
            c = mf.Manifold.cylinder(1.6, r, r, 48).translate((0, 0, zc - 0.8))
            if len((fig + c).decompose()) < len(fig.decompose()): break
            r += 0.2
        fig = fig + c; necks.append((round(zc, 2), round(r, 1)))
        ps = sorted(fig.decompose(), key=lambda p: -p.volume())
    info['necks'] = necks
    info['dropped_mm3'] = round(sum(p.volume() for p in ps[1:]), 2); fig = ps[0]
    base, _ = mech2.base(R); figw = fig.translate((0, 0, Zb))
    gap = min(figw.rotate((0, 0, float(g))).min_gap(base, 2.0) for g in range(0, 360, 15))      # напечатано раздельно при любом повороте
    held = (figw.translate((0, 0, 1.2)) ^ base).volume() > 0.01 and (figw.translate((0.6, 0, 0)) ^ base).volume() > 0.01
    info['base_bodies'] = len(base.decompose()); info['base_vol'] = round(base.volume(), 1)
    bb = fig.bounding_box()
    # острова (нижние точки свисающих деталей) — только отчёт
    isl, prev = [], None
    for z in np.arange(0.3, bb[5], 0.2):
        cs = fig.slice(z)
        if prev is not None:
            for c in cs.decompose():
                if c.area() > 0.005 and (c ^ prev.offset(0.2, mf.JoinType.Round)).area() < 0.01:
                    b_ = c.bounds(); isl.append((round(float(z), 1), round(c.area(), 2)))
        prev = cs
    Vf, Ff = mesh(fig)
    tm = trimesh.Trimesh(Vf, Ff, process=False)
    info.update(gap=round(gap, 2), held=held, unbalance_mm=round(float(np.hypot(*tm.center_mass[:2])), 2), height=round(bb[5], 2),
                width=round(max(bb[3] - bb[0], bb[4] - bb[1]), 1), bodies=len(fig.decompose()), islands=isl,
                bands=[(round(a_, 1), round(b_, 1)) for a_, b_ in bs], volume=round(fig.volume(), 1))
    # цвет
    tree = cKDTree(cen2); dd, nn = tree.query(Vf[Ff].mean(1), workers=-1); Cf = col2[nn]
    cc = Vf[Ff].mean(1); zf = cc[:, 2]; rf = np.hypot(cc[:, 0], cc[:, 1]); far = dd > 0.12
    ang = np.linspace(0, 2 * np.pi, 24, endpoint=False)
    for zb in np.unique(np.round(zf[far] * 2) / 2):              # добавленное — цвет кольца фигурки на той же высоте
        m_ = far & (np.round(zf * 2) / 2 == zb)
        _, nr = tree.query(np.c_[(HUB_R + 0.8) * np.cos(ang), (HUB_R + 0.8) * np.sin(ang), np.full(24, max(zb, 0.2))])
        Cf[m_] = np.bincount(col2[nr], minlength=4).argmax()
    _, nr = tree.query(np.c_[(HUB_R + 0.8) * np.cos(ang), (HUB_R + 0.8) * np.sin(ang), np.full(24, 0.3)])
    if n == 'котёнок': Cf[far & (zf > 0.3) & (zf < 0)] = 1                     # стенка гнезда видна только в топке камина — там тёмное
    if dext > 0:                                                   # продлённый подиум — цвет боковины подиума
        N_ = np.cross(Vf[Ff[:, 1]] - Vf[Ff[:, 0]], Vf[Ff[:, 2]] - Vf[Ff[:, 0]]); A_ = np.linalg.norm(N_, axis=1); nz = np.abs(N_[:, 2]) / np.maximum(A_, 1e-12)
        side = (zf > dext + 0.1) & (zf < dext + 1.2) & (nz < 0.5) & (rf > HUB_R + 1)
        sc_ = np.bincount(Cf[side], weights=A_[side], minlength=4).argmax() if side.any() else Cf[zf > dext].astype(int)[0]
        if n == 'снеговик': sc_ = 0                                 # сугроб белый (серые тени в текстуре — не чёрный)
        Cf[zf < dext + 0.05] = sc_; info['ext_color'] = int(sc_)
    if n == 'снеговик': Cf[(zf > 17.5) & (Cf == 0)] = 1      # цилиндр шляпы — чёрный (серые блики в текстуре)
    if n == 'пряник':
        Cf[(zf > 15.5) & (Cf == 2)] = 1                     # красные ободки у глаз — нет, глаза чёрные
        Cf[(zf < joints[0]) & (Cf == 1)] = 2                # тарелка: тени в текстуре — красная, не чёрная
    info['base_color'] = int(np.bincount(col2[nr], minlength=4).argmax())
    if n == 'снеговик': info['base_color'] = 0
    Cf[zf < 0] = info['base_color']              # ось — цвет подставки: меньше смен сопла
    Vf = thicken(Vf, Ff); Vf[:, 2] = np.maximum(Vf[:, 2], mech2.Z_K0 - Zb) + Zb       # фигурка над полкой; ниже низа шишки ничего
    Vb, Fb = mesh(base); info['base_minz'] = float(Vb[:, 2].min()); info['fig_minz'] = round(float(Vf[:, 2].min()), 3)
    print(json.dumps(info, ensure_ascii=False))
    return (Vf, Ff, Cf), info, (Vb, Fb)

if __name__ == '__main__':
    import pickle
    os.makedirs('out4', exist_ok=True)
    for n in sys.argv[1:]:
        f, info, b = build(n)
        pickle.dump(dict(fig=f, info=info, base=b), open(f'out4/{n}.pkl', 'wb'))
