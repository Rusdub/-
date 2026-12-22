"""Щиток-хамелеон для мюли (основа V2, размер 40): печать ПЛОСКО, рёбрами вверх, потом сгибается по дуге основы.
Рёбра-плиссе: шаг 3,2, высота 2,2. Левая грань каждого ребра — Железный человек, правая — Доктор Дум.
Рёбра идут вдоль Y (подъём сверху, носок снизу). Слоты: 1 зелёный, 2 красный/чёрный, 3 светящийся, 4 золотой (PETG)."""
import math, sys, os, numpy as np
from shapely.geometry import Polygon, LineString, box
from shapely.ops import unary_union
D = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, D); sys.path.insert(0, D + '/../../3_vazy/vaza_kally')
from gen3 import Out, HEAD, TAIL, FIL
import maski
PROBA = len(sys.argv) > 1 and sys.argv[1] == 'proba'       # пробник: полоса с глазами
IR, DM = maski.iron(), maski.doom(); S = maski.S
TEMP = [245, 245, 250, 245]; F = [3300, 3300, 1500, 3300]
W, H, PITCH, RH = 0.45, 0.2, 3.2, 2.2
NB, NR = 5, 11                                             # слоёв в основании и в рёбрах
RC = 128.9                                                 # радиус дуги гнезда
def K(w, h): return w * h / (0.75 * 0.3)
# контур щитка (полуширина по хорде, замер по щитку из архива) -> развёртка по дуге
ZX = [(0.3, 31.6), (6.5, 37.1), (12.5, 42.7), (18.5, 47.8), (24.5, 49.3), (54.5, 49.3), (78.5, 49.2), (84.5, 48.4), (90.5, 46.5), (96.5, 43.5), (102.5, 39.0), (108.5, 32.5), (114.5, 22.4), (118.9, 9.0)]
un = lambda x: RC * math.asin(x / RC)
LEN = 119.2
Y = lambda zz: 128 + LEN / 2 - zz                          # подъём ноги — к задней стенке, носок — к двери
R_ = [(128 + un(x), Y(z)) for z, x in ZX]; PAN = Polygon(R_ + [(256 - x, y) for x, y in R_[::-1]]).buffer(0)
TABS = unary_union([box(min(128 + s * 47, 128 + s * (un(49.3) + 3.4)), Y(b), max(128 + s * 47, 128 + s * (un(49.3) + 3.4)), Y(a)) for s in (1, -1) for a, b in ((29.8, 37.4), (63.6, 71.2))])   # язычки: пазы основы 29,4–37,8 и 63,2–71,6
BASE = PAN.union(TABS).buffer(0)
if PROBA:
    cut = box(120, Y(64), 256, Y(44)); PAN = PAN.intersection(cut); BASE = PAN
o = Out(); o.tool = 1; o.ch = 0; o.et = [0.0] * 4; o.e0 = 0.0; SEG = []
def tool(t, z):
    if t == o.tool: return
    o.et[o.tool] += o.e - o.e0; o.e0 = o.e; n = o.ch; px = 196 + (n % 10) * 6; py = 236 - (n // 10) * 6      # сброс справа сзади, каждый раз на новом месте
    o.b.append('G1 E-2 F1800\nG1 Z%.3f F1500\nM104 S190 T%d\nT%d\nM109 S%d T%d' % (z + 2, o.tool, t, TEMP[t], t))
    o.b.append('G0 X%.3f Y%.3f F12000\nG1 E2.0 F1200\nG1 E2.5 F300\nG1 E-0.8 F2400\nG0 X%.3f Y%.3f F12000\nG0 X%.3f Y%.3f F12000' % (px, py, px - 4, py, px + 2, py))
    o.b.append('G1 E0.8 F1800'); o.t += 25; o.x, o.y, o.z = px + 2, py, z + 2; o.tool = t; o.ch += 1
def path(c, z, f, k, w=W):
    d = math.hypot(c[0][0] - o.x, c[0][1] - o.y)
    if d > 6: o.b.append("G1 E-0.8 F2400\nG0 Z%.3f F1500\nG0 X%.3f Y%.3f F12000\nG0 Z%.3f F1500\nG1 E0.8 F2400" % (z + 0.4, c[0][0], c[0][1], z)); o.t += d / 180 + 0.45
    elif d > 0.9: o.b.append("G1 E-0.6 F2400\nG0 X%.3f Y%.3f F12000\nG1 E0.6 F2400" % (c[0][0], c[0][1])); o.t += d / 180 + 0.08
    else: o.b.append("G0 X%.3f Y%.3f Z%.3f F12000" % (c[0][0], c[0][1], z)); o.t += d / 180 + 0.02
    o.x, o.y, o.z = c[0][0], c[0][1], z
    for x, y in c[1:]: o.ex(x, y, z, f, k); 
    for a, b in zip(c, c[1:]): SEG.append((a[0], a[1], b[0], b[1], z, w, o.tool))
def geoms(g): return [] if g.is_empty else [q for q in (g.geoms if hasattr(g, 'geoms') else [g]) if not q.is_empty]
z = 0.0
for i in range(NB):                                        # гибкое основание 1,0 мм: кольцо по краю + нити накрест
    z = round(z + H, 3); o.layer(z); f = 1200 if i == 0 else 3600; k = K(W, H) * (1.08 if i == 0 else 1.0)
    if i == 1: o.b.append("M106 S110")
    BASE_ = BASE if i < 3 else PAN                         # язычки 0,6 мм: подгибаются вниз по пазу
    for q in geoms(BASE_.buffer(-W / 2, join_style=1)): path(list(q.exterior.coords), z, f, k)
    reg = BASE_.buffer(-W * 1.33, join_style=1); a = math.pi / 4 * (1 if i % 2 else -1); ca, sa = math.cos(a), math.sin(a); t = -90.0; m = 0
    while t < 90:
        ln = LineString([(128 - 95 * ca - t * sa, 128 - 95 * sa + t * ca), (128 + 95 * ca - t * sa, 128 + 95 * sa + t * ca)]); fr = [list(q.coords) for q in geoms(reg.intersection(ln)) if q.length > 0.6]
        if fr:
            fr.sort(key=lambda q: (q[0][0] - 128) * ca + (q[0][1] - 128) * sa)
            if m % 2: fr = [q[::-1] for q in fr[::-1]]
            for q in fr: path(q, z, f, k)
            m += 1
        t += W
def runs(side, xa, x, reg):
    """нити одной линии ребра: [(y0, y1, цвет)] по рисунку в столбце xa"""
    out = []; A = IR if side < 0 else DM
    for q in geoms(reg.intersection(LineString([(x, 0), (x, 256)]))):
        y0, y1 = q.bounds[1], q.bounds[3]
        if y1 - y0 < 1.5: continue
        n = max(2, int((y1 - y0) / 0.1)); ys = np.linspace(y0, y1, n); cx = min(A.shape[1] - 1, max(0, int((xa - 128 + maski.WMM / 2) * S)))
        cy = np.clip(((Y(0) - ys) * S).astype(int), 0, A.shape[0] - 1); c = A[cy, cx].copy()
        e = [0] + list(np.nonzero(np.diff(c))[0] + 1) + [n]; r = [[ys[a], ys[min(b, n - 1)], int(c[a])] for a, b in zip(e, e[1:])]
        while len(r) > 1:                                  # короче 1,1 мм сопло чисто не положит — отдаём соседу
            j = min(range(len(r)), key=lambda j: r[j][1] - r[j][0])
            if r[j][1] - r[j][0] >= 1.1: break
            nb = [q_ for q_ in (j - 1, j + 1) if 0 <= q_ < len(r)]; b = max(nb, key=lambda q_: r[q_][1] - r[q_][0])
            r[b][0], r[b][1] = min(r[b][0], r[j][0]), max(r[b][1], r[j][1]); r.pop(j)
            r2 = [r[0]]
            for q_ in r[1:]:
                if q_[2] == r2[-1][2]: r2[-1][1] = q_[1]
                else: r2.append(q_)
            r = r2
        out += r
    return out
NX = int(56 / PITCH) + 1
for j in range(NR):
    z = round(z + H, 3); o.layer(z); hw = 1.52 + (0.38 - 1.52) * j / (NR - 1); n = max(1, round(hw / 0.47)); w = hw / n; tt = (j + 0.5) / NR
    reg = PAN.buffer(-0.35 - 0.12 * j, join_style=1); jobs = {c: [] for c in range(4)}
    for i in range(-NX, NX + 1):
        xc = 128 + i * PITCH
        for side in (-1, 1):
            xa = xc - PITCH / 2 + (tt if side < 0 else 1 - tt) * PITCH
            for m in range(n):
                x = xc + side * (hw - w * (m + 0.5))
                for y0, y1, c in runs(side, xa, x, reg): jobs[c].append((x, y0, y1))
    for c in [o.tool] + [c for c in range(4) if c != o.tool]:
        if not jobs[c]: continue
        tool(c, z); last = o.y; cols = {}
        for x, y0, y1 in jobs[c]: cols.setdefault(round(x, 3), []).append((y0, y1))
        for x in sorted(cols):
            v = sorted(cols[x]); up = abs(v[0][0] - o.y) < abs(v[-1][1] - o.y)
            if not up: v = [(b, a) for a, b in v[::-1]]
            for a, b in v: path([(x, a + (0.1 if up else -0.1)), (x, b - (0.1 if up else -0.1))], z, F[c], K(w, H), w)
o.et[o.tool] += o.e - o.e0; t = int(o.t + 240); kk = math.pi * (FIL / 2) ** 2 / 1000 * 1.27; g = [e * kk + 4.5 * kk * o.ch / 4 for e in o.et]
name = 'Shitok_hameleon' + ('_proba_glaza' if PROBA else '')
head = HEAD.replace(";C5MODE:slow", ";C5MODE:normal").replace("S236", "S245").replace("star weave (vaza kally)", "lenticular shield")
with open(D + '/' + name + '.gcode', 'w') as fh:
    fh.write(head.format(hms="%dh %dm %ds" % (t // 3600, t % 3600 // 60, t % 60), slot="1,2,3,4", t=1)); fh.write("\n".join(o.b) + "\n")
    fh.write(TAIL.format(t=o.tool, g=",".join("%.2f" % q for q in g), gt=sum(g)).replace("M140 S0", "M104 S0 T0\nM104 S0 T1\nM104 S0 T2\nM104 S0 T3\nM140 S0"))
np.save('/tmp/claude-0/s/129253375569/scratchpad/mul/seg_%s.npy' % name, np.array(SEG)); print("%s: %d ч %d мин, %.1f г (%s), слоёв %d, смен %d, контур %s" % (name, t // 3600, t % 3600 // 60, sum(g), [round(q, 1) for q in g], o.L, o.ch, [round(q, 1) for q in BASE.bounds]))
