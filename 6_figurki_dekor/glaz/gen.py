"""Проба «живой глаз» Ø24: радужка (чёрный T1 + золото T3) и сразу на ней прозрачная линза (T0), способ из видео владельца:
слой 0,1, нить 0,7, 20 мм/с, 265 °C, обдув 0, все нити в одну сторону. Левый глаз (с язычком) поток 1,10 как в видео, правый 1,03."""
import math, random, sys, numpy as np
from shapely.geometry import Point, LineString, Polygon, box
from shapely.ops import unary_union
from shapely import affinity
sys.path.insert(0, '/home/user/-/3_vazy/vaza_kally')
from gen3 import Out, HEAD, TAIL, FIL
def geoms(g):
    if g.is_empty: return []
    return [x for x in (g.geoms if hasattr(g, "geoms") else [g]) if not x.is_empty]
CLEAR, BLACK, GOLD, TPU = 0, 1, 3, -1
TEMP = {CLEAR: 265, BLACK: 236, GOLD: 240}
W = 0.45; EY = [(108.0, 128.0, 1.10), (148.0, 128.0, 1.03)]; A, HD = 12.0, 8.0; RS = (A * A + HD * HD) / (2 * HD)
def K(w, h): return w * h / (0.75 * 0.3)
o = Out(); o.tool = BLACK; o.ch = 0; o.et = [0.0] * 4; o.e0 = 0.0
exec('\n'.join(open('/home/user/-/5_chehly/s23_ayat/gen_shit.py').read().split('\n')[163:219]).replace('c = reg.centroid; R = 100;', 'c = reg.centroid; R = 16;'))
def tool(t, z):
    if t == o.tool: return
    o.et[o.tool] += o.e - o.e0; o.e0 = o.e
    px = 60 + o.ch * 8; py = 60; e1, e2 = (14, 8) if t == CLEAR else (4, 3)
    o.b.append('G1 E-2 F1800\nG1 Z%.3f F1500\nM104 S%d T%d\nT%d\nM109 S%d T%d' % (z + 3, 0 if t == CLEAR else 200, o.tool, t, TEMP[t], t))
    o.b.append('G0 X%.3f Y%.3f F9000\nG1 E%.1f F300\nG1 E%.1f F200\nG4 P500\nG1 E-1.2 F2400\nG0 X%.3f Y%.3f F12000\nG0 X%.3f Y%.3f F12000' % (px, py, e1, e2, px + 4, py, px - 2, py))
    o.b.append('G0 X%.3f Y%.3f F9000\nG0 Z%.3f F1500\nG1 E1.1 F1800' % (EY[0][0] - 16, EY[0][1], z)); o.t += 60; o.x, o.y, o.z = EY[0][0] - 16, EY[0][1], z; o.tool = t; o.ch += 1
random.seed(7)
c0 = Point(0, 0); d = (9.2 ** 2 - 1.9 ** 2) / (2 * 1.9)                    # зрачок: щель 3,8 × 18,4
pupil = Point(-d, 0).buffer(d + 1.9, 256).intersection(Point(d, 0).buffer(d + 1.9, 256))
RB = 12.3; RI = 10.95; ring = c0.buffer(RB, 128).difference(c0.buffer(RI, 128)); NR = 152
pe = pupil.buffer(0.2)
def lvl(r): return 1 if r > 7.6 else (2 if r > 3.8 else 4)             # чем ближе к зрачку, тем реже лучи — без наплыва
cl = [random.random() for _ in range(38)]                               # тёмные прожилки пучками, как у рептилии
SEG = {BLACK: [], GOLD: []}
for q in range(NR):
    a = 2 * math.pi * q / NR; b_ = cl[q // 4] < 0.24; r1 = random.uniform(5.0, 8.5) if b_ else random.uniform(9.3, 10.9)
    if random.random() < 0.10: r1 = random.uniform(6, 10.5)
    fl = [(f0, f0 + random.uniform(0.7, 1.8)) for f0 in [random.uniform(2.5, 9.5) for _ in range(random.choice([0, 0, 1, 1, 2]))]]   # крапинки
    r = 2.0; cur = None
    while r < RI - 0.05:
        rm = r + 0.1; p = (rm * math.cos(a), rm * math.sin(a))
        ok = q % lvl(rm) == 0 and not pe.contains(Point(p))
        t = None if not ok else (BLACK if rm > r1 or any(u < rm < v for u, v in fl) else GOLD); key = (t, lvl(rm))
        if t is not None:
            if cur and cur[0] == key and abs(cur[2] - r) < 1e-6: cur[2] = r + 0.2
            else: cur = [key, r, r + 0.2, a]; SEG[t].append(cur)
        r = round(r + 0.2, 3)
def rays(t, e, z, li):
    for n, (key, r0, r1, a) in enumerate(SEG[t]):
        if r1 - r0 < 0.3: continue
        w = min(0.62, max(0.36, 2 * math.pi * (r0 + r1) / 2 / (NR / key[1])))
        c = [(e[0] + r * math.cos(a), e[1] + r * math.sin(a)) for r in (r0 + 0.02, r1 - 0.02)]
        path(c if n % 2 else c[::-1], z, 1200, K(w, 0.15) * 1.05)
def at(g, e): return affinity.translate(g, e[0], e[1])
z = 0.2; o.layer(z); o.L = 1
for n, e in enumerate(EY):
    base = c0.buffer(RB, 128)
    if n == 0: base = base.union(box(-RB - 2.2, -2, -RB + 1, 2))        # язычок: этот глаз — поток из видео
    fill(at(base, e), z, 1200, K(W, 0.2) * 1.05, 0.6)
for li in range(2):                                                   # радужка: 2 слоя вровень
    z = round(z + 0.15, 3); o.layer(z); o.L += 0
    for t in ((BLACK, GOLD) if li == 0 else (GOLD, BLACK)):
        tool(t, z)
        for e in EY:
            if t == BLACK:
                fill(at(pupil.buffer(0.05), e), z, 1500, K(W, 0.15) * 1.05, 0.6 + li * 1.57); concentric(at(ring, e), z, 1500, K(W, 0.15) * 1.05)
            rays(t, e, z, li)
Z0 = z; o.b.append('M106 S0'); LW, LH = 0.7, 0.1
tool(CLEAR, Z0 + LH)
def rcap(h): return math.sqrt(max(0.0, RS ** 2 - (RS - HD + h) ** 2))
nl = round(HD / LH); 
for i in range(nl):
    z = round(Z0 + LH * (i + 1), 3); o.layer(z); r = rcap(LH * (i + 0.5))
    if r < 0.5: break
    P = []
    for cx, cy, fl in EY:
        rr = r - LW / 2; a0 = i * 2.4; ring_ = [(cx + rr * math.cos(a0 + 2 * math.pi * k / 180), cy + rr * math.sin(a0 + 2 * math.pi * k / 180)) for k in range(181)]
        ri = rr - LW * 0.72; Z = []; n = int(ri / LW)
        for q in range(-n, n + 1):                                    # нити всегда на одних и тех же местах, вдоль X
            y = q * LW; x = math.sqrt(max(0, ri * ri - y * y)); s = [(cx - x, cy + y), (cx + x, cy + y)]
            Z += s if (q + n) % 2 == 0 else s[::-1]
        P.append((ring_, Z if ri > 0.5 else [], fl))
    LL = sum(LineString(a).length + (LineString(b).length if len(b) > 1 else 0) for a, b, _ in P)
    v = min(20.0, max(8.0, LL / 14.0)); f = v * 60
    for a, b, fl in P:
        k = K(LW, LH) * fl
        o.mv(a[0][0], a[0][1], z)
        for p in a[1:]: o.ex(p[0], p[1], z, f, k)
        if len(b) > 1:
            o.b.append('G0 X%.3f Y%.3f F6000' % b[0]); o.x, o.y = b[0]
            for p in b[1:]: o.ex(p[0], p[1], z, f, k)
    w = 14.0 - LL / v
    if w > 0.5:                                                       # верхушка: дать остыть, сопло в стороне
        o.b.append('G1 E-1.5 F2400\nG0 Z%.3f F1200\nG0 X128 Y100 F9000\nG4 P%d' % (z + 0.6, w * 1000)); o.t += w
        o.b.append('G0 X%.3f Y%.3f F9000\nG0 Z%.3f F1200\nG1 E1.5 F1800' % (P[0][0][0][0] - 0, P[0][0][0][1], z)); o.x, o.y = P[0][0][0]
o.et[o.tool] += o.e - o.e0
tt = int(o.t + 300); kk = math.pi * (FIL / 2) ** 2 / 1000 * 1.27; g = [e * kk for e in o.et]
head = HEAD.replace("M140 S85", "M140 S80").replace("M190 S85", "M190 S80").replace("star weave (vaza kally)", "glaz proba").replace("; filament: {slot}", "; filament: 1,2,4")
head = head.replace("M104 S236 T{t}", "M104 S236 T{t}\nM104 S200 T3", 1)
OUTF = 'Glaz_proba_2sht.gcode'
with open(OUTF, 'w') as fh:
    fh.write(head.format(hms="%dh %dm %ds" % (tt // 3600, tt % 3600 // 60, tt % 60), slot="1,2,4", t=BLACK))
    fh.write("\n".join(o.b) + "\n"); fh.write(TAIL.format(t=o.tool, g=",".join("%.2f" % x for x in g), gt=sum(g)).replace("M140 S0", "M104 S0 T1\nM104 S0 T3\nM140 S0"))
print("%s: %d ч %d мин, %.1f г %s, высота %.1f" % (OUTF, tt // 3600, tt % 3600 // 60, sum(g), [round(x, 1) for x in g], z))
