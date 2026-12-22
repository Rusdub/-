"""Глаз-шаринган Ø28, лицом вверх, цельный. Рисунок лежит на чаше: край у поверхности, зрачок в глубине — при повороте зрачок
уходит за смотрящим, глаз «следит». Левый (с язычком): чаша залита прозрачным почти вровень, 2 последних прохода дугой, без ступенек.
Правый: такая же чаша открытая, без прозрачного (движение сильнее). Слоты: 1 красный TPU, 2 чёрный TPU, 4 прозрачный PETG."""
import math, sys, numpy as np
from shapely.geometry import Point, LineString, Polygon, box
from shapely.ops import unary_union
from shapely import affinity
sys.path.insert(0, '/home/user/-/3_vazy/vaza_kally')
from gen3 import Out, HEAD, TAIL, FIL
RED, BLK, CLR = 0, 1, 3; TEMP = {RED: 225, BLK: 225, CLR: 255}; IDLE = {RED: 180, BLK: 180, CLR: 205}; FLOW = {RED: 1.07, BLK: 1.04, CLR: 1.08}
SPD = {RED: 1500, BLK: 1500, CLR: 1300}; WD = {RED: 0.45, BLK: 0.45, CLR: 0.6}
R, H = 14.0, 0.2
def shape(flat):
    """левый: верх почти плоский (выпуклость гасит движение), правый: купол"""
    global ZE, CAP, RS, ZR1
    ZE, CAP = 4.0, 0.4; RS = (R * R + CAP * CAP) / (2 * CAP); ZR1 = dome(RIN) - 0.5 if flat else 4.2
RIN = 12.5; EYES = [(108.0, 128.0, True), (148.0, 128.0, False)]
dome = lambda r: ZE + CAP - RS + math.sqrt(max(0, RS * RS - r * r)); rad = lambda z: math.sqrt(max(0, RS * RS - (z - ZE - CAP + RS) ** 2)) if z > ZE else (R if z <= ZE else 0)
UND = 0.30; TOPC = 0.5                                         # запас под дуговые проходы; чёрное не доходит до поверхности на 0,5
ZR0 = 1.0; shape(False)
zred = lambda r: ZR0 + (ZR1 - ZR0) * (r / RIN) ** 1.6          # дно красной чаши
geoms = lambda g: [] if g.is_empty else [q for q in (g.geoms if hasattr(g, 'geoms') else [g]) if q.geom_type in ('Polygon', 'LineString') and not q.is_empty]
def disc(r): return Point(0, 0).buffer(r, 96)
def tomoe():
    rr = 7.3; P = [Point(rr, 0).buffer(1.95, 48)]
    for t in np.linspace(0, 1, 40): a = math.radians(8 + 50 * t); q = rr + 0.9 + 1.5 * math.sin(t * 1.5); P.append(Point(q * math.cos(a), q * math.sin(a)).buffer(1.35 * (1 - t) ** .8 + .30, 16))
    return unary_union(P).buffer(.15).buffer(-.15)
T1 = tomoe(); PAT = unary_union([disc(2.9), disc(7.65).difference(disc(6.95))] + [affinity.rotate(T1, 120 * i + 90, origin=(0, 0)) for i in range(3)])
ZTOP = dome(0) - TOPC; NL = int(math.floor((dome(0) - UND) / H + 1e-6))
def regions(z, bowl):
    shape(bowl)
    lim = R if z <= ZE - UND + 1e-9 or not bowl else rad(z + UND); sl = disc(lim)
    if not bowl and z > 4.2 + 1e-9: return {t: Polygon() for t in (RED, BLK, CLR)}
    if z <= 0.6 + 1e-9: return {BLK: sl, RED: disc(0).buffer(0), CLR: disc(0).buffer(0)}
    pat = PAT.intersection(disc(rad(z + TOPC) if bowl and z + TOPC > ZE else R))
    rim = sl.difference(disc(RIN)); blk = pat.union(rim).intersection(sl).buffer(-.12).buffer(.12)
    ri = 0.0 if z <= ZR0 + 1e-9 else RIN * min(1, ((z - ZR0) / (ZR1 - ZR0))) ** (1 / 1.6)
    if ri > 0: blk = pat.difference(disc(ri)).union(rim).intersection(sl).buffer(-.12).buffer(.12)
    red = disc(RIN) if ri == 0 else (disc(RIN).difference(disc(ri)) if ri < RIN - .25 else Polygon()); red = red.intersection(sl).difference(blk).buffer(-.12).buffer(.12)
    return {BLK: blk, RED: red, CLR: sl.difference(blk).difference(red) if bowl else Polygon()}
def K(w, h): return w * h / (0.75 * 0.3)
o = Out(); o.tool = BLK; o.ch = 0; o.et = [0.0] * 4; o.e0 = 0.0
def tool(t, z):
    if t == o.tool: return
    o.et[o.tool] += o.e - o.e0; o.e0 = o.e; n = o.ch; px = 60 + (n % 16) * 8; py = 80 - (n // 16) * 8; e1, e2 = (7, 5) if t == CLR else (3, 3)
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
    z = round((i + 1) * H, 3); o.layer(z); G = [regions(z, e[2]) for e in EYES]
    if i == 0: G[0][BLK] = G[0][BLK].union(box(-R - 2.5, -2, -R + 1, 2))
    for g in G:
        for t in VOL: VOL[t] += g[t].area * H
    for t in [o.tool] + [t for t in (RED, BLK, CLR) if t != o.tool]:
        if all(g[t].area < .15 for g in G): continue
        tool(t, z)
        for e, g in zip(EYES, G): fill(g[t], e, z, t)
# дуговые проходы прозрачным: 1-й выравнивает ступеньки, 2-й — чистая поверхность
tool(CLR, dome(0)); w = 0.42; zp = lambda r: max([H * n for n in range(1, NL + 1) if (r <= R - 1e-6 if H * n <= ZE - UND + 1e-9 else r <= rad(H * n + UND))])
for s, (off, base) in enumerate(((0.15, None), (0.0, 0.15))):
    o.layer(round(dome(0) - off, 3))
    for e in EYES[:1]:
        shape(e[2]); n = int((R - .25) / w); fl = 1
        for j in range(-n, n + 1):
            y = (j + .5 * s) * w; 
            if abs(y) > R - .25: continue
            X = math.sqrt((R - .22) ** 2 - y * y); m = max(2, int(2 * X / .5) + 1); xs = np.linspace(-X, X, m) * fl; fl = -fl; zz = [dome(math.hypot(x, y)) - off for x in xs]
            go(e[0] + xs[0], e[1] + y, zz[0])
            for a in range(1, m):
                rm = math.hypot((xs[a] + xs[a - 1]) / 2, y); h = .15 if s else max(.08, dome(rm) - off - zp(rm)); d = abs(xs[a] - xs[a - 1]); q = d * 0.3125 * 0; o.ex(e[0] + xs[a], e[1] + y, zz[a], 1200, K(w, h) * FLOW[CLR]); o.b[-1] = o.b[-1].replace(' E', ' Z%.3f E' % zz[a], 1); o.z = zz[a]; VOL[CLR] += d * w * h
o.et[o.tool] += o.e - o.e0; t = int(o.t + 300); kk = math.pi * (FIL / 2) ** 2 / 1000 * 1.23; g = [e * kk for e in o.et]
head = HEAD.replace(";C5MODE:slow", ";C5MODE:normal").replace("S236", "S225").replace("M140 S85", "M140 S65").replace("M190 S85", "M190 S65").replace("star weave (vaza kally)", "sharingan eyes")
with open('Glaz_sharingan_2sht.gcode', 'w') as fh:
    fh.write(head.format(hms="%dh %dm %ds" % (t // 3600, t % 3600 // 60, t % 60), slot="1,2,4", t=BLK)); fh.write("\n".join(o.b) + "\n")
    fh.write(TAIL.format(t=o.tool, g=",".join("%.2f" % q for q in g), gt=sum(g)).replace("PETG;PETG;PETG;PETG", "TPU;TPU;TPU;PETG").replace("M140 S0", "M104 S0 T0\nM104 S0 T1\nM104 S0 T3\nM140 S0"))
print("%d ч %d мин, г %s, смен %d, слоёв %d, верх %.2f; уклон края %.1f°" % (t // 3600, t % 3600 // 60, [round(q, 2) for q in g], o.ch, o.L, dome(0), math.degrees(math.asin(R / RS))))
print('нить/объём:', {t: round(o.et[t] * math.pi * (FIL / 2) ** 2 / VOL[t], 2) for t in VOL})
