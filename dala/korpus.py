"""Dala — корпус целиком (халат, рукава, пояс, основание) звёздным плетением, внутри пусто.
Снизу отсек под держатель 4×AAA (снизу открыт), сзади внизу щель под кабель,
сверху гнездо под шип шеи (голова вставляется), внутри — трубка для провода от отсека до шеи.
Узоры не печатаются тут: в стенке отверстия под их заклёпки. Слоты: 2 тёмный (основание), 4 красный (кайма), 1 кремовый."""
import sys, json, pickle
sys.path.insert(0, __file__.rsplit('/', 1)[0])
from common import *
H = 0.3
PB = load(); body, hat, head, ins = groups(PB)
HOLES = []
for n, m in ins.items():
    if n.startswith(('Золотой', 'Пряжка')): HOLES += insert_frame(m)[2]
# шип шеи: оболочка сечений шеи 165-180
Psp = unary_union([sect(head, z) for z in np.arange(165, 180.1, 1.0)]).convex_hull
C0 = Psp.centroid; cx, cy = C0.x, C0.y
HOLE = Psp.buffer(0.3, join_style=1)                       # отверстие под шип, зазор 0,3
TW = HOLE.buffer(2 * W + 0.05, join_style=1)               # трубка-гнездо снаружи
BAYIN = Polygon([(cx - 27, cy - 23), (cx + 27, cy - 23), (cx + 27, cy + 23), (cx - 27, cy + 23)])   # держатель 4×AAA ≈ 52×44×12
ZBR = 12.6; ZT0 = ZBR + 6 * H
CAB = Point(cx, cy).buffer(3.0)
SPIG = 15.0                                                # глубина гнезда под шип
# ---------- проход 1: контуры ----------
Es = []; prev = None; z = H
while True:
    M = sect(body, z - H / 2)
    E = M if prev is None else M.union(prev.buffer(-0.25, join_style=1)).intersection(prev.buffer(0.25, join_style=1))
    E = E.buffer(1.5, join_style=1).buffer(-1.5, join_style=1)
    E = unary_union([Polygon(g.exterior) for g in geoms(E) if g.area > 2])
    if z > 100 and E.difference(TW.buffer(0.5)).area < 4: break
    Es.append((round(z, 3), E)); prev = E; z += H
ZEND = Es[-1][0]; ZS = ZEND - SPIG
assert BAYIN.buffer(1.5).within(Es[int(ZBR / H)][1].buffer(-3)), 'отсек не влезает'
def tube(z):
    if z >= ZS: return HOLE
    return Psp.buffer(-(ZS - z) * 0.25 / H, join_style=1).buffer(0.3).union(CAB)
# ---------- проход 2: печать ----------
o = newout(1); o.b.append("M104 S236 T1\nM104 S236 T3\nM104 S236 T0")
HOT = {0: (236, 200), 1: (236, 200), 3: (236, 200)}
bay_up = None
for L, (z, E) in enumerate(Es):
    o.layer(z); band = int(z // GS.BAND); f = 900 if L < 2 else 1500; k = 1.12 if L == 0 else 1.0
    want = 1 if z < 13.0 else (3 if z < 26.0 else 0)
    if want != o.tool:
        pp = E.buffer(-5).difference(TW.buffer(3)).difference(BAYIN.buffer(3)).representative_point()
        o.et[o.tool] += o.e - o.e0; o.e0 = o.e
        tool_change(o, o.tool, want, z, pp.x + CX, pp.y + CY, HOT); o.tool = want; o.ch += 1
    T = tube(z) if z > ZT0 else None
    TWz = T.buffer(2 * W + 0.05) if T is not None else Polygon()
    def ok(pts, outer):
        x, y = pts[:, 0], pts[:, 1]
        g = axis_skip(HOLES, x, y, z)
        if not TWz.is_empty:
            import shapely
            g &= ~shapely.contains_xy(TWz.buffer(0.15), x, y)
        if 2.0 <= z <= 7.4: g &= ~((abs(x - cx) < 3.5) & (y > cy + 10))      # щель под кабель сзади
        return g
    for e in geoms(E):
        sp = star_pts(e.exterior, band)
        draw_mask(sp + [CX, CY], ok(sp, True), z, f, k)
        for g in geoms(e.buffer(-2.55, join_style=1)):                        # гладкое кольцо изнутри
            ip = np.array(g.exterior.coords)
            draw_mask(ip + [CX, CY], ok(ip, False), z, f, k)
        if z <= 0.9 + 1e-6:                                                    # дно — кольцо 6 мм
            from shapely import affinity
            R = affinity.translate(e.buffer(-2.55 - W / 2).difference(e.buffer(-7)).difference(BAYIN.buffer(1.0)), CX, CY)
            concentric(R, z, f, k)
    if z <= ZBR + 1e-6:                                                        # стенки отсека
        for d in (W / 2, W * 1.45):
            r = np.array(BAYIN.buffer(d, join_style=2).exterior.coords)
            r = np.vstack([GS.ring_pts(LinearRing(r))[0], ]) if False else r
            pts = np.array(LineString(r).segmentize(0.5).coords)
            g = ~((abs(pts[:, 0] - cx) < 3.0) & (pts[:, 1] > cy) & (z < 5.0))
            draw_mask(pts + [CX, CY], g, z, f, k)
    elif z <= ZT0 + 1e-6:                                                      # потолок отсека: паутинка, 2 креста, 3 сплошных
        from shapely import affinity
        N = affinity.translate(BAYIN.difference(CAB), CX, CY); j = int((z - ZBR) / H + 0.5)
        if j == 1: web(N, affinity.translate(BAYIN.buffer(0.9).difference(BAYIN), CX, CY), z, k)
        elif j <= 3: lines(N, z, math.pi / 4 * (1 if j % 2 else -1), 1500, K(0.5, H), 2.5)
        else: lines(N, z, math.pi / 4 * (1 if j % 2 else -1), 1800, k, W)
    if T is not None:                                                          # трубка: внизу провод, сверху гнездо под шип
        from shapely import affinity
        for d in ((W / 2, W * 1.45) if z >= ZS - 3 else (W / 2,)):
            rings(affinity.translate(T.buffer(d, join_style=1).boundary.buffer(0.01).buffer(-0.01) if False else T.buffer(d, join_style=1), CX, CY).exterior if False else Polygon(affinity.translate(T.buffer(d, join_style=1), CX, CY).exterior), z, 1200, k)
    if L == 1: o.b.append("M106 S170")
print(write(o, D + '/Dala_korpus_zvezda.gcode', "1,2,4", [1, 3, 0]))
json.dump({'ZEND': ZEND, 'ZS': ZS, 'Psp': list(Psp.exterior.coords)}, open(D + '/korpus.json', 'w'))
print('верх корпуса', ZEND, 'гнездо с', ZS, 'шип', [round(v, 1) for v in Psp.bounds], 'заклёпок', len(HOLES))
