"""Dala — шапка звёздным плетением (печать полями вниз), внутри пусто.
Верх срезан на 218 мм: там кольцо-крышка с отверстием Ø17 — шапка надевается на держатель патрона E10
на голове и защёлкивается за бортик; лампочка выходит над шапкой. Отверстия под заклёпки 4 узоров.
Слот 1 кремовый (низ), слот 2 тёмный (верх с 210 мм)."""
import sys, json, shapely
sys.path.insert(0, __file__.rsplit('/', 1)[0])
from common import *
from shapely import affinity
H = 0.3; ZTOP = 218.0; ZANN = ZTOP - 5 * H; OPEN_D = 17.0
PB = load(); body, hat, head, ins = groups(PB)
HOLES = []
for n, m in ins.items():
    if n.startswith('Колпак'): HOLES += insert_frame(m, zcut=217)[2]
A = sect(hat, 216).centroid; hx, hy = A.x, A.y
OPEN = Point(hx, hy).buffer(OPEN_D / 2)
ref = sect(hat, 203).area; z0 = 197.0
while sect(hat, z0).area < 0.85 * ref: z0 += 0.3
o = newout(0); o.b.append("M104 S236 T0\nM104 S236 T1"); HOT = {0: (236, 200), 1: (236, 200)}
prev = None; prevS = Polygon(); z = z0 + H / 2; L = 0
while z < ZTOP - 1e-6:
    zp = round(z - z0 + H / 2, 3); o.layer(zp); f = 900 if L < 2 else 1500; k = 1.12 if L == 0 else 1.0
    M = sect(hat, z)
    E = unary_union([Polygon(g.exterior) for g in geoms(M.buffer(1.5, join_style=1).buffer(-1.5, join_style=1)) if g.area > 2])   # точно по модели
    want = 0 if z < 210 else 1
    if want != o.tool:
        pp = OPEN.centroid; o.et[o.tool] += o.e - o.e0; o.e0 = o.e
        tool_change(o, o.tool, want, zp, pp.x + CX, pp.y + CY, HOT); o.tool = want; o.ch += 1
    Nr, Cor = roof(E, prev, prevS)                                             # сужение конуса — паутинкой от прошлой стенки
    if not Nr.is_empty and z < ZANN: web(affinity.translate(Nr, CX, CY), affinity.translate(prevS, CX, CY), zp, k)
    band = int(z // GS.BAND); fade = float(np.clip((ZANN - z) / 4.0, 0, 1))
    for e in geoms(E):
        sp = star_pts(e.exterior, band, depth=lambda p: fade)
        draw_mask(sp + [CX, CY], axis_skip(HOLES, sp[:, 0], sp[:, 1], z), zp, f, k)
        if z < ZANN:
            for g in geoms(e.buffer(-2.55, join_style=1)):
                ip = np.array(g.exterior.coords); draw_mask(ip + [CX, CY], axis_skip(HOLES, ip[:, 0], ip[:, 1], z, 1.6), zp, f, k)
        if z >= ZANN:
            j = int((z - ZANN) / H + 1e-6) + 1
            N = affinity.translate(e.buffer(-W * 0.9, join_style=1).difference(OPEN), CX, CY)
            if j == 1: web(N, affinity.translate(e.difference(e.buffer(-W * 0.9, join_style=1)), CX, CY), zp, k)
            elif j == 2: lines(N, zp, math.pi / 4, 1500, K(0.5, H), 2.5)
            else:
                rings(affinity.translate(OPEN.buffer(W / 2), CX, CY), zp, 1200, k)
                lines(N.difference(affinity.translate(OPEN.buffer(W), CX, CY)), zp, math.pi / 4 * (1 if j % 2 else -1), 1800, k, W)
    prevS = wall_band(E).union(Nr); prev = E; z += H; L += 1
    if L == 2: o.b.append("M106 S170")
print(write(o, D + '/Dala_shapka_zvezda.gcode', "1,2", [0, 1]))
json.dump({'hx': hx, 'hy': hy, 'z0': z0}, open(D + '/shapka.json', 'w'))
print('шапка с', round(z0, 1), 'до', ZTOP, 'ось', round(hx, 1), round(hy, 1), 'заклёпок', len(HOLES))
