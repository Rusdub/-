"""Глаз-шаринган Ø28 «окошко»: лицом ВНИЗ, цельный, весь PETG. Прозрачное окошко 0,4 мм на столе, за ним воздух, рисунок — на
внутренней стороне воронки (кольца, каждый слой уже на STEP), зрачок на дне воронки. Воздух не съедает глубину: зрачок «следит».
Слоты: 1 красный PETG, 3 чёрный PETG, 4 прозрачный PETG. Левый на столе (с язычком) мельче, правый глубже."""
import math, sys, numpy as np
from shapely.geometry import Point, LineString, box
from shapely.ops import unary_union
from shapely.prepared import prep
from shapely import affinity
sys.path.insert(0, '/home/user/-/3_vazy/vaza_kally')
from gen3 import Out, HEAD, TAIL, FIL
RED, BLK, CLR = 0, 2, 3; TEMP = {RED: 240, BLK: 240, CLR: 255}; W, H = 0.45, 0.2
R, RIN, RP, NW = 14.0, 12.2, 2.2, 2; EYES = [(108.0, 128.0, 0.35), (148.0, 128.0, 0.25)]; LINES = 6; CAPN = 4
def disc(r): return Point(0, 0).buffer(r, 96)
def tomoe():
    rr = 7.3; P = [Point(rr, 0).buffer(1.95, 48)]
    for t in np.linspace(0, 1, 40): a = math.radians(8 + 50 * t); q = rr + 0.9 + 1.5 * math.sin(t * 1.5); P.append(Point(q * math.cos(a), q * math.sin(a)).buffer(1.35 * (1 - t) ** .8 + .30, 16))
    return unary_union(P).buffer(.15).buffer(-.15)
PAT = affinity.scale(unary_union([disc(2.9), disc(7.65).difference(disc(6.95))] + [affinity.rotate(tomoe(), 120 * i + 90, origin=(0, 0)) for i in range(3)]), -1, 1, origin=(0, 0))   # зеркально: смотрим снизу
PP = prep(PAT)
def K(w, h): return w * h / (0.75 * 0.3)
o = Out(); o.tool = CLR; o.ch = 0; o.et = [0.0] * 4; o.e0 = 0.0; INSIDE = [None]
def tool(t, z):
    if t == o.tool: return
    leave(z); o.et[o.tool] += o.e - o.e0; o.e0 = o.e; n = o.ch; px = 60 + (n % 16) * 8; py = 80 - (n // 16) * 8
    o.b.append('G1 E-2 F1800\nG1 Z%.3f F1500\nM104 S%d T%d\nT%d\nM106 S%d\nM109 S%d T%d' % (z + 3, 0 if o.tool == CLR else 200, o.tool, t, 0 if t == CLR else 128, TEMP[t], t))
    o.b.append('G0 X%.3f Y%.3f F12000\nG1 E4 F300\nG1 E3 F200\nG4 P400\nG1 E-1.0 F2400\nG0 X%.3f Y%.3f F12000\nG0 X%.3f Y%.3f F12000\nG1 E1.0 F1800' % (px, py, px + 3.5, py, px - 2, py))
    o.t += 35; o.x, o.y, o.z = px - 2, py, z + 3; o.tool = t; o.ch += 1
def raw(x, y): o.b.append('G0 X%.3f Y%.3f F12000' % (x, y)); o.t += math.hypot(x - o.x, y - o.y) / 200; o.x, o.y = x, y
def leave(z):
    """выйти из глаза наружу по радиусу: через полость не ездить — нитки упали бы на окошко"""
    if INSIDE[0] is None: return
    e = INSIDE[0]; a = math.atan2(o.y - e[1], o.x - e[0]); o.b.append('G1 E-0.8 F2400\nG0 Z%.3f F1500' % (z + .5)); raw(e[0] + 15.5 * math.cos(a), e[1] + 15.5 * math.sin(a)); o.b.append('G1 E0.8 F2400'); INSIDE[0] = None
def goto(e, r, a, z):
    """к точке (r, a) глаза e — в обход полости, по дуге над стенкой"""
    x, y = e[0] + r * math.cos(a), e[1] + r * math.sin(a); d = math.hypot(x - o.x, y - o.y)
    if INSIDE[0] == e and d < .9: raw(x, y); return
    if INSIDE[0] == e: a0, r0 = math.atan2(o.y - e[1], o.x - e[0]), math.hypot(o.x - e[0], o.y - e[1]); o.b.append('G1 E-0.8 F2400\nG0 Z%.3f F1500' % (z + .3))
    else:
        leave(z); o.b.append('G1 E-0.8 F2400\nG0 Z%.3f F1500' % (z + .5)); r0 = 15.5; a0 = math.pi * (0 if o.x > e[0] + 15 else 1) if o.y > 100 else -math.pi / 2; raw(e[0] + r0 * math.cos(a0), e[1] + r0 * math.sin(a0))
    da = (a - a0 + math.pi) % (2 * math.pi) - math.pi; n = max(1, int(abs(da) / .15))
    for i in range(1, n + 1): q = a0 + da * i / n; rr = r0 + (r - r0) * i / n; raw(e[0] + rr * math.cos(q), e[1] + rr * math.sin(q))
    o.b.append('G0 Z%.3f F1500\nG1 E0.8 F2400' % z); o.z = z; INSIDE[0] = e; o.t += .5
def arc(e, r, a0, a1, z, f, fl=1.0):
    goto(e, r, a0, z); n = max(1, int(abs(a1 - a0) * r / .5))
    for i in range(1, n + 1): q = a0 + (a1 - a0) * i / n; o.ex(e[0] + r * math.cos(q), e[1] + r * math.sin(q), z, f, K(W, H) * fl)
def segs(r):
    """куски круга радиуса r: [(угол0, угол1, чёрный?)]"""
    n = max(24, int(2 * math.pi * r / .12)); c = [PP.contains(Point(r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n))) for i in range(n)]
    if all(c) or not any(c): return [(0, 2 * math.pi, c[0])]
    s = next(i for i in range(n) if c[i] != c[i - 1]); S = []; b = s
    for i in range(s + 1, s + n + 1):
        if i == s + n or c[i % n] != c[b % n]: S.append([b, i, c[b % n]]); b = i
    g = [q for q in S if (q[1] - q[0]) * .12 >= .7]                       # куски короче 0,7 мм не печатаются — забирает сосед
    if len(g) < 2: return [(0, 2 * math.pi, max(S, key=lambda q: q[1] - q[0])[2])]
    M = []
    for q in S:
        if (q[1] - q[0]) * .12 >= .7 and (not M or M[-1][2] != q[2]): M.append(list(q))
        elif M: M[-1][1] = q[1]
        else: first = q
    return [(2 * math.pi * a / n, 2 * math.pi * b / n, k) for a, b, k in M]
# окошко
def window(e, z, i):
    g = disc(R)
    if e is EYES[0] and i == 0: g = g.union(box(-R - 2.5, -2, -R + 1, 2))
    w = 0.5; k = K(w, H) * (1.10 if i == 0 else 1.06); f = 1000 if i == 0 else 1200; c = list(g.buffer(-w / 2).exterior.coords); mv(e[0] + c[0][0], e[1] + c[0][1], z)
    for x, y in c[1:]: o.ex(e[0] + x, e[1] + y, z, f, k)
    q = g.buffer(-w * 1.25); a, b, c_, d = q.bounds; n = int(d / w); fl = 0
    for j in range(-n, n + 1):
        s = q.intersection(LineString([(a - 1, j * w), (c_ + 1, j * w)]))
        if s.is_empty or s.length < .3: continue
        p = list(s.coords)[:: -1 if fl else 1]; fl ^= 1; mv(e[0] + p[0][0], e[1] + p[0][1], z); o.ex(e[0] + p[1][0], e[1] + p[1][1], z, f, k)
def mv(x, y, z):
    d = math.hypot(x - o.x, y - o.y)
    if d > 2: o.b.append('G1 E-0.8 F2400\nG0 Z%.3f F1500\nG0 X%.3f Y%.3f F12000\nG0 Z%.3f F1500\nG1 E0.8 F2400' % (z + .4, x, y, z)); o.t += d / 200 + .5
    else: o.b.append('G0 X%.3f Y%.3f Z%.3f F6000' % (x, y, z)); o.t += .03
    o.x, o.y, o.z = x, y, z
z = 0.0
for i in range(NW):
    z = round(z + H, 3); o.layer(z)
    for e in EYES: window(e, z, i)
NC = [int(round((RIN - RP) / e[2])) for e in EYES]; NT = [n + 1 + CAPN for n in NC]; print('глубина воронки', [round(n * H, 1) for n in NC], 'высота', [round((NW + n) * H, 1) for n in NT])
for i in range(max(NT)):
    z = round(z + H, 3); o.layer(z); J = {RED: [], BLK: []}
    for e, nc, nt in zip(EYES, NC, NT):
        if i >= nt: continue
        r = RIN - e[2] * min(i, nc); out = R if i < 5 else max(r + LINES * W, 0); n = max(3, int(round((out - r) / W))); rr = [r + W * (m + .5) for m in range(n)]
        if i < 5: st = (R - r) / n; rr = [r + st * (m + .5) for m in range(n)]
        if i <= nc:
            for m, q in enumerate(rr[::-1]):
                last = n - 1 - m; fl = ((R - r) / n / W) if i < 5 else 1.0
                if last >= 3 or i == 0: J[BLK].append((e, q, 0, 2 * math.pi, fl))      # снаружи чёрное: не просвечивает
                else:
                    for a0, a1, b in segs(rr[0]): J[BLK if b else RED].append((e, q, a0, a1, fl))
        else: J[BLK].append((e, 'cap', r + LINES * W - (i - nc) * .3, i, 1.0))
    if i == 0: J[BLK].sort(key=lambda q: 0)
    for t in [o.tool] + [t for t in (BLK, RED) if t != o.tool]:
        if t == CLR or not J[t]: continue
        tool(t, z); f = 1800 if i > 1 else 1200
        for e in EYES:
            L = [q for q in J[t] if q[0] is e]
            for q in [q for q in L if q[1] == 'cap']:
                # дно зрачка: мостик 4,4 мм сплошными нитями, слои крест-накрест
                g = disc(q[2]); leave(z); a = 0 if q[3] % 2 else 90; n = int((q[2] - .3) / W); fl = 0
                for j in range(-n, n + 1):
                    X = math.sqrt(max(0, (q[2] - .2) ** 2 - (j * W) ** 2)); p = [(-X, j * W), (X, j * W)][:: -1 if fl else 1]; fl ^= 1; p = [(y, x) if a else (x, y) for x, y in p]
                    mv(e[0] + p[0][0], e[1] + p[0][1], z); o.ex(e[0] + p[1][0], e[1] + p[1][1], z, 1200, K(W, H))
            L = [q for q in L if q[1] != 'cap']
            for q in L:
                arc(e, q[1], q[2], q[3], z, f if len(L) > 2 else 1200, q[4])
o.et[o.tool] += o.e - o.e0; t = int(o.t + 300); kk = math.pi * (FIL / 2) ** 2 / 1000 * 1.27; g = [q * kk for q in o.et]
head = HEAD.replace(";C5MODE:slow", ";C5MODE:normal").replace("S236", "S255").replace("M140 S85", "M140 S80").replace("M190 S85", "M190 S80").replace("star weave (vaza kally)", "sharingan window eyes")
with open('Glaz_okoshko_PETG_sloty_1_3_4.gcode', 'w') as fh:
    fh.write(head.format(hms="%dh %dm %ds" % (t // 3600, t % 3600 // 60, t % 60), slot="1,3,4", t=CLR)); fh.write("\n".join(o.b) + "\n")
    fh.write(TAIL.format(t=o.tool, g=",".join("%.2f" % q for q in g), gt=sum(g)).replace("M140 S0", "M104 S0 T0\nM104 S0 T2\nM104 S0 T3\nM140 S0"))
print("%d ч %d мин, г %s, смен %d, слоёв %d" % (t // 3600, t % 3600 // 60, [round(q, 2) for q in g], o.ch, o.L))
