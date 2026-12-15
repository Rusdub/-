"""Dala — мелочи обычной печатью: 1) голова (лицо, шея с шипом, подвески) с держателем патрона E10;
2) золото: узоры плоскими пластинами 1,2 мм с отверстиями + заклёпки-защёлки."""
import sys, json
sys.path.insert(0, __file__.rsplit('/', 1)[0])
from common import *
from shapely import affinity
PB = load(); body, hat, head, ins = groups(PB)
KJ = json.load(open(D + '/korpus.json')); SJ = json.load(open(D + '/shapka.json'))
Psp = Polygon(KJ['Psp']); ZEND, ZS = KJ['ZEND'], KJ['ZS']; hx, hy = SJ['hx'], SJ['hy']
pend = [m for n, m in ins.items() if n.startswith('Подвеска')]
def solid_print(o, region, zs, h, f=1500):
    prev = None
    for j, z in enumerate(zs):
        o.layer(z); t0 = o.t; k = K(W, h) * (1.1 if j == 0 else 1)
        a = unary_union([g for g in geoms(region(z).buffer(0)) if g.area > 0.5])   # точно по модели
        if prev is not None and j > 0:                                            # выступ наружу — паутинкой от слоя ниже
            Ov = a.difference(prev.buffer(0.3, join_style=1))
            if Ov.area > 0.3: web(affinity.translate(Ov.buffer(0.4).intersection(a).difference(prev), CX, CY), affinity.translate(prev, CX, CY), z, k)
        up = a; dn = a
        for q in range(1, 5):
            up = up.intersection(region(z + h * q)) if z + h * q <= zs[-1] else Polygon()
            dn = dn.intersection(region(z - h * q)) if z - h * q >= zs[0] else Polygon()
        for p in geoms(a):
            p = affinity.translate(p, CX, CY)
            rings(p.buffer(-W / 2, join_style=1), z, f, k); rings(p.buffer(-W * 1.45, join_style=1), z, f, k)
            Rg = p.buffer(-W * 1.9, join_style=1)
            if Rg.is_empty: continue
            U = affinity.translate(up, CX, CY).buffer(-0.6); Dn = affinity.translate(dn, CX, CY).buffer(-0.6)
            sol = Rg.difference(U).union(Rg.difference(Dn)).buffer(0.3).intersection(Rg); sp = Rg.difference(sol)
            if sol.area > 0.2: lines(sol, z, math.pi / 4 * (1 if j % 2 else -1), 2400, k, W)
            if sp.area > 1: lines(sp, z, (j % 2) * math.pi / 2, 3600, K(0.5, h), 4.0)
        prev = a
        if o.t - t0 < 8:
            o.mv(o.x + 12, o.y, z + 2); o.b.append("G4 P%d" % int((8 - (o.t - t0)) * 1000)); o.t += 8 - (o.t - t0)
# ---------- 1. голова ----------
HTOP = 202.0; ZSH = 216.5; ZH1 = 219.5
CAV = Point(hx, hy).buffer(13.4 / 2)                 # гнездо под патрон E10
okc = None
for z in np.arange(ZS, HTOP - 18, 1.0):
    g = (Psp if z < ZEND else sect(head, z)).buffer(-2.6); okc = g if okc is None else okc.intersection(g)
chp = okc.representative_point() if not okc.is_empty else Point(hx, hy)
Z1C = HTOP - 2.0; Z0C = Z1C - 16.0
def CHAN(z):                                          # канал провода Ø4,8: внизу по шипу, потом наклонно к гнезду патрона
    t = float(np.clip((z - Z0C) / (Z1C - Z0C), 0, 1))
    return Point(chp.x + (hx - chp.x) * t, chp.y + (hy - chp.y) * t).buffer(2.4)
def head_reg(z):
    if z < ZS + 0.3 - 1e-3: return Polygon()
    if z < ZEND: a = Psp
    else:
        a = sect(head + pend, z) if z <= HTOP else Polygon()
        if z < ZEND + 2: a = a.union(Psp)
    if z >= HTOP - 3: a = a.union(Point(hx, hy).buffer((19.6 if z < ZSH else 16.6) / 2))
    if 218.2 <= z < ZH1: a = a.union(Point(hx, hy).buffer((17.4 - max(0, z - 218.8) / 0.7 * 0.8) / 2))
    if z > ZH1: return Polygon()
    a = a.difference(CHAN(z))
    if z >= HTOP - 2: a = a.difference(CAV)
    return a
h = 0.2; zs = [round(ZS + 0.3 + h * i, 3) for i in range(int((ZH1 - ZS - 0.3) / h) + 1)]
o = newout(0); o.b.append("M104 S236 T0")
solid_print(o, lambda z: head_reg(z) if zs[0] <= z <= zs[-1] else Polygon(), zs, h)
# печатаем с z = 0.2: сдвиг по высоте
z0 = zs[0] - h
o.b = [l.replace(l, l) for l in o.b]
import re
o.b = [re.sub(r'Z([\d.]+)', lambda m: 'Z%.3f' % (float(m[1]) - z0), l) for l in o.b]
print(write(o, D + '/Dala_golova.gcode', "1", [0]))
# ---------- 2. золото ----------
pieces = []                                           # (polygon, holes, name)
for n, m in ins.items():
    if n.startswith('Подвеска'): continue
    mr, T, riv, F = insert_frame(m, zcut=217 if 'Колпак' in n else None)
    F = F.buffer(0.15).buffer(-0.15)
    for _, _, _, (u, v) in riv: F = F.difference(Point(u, v).buffer(2.3 / 2))
    r = F.minimum_rotated_rectangle; c = list(r.exterior.coords)
    e1 = (c[1][0] - c[0][0], c[1][1] - c[0][1]); e2 = (c[2][0] - c[1][0], c[2][1] - c[1][1])
    ee = e1 if math.hypot(*e1) >= math.hypot(*e2) else e2
    F = affinity.rotate(F, -math.degrees(math.atan2(ee[1], ee[0])), origin='centroid')
    pieces.append((F, n, len(riv)))
nriv = sum(p[2] for p in pieces) + 3
pieces.sort(key=lambda p: -(p[0].bounds[3] - p[0].bounds[1]))
lay = []; x = -100; y = -100; rowh = 0
for F, n, _ in pieces:
    b = F.bounds; w, hh = b[2] - b[0], b[3] - b[1]
    if x + w > 100: x = -100; y += rowh + 4; rowh = 0
    lay.append(affinity.translate(F, x - b[0], y - b[1])); x += w + 4; rowh = max(rowh, hh)
y += rowh + 6
RV = []
for i in range(nriv): RV.append((-100 + (i % 20) * 8 + 2, y + (i // 20) * 8 + 2))
TH = 1.2; LS = TH + 0.45 + 0.35; ZB = 0.8 + LS
def gold(z):
    a = unary_union(lay) if z <= TH + 1e-6 else Polygon()
    for (px, py) in RV:
        if z <= 0.8: r = 2.1
        elif z <= ZB: r = 1.0
        elif z <= ZB + 2.2: r = 1.45 - (z - ZB) / 2.2 * 0.7
        else: continue
        a = a.union(Point(px, py).buffer(r, 16))
    return a
zt = ZB + 2.2; zs = [round(0.2 * (i + 1), 3) for i in range(int(zt / 0.2))]
o = newout(2); o.b.append("M104 S236 T2")
solid_print(o, gold, zs, 0.2, f=1200)
print(write(o, D + '/Dala_zoloto_uzory.gcode', "3", [2]))
print('канал провода', round(chp.x, 1), round(chp.y, 1), 'узоров', len(pieces), 'заклёпок', nriv)
