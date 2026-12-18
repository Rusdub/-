"""Шаңырақ — опора бусинами. Форма по модели, без опор.
Стенка конуса — ряды прозрачных бусин Ø3 (слот 4, T3). Видимый низ (до 20 мм) — 2 пояса серого жемчуга Ø5 (слот 3, T2).
Выше конус закрыт корпусом: тонкая стенка звёздным плетением (−0,3 мм зазор), воротник на 157 мм — посадка корпуса.
Низ: дно с дырой под провод. Плечо конуса — паутинка. Штырь (скрыт в шапке) — гладкая трубка, верх ОТКРЫТ (провод к патрону)."""
import sys, math, pickle, numpy as np, trimesh, shapely
sys.path.insert(0, '/home/user/-/6_figurki_dekor/dala')
from common import *
from shapely.geometry import Polygon, Point
from shapely import affinity

D = __file__.rsplit('/', 1)[0]
d = pickle.load(open(D + '/ostalnoe.pkl', 'rb'))
m = trimesh.Trimesh(*d['Стол 2 · Опора'])
c = (m.bounds[0][:2] + m.bounds[1][:2]) / 2; m.apply_translation([-c[0], -c[1], -m.bounds[0][2]])
ZT = float(m.bounds[1][2])
WALL, PEARL = 3, 2                       # T3 прозрачный, T2 серый
HOT = {3: (240, 200), 2: (240, 200)}
H = 0.3; H0 = 0.2; BR = 1.5; PITCH = 2.5
FA = 1 / (math.pi * 0.875 ** 2); BEAD_E = math.pi / 4 * 9 * H * FA
PD = 5.0; PEARL_EVERY = 7.0; PZ0, PZ1 = 3.0, 16.0      # жемчуг только на видимом низу: выше 20 мм конус закрыт корпусом (зазор 0,5–0,8 мм)
ZBEAD = 22.0                             # выше — под корпусом, бусины не видны
RPIN = 13.0                              # всё уже этого радиуса — штырь
o = newout(WALL); o.b.append("M104 S240 T3\nM104 S240 T2")
T = lambda g: affinity.translate(g, CX, CY)


def change(to, z):
    if to == o.tool: return
    o.et[o.tool] += o.e - o.e0; o.e0 = o.e
    tool_change(o, o.tool, to, z, CX, CY, HOT); o.tool = to; o.ch += 1      # сброс в середину полого конуса


def ring_pts(Ef, L, z):
    g = Ef.buffer(-(BR if z < 20 else BR + 0.3), join_style=1)   # под корпусом бусины утоплены на 0,3 мм — зазор для посадки
    if g.is_empty: return None
    r = max(geoms(g), key=lambda q: q.area).exterior
    n = max(12, int(r.length / PITCH)); st = r.length / n
    return r, np.array([r.interpolate((i + 0.5 * (L % 2)) * st).coords[0] for i in range(n)])


def pearl_row(ring, z):
    n = int(ring.length / (PD * 1.05)); st = ring.length / n
    e = math.pi / 6 * PD ** 3 * 0.8 * FA; hz = 0.7 * PD
    o.b.append("M106 S80")
    for i in range(n):
        x, y = ring.interpolate(i * st).coords[0]; x += CX; y += CY
        o.b.append("G0 Z%.3f F1200" % (z + hz + 1.5)); o.b.append("G0 X%.3f Y%.3f F6000" % (x, y))
        o.b.append("G0 Z%.3f F1200" % z)
        o.b.append("G1 Z%.3f E%.4f F%.0f" % (z + hz * 0.6, e, hz * 0.6 / (e / 3.0) * 60))
        o.b.append("G4 P400"); o.b.append("G0 Z%.3f F600" % (z + hz + 1.5))
        o.e += e; o.t += e / 3.0 + 1.5; o.x, o.y = x, y
    o.b.append("M106 S255")
    return hz


z = H0; L = 0; PZ = 0.0; prevEf = None; prevS = None; nextP = PZ0; npearl = 0; skip = False
while z <= ZT - 0.05:
    zc = z - (H0 if L == 0 else H) / 2
    E = evenodd(m, zc)
    if E.is_empty: z += H; L += 1; continue
    o.layer(z); k = 1.12 if L == 0 else 1.0; f = 900 if L < 2 else 1500
    Ef = unary_union([Polygon(e.exterior) for e in geoms(E)])
    rmax = max(math.hypot(*q) for q in Ef.exterior.coords) if Ef.geom_type == 'Polygon' else 99
    change(WALL, z)
    if L < 3:                                            # дно: сплошное, дыра под провод остаётся
        E = E.difference(Ef.buffer(-6, join_style=1)); concentric(T(E), z, f, k); S = E    # дно — только кольцо 6 мм под стенкой (внутри пусто: провод проходит свободно)
        Ef = E; PZ = z
    elif rmax > RPIN:                                    # конус: паутинка на плече + ряд бусин
        N, _ = roof(Ef, prevEf, prevS) if not skip else (Polygon(), None); skip = False
        En = evenodd(m, zc + H)                         # следующий слой уже штырь — закрыть плечо паутинкой до трубки
        if not En.is_empty and max(math.hypot(*q) for g in geoms(En) for q in g.exterior.coords) <= RPIN:
            N = N.union(Ef.difference(Point(0, 0).buffer(9.2, 128))).difference(prevS).buffer(0)
        if not N.is_empty: web(T(N), T(prevS), z, k)
        rp = ring_pts(Ef, L, z) if z < ZBEAD else None
        if z >= ZBEAD:                                   # скрыто корпусом: одна линия звёздного плетения (легко), снаружи −0,3 мм — зазор
            g = Ef.buffer(-0.3, join_style=1)
            if not g.is_empty:
                sp = star_pts(max(geoms(g), key=lambda q: q.area).exterior, int(z // 4.0))
                draw_mask(sp + [CX, CY], np.ones(len(sp), bool), z, 1800, k)
            PZ = z
        if rp:
            ring, bp = rp
            be = BEAD_E * (z - PZ) / H
            for x, y in bp:
                o.mv(x + CX, y + CY, z, 3000, lift=math.hypot(x + CX - o.x, y + CY - o.y) > 6)
                o.b.append("G1 E%.4f F200" % be); o.e += be; o.t += be / (200 / 60)
            PZ = z
            if PZ0 <= z <= PZ1 and z >= nextP:          # пояс жемчуга на этот ряд
                change(PEARL, z); hz = pearl_row(ring, z + H); npearl += 1
                z = z + H + hz - H * 0.5; PZ = z; nextP = z + PEARL_EVERY; skip = True
        S = wall_band(Ef).union(N)
    else:                                                # штырь: гладкая трубка, внутри пусто до верха
        P = Ef.difference(Point(0, 0).buffer(9.2, 128))
        if not P.is_empty: concentric(T(P), z, f, k)
        S = P; PZ = z
    prevEf, prevS = Ef, S
    if L == 1: o.b.append("M106 S255")
    z = round(z + (H if L > 0 else H), 3); L += 1
print('поясов жемчуга', npearl)
print(write(o, D + '/Shanyrak_opora_busy.gcode', "3,4", [3, 2]))
