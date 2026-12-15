"""Шаңырақ — колпак (абажур) звёздным плетением, БЕЗ опор и без изменения формы.
Печать вверх дном: шапочка с эмблемой на столе, втулка растёт от шапочки, купол расширяется наружу
полосой ~6,5 мм (каждый слой сдвиг 0,6 мм — лежит на прошлом), обод с меандром сверху.
Снаружи купола и обода — звёздное плетение, изнутри гладко, между ними сплошное кольцо.
Цвета: слот 1 кремовый (T0), слот 2 коричневый (T1) — меандр и эмблема вровень с поверхностью."""
import sys, math, pickle, numpy as np, trimesh, shapely
sys.path.insert(0, '/home/user/-/dala')
from common import *
from shapely.geometry import Polygon, Point
from shapely import affinity

D = __file__.rsplit('/', 1)[0]
d = pickle.load(open(D + '/kolpak.pkl', 'rb'))
CR = trimesh.Trimesh(*d['Стол 1 · Колпак_2']); DK = trimesh.Trimesh(*d['Стол 1 · Колпак_3'])
FULL = trimesh.util.concatenate([CR, DK])
ZT = float(FULL.bounds[1][2])
H = 0.3; H0 = 0.2
zs = [H0]
while zs[-1] + H <= ZT + 1e-6: zs.append(round(zs[-1] + H, 3))
HOT = {0: (236, 200), 1: (236, 200)}
o = newout(0); o.b.append("M104 S236 T0\nM104 S236 T1")


def sec(z):
    zc = ZT - (z - (H0 if z == zs[0] else H) / 2)      # середина слоя в координатах модели
    A = evenodd(FULL, zc)
    seg = trimesh.intersections.mesh_plane(DK, [0, 0, 1], [0, 0, zc])      # сетка орнамента не замкнута — берём линии сечения
    if len(seg):
        from shapely.geometry import MultiLineString
        Dk = MultiLineString([s_[:, :2].tolist() for s_ in seg]).buffer(0.7).intersection(A)
    else: Dk = Polygon()
    return A, Dk


def purge_pt(A):
    """точка сброса: внутри пустоты колпака; если пустоты ещё нет — на столе за краем"""
    for e in geoms(A):
        for h in e.interiors:
            I = Polygon(h).difference(unary_union([g.buffer(5) for g in geoms(A)])).buffer(-4)
            if not I.is_empty and I.area > 30:
                c = I.representative_point(); return c.x + CX, c.y + CY
    return CX, 12.0


def change(to, z, A):
    if to == o.tool: return
    px, py = purge_pt(A)
    o.et[o.tool] += o.e - o.e0; o.e0 = o.e
    tool_change(o, o.tool, to, z, px, py, HOT); o.tool = to; o.ch += 1


T = lambda g: affinity.translate(g, CX, CY)
for L, z in enumerate(zs):
    A, Dk = sec(z)
    if A.is_empty: continue
    o.layer(z); band = int(z // GS.BAND); f = 900 if L < 2 else 1500; k = 1.12 if L == 0 else 1.0
    DB = Dk.buffer(0.3) if not Dk.is_empty else Polygon()
    jobs = {0: [], 1: []}                                     # по цветам: список (вид, данные)
    for e in geoms(A):
        big = e.length > 2 * math.pi * 45
        if big:                                              # купол/обод: зубцы на всю толщину стенки (сквозное плетение) + гладкое кольцо изнутри
            inner = unary_union([Polygon(h) for h in e.interiors]).boundary if e.interiors else None
            def dep(p, inner=inner):
                if inner is None: return np.ones(len(p))
                dist = shapely.distance(inner, shapely.points(p[:, 0], p[:, 1]))
                return np.clip((dist - W) / GS.DEPTH, 0.3, 6.0)
            sp = star_pts(e.exterior, band, dep)
            dk = shapely.contains_xy(DB, sp[:, 0], sp[:, 1]) if not DB.is_empty else np.zeros(len(sp), bool)
            jobs[0].append(('m', sp, ~dk)); jobs[1].append(('m', sp, dk))
            for h in e.buffer(-W / 2, join_style=1).interiors if e.buffer(-W / 2).geom_type == 'Polygon' else []:
                hp = np.array(h.coords); hk = shapely.contains_xy(DB, hp[:, 0], hp[:, 1]) if not DB.is_empty else np.zeros(len(hp), bool)
                jobs[0].append(('m', hp, ~hk)); jobs[1].append(('m', hp, hk))
        elif L < 3 or z > ZT - 0.7:                          # шапочка у стола (эмблема) — сплошная
            jobs[0].append(('c', e.difference(Dk) if not Dk.is_empty else e))
            if not Dk.is_empty: jobs[1].append(('c', e.intersection(Dk)))
        else:                                                # шапочка/стержень/втулка изнутри: 3 кольца + редкое заполнение
            jobs[0].append(('r', e))
    def run(t):
        for j in jobs[t]:
            if j[0] == 'm':
                if j[2].any(): draw_mask(j[1] + [CX, CY], j[2], z, f, k)
            elif j[0] == 'r':
                concentric(T(j[1]), z, f, k, n=3)
                inn = j[1].buffer(-3 * W * 0.95, join_style=1)
                if not inn.is_empty: lines(T(inn), z, math.pi / 4 * (1 if L % 2 else -1), 1800, k, 2.0)
            elif not j[1].is_empty and j[1].area > 0.2:
                concentric(T(j[1]), z, f, k)
    has_dk = any((j[0] == 'm' and j[2].any()) or (j[0] == 'c' and not j[1].is_empty and j[1].area > 0.2) for j in jobs[1])
    order = [0, 1] if not has_dk else ([1, 0] if L % 2 else [0, 1])
    for t in order:
        if t == 1 and not has_dk: continue
        change(t, z, A); run(t)
    if L == 1: o.b.append("M106 S170")
print(write(o, D + '/Shanyrak_kolpak_zvezda.gcode', "1,2", [0, 1]))
