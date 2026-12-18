"""Шаңырақ — опора, корпус, домбра. Без опор, форма по модели.
Стол A: опора (коричневый, слот 3) — звёздное плетение, полая, верх закрывается паутинкой.
Стол B: корпус (кремовый, слот 4) — звёздное плетение сквозь всю толщину стенки (каждый слой лежит на прошлом)
        + домбра лицом вниз (слот 4, струны слот 3 — вровень с лицом, обычная печать: мелкая вставка).
Запуск: python3 detali.py A | B"""
import sys, math, pickle, numpy as np, trimesh, shapely
sys.path.insert(0, '/home/user/-/6_figurki_dekor/dala')
from common import *
from shapely.geometry import Polygon, Point
from shapely import affinity

D = __file__.rsplit('/', 1)[0]
BED = sys.argv[1]
d = pickle.load(open(D + '/ostalnoe.pkl', 'rb'))
M = lambda n: trimesh.Trimesh(*d[n])
CREAM, BROWN = 3, 2                     # T3 = слот 4, T2 = слот 3
HOT = {3: (236, 200), 2: (236, 200)}
H = 0.3; H0 = 0.2


def star_full(E, band):
    """звезда, у которой впадины доходят до противоположной стороны тонкой стенки (решётка — без нитей в воздухе)"""
    out = []
    for e in geoms(E):
        def dep(p, e=e):
            n = len(p); tg = np.roll(p, -1, 0) - np.roll(p, 1, 0); tg /= np.linalg.norm(tg, axis=1)[:, None] + 1e-9
            nin = np.stack([-tg[:, 1], tg[:, 0]], 1)
            q = p + nin * 0.3
            if shapely.contains_xy(e, q[:, 0], q[:, 1]).mean() < 0.5: nin = -nin     # нормаль внутрь детали
            th = np.full(n, 9.0)
            for dd in np.arange(0.6, 9.0, 0.3)[::-1]:
                q = p + nin * dd; inside = shapely.contains_xy(e, q[:, 0], q[:, 1]); th[~inside] = dd
            return np.clip((th - W) / GS.DEPTH, 0.25, 1.0)
        out.append(star_pts(e.exterior, band, dep))
    return out


class Part:
    def __init__(s, mesh, dx, dy, mode, tool, dark=None, flip=False):
        if flip:                                    # лицом вниз: поворот 180° вокруг X
            mesh = mesh.copy(); mesh.apply_transform(trimesh.transformations.rotation_matrix(math.pi, [1, 0, 0]))
            mesh.apply_translation([0, 0, -mesh.bounds[0][2]])
            if dark is not None:
                dark = dark.copy(); dark.apply_transform(trimesh.transformations.rotation_matrix(math.pi, [1, 0, 0]))
                dark.apply_translation([0, 0, -s_min(dark, mesh)])
        s.m, s.dx, s.dy, s.mode, s.tool, s.dark = mesh, dx, dy, mode, tool, dark
        s.top = float(mesh.bounds[1][2]); s.prevE = None; s.prevS = Polygon(); s.prevL = None
    def E(s, zc):
        return affinity.translate(evenodd(s.m, zc), s.dx, s.dy)


def s_min(dark, mesh): return 0.0


def place(mesh, cx, cy):
    c = (mesh.bounds[0][:2] + mesh.bounds[1][:2]) / 2
    mesh = mesh.copy(); mesh.apply_translation([-c[0], -c[1], 0]); return mesh, cx, cy


parts = []
if BED == 'A':
    m, cx, cy = place(M('Стол 2 · Опора'), 0, 0)
    parts.append(Part(m, cx, cy, 'star', BROWN))
    OUT = D + '/Shanyrak_opora_zvezda.gcode'
else:
    K = M('Стол 2 · Корпус вверх дном'); DB2 = M('Стол 2 · Домбра на боку_2'); DB3 = M('Стол 2 · Домбра на боку_3')
    # домбра лицом вниз: переворот вокруг X, общий для тела и струн
    R = trimesh.transformations.rotation_matrix(math.pi, [1, 0, 0])
    dom = trimesh.util.concatenate([DB2, DB3]); c0 = dom.bounds.mean(0)
    for mm in (DB2, DB3): mm.apply_translation(-c0); mm.apply_transform(R)
    zmin = min(DB2.bounds[0][2], DB3.bounds[0][2])
    for mm in (DB2, DB3): mm.apply_translation([0, 0, -zmin])
    # раскладка как в модели (стол 2), центр всей раскладки — в центр стола
    kc = (K.bounds[0][:2] + K.bounds[1][:2]) / 2
    allx = [K.bounds[0][0], K.bounds[1][0], c0[0] - 70, c0[0] + 70]; ally = [K.bounds[0][1], K.bounds[1][1], c0[1] - 47, c0[1] + 47]
    mid = np.array([(min(allx) + max(allx)) / 2, (min(ally) + max(ally)) / 2])
    K.apply_translation([-kc[0], -kc[1], 0])
    kpos = kc - mid; dpos = c0[:2] - mid
    pk = Part(K, kpos[0], kpos[1], 'star', CREAM)
    pd = Part(DB2, dpos[0], dpos[1] - 6.0, 'solid', CREAM, dark=DB3)   # домбру чуть дальше от корпуса (зазор)
    parts += [pk, pd]
    OUT = D + '/Shanyrak_korpus_dombra.gcode'

ZT = max(p.top for p in parts)
zs = [H0]
while zs[-1] + H <= ZT + 1e-6: zs.append(round(zs[-1] + H, 3))
o = newout(parts[0].tool); o.b.append("M104 S236 T3\nM104 S236 T2")
T = lambda g: affinity.translate(g, CX, CY)


def purge_pt():
    return CX, 8.0                                   # сброс на стол у переднего края (за деталями)


def change(to, z):
    if to == o.tool: return
    px, py = purge_pt()
    o.et[o.tool] += o.e - o.e0; o.e0 = o.e
    tool_change(o, o.tool, to, z, px, py, HOT); o.tool = to; o.ch += 1


for L, z in enumerate(zs):
    zc = z - (H0 if L == 0 else H) / 2
    o.layer(z); band = int(z // GS.BAND); f = 900 if L < 2 else 1500; k = 1.12 if L == 0 else 1.0
    jobs = {CREAM: [], BROWN: []}
    for p in parts:
        if zc > p.top: continue
        E = p.E(zc)
        if p.mode == 'star':
            if E.is_empty: continue
            Ef = unary_union([Polygon(e.exterior) for e in geoms(E)])   # внутри всё равно пусто: стенки у отверстий не печатаем
            Hh = Ef.difference(E); E = Ef
            Nr, Cor = roof(E, p.prevE, p.prevS)
            if not Hh.is_empty: Nr = Nr.difference(Hh.buffer(0.2))      # отверстия (провод) в потолке остаются открытыми
            if not Nr.is_empty: jobs[p.tool].append(('web', Nr, p.prevS))
            curL = []
            for sp in star_full(E, band): jobs[p.tool].append(('pts', sp)); curL.append(LineString(sp))
            for e in geoms(E):                                   # гладкое кольцо изнутри — только там, где под ним нить прошлого слоя
                gg = geoms(e.buffer(-2.55, join_style=1))
                for g in ([max(gg, key=lambda q: q.area)] if gg else []):      # только главное кольцо (без обрывков у отверстий)
                    if g.area > 30:
                        rp = np.array(g.exterior.segmentize(0.5).coords)
                        ok = np.ones(len(rp), bool) if p.prevL is None else shapely.distance(p.prevL, shapely.points(rp[:, 0], rp[:, 1])) < 0.6
                        jobs[p.tool].append(('pm', rp, ok)); curL.append(LineString(rp))
            p.prevL = shapely.union_all(curL) if curL else None
            if z <= 0.9:                                         # пол: кольцо 6 мм по краю
                for e in geoms(E): jobs[p.tool].append(('fill', e.buffer(-2.55 - W / 2).difference(e.buffer(-7))))
            S = wall_band(E).union(Nr)
            if L == len(zs) - 1 or zc + H > p.top:               # верх детали — закрыть
                jobs[p.tool].append(('web', E.buffer(-2.6), S))
            p.prevE, p.prevS = E, S
        else:                                                    # домбра: обычная печать (мелкая вставка)
            Dk = Polygon()
            if p.dark is not None:
                Dk = affinity.translate(evenodd(p.dark, zc), p.dx, p.dy)
            if not hasattr(p, 'PL'):                            # лицо домбры: самое широкое сечение у стола
                cand = [(p.E(q).area, q) for q in np.arange(0.3, 8.0, 0.3)]
                p.PA, p.PZ = max(cand); p.PL = p.E(p.PZ)
            if zc < p.PZ: E = p.PL.union(Dk).buffer(0)           # струны вровень с лицом: вокруг них сразу всё лицо (не в воздухе)
            if E.is_empty: continue
            if p.prevE is not None and not p.prevE.is_empty:
                grow = E.difference(p.prevE.buffer(0.3))
                if grow.area > 0.5: jobs[p.tool].append(('web', grow.intersection(E), p.prevE))
            top = evenodd_top = None
            solid = L < 3 or p.E(zc + 3 * H).is_empty
            jobs[p.tool].append(('per', E.difference(Dk) if not Dk.is_empty else E, solid))
            if not Dk.is_empty: jobs[BROWN].append(('fill', Dk))
            p.prevE = E
    def run(t):
        for j in jobs[t]:
            if j[0] == 'web': web(T(j[1]), T(j[2]), z, k)
            elif j[0] == 'pts': draw_mask(j[1] + [CX, CY], np.ones(len(j[1]), bool), z, f, k)
            elif j[0] == 'pm': draw_mask(j[1] + [CX, CY], j[2], z, f, k)
            elif j[0] == 'fill':
                if not j[1].is_empty and j[1].area > 0.2: concentric(T(j[1]), z, f, k)
            elif j[0] == 'per':
                g = j[1]
                if g.is_empty: continue
                if j[2]: concentric(T(g), z, f, k)
                else:
                    concentric(T(g), z, f, k, n=2)
                    inn = g.buffer(-2 * W * 0.95, join_style=1)
                    if not inn.is_empty: lines(T(inn), z, math.pi / 4 * (1 if L % 2 else -1), 2400, k, 2.0)
    have = [t for t in (CREAM, BROWN) if jobs[t]]
    if o.tool in have: have.remove(o.tool); have.insert(0, o.tool)
    for t in have: change(t, z); run(t)
    if L == 1: o.b.append("M106 S170")
used = [parts[0].tool] + ([BROWN] if BED == 'B' else [])
print(write(o, OUT, ",".join(str(t + 1) for t in sorted(used)), used))
