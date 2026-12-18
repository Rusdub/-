"""Основание Jaryq 240×150 художественной печатью, без опор:
борт — звёздное плетение (коричневый, слот 2) + гладкое кольцо изнутри; внутри пусто;
отсек 2×AAA — стенки до потолка, снизу открыт (крышка-пробка отдельно);
потолок — паутинка от стенок внутрь, 2 слоя креста, сплошной коричневый верх до 13 мм;
зелёная плита (слот 4) 13–16,8 мм с гнёздами под дерево, фигуру, фонарь (провод идёт через гнездо фонаря в пустоту)."""
import math, sys, numpy as np, trimesh
from shapely.geometry import Polygon, LineString, Point, box
from shapely.ops import unary_union
D = __file__.rsplit('/', 1)[0]
sys.path.insert(0, D + '/../../3_vazy/vaza_kally')
from gen3 import Out, HEAD, TAIL, FIL
import gen_stl as G
BRN, GRN = 1, 3                     # слот 2 коричневый, слот 4 зелёный
W = 0.45; CX, CY = 128.0, 128.0
def K(w, h): return w * h / (0.75 * 0.3)
s = trimesh.load(sys.argv[1])
R = np.array([[1, 0, 0, 0], [0, 0, -1, 0], [0, 1, 0, 0], [0, 0, 0, 1]], float)
def get(name):
    for n in s.graph.nodes_geometry:
        if n == name:
            T, g = s.graph[n]; m = s.geometry[g].copy(); m.apply_transform(T); m.apply_scale(1000); m.apply_transform(R)
            m.merge_vertices(merge_tex=True, merge_norm=True); m.apply_translation([CX, CY, 0]); return m
ped = get('Walnut | drilled pedestal'); top = get('Jade | removable top with sockets')
def outer(m, z):
    sc = m.section(plane_origin=[0, 0, z], plane_normal=[0, 0, 1])
    return Polygon(max([Polygon(d[:, :2]).buffer(0) for d in sc.discrete], key=lambda p: p.area).exterior)
HOLES = [Point(CX + x, CY + y).buffer(r, resolution=24) for x, y, r in
         ((-79, 8, 2.39), (-66, 8, 2.39), (100, 4, 1.9))]            # дерево (отдельно) + провод фонаря
BX, BY, BW, BL = CX + 55.0, CY + 4.0, 25.0, 51.0
BAY = box(BX - BL / 2, BY - BW / 2, BX + BL / 2, BY + BW / 2)
CEIL = 10.6; PEDTOP = 13.0; TOPZ = 16.8
o = Out(); o.tool = BRN; o.ch = 0; o.et = [0.0] * 4; o.e0 = 0.0
def tool(t, z):
    if t == o.tool: return
    o.et[o.tool] += o.e - o.e0; o.e0 = o.e
    px, py = 40 + (o.ch % 30) * 6, 22 + (o.ch // 30 % 4) * 7
    o.b.append('G1 E-2 F1800\nG1 Z%.3f F1500\nM104 S200 T%d\nT%d\nM109 S240 T%d' % (z + 3, o.tool, t, t))
    o.b.append('G0 X%.3f Y%.3f F9000\nG1 E3.5 F1200\nG1 E2.5 F300\nG4 P500\nG1 E-1.2 F2400\nG0 X%.3f Y%.3f F12000\nG0 X%.3f Y%.3f F12000' % (px, py, px + 4, py, px - 2, py))
    o.b.append('G1 E1.1 F1800'); o.t += 40; o.x, o.y, o.z = px - 2, py, z + 3; o.tool = t; o.ch += 1
def geoms(g):
    if g.is_empty: return []
    return [x for x in (g.geoms if hasattr(g, 'geoms') else [g]) if not x.is_empty]
def path(c, z, f, k):
    c = list(c)
    if len(c) < 2: return
    d = math.hypot(c[0][0] - o.x, c[0][1] - o.y)
    if d > 15: o.mv(c[0][0], c[0][1], z)
    else: o.b.append("G0 X%.3f Y%.3f F12000" % c[0]); o.t += d / 200 + 0.05; o.x, o.y = c[0]
    for x, y in c[1:]: o.ex(x, y, z, f, k)
def rings(g, z, f, k):
    for p in geoms(g):
        if p.geom_type != 'Polygon': continue
        path(p.exterior.coords, z, f, k)
        for h in p.interiors: path(h.coords, z, f, k)
def concentric(reg, z, f, k, n=99):
    d = W / 2; i = 0; rr = []
    while i < n:
        g = reg.buffer(-d, join_style=1)
        if g.is_empty or g.area < 0.3: break
        rr.append(g); d += W * 0.95; i += 1
    for g in rr[::-1]: rings(g, z, f, k)                 # изнутри наружу: каждое кольцо ложится на предыдущее
def lines(reg, z, ang, f, k, step=W):
    if reg.is_empty: return
    ca, sa = math.cos(ang), math.sin(ang); c = reg.centroid; Rr = 160; t = -Rr; n = 0
    while t <= Rr:
        a = (c.x - Rr * ca - t * sa, c.y - Rr * sa + t * ca); b = (c.x + Rr * ca - t * sa, c.y + Rr * sa + t * ca)
        fr = [list(g.coords) for g in geoms(reg.intersection(LineString([a, b]))) if g.geom_type == 'LineString' and g.length >= 0.5]
        if fr:
            pj = lambda p: (p[0] - a[0]) * ca + (p[1] - a[1]) * sa
            fr = [q if pj(q[0]) <= pj(q[-1]) else q[::-1] for q in fr]; fr.sort(key=lambda q: pj(q[0]))
            if n % 2: fr = [q[::-1] for q in fr[::-1]]
            for p in fr: path(p, z, f, k)
            n += 1
        t += step
def web(N, P, z, k):
    d = 0.1
    while d < 90:
        Gp = P.buffer(d, join_style=1)
        if N.difference(Gp.buffer(0.2)).area < 0.3: break
        f = 300 if d < 2 else 360 if d < 4 else (480 if d < 10 else 720)
        for g in geoms(Gp.boundary.intersection(N)):
            for q in (g.geoms if hasattr(g, 'geoms') else [g]):
                if q.geom_type == 'LineString' and q.length > 0.4: path(q.coords, z, f, k)
        d += 0.4
zs = [0.25]
while zs[-1] + 0.2 <= TOPZ + 0.01: zs.append(round(zs[-1] + 0.2, 3))
NPL = len(zs)
from upper import Upper
UP = Upper(sys.argv[2], CX, CY, TOPZ)
while zs[-1] + 0.2 <= UP.Z1 - 0.05: zs.append(round(zs[-1] + 0.2, 3))
CEIL = 12.0; PCEIL = 15.8
WIRE = HOLES[2]
def zone(zm, P, IN, extra, prevwalls, st, slab, color):
    """стенки -> паутинка -> 2 редких креста -> сплошной верх (только 3 слоя)"""
    pass
st = {'b': 0, 'g': 0}; L = 0
for i, z in enumerate(zs):
    h = 0.25 if i == 0 else 0.2; zm = z - h / 2
    o.layer(z); k = K(W, h) * (1.1 if i == 0 else 1.0); f = 900 if i == 0 else 1800
    if i == 1: o.b.append("M106 S110")
    if zm < PEDTOP:
        P = outer(ped, min(max(zm, 0.3), 12.7)).buffer(0); IN = P.buffer(-2.9, join_style=1)
        band = int(zm // 4.0)
        walls = unary_union([P.difference(IN.buffer(-0.225)), BAY.buffer(0.9, join_style=2).difference(BAY), WIRE.buffer(0.925)])
        if zm < CEIL:
            pts = G.star_loop(P.exterior if P.exterior.is_ccw else P.exterior.reverse(), z, band)
            path([tuple(p) for p in pts], z, f, k); path(IN.exterior.coords, z, f, k)
            bw = BAY.buffer(0.9, join_style=2).difference(BAY)
            if zm < 3.0: bw = bw.difference(box(BX + BL / 2 - 1, BY - 2.5, BX + BL / 2 + 2, BY + 2.5))   # проход провода в отсек
            concentric(bw, z, f, k, n=2)
            rings(WIRE.buffer(0.25), z, f, k); rings(WIRE.buffer(0.7), z, f, k)
        else:
            S = P.difference(WIRE)
            concentric(P.difference(IN.buffer(-0.45)), z, f, k)
            N = S.difference(walls.buffer(-0.05))
            if st['b'] == 0: o.b.append("M106 S255"); web(N, walls, z, k); o.b.append("M106 S110")
            elif st['b'] <= 2: rings(WIRE.buffer(0.25), z, f, k); lines(N, z, (st['b'] - 1) * math.pi / 2, 2400, K(0.5, h), step=2.5)
            else: rings(WIRE.buffer(0.25), z, f, k); lines(S.buffer(-W), z, math.pi / 4 * (1 if L % 2 else -1), 3000, K(0.5, h), step=0.5)
            st['b'] += 1
    elif i < NPL:                                                # зелёная плита — так же: звезда, паутинка, крест, 3 слоя верха
        tool(GRN, z)
        PL = outer(top, min(zm, 16.6)).buffer(0); PIN = PL.buffer(-1.9, join_style=1)
        HR = [hh.buffer(0.925) for hh in HOLES]
        walls = unary_union([PL.difference(PIN.buffer(-0.225))] + HR).difference(unary_union(HOLES))
        if zm < PCEIL:
            pts = G.star_loop(PL.exterior if PL.exterior.is_ccw else PL.exterior.reverse(), z, int(zm // 4.0))
            path([tuple(p) for p in pts], z, f, k); path(PIN.exterior.coords, z, f, k)
            for hh in HOLES: rings(hh.buffer(0.25), z, f, k); rings(hh.buffer(0.7), z, f, k)
        else:
            S = PL.difference(unary_union(HOLES))
            concentric(PL.difference(PIN.buffer(-0.45)), z, f, k)
            for hh in HOLES: rings(hh.buffer(0.25), z, f, k)
            N = S.difference(walls.buffer(-0.05))
            last = z + 0.2 > TOPZ + 0.01
            if st['g'] == 0: o.b.append("M106 S255"); web(N, walls, z, k); o.b.append("M106 S110")
            elif st['g'] <= 2: lines(N, z, (st['g'] - 1) * math.pi / 2, 2400, K(0.5, h), step=2.5)
            else: lines(S.buffer(-W), z, math.pi / 4 * (1 if L % 2 else -1), 1800 if last else 3000, K(0.5, h), step=0.45 if last else 0.5)
            st['g'] += 1
    else:
        UP.layer(o, z, h, i - NPL, tool, path, lines, geoms, K)
    L += 1
o.et[o.tool] += o.e - o.e0
t = int(o.t + 240); kk = math.pi * (FIL / 2) ** 2 / 1000 * 1.24; g = (o.e + 6 * o.ch) * kk
gs = ",".join("%.2f" % (e * kk) for e in o.et)
head = HEAD.replace("star weave (vaza kally)", "Jaryq base: star weave + web lid")
out = D + "/Jaryq_vse_razom_bez_dereva.gcode"
with open(out, "w") as fh:
    fh.write(head.format(hms="%dh %dm %ds" % (t // 3600, t % 3600 // 60, t % 60), slot="1,2,3,4", t=BRN))
    fh.write("M104 S200 T0\nM104 S200 T2\nM104 S200 T%d\n" % GRN)
    fh.write("\n".join(o.b) + "\n"); fh.write(TAIL.format(t=o.tool, g=gs, gt=g))
print("%s: %d ч %d мин, %.1f г (%s), слоёв %d" % (out, t // 3600, t % 3600 // 60, g, gs, o.L))
