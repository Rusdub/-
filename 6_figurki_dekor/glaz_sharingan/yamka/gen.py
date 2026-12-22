"""Глаз-шаринган «ямка» Ø28, лицом вверх, открытый: рисунок на стенках ямки, зрачок на дне — при повороте уходит за смотрящим.
Весь PETG, 2 цвета: красный и чёрный. Слоты — в строке RED, BLK."""
import math, sys, numpy as np
from shapely.geometry import Point, LineString, Polygon, box
from shapely.ops import unary_union
from shapely import affinity
sys.path.insert(0, '/home/user/-/3_vazy/vaza_kally')
from gen3 import Out, HEAD, TAIL, FIL
RED, BLK, CLR = 0, 2, 3; TEMP = {RED: 240, BLK: 240, CLR: 255}; IDLE = {RED: 200, BLK: 200, CLR: 205}; FLOW = {RED: 1.07, BLK: 1.04, CLR: 1.08}
SPD = {RED: 1500, BLK: 1500, CLR: 1300}; WD = {RED: 0.45, BLK: 0.45, CLR: 0.6}
R, H, RIN, RPU = 14.0, 0.2, 12.2, 2.9; EYES = [(108.0, 128.0, 1), (148.0, 128.0, 1)]
ZF, DEPTH = 1.4, 7.6                                          # дно зрачка, глубина ямки
ZT = ZF + DEPTH
zs = lambda r: ZF + DEPTH * np.clip((np.asarray(r, float) - RPU) / (RIN - RPU), 0, 1) ** 0.92        # стенка ямки, ~40 градусов
_r = np.linspace(RPU, RIN, 2000); rc = lambda z: float(np.interp(z, zs(_r), _r))                      # радиус ямки на высоте z
out = lambda z: min(R, 9.5 + z * 0.8)                          # снаружи снизу сужается, как глазное яблоко
geoms = lambda g: [] if g.is_empty else [q for q in (g.geoms if hasattr(g, 'geoms') else [g]) if q.geom_type in ('Polygon', 'LineString') and not q.is_empty]
def disc(r): return Point(0, 0).buffer(r, 96)
def tomoe():
    rr = 7.3; P = [Point(rr, 0).buffer(1.95, 48)]
    for t in np.linspace(0, 1, 40): a = math.radians(8 + 50 * t); q = rr + 0.9 + 1.5 * math.sin(t * 1.5); P.append(Point(q * math.cos(a), q * math.sin(a)).buffer(1.35 * (1 - t) ** .8 + .30, 16))
    return unary_union(P).buffer(.15).buffer(-.15)
T1 = tomoe(); PAT = unary_union([disc(2.9), disc(7.65).difference(disc(6.95))] + [affinity.rotate(T1, 120 * i + 90, origin=(0, 0)) for i in range(3)])
NL = int(round(ZT / H))
def regions(z, _):
    sl = disc(out(z)); zm = z - H / 2
    if zm > ZF: sl = sl.difference(disc(rc(zm)))
    vis = disc(rc(max(ZF, zm + .85)) if zm + .85 < ZT else RIN).difference(disc(RPU)) if zm + .85 > ZF else Polygon()      # красное видно только у поверхности ямки
    red = vis.difference(PAT).intersection(sl).buffer(-.12).buffer(.12); return {BLK: sl.difference(red).buffer(-.1).buffer(.1), RED: red, CLR: Polygon()}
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
    for g in G:
        for t in VOL: VOL[t] += g[t].area * H
    for t in [o.tool] + [t for t in (RED, BLK, CLR) if t != o.tool]:
        if all(g[t].area < .15 for g in G): continue
        tool(t, z)
        for e, g in zip(EYES, G): fill(g[t], e, z, t)
o.et[o.tool] += o.e - o.e0; t = int(o.t + 300); kk = math.pi * (FIL / 2) ** 2 / 1000 * 1.23; g = [e * kk for e in o.et]
head = HEAD.replace(";C5MODE:slow", ";C5MODE:normal").replace("S236", "S240").replace("M140 S85", "M140 S75").replace("M190 S85", "M190 S75").replace("star weave (vaza kally)", "sharingan pit eyes")
with open('Glaz_yamka_2sht.gcode', 'w') as fh:
    fh.write(head.format(hms="%dh %dm %ds" % (t // 3600, t % 3600 // 60, t % 60), slot="1,3", t=BLK)); fh.write("\n".join(o.b) + "\n")
    fh.write(TAIL.format(t=o.tool, g=",".join("%.2f" % q for q in g), gt=sum(g)).replace("M140 S0", "M104 S0 T0\nM104 S0 T2\nM140 S0"))
print("%d ч %d мин, г %s, смен %d, слоёв %d, высота %.1f" % (t // 3600, t % 3600 // 60, [round(q, 2) for q in g], o.ch, o.L, ZT))
print('нить/объём:', {t: round(o.et[t] * math.pi * (FIL / 2) ** 2 / VOL[t], 2) for t in (RED, BLK)})
