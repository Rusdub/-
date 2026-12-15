"""Dala — корпус целиком (халат, рукава, пояс, основание) звёздным плетением, внутри пусто. ФОРМА = МОДЕЛЬ (углы не меняются):
сужения — полосой паутинки от прошлой стенки, выступы наружу — на опоре (колонна + 2 слоя PLA, отламывается).
Снизу отсек под держатель 4×AAA, сзади щель под кабель, сверху гнездо под шип шеи, внутри трубка для провода.
Слоты: 2 тёмный (основание), 4 красный (кайма), 1 кремовый, 3 — PLA для опор."""
import sys, json, shapely
sys.path.insert(0, __file__.rsplit('/', 1)[0])
from common import *
from shapely import affinity
H = 0.3; PLA = 2
PB = load(); body, hat, head, ins = groups(PB)
DARKN = ('Тёмная вставка', 'Ворот', 'Пояс', 'Пряжка · ореховый')
DARKM = [m for n, m in PB.items() if n.startswith(DARKN)]
DK = 1   # слот 2 — коричневый: полоса спереди, ворот, пояс
HOLES = []
for n, m in ins.items():
    if n.startswith(('Золотой', 'Пряжка')): HOLES += insert_frame(m)[2]
ZEND = 186.0; ZS = ZEND - 15.0                              # ниже 186 мм корпус = халат + шея и низ лица (как в модели); выше — голова
Psp = unary_union([sect(head, z) for z in np.arange(165, 180.1, 1.0)]).convex_hull
for z in np.arange(ZS - 3, ZEND + 0.1, 0.5): Psp = Psp.intersection(sect(body + head, z).buffer(-1.4))   # шип и гнездо целиком внутри модели
C0 = Psp.centroid; cx, cy = C0.x, C0.y
HOLE = Psp.buffer(0.3, join_style=1); TW = HOLE.buffer(2 * W + 0.05, join_style=1)
def _bay(bx, by): return Polygon([(bx - 27, by - 23), (bx + 27, by - 23), (bx + 27, by + 23), (bx - 27, by + 23)])
_E12 = sect(body, 12.45).buffer(1.5, join_style=1).buffer(-1.5, join_style=1).buffer(-4.5)
_c = [(abs(dx) + abs(dy), cx + dx, cy + dy) for dx in np.arange(-15, 15.1, 0.5) for dy in np.arange(-15, 15.1, 0.5)
      if _bay(cx + dx, cy + dy).within(_E12) and _bay(cx + dx, cy + dy).buffer(-4).contains(Point(cx, cy))]
_, bxx, byy = min(_c); BAYIN = _bay(bxx, byy)                   # отсек под 4×AAA, провод выходит в трубку по центру шипа
ZBR = 12.6; ZT0 = ZBR + 6 * H; CAB = Point(cx, cy).buffer(3.0); SPIG = 15.0
Es = []; z = H
while z <= ZEND + 1e-6:
    E = sect(body + head if z > 150 else body, z - H / 2).buffer(1.5, join_style=1).buffer(-1.5, join_style=1)
    E = unary_union([Polygon(g.exterior) for g in geoms(E) if g.area > 2])
    Es.append((round(z, 3), E)); z += H
ZEND = Es[-1][0]; ZS = ZEND - SPIG
import os
ZLO = float(os.environ.get('ZLO', 0)); ZHI = float(os.environ.get('ZHI', 999))
PROBA = ZLO > 0
assert BAYIN.buffer(1.5).within(Es[int(ZBR / H)][1].buffer(-3)), 'отсек не влезает'
def tube(z):
    if z >= ZS: return HOLE
    return Psp.buffer(-(ZS - z) * 0.25 / H, join_style=1).buffer(0.3).union(CAB)
T0_ = (1 if ZLO < 13 else (3 if ZLO < 26 else 0))
o = newout(T0_); o.b.append("M104 S236 T1\nM104 S236 T3\nM104 S236 T0\nM104 S190 T2")
HOT = {0: (236, 200), 1: (236, 200), 3: (236, 200), PLA: (210, 180)}
def change(to, z, E):
    if to == o.tool: return
    I = E.buffer(-6).difference(TW.buffer(3)).difference(BAYIN.buffer(2) if z < 20 else Polygon())
    b = I.bounds; rng = np.random.default_rng(o.ch)
    for _ in range(200):
        p = Point(rng.uniform(b[0], b[2]), rng.uniform(b[1], b[3]))
        if I.contains(p): break
    o.et[o.tool] += o.e - o.e0; o.e0 = o.e
    tool_change(o, o.tool, to, z, p.x + CX, p.y + CY, HOT); o.tool = to; o.ch += 1
prevE = None; prevS = Polygon()
Es = [(z, E) for z, E in Es if ZLO - 1e-6 <= z <= ZHI + 1e-6]
for L, (z, E) in enumerate(Es):
    o.layer(z); band = int(z // GS.BAND); f = 900 if L < 2 else 1500; k = 1.12 if L == 0 else 1.0
    body_t = 1 if z < 13.0 else (3 if z < 26.0 else 0)
    Dz = sect(DARKM, z, close=0.5).buffer(0.6) if z >= 13.0 else Polygon()
    if body_t == DK: Dz = Polygon()
    dark_first = (not Dz.is_empty) and L % 2 == 1
    T = tube(z) if z > ZT0 else None
    TWz = T.buffer(2 * W + 0.05) if T is not None else Polygon()
    def ok(pts):
        x, y = pts[:, 0], pts[:, 1]
        g = axis_skip(HOLES, x, y, z)
        if not TWz.is_empty: g &= ~shapely.contains_xy(TWz.buffer(0.15), x, y)
        if 2.0 <= z <= 7.4: g &= ~((abs(x - cx) < 3.5) & (y > cy + 10))
        return g
    STARS = {}
    for ie, e in enumerate(geoms(E)):
        sp = star_pts(e.exterior, band); okm = ok(sp)
        dk = shapely.contains_xy(Dz, sp[:, 0], sp[:, 1]) if not Dz.is_empty else np.zeros(len(sp), bool)
        STARS[ie] = (sp, okm, dk)
    def dark_pass():
        for sp, okm, dk in STARS.values():
            if (okm & dk).any(): draw_mask(sp + [CX, CY], okm & dk, z, f, k)
    Nr, Cor = roof(E, prevE, prevS)
    if dark_first and not Nr.is_empty:
        NB = Nr.buffer(0.6)
        if any(shapely.contains_xy(NB, sp[okm & dk, 0], sp[okm & dk, 1]).any() for sp, okm, dk in STARS.values()): dark_first = False          # стенка стоит на паутинке этого слоя — тёмное печатать после неё
    if dark_first:
        change(DK, z, E); dark_pass()
    change(body_t, z, E)                                          # сужение/выступ — паутинкой от прошлой стенки
    if not Cor.is_empty:                                                       # мостик PLA к выступу, который начинается в воздухе
        change(PLA, z, E); web(affinity.translate(Cor, CX, CY), affinity.translate(prevS, CX, CY), z, k); change(body_t, z, E)
    if not Nr.is_empty: web(affinity.translate(Nr, CX, CY), affinity.translate(prevS.union(Cor), CX, CY), z, k)
    for ie, e in enumerate(geoms(E)):
        sp, okm, dk = STARS[ie]
        draw_mask(sp + [CX, CY], okm & ~dk, z, f, k)
        for g in geoms(e.buffer(-2.55, join_style=1)):
            ip = np.array(g.exterior.coords); draw_mask(ip + [CX, CY], ok(ip), z, f, k)
        if z <= 0.9 + 1e-6:
            R = affinity.translate(e.buffer(-2.55 - W / 2).difference(e.buffer(-7)).difference(BAYIN.buffer(1.0)), CX, CY)
            concentric(R, z, f, k)
    S = wall_band(E).union(Nr).union(Cor)
    if z <= ZBR + 1e-6:
        for d in (W / 2, W * 1.45):
            pts = np.array(LineString(BAYIN.buffer(d, join_style=2).exterior.coords).segmentize(0.5).coords)
            draw_mask(pts + [CX, CY], ~((abs(pts[:, 0] - bxx) < 3.0) & (pts[:, 1] > byy) & (z < 5.0)), z, f, k)
    elif z <= ZT0 + 1e-6:
        N = affinity.translate(BAYIN.difference(CAB), CX, CY); j = int((z - ZBR) / H + 0.5)
        if j == 1: web(N, affinity.translate(BAYIN.buffer(0.9).difference(BAYIN), CX, CY), z, k)
        elif j <= 3: lines(N, z, math.pi / 4 * (1 if j % 2 else -1), 1500, K(0.5, H), 2.5)
        else: lines(N, z, math.pi / 4 * (1 if j % 2 else -1), 1800, k, W)
    if T is not None:
        for d in ((W / 2, W * 1.45) if z >= ZS - 3 else (W / 2,)):
            rings(Polygon(affinity.translate(T.buffer(d, join_style=1), CX, CY).exterior), z, 1200, k)
        S = S.union(TWz)
    if L == len(Es) - 1 and not PROBA:                                                       # последний слой: закрыть щель стенка-трубка
        web(affinity.translate(E.buffer(-2.6).difference(TWz), CX, CY), affinity.translate(S, CX, CY), z, k)
    if not Dz.is_empty and not dark_first:
        change(DK, z, E); dark_pass()
    prevE, prevS = E, S
    if L == 1: o.b.append("M106 S170")
if PROBA:
    import re
    dz = ZLO - H
    o.b = [re.sub(r'Z([\d.]+)', lambda m: 'Z%.3f' % (float(m[1]) - dz), l) if l.startswith(('G0', 'G1')) else l for l in o.b]
    print(write(o, D + '/Dala_proba_rukav_%d-%d.gcode' % (ZLO, ZHI), "1,3", [0, 2])); sys.exit()
print(write(o, D + '/Dala_korpus_zvezda.gcode', "1,2,3,4", [1, 3, 0, 2]))
json.dump({'ZEND': ZEND, 'ZS': ZS, 'Psp': list(Psp.exterior.coords)}, open(D + '/korpus.json', 'w'))
print('верх', ZEND, 'гнездо с', ZS)
