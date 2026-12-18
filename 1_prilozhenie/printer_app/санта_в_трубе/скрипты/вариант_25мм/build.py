"""Санта в трубе — топпер на крышку стакана. Печать одним заданием, без поддержек и сборки.
Рамка крышки: центр (0,0), питьевая дырка (0,26) Ø13, овал №9 (0,9.2) длинной осью по Y, борт — круг R33.5.
python3 build.py [SH]"""
import sys, json, numpy as np, manifold3d as mf, trimesh
from scipy.spatial import cKDTree
import mech3
S = float(__import__('os').environ.get('SC', 0.44)); K = S / 0.44; TH = float(sys.argv[2]) if len(sys.argv) > 2 else 28.0                      # масштаб; направление «шахта -> пробка» в осях модели
SH = float(sys.argv[1]) if len(sys.argv) > 1 else 4.5     # дырка смещена от оси шахты к дому (иначе труба вылезает за борт)
HOLE = np.array([0.0, 26.0]); HOLE_R = 6.5; PLUG = np.array([0.0, 9.2]); RIM = 33.5
WALLCHK = float(__import__("os").environ.get("WALLCHK", 1.0)); GAP = 0.5                                 # ноги — зазор
ROD_R, ROD_L = 0.6, 3.0                  # пружина ноги Ø1.3
ZCUT0 = 37.0                              # исходн. ед.: ниже кромки люка — шов не виден
def man(V, F): return mf.Manifold(mf.Mesh(vert_properties=np.array(V, np.float32, order='C'), tri_verts=np.array(F, np.uint32, order='C')))
def mesh(m):
    q = m.to_mesh(); return np.asarray(q.vert_properties)[:, :3].astype(float), np.asarray(q.tri_verts).astype(np.int64)
d = np.load('clean.npz'); V0, F0, C0 = d['V'].copy(), d['F'], d['C']
zmin = V0[:, 2].min(); V0[:, 2] -= zmin
Fc0 = np.array([-19.0, -10.0]); legs0 = [np.array([10.5, 15.3]), np.array([19.9, -5.2])]
# поворот: направление TH -> -Y
rot = -90.0 - TH
def xf2(p):
    a = np.radians(rot); R = np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]]); return (R @ ((np.asarray(p) - Fc0) * S).T).T
flue_c = HOLE + np.array([0, SH])           # ось шахты в рамке крышки (дальше от центра, чем дырка)
def xf(V):
    W = V.copy(); W[:, :2] = xf2(V[:, :2]) + flue_c; W[:, 2] *= S; return W
V = xf(V0); M = man(V, F0)
info = dict(scale=S, SH=SH)
# 1. шахта — продолжение чаши трубы вниз до низа
hz = [c for c in M.slice(88 * S).decompose()]
hole_poly = None
for p in M.slice(88 * S).to_polygons():
    p = np.asarray(p); a = 0.5 * np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1])
    if a < 0 and np.hypot(*(p.mean(0) - flue_c)) < 6: hole_poly = p
flue = mf.CrossSection([hole_poly[::-1]]).offset(-0.2, mf.JoinType.Round)
inter = None
for zz in np.arange(5.0 * K, 35.0 * K, 0.3):
    sl_ = M.slice(float(zz)); outer = mf.CrossSection([np.asarray(p) for p in sl_.to_polygons()], mf.FillRule.Positive)
    inter = outer if inter is None else inter ^ outer          # сплошь по всей высоте шахты (люк врезан в трубу спереди)
flue = flue ^ inter.offset(-1.4, mf.JoinType.Round)
fp_ = np.asarray(flue.to_polygons()[0]); yfront = np.sort(fp_[np.abs(fp_[:, 0] - flue_c[0]) < 6, 1])
flue = flue ^ mf.CrossSection.square((60, 60)).translate((-30, float(yfront[yfront < flue_c[1]].max()) + 0.05))   # волнистый перед (снег люка) срезаю — шахта выпуклая
info['flue_area'] = round(flue.area(), 1)
zfl = 84.0 * S                               # дно чаши трубы
# воронка: круг над дыркой (с запасом на неточность замера) -> сечение шахты, стенки не круче 45°
inlet = mf.CrossSection.circle(HOLE_R + 1.0, 64).translate(tuple(HOLE)) ^ mf.CrossSection.square((40, 40)).translate((-20, RIM - 0.7 - 40))   # сзади не ближе 0,7 к борту
fb = np.asarray(flue.to_polygons()[0]); ib = np.asarray(inlet.to_polygons()[0])
hfun = max(0.5, float(cKDTree(fb).query(ib)[0].max()) * 1.0 + 0.3)
funnel = mf.Manifold.batch_hull([inlet.extrude(1.0).translate((0, 0, -1.0)), flue.extrude(0.01).translate((0, 0, hfun))])
info['funnel_h'] = round(hfun, 1)
shaft = flue.extrude(zfl + 0.5 - (hfun - 0.3)).translate((0, 0, hfun - 0.3))     # шахта начинается над воронкой
# 2. ноги: всё выше среза, что относится к ногам
zc = ZCUT0 * S
up = M.trim_by_plane((0, 0, 1), zc)
lc = [np.array(xf2(l)) + flue_c for l in legs0]
legs_up = sorted(up.decompose(), key=lambda c: -c.volume())[1:3]           # две ноги — отдельные куски над срезом
info['legs_parts'] = [round(c.volume(), 1) for c in legs_up]
def gussets(c):
    # клинья 45° под нависающими носками сапог: от нависания вниз до голенища
    out = []; bb = c.bounding_box(); prev = None
    for z in np.arange(zc + 3.0, bb[5], 0.2):
        cs = c.slice(float(z))
        if prev is not None:
            un = cs - prev.offset(0.25, mf.JoinType.Round)
            if un.area() > 0.3:
                reach = next((k for k in np.arange(0.4, 10, 0.2) if (cs - prev.offset(float(k), mf.JoinType.Round)).area() < 0.02), 10)
                lo = c.slice(float(z - reach - 0.4))
                if lo.area() > 0:
                    out.append(mf.Manifold.batch_hull([cs.extrude(0.2).translate((0, 0, float(z) - 0.1)), lo.extrude(0.2).translate((0, 0, float(z - reach - 0.5)))]))
        prev = cs
    return out
g_all = []
for i, c in enumerate(legs_up):
    g = gussets(c); g_all += g
    if g: legs_up[i] = c + (mf.Manifold.batch_boolean(g, mf.OpType.Add) ^ mf.Manifold.cube((200, 200, 200), True).translate((0, 0, 100 + zc + 0.5)))
info['gussets'] = len(g_all)
LEGS = mf.Manifold.batch_boolean(legs_up, mf.OpType.Add)
# свес крыши спереди висит ~2 мм над столом — опускаю до стола (только передняя половина)
eave = (M.slice(2.6 * K) - M.slice(0.3)) ^ mf.CrossSection.square((80, 40)).translate((-40, HOLE[1] - 8 - 40))
eave = eave - eave.offset(-0.0, mf.JoinType.Round).offset(0.0)  if False else eave
M = M + eave.offset(-0.05, mf.JoinType.Round).extrude(2.6 * K + 0.1)
info['eave_fill_mm2'] = round(eave.area(), 1)
STAT = M - LEGS
# щель: ноги минус статика с зазором — вычитаю «раздутые» срезы ног из статики
sl = []
for z in np.arange(zc + 0.02, LEGS.bounding_box()[5], 0.15):
    cs = LEGS.slice(float(z))
    if cs.area() > 0: sl.append(cs.offset(GAP + 0.05, mf.JoinType.Round).extrude(2 * GAP).translate((0, 0, float(z) - GAP)))   # объёмное раздутие ног
STAT = STAT - mf.Manifold.batch_boolean(sl, mf.OpType.Add)
moving, sockets = [], []
for c in legs_up:
    cs = c.slice(zc + 0.05); hb = cs.hull(); poly = np.asarray(hb.to_polygons()[0]); cen = poly.mean(0)
    rmax = float(np.hypot(*(poly - cen).T).max())
    pyr = (rmax - ROD_R) * 1.0 + 0.3          # пирамида 45°
    ztip = zc - pyr; zb = ztip - ROD_L
    low = mf.Manifold.batch_hull([hb.extrude(0.35).translate((0, 0, zc - 0.3)), mf.Manifold.cylinder(0.01, ROD_R, ROD_R, 24).translate((cen[0], cen[1], ztip))])
    rod = mf.Manifold.cylinder(ROD_L + 0.6, ROD_R, ROD_R, 24).translate((cen[0], cen[1], zb - 0.3))
    moving.append(c + low + rod)
    sockets.append(hb.offset(GAP, mf.JoinType.Round).extrude(zc + 0.3 - zb).translate((0, 0, zb)))
    info.setdefault('springs', []).append(dict(r_leg=round(rmax, 1), pyr=round(pyr, 1), z_base=round(zb, 1), z_cut=round(zc, 1)))
STAT = STAT - mf.Manifold.batch_boolean(sockets, mf.OpType.Add)
# 3. пробка с замком
ch = mech3.chamber().translate((PLUG[0], PLUG[1], 0))
plug = mech3.plug().translate((PLUG[0], PLUG[1], 0))
dirs = [(1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1)] + [(a*.75,b*.75,c*.6) for a in (-1,1) for b in (-1,1) for c in (0,1)]
SHELL = mf.Manifold.batch_boolean([ch.translate(tuple(1.0 * np.array(d))) for d in dirs], mf.OpType.Add) ^ mf.Manifold.cube((80, 80, 40), True).translate((0, 0, 20))
v0 = STAT.volume(); STAT = (STAT + SHELL) - mf.Manifold.batch_boolean(sockets, mf.OpType.Add)
info['chamber_skin_mm3'] = round(STAT.volume() - v0, 1)          # стенка камеры ≥1 мм там, где скат крыши тонкий
MOUND = None
if 'MOUND' in __import__('os').environ:
    # сугроб над пробкой: овальный купол, бока вертикальные/наклон внутрь — без нависаний
    mz = mech3.TOP + 1.0; ax = [float(x) for x in __import__('os').environ['MOUND'].split(',')]
    def el(a, b, z, h): return mech3.oval(a, b).extrude(h).translate((PLUG[0], PLUG[1] + ax[2], z))
    MOUND = mf.Manifold.batch_hull([el(ax[0], ax[1], 0, 0.01), el(ax[0], ax[1], mz * 0.45, 0.01), el(ax[0] - 1.0, ax[1] - 1.0, mz * 0.8, 0.01), el(ax[0] - 3.0, ax[1] - 3.0, mz, 0.01), el(ax[0] - 5.5, ax[1] - 5.5, mz + 0.8, 0.01)])
    STAT = (STAT + MOUND) - mf.Manifold.batch_boolean(sockets, mf.OpType.Add)
    info['mound_h'] = round(mz + 0.8, 1)
STAT = STAT - shaft - funnel - ch
# 4. борт крышки — скругляю зад
clip = mf.Manifold.cylinder(80, RIM - 1.0, RIM + 79.0, 256).translate((0, 0, -1.0))   # низ зада — по кругу борта, выше расходится под 45° (печатается, труба цела)
v0 = STAT.volume(); STAT = STAT ^ clip; info['clip_mm3'] = round(v0 - STAT.volume(), 1)
# 5. клинья 45° под оставшимися навесами >1,8 мм (петля и верх крышки люка): от навеса вниз до ближайшей опоры
wedges, prev = [], None
for z in np.arange(0.25, STAT.bounding_box()[5], 0.2):
    cs = STAT.slice(float(z))
    if prev is not None:
        for c in (cs - prev.offset(0.3, mf.JoinType.Round)).decompose():
            if c.area() < 0.3: continue
            b = c.bounds(); cxy = np.array([(b[0] + b[2]) / 2, (b[1] + b[3]) / 2])
            if np.hypot(*(cxy - PLUG)) < 7 and z < 10: continue          # мост над пробкой — так задумано
            reach = next((k for k in np.arange(0.4, 12, 0.2) if (c - prev.offset(float(k), mf.JoinType.Round)).area() < 0.02), 12)
            if reach < 1.8 or z > 35 * K: continue          # верх крышки люка (2,4 мм) — PETG вытянет, клин там уродлив
            zl = float(z) - reach - 0.4
            sup = STAT.slice(zl) ^ c.offset(reach + 0.6, mf.JoinType.Round)
            if sup.area() > 0.01:
                wedges.append(mf.Manifold.batch_hull([c.extrude(0.2).translate((0, 0, float(z) - 0.1)), sup.extrude(0.2).translate((0, 0, zl - 0.1))]))
    prev = cs
info['wedges'] = len(wedges)
if wedges:
    VOIDS = mf.Manifold.batch_boolean(sl + sockets + [shaft, funnel, ch], mf.OpType.Add)
    STAT = (STAT + mf.Manifold.batch_boolean(wedges, mf.OpType.Add)) - VOIDS
    STAT = STAT ^ clip
LEGM = mf.Manifold.batch_boolean(moving, mf.OpType.Add) ^ clip
BODY = STAT + LEGM
parts = sorted(BODY.decompose(), key=lambda p: -p.volume())
info['body_parts'] = [round(p.volume(), 1) for p in parts[:5]]
BODY = parts[0]
info['plug_gap'] = round(plug.min_gap(BODY, 1.0), 3)
info['legs_gap'] = round(min(c.min_gap(STAT, 2.0) for c in legs_up), 3)
info['plug_vs_sockets'] = round(min(mf.Manifold.batch_boolean(sockets, mf.OpType.Add).min_gap(ch, 5.0), 5.0), 2)
info['funnel_vs_chamber'] = round(funnel.min_gap(ch, 5.0), 2)
bb = BODY.bounding_box(); info['bbox'] = [round(x, 1) for x in bb]
opn = []; path = shaft + funnel
for z in np.arange(0.3, zfl - 0.8, 0.4):
    ps = path.slice(float(z)); sl = BODY.slice(float(z)); ring = ps.offset(WALLCHK, mf.JoinType.Round) - ps
    if (ring - sl).area() > 0.05: opn.append(round(float(z), 1))
info['flue_open_z'] = opn[:20]
print(json.dumps(info, ensure_ascii=False))
# цвет
Vb, Fb = mesh(BODY); Vp, Fp = mesh(plug)
tree = cKDTree(V[F0].mean(1)); dd, nn = tree.query(Vb[Fb].mean(1), workers=-1); Cb = C0[nn]
far = dd > 0.25; zf = Vb[Fb].mean(1)[:, 2]
Cb[far] = 1                                     # внутренние поверхности (шахта, гнёзда, камера) — кирпич
inside_flue = far & (zf > 0.5)
cc = Vb[Fb].mean(1)
for i, c in enumerate(legs_up):
    sp = info['springs'][i]; cen = np.asarray(c.slice(zc + 0.05).hull().to_polygons()[0]).mean(0)
    Cb[far & (cc[:, 2] < zc + 0.3) & (cc[:, 2] > sp['z_base'] - 0.5) & (np.hypot(cc[:, 0] - cen[0], cc[:, 1] - cen[1]) < sp['r_leg'] + 1.5)] = 3   # пружина и гнездо в тёмной глубине люка
LG = mf.Manifold.batch_boolean(legs_up, mf.OpType.Add)
for i in np.where(far & (cc[:, 2] > zc + 3.0))[0][:0]: pass
legmask = far & (cc[:, 2] > zc + 3.0)
if legmask.any():
    # клинья сапог — цвет ближайшей исходной грани ноги (сапог чёрный, штанина красная)
    legsrc = np.where((V[F0].mean(1)[:, 2] > zc + 1.0) & (C0 >= 2))[0]
    t2 = cKDTree(V[F0][legsrc].mean(1)); dd2, n2 = t2.query(cc[legmask])
    Cb[np.where(legmask)[0][dd2 < 4.0]] = C0[legsrc[n2[dd2 < 4.0]]]
if MOUND is not None:
    q = MOUND.refine_to_length(0.4).to_mesh(); mp = np.asarray(q.vert_properties)[:, :3]
    dm, _ = cKDTree(mp).query(cc); Cb[(dm < 0.35) & (cc[:, 2] > 0.2)] = 0          # сугроб — белый
Cp = np.full(len(Fp), 1)
np.savez_compressed('out.npz', Vb=Vb, Fb=Fb, Cb=Cb, Vp=Vp, Fp=Fp, Cp=Cp, info=json.dumps(info))
if __name__ == '__main__' and 'DBG' in __import__('os').environ:
    for c in legs_up:
        for z in np.arange(zc, c.bounding_box()[5], 0.5):
            a = c.slice(float(z)); b = STAT.slice(float(z))
            g = (a.offset(0.3, mf.JoinType.Round) ^ b).area()
            if g > 0.001: print('касание z', round(float(z), 2), round(g, 3))
if __name__ == '__main__' and 'DBG' in __import__('os').environ:
    for i, c in enumerate(legs_up):
        m = moving[i]
        print('leg', i, 'gap', round(c.min_gap(STAT, 2.0), 3), 'moving∩stat', round((m ^ STAT).volume(), 3))
        for z in np.arange(zc - 5, zc + 1, 0.25):
            a = m.slice(float(z)); b = STAT.slice(float(z))
            g = (a.offset(0.3, mf.JoinType.Round) ^ b).area()
            if g > 0.001: print('  касание z', round(float(z), 2), round(g, 3))
if __name__ == '__main__' and 'DBG' in __import__('os').environ:
    c = legs_up[0]; bb = c.bounding_box()
    for z0 in np.arange(bb[2] - 0.2, bb[5] + 0.2, 1.0):
        box = mf.Manifold.cube((60, 60, 1.0)).translate((-30, -30, float(z0)))
        g = (c ^ box).min_gap(STAT, 1.0) if (c ^ box).volume() > 0 else 9
        if g < 0.3: print('  слой', round(float(z0), 1), 'зазор', round(g, 3))
if __name__ == '__main__' and 'DBG2' in __import__('os').environ:
    from PIL import Image, ImageDraw
    Sx = 14; W = 520; o = Image.new('RGB', (W * 3, W), 'white')
    for i, z in enumerate((18.0, 21.0, 26.0)):
        im = Image.new('RGB', (W, W), 'white'); dr = ImageDraw.Draw(im)
        def dp(cs, col):
            for p in cs.to_polygons():
                p = np.asarray(p); dr.polygon([(W / 2 + (x - flue_c[0]) * Sx, W / 2 - (y - flue_c[1]) * Sx) for x, y in p], outline=col)
        dp(BODY.slice(z), (200, 80, 50)); dp(flue, (0, 0, 255)); dp(M.slice(z), (0, 160, 0))
        dr.text((5, 5), f'z={z} красн-итог син-шахта зел-исходн', fill='black'); o.paste(im, (W * i, 0))
    o.save('flue_dbg.png')
if __name__ == '__main__' and 'DBG3' in __import__('os').environ:
    from PIL import Image, ImageDraw
    Sx = 10; W = 600; o = Image.new('RGB', (W * 2, W), 'white')
    for i, z in enumerate((1.5, 3.1)):
        im = Image.new('RGB', (W, W), 'white'); dr = ImageDraw.Draw(im)
        def dp(cs, col):
            for p in cs.to_polygons():
                p = np.asarray(p); dr.polygon([(W / 2 + (x - HOLE[0]) * Sx, W / 2 - (y - HOLE[1]) * Sx) for x, y in p], outline=col)
        dp(BODY.slice(z), (200, 80, 50)); dp(path.slice(z), (0, 0, 255)); dp(mf.CrossSection.circle(RIM, 200), (0, 160, 0))
        o.paste(im, (W * i, 0))
    o.save('fun_dbg.png')
if __name__ == '__main__' and 'DBG4' in __import__('os').environ:
    print('flue', round(flue.area(), 1), 'hull', round(flue.hull().area(), 1), [np.round(np.asarray(p), 1).tolist() for p in flue.simplify(0.3).to_polygons()])
