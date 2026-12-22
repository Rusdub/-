"""Проба заливки (идея владельца): 2 чашечки с рисунком, в конце прозрачный PETG 270° заливается одной порцией, объём посчитан.
A — сопло стоит в центре и поднимается вместе с уровнем; B — ещё и медленно водит по кругу внутри расплава, в конце разглаживает купол.
Слоты: 2 красный PETG, 3 прозрачный PETG, 4 чёрный PETG."""
import math, sys, numpy as np
from shapely.geometry import Point, LineString, Polygon, box
from shapely.ops import unary_union
from shapely import affinity
sys.path.insert(0, '/home/user/-/3_vazy/vaza_kally')
from gen3 import Out, HEAD, TAIL, FIL
RED, BLK, CLR = 1, 3, 2; TEMP = {RED: 240, BLK: 240, CLR: 270}; IDLE = {RED: 200, BLK: 200, CLR: 205}; FLOW = {RED: 1.07, BLK: 1.04, CLR: 1.08}
SPD = {RED: 1500, BLK: 1500, CLR: 1300}; WD = {RED: 0.45, BLK: 0.45, CLR: 0.6}
H = 0.2; ZF, ZR = 1.0, 3.0; WALL = 1.8                       # пол с рисунком, верх бортика
EYES = [(112.0, 128.0, 6.0, 'A'), (136.0, 128.0, 6.0, 'B')]   # x, y, радиус внутри, способ
CAPH = lambda r: r * 0.2; NL = 15
geoms = lambda g: [] if g.is_empty else [q for q in (g.geoms if hasattr(g, 'geoms') else [g]) if q.geom_type in ('Polygon', 'LineString') and not q.is_empty]
def disc(r): return Point(0, 0).buffer(r, 96)
def tomoe():
    rr = 7.3; P = [Point(rr, 0).buffer(1.95, 48)]
    for t in np.linspace(0, 1, 40): a = math.radians(8 + 50 * t); q = rr + 0.9 + 1.5 * math.sin(t * 1.5); P.append(Point(q * math.cos(a), q * math.sin(a)).buffer(1.35 * (1 - t) ** .8 + .30, 16))
    return unary_union(P).buffer(.15).buffer(-.15)
T1 = tomoe(); PAT = unary_union([disc(2.9), disc(7.65).difference(disc(6.95))] + [affinity.rotate(T1, 120 * i + 90, origin=(0, 0)) for i in range(3)])
def pat(r):
    if r > 6: return affinity.scale(PAT, r / 12.2, r / 12.2, origin=(0, 0))
    return unary_union([disc(1.75)] + [Point(3.85 * math.cos(q), 3.85 * math.sin(q)).buffer(.92) for q in (math.pi / 2, math.pi * 7 / 6, math.pi * 11 / 6)])
def regions(z, e):
    r = e[2]; full = disc(r + WALL)
    if z > ZF + 1e-9: return {BLK: full.difference(disc(r)), RED: Polygon(), CLR: Polygon()}
    red = disc(r).difference(pat(r)).buffer(-.1).buffer(.1) if z > ZF - .41 else Polygon()
    return {BLK: full.difference(red), RED: red, CLR: Polygon()}
def K(w, h): return w * h / (0.75 * 0.3)
o = Out(); o.tool = BLK; o.ch = 0; o.et = [0.0] * 4; o.e0 = 0.0
def tool(t, z):
    if t == o.tool: return
    o.et[o.tool] += o.e - o.e0; o.e0 = o.e; n = o.ch; px = 60 + (n % 16) * 8; py = 80 - (n // 16) * 8; e1, e2 = (5, 5) if t == CLR else (3, 3)
    o.b.append('G1 E-2 F1800\nG1 Z%.3f F1500\nM104 S%d T%d\nT%d\nM106 S%d\nM109 S%d T%d' % (z + 3, IDLE[o.tool], o.tool, t, 0 if t == CLR else 130, TEMP[t], t))
    o.b.append('G0 X%.3f Y%.3f F12000\nG1 E%.1f F300\nG1 E%.1f F200\nG4 P400\nG1 E-1.0 F2400\nG0 X%.3f Y%.3f F12000\nG0 X%.3f Y%.3f F12000\nG1 E1.0 F1800' % (px, py, e1, e2, px + 3.5, py, px - 2, py))
    o.t += 45; o.x, o.y, o.z = px - 2, py, z + 3; o.tool = t; o.ch += 1
def go(x, y, z):
    d = math.hypot(x - o.x, y - o.y)
    if d > 1.5: o.b.append('G1 E-1.0 F2400\nG0 Z%.3f F1500\nG0 X%.3f Y%.3f F12000\nG0 Z%.3f F1500\nG1 E1.0 F1800' % (z + .5, x, y, z)); o.t += d / 200 + .7
    else: o.b.append('G0 X%.3f Y%.3f Z%.3f F6000' % (x, y, z)); o.t += .03
    o.x, o.y, o.z = x, y, z
def path(c, z, t, h):
    go(c[0][0], c[0][1], z); k = K(WD[t], h) * FLOW[t] * (1.06 if z < .25 else 1)
    for x, y in c[1:]: o.ex(x, y, z, 1000 if z < .25 else SPD[t], k)
def fill(reg, e, z, t):
    """1 контур + параллельные нити вдоль X (как просил владелец); тонкие места — кольцами"""
    w = WD[t]
    for g in geoms(reg):
        thin = g.buffer(-w * .5).is_empty
        if thin: 
            if g.area > .12:
                a, b, c_, d = g.bounds; m = g.representative_point(); L = max(geoms(g.intersection(LineString([(a, m.y), (c_, m.y)]))) + geoms(g.intersection(LineString([(m.x, b), (m.x, d)]))), key=lambda q: q.length, default=None)
                if L is not None and L.length > .3: path([(e[0] + x, e[1] + y) for x, y in L.coords], z, t, H)
            continue
        nw = 1 if t == CLR else 2                             # цветному — 2 контура, прозрачному — 1
        for q in [q for m in range(nw) for q in geoms(g.buffer(-w * (.5 + m) + .02))]:
            for r in [q.exterior] + list(q.interiors): path([(e[0] + x, e[1] + y) for x, y in r.simplify(.01).coords], z, t, H)
        inn = g.buffer(-w * (nw + .28)); L = []
        for q in geoms(inn):
            a, b, c_, d = q.bounds; n0, n1 = math.ceil((b) / w), math.floor((d) / w)
            for j in range(n0, n1 + 1):
                for s in geoms(q.intersection(LineString([(a - 1, j * w), (c_ + 1, j * w)]))):
                    if s.length > .25: L.append(list(s.coords))
        while L:
            i = min(range(len(L)), key=lambda i: min(math.hypot(e[0] + p[0] - o.x, e[1] + p[1] - o.y) for p in (L[i][0], L[i][-1]))); s = L.pop(i)
            if math.hypot(e[0] + s[-1][0] - o.x, e[1] + s[-1][1] - o.y) < math.hypot(e[0] + s[0][0] - o.x, e[1] + s[0][1] - o.y): s = s[::-1]
            path([(e[0] + x, e[1] + y) for x, y in s], z, t, H)
VOL = {RED: 0., BLK: 0., CLR: 0.}
for i in range(NL):
    z = round((i + 1) * H, 3); o.layer(z); G = [regions(z, e) for e in EYES]
    for g in G:
        for t in VOL: VOL[t] += g[t].area * H
    for t in [o.tool] + [t for t in (RED, BLK, CLR) if t != o.tool]:
        if all(g[t].area < .15 for g in G): continue
        tool(t, z)
        for e, g in zip(EYES, G): fill(g[t], e, z, t)
# заливка обычными ходами по маленькому кругу, сечение нити 0,5 мм2 (предел прошивки 0,64), 5 мм3/с
A_F = math.pi * (FIL / 2) ** 2; Q = 5.0; AR = 0.5
tool(CLR, ZR + 2); o.b.append('M104 S0 T1\nM104 S0 T3\nM106 S0\nM106 P2 S0\nM106 P3 S0'); LIV = []
for k in range(5): o.b.append('G0 X%.3f Y%.3f F12000\nG1 E5 F250' % (90 - 4 * (k % 2), 70 - 4 * k)); o.e += 5; o.t += 1.5
o.b.append('G1 E-1.0 F2400')
for n, (cx, cy, r, m) in enumerate(EYES):
    hc = CAPH(r); vc = math.pi * r * r * (ZR - ZF); vk = math.pi * hc / 6 * (3 * r * r + hc * hc); V = vc + vk; LIV.append((m, 2 * r, round(V), round(V / Q)))
    z0 = ZF + .7; zc = z0; a = 0.; v = 0.; o.layer(round(ZR + hc + .02 * n, 3)); rr = .5; X, Y = cx + rr, cy
    o.b.append('G0 Z%.3f F1500\nG0 X%.3f Y%.3f F12000\nG0 Z%.3f F600\nG1 E1.0 F1800' % (ZR + 6, X, Y, z0))
    while v < V - 1e-6:
        f = v / V; rr = .5 if m == 'A' else .5 + (r * .4 - .5) * min(1, f * 4) * (1 if f < .75 else (1 - f) * 4)
        a += .3 / rr; nx, ny = cx + rr * math.cos(a), cy + rr * math.sin(a); d = math.hypot(nx - X, ny - Y); dv = min(d * AR, V - v); v += dv
        lev = ZF + v / (math.pi * r * r) if v < vc else ZR + hc * min(1, (v - vc) / vk); zc = max(zc, min(lev - .35, ZR + hc - .35))      # кончик сопла утоплен на 0,35
        o.b.append('G1 X%.3f Y%.3f Z%.3f E%.5f F%.0f' % (nx, ny, zc, dv / A_F, Q / AR * 60)); o.e += dv / A_F; o.t += dv / Q; X, Y = nx, ny
    o.b.append('G1 E-1.0 F2400\nG4 P400'); o.t += 1
    if m == 'B':                                                # горячим соплом по спирали от центра к борту, вдоль купола
        RS_ = (r * r + hc * hc) / (2 * hc)
        for k in range(200): q = k / 199; rr = (r - .4) * q; a = 2 * math.pi * 9 * q; o.b.append('G0 X%.3f Y%.3f Z%.3f F900' % (cx + rr * math.cos(a), cy + rr * math.sin(a), ZR + hc - RS_ + math.sqrt(RS_ ** 2 - rr * rr) + .02))
        o.b.append('G0 X%.3f Y%.3f Z%.3f F3000' % (cx + r + 5, cy, ZR + .5)); o.t += 25
    o.b.append('G0 Z%.3f F1500' % (ZR + 8)); o.x, o.y = cx, cy
print('заливка (способ, Ø, мм3, секунд):', LIV)
o.et[o.tool] += o.e - o.e0; t = int(o.t + 300); kk = math.pi * (FIL / 2) ** 2 / 1000 * 1.23; g = [e * kk for e in o.et]
head = HEAD.replace(";C5MODE:slow", ";C5MODE:normal").replace("S236", "S240").replace("M140 S85", "M140 S80").replace("M190 S85", "M190 S80").replace("star weave (vaza kally)", "lens pour test")
with open('Zaliv4_2kr_3prozr_4chern.gcode', 'w') as fh:
    fh.write(head.format(hms="%dh %dm %ds" % (t // 3600, t % 3600 // 60, t % 60), slot="2,3,4", t=BLK)); fh.write("\n".join(o.b) + "\n")
    fh.write(TAIL.format(t=o.tool, g=",".join("%.2f" % q for q in g), gt=sum(g)).replace("M140 S0", "M104 S0 T1\nM104 S0 T2\nM104 S0 T3\nM140 S0"))
print("%d ч %d мин, г %s, смен %d, слоёв %d, смена" % (t // 3600, t % 3600 // 60, [round(q, 2) for q in g], o.ch, o.L))
print('нить/объём:', {t: round(o.et[t] * math.pi * (FIL / 2) ** 2 / VOL[t], 2) for t in (RED, BLK)})
