"""Шаңырақ — колпак (абажур) звёздным плетением, БЕЗ опор и без изменения формы.
Печать вверх дном: шапочка с эмблемой на столе, втулка растёт от шапочки, купол расширяется наружу
полосой ~6,5 мм (каждый слой сдвиг 0,6 мм — лежит на прошлом), обод с меандром сверху.
Снаружи купола и обода — звёздное плетение, изнутри гладко, между ними сплошное кольцо.
Цвета: слот 1 кремовый (T0), слот 2 коричневый (T1) — меандр и эмблема вровень с поверхностью."""
import sys, math, pickle, numpy as np, trimesh, shapely
sys.path.insert(0, '/home/user/-/6_figurki_dekor/dala')
from common import *
from shapely.geometry import Polygon, Point
from shapely import affinity

D = __file__.rsplit('/', 1)[0]
d = pickle.load(open(D + '/kolpak.pkl', 'rb'))
CR = trimesh.Trimesh(*d['Стол 1 · Колпак_2']); DK = trimesh.Trimesh(*d['Стол 1 · Колпак_3'])
FULL = trimesh.util.concatenate([CR, DK])
_v = DK.vertices; _r = np.hypot(_v[:, 0], _v[:, 1])
ZB0, ZB1 = float(_v[_r > 100, 2].min()), float(_v[_r > 100, 2].max())       # полоса меандра по высоте
ZE0 = float(_v[_r < 40, 2].min()); RE = float(_r[_r < 40].max())          # эмблема: высота и радиус
ZT = float(FULL.bounds[1][2])
H = 0.3; H0 = 0.2
zs = [H0]
def hstep(z): return 0.2 if (8 <= z <= 25 or z >= 63) else H      # пологие места купола — тоньше слой: бусина сдвигается меньше
while zs[-1] + hstep(zs[-1]) <= ZT + 1e-6: zs.append(round(zs[-1] + hstep(zs[-1]), 3))
TL = {0: 3, 1: 2}    # основной цвет — 4 сопло (T3), узоры — 3 сопло (T2)
HOT = {3: (236, 200), 2: (236, 200)}
BR = 1.5; PITCH = 2.5; BEAD_E = math.pi / 4 * 9 * 0.3 / (math.pi * 0.875 ** 2); PREV = [None]; PZ = [0.0]; NEXT = [None]; SHIFT = [0.0]
TB = 3.0            # толщина стенки купола/обода по горизонтали (изнутри тоньше; снаружи форма модели)
KW = 0.62           # нить тоньше: 0,45 мм вместо 0,75
FW = 2700           # скорость звезды 45 мм/с
o = newout(3); o.b.append("M104 S236 T3\nM104 S236 T2")


def sec(z):
    zc = ZT - (z - (H0 if z == zs[0] else H) / 2)      # середина слоя в координатах модели
    A = evenodd(FULL, zc)
    if ZB0 <= zc <= ZB1: Dk = A                                 # узоры убраны: на их высоте вся полоса коричневая
    elif zc >= ZE0: Dk = A.intersection(Point(0, 0).buffer(RE, 128))   # эмблема — коричневый круг её размера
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
CAP0 = evenodd(FULL, ZT - 0.8).union(evenodd(FULL, ZT - 1.4)).union(evenodd(FULL, ZT - 2.0)).buffer(0)
for L, z in enumerate(zs):
    A, Dk = sec(z)
    if z < 1.0: A = A.union(CAP0).buffer(0)          # эмблема выступает 0,65 мм — вокруг неё кремовый вровень (иначе шапочка начиналась бы в воздухе)
    if A.is_empty: continue
    o.layer(z); band = int(z // GS.BAND); f = 900 if L < 2 else 1500; k = 1.12 if L == 0 else 1.0
    DB = Dk.buffer(0.3) if not Dk.is_empty else Polygon()
    jobs = {0: [], 1: []}                                     # по цветам: список (вид, данные)
    for e in geoms(A):
        big = e.length > 2 * math.pi * 45
        if big:
            PE = Polygon(e.exterior); e = PE.difference(PE.buffer(-TB, join_style=1)).intersection(e)
            e = max(geoms(e), key=lambda g: g.area)                                              # купол/обод: зубцы на всю толщину стенки (сквозное плетение) + гладкое кольцо изнутри
            ring = Polygon(e.exterior).buffer(-BR, join_style=1)            # купол/обод: ряд больших бусин Ø3 (проба 62° удержала)
            if ring.is_empty: continue
            ring = max(geoms(ring), key=lambda g: g.area).exterior
            n = max(12, int(ring.length / PITCH)); st = ring.length / n
            bp = np.array([ring.interpolate((i + 0.5 * (L % 2)) * st).coords[0] for i in range(n)])
            if PREV[0] is not None:
                _d = float(shapely.distance(PREV[0], shapely.points(bp[:, 0], bp[:, 1])).max()); SHIFT[0] = max(SHIFT[0], _d)
                if _d > 0.65: print("сдвиг", L, round(z, 1), round(_d, 2))
            NEXT[0] = ring
            dk = shapely.contains_xy(DB, bp[:, 0], bp[:, 1]) if not DB.is_empty else np.zeros(len(bp), bool)
            jobs[0].append(('b', bp, ~dk)); jobs[1].append(('b', bp, dk))
        elif L < 3 or z > ZT - 0.7:                          # шапочка у стола (эмблема) — сплошная
            jobs[0].append(('c', e.difference(Dk) if not Dk.is_empty else e))
            if not Dk.is_empty: jobs[1].append(('c', e.intersection(Dk)))
        else:                                                # шапочка/стержень/втулка изнутри: 3 кольца + редкое заполнение
            jobs[0].append(('r', e))
    if Dk.equals(A) if not Dk.is_empty else False:              # слой целиком коричневый — всё одним цветом
        jobs[1] = [j for j in jobs[1] if j[0] in 'mb'] + [j for j in jobs[0] if j[0] not in 'mb']; jobs[0] = []
    def run(t):
        for j in jobs[t]:
            if j[0] == 'b':
                for (x, y), m in zip(j[1], j[2]):
                    if not m: continue
                    o.mv(x + CX, y + CY, z, 3000, lift=math.hypot(x + CX - o.x, y + CY - o.y) > 6)
                    be = BEAD_E * (z - PZ[0]) / 0.3; o.b.append("G1 E%.4f F200" % be); o.e += be; o.t += be / (200 / 60)
                continue
            if j[0] == 'm':
                if j[2].any(): draw_mask(j[1] + [CX, CY], j[2], z, f if L < 2 else FW, k * KW)
            elif j[0] == 'r':
                concentric(T(j[1]), z, 2400, k, n=2)
                inn = j[1].buffer(-2 * W * 0.95, join_style=1)
                if not inn.is_empty: lines(T(inn), z, math.pi / 4 * (1 if L % 2 else -1), 3000, k, 2.5)
            elif not j[1].is_empty and j[1].area > 0.2:
                concentric(T(j[1]), z, f, k)
    has_dk = any((j[0] in 'mb' and j[2].any()) or (j[0] == 'c' and not j[1].is_empty and j[1].area > 0.2) for j in jobs[1])
    order = [0, 1] if not has_dk else ([1, 0] if L % 2 else [0, 1])
    for t in order:
        if t == 1 and not has_dk: continue
        if t == 0 and not any((j[0] in 'mb' and j[2].any()) or (j[0] not in 'mb' and not j[1].is_empty and j[1].area > 0.2) for j in jobs[0]): continue
        change(TL[t], z, A); run(t)
    if NEXT[0] is not None: PREV[0] = NEXT[0]; NEXT[0] = None
    PZ[0] = z
    if L == 1: o.b.append("M106 S255")
print('макс сдвиг бусины от ряда ниже %.2f мм' % SHIFT[0])
print(write(o, D + '/Shanyrak_kolpak_busy.gcode', "3,4", [3, 2]))
