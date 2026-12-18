"""Шаңырақ — домбра. Прозрачный (слот 4, T3) + серые струны (слот 3, T2). Без опор.
Печать спинкой на стол (лицом вверх). Ножки модели (2 шт 4,4×9 мм) — отдельные штырьки, в спинке под них дырки Ø4,8.
Спинка 2 слоя, по контуру ряды прозрачных бусин Ø3 (внутри пусто), лицо — паутинка в 2 слоя, сверху струны серым."""
import sys, math, pickle, numpy as np, trimesh, shapely
sys.path.insert(0, '/home/user/-/6_figurki_dekor/dala')
from common import *
from shapely.geometry import Polygon, Point
from shapely import affinity

D = __file__.rsplit('/', 1)[0]
d = pickle.load(open(D + '/ostalnoe.pkl', 'rb'))
B = trimesh.Trimesh(*d['Стол 2 · Домбра на боку_2']); S = trimesh.Trimesh(*d['Стол 2 · Домбра на боку_3'])
ZP = 9.0                                    # ниже — ножки
c = B.bounds.mean(0)
for mm in (B, S): mm.apply_translation([-c[0], -c[1], -ZP])
ZT = max(B.bounds[1][2], S.bounds[1][2])
FACE = evenodd(B, 2.5); FACE = unary_union([Polygon(e.exterior) for e in geoms(FACE)])
LEGS = evenodd(B, -4.0)                     # сечения ножек — места дырок
SLAB = 0.0
for q in np.arange(0.3, 8, 0.1):            # верх пластины: где сечение резко уменьшилось
    if evenodd(B, q).area < FACE.area * 0.5: SLAB = q - 0.05; break
WALL, STR = 3, 2
HOT = {3: (240, 200), 2: (240, 200)}
H = 0.3; H0 = 0.2; BR = 1.5; PITCH = 2.5
FA = 1 / (math.pi * 0.875 ** 2); BEAD_E = math.pi / 4 * 9 * H * FA
o = newout(WALL); o.b.append("M104 S240 T3\nM104 S240 T2")
T = lambda g: affinity.translate(g, CX, CY)


def change(to, z):
    if to == o.tool: return
    o.et[o.tool] += o.e - o.e0; o.e0 = o.e
    tool_change(o, o.tool, to, z, CX, 12.0, HOT); o.tool = to; o.ch += 1


PINH = 12.0; PINS = unary_union([Point(x, -FACE.bounds[1] * 0 + FACE.bounds[1] - 8).buffer(2.2, 64) for x in (-10.0, 10.0)])   # 2 штырька Ø4,4×12 рядом
band = FACE.difference(FACE.buffer(-3.0, join_style=1))
inner = FACE.buffer(-2.6, join_style=1)
z = H0; L = 0; PZ = 0.0; webs = 0; PREV = [FACE]
while z <= max(ZT, PINH) + 0.05:
    zc = z - (H0 if L == 0 else H) / 2
    o.layer(z); k = 1.12 if L == 0 else 1.0; f = 900 if L < 2 else 1500
    if L < 2:                                                   # спинка с дырками под штырьки
        change(WALL, z); concentric(T(FACE.difference(LEGS.buffer(0.2))), z, f, k); PZ = z
    elif zc < SLAB - 2 * H:                                     # ряды бусин по контуру
        change(WALL, z)
        ring = max(geoms(FACE.buffer(-BR, join_style=1)), key=lambda q: q.area).exterior
        n = max(12, int(ring.length / PITCH)); st = ring.length / n
        be = BEAD_E * (z - PZ) / H
        for i in range(n):
            x, y = ring.interpolate((i + 0.5 * (L % 2)) * st).coords[0]
            o.mv(x + CX, y + CY, z, 3000, lift=math.hypot(x + CX - o.x, y + CY - o.y) > 6)
            o.b.append("G1 E%.4f F200" % be); o.e += be; o.t += be / (200 / 60)
        PZ = z
    elif webs < 2:                                              # лицо: паутинка (второй слой ложится на первый)
        change(WALL, z); concentric(T(band), z, f, k, n=2); web(T(inner), T(band), z, k); webs += 1; PZ = z
    else:                                                       # над лицом: струны (серые) и подставка струн
        Es = evenodd(S, zc).union(evenodd(S, zc + 0.6)).buffer(0); Eb = evenodd(B, zc)   # в модели узор грифа висит на 0,4 мм над декой — опускаем на деку
        Eb = Eb.difference(FACE.buffer(-0.01)) if zc < SLAB else Eb
        Eb = Eb.difference(Es.buffer(0.1)).buffer(0)
        sup = PREV[0].buffer(0.6)                               # только то, что стоит на напечатанном ниже
        Es = unary_union([g for g in geoms(Es) if g.intersection(sup).area > 0.5 * g.area])
        Eb = unary_union([g for g in geoms(Eb) if g.intersection(sup).area > 0.5 * g.area])
        PREV[0] = unary_union([Es, Eb])
        if not Eb.is_empty and Eb.area > 0.3: change(WALL, z); concentric(T(Eb), z, f, k)
        if not Es.is_empty: change(STR, z); concentric(T(Es), z, f, k)
        if Es.is_empty and (Eb.is_empty or Eb.area <= 0.3) and zc > SLAB + 0.5 and z > PINH: break
    if z <= PINH: change(WALL, z); concentric(T(PINS), z, f, k)
    if L == 1: o.b.append("M106 S255")
    z = round(z + H, 3); L += 1
print('пластина %.2f мм, верх %.2f мм, лицо %.0f мм²' % (SLAB, ZT, FACE.area))
print(write(o, D + '/Shanyrak_dombra_busy.gcode', "3,4", [3, 2]))
