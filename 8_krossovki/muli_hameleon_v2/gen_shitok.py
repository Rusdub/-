"""Щиток с масками: печать плоско, рёбрами вверх. Чёрный TPU — ТОЛЬКО подложка 0,8 мм (первые 4 слоя), весь рисунок — PETG:
рёбра-плиссе пустые внутри, стенка в 2 нити, сплошная (без просветов). Между рёбрами щель 1 мм — по ней щиток гнётся.
Слоты: 1 красный PETG, 2 чёрный TPU, 3 зелёный PETG, 4 белый PETG.  python3 gen_shitok.py [proba]"""
import math, os, sys, numpy as np
from shapely.geometry import Polygon, LineString, box
D = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, D); sys.path.insert(0, D + '/../../3_vazy/vaza_kally')
from gen3 import Out, HEAD, TAIL, FIL
import forma as f
PROBA = len(sys.argv) > 1; W, H, HB = 0.45, 0.2, 0.8
RED, BLK, GRN, WHT = 0, 1, 2, 3; CODE = {-1: np.array([GRN, RED, WHT, RED, WHT]), 1: np.array([GRN, RED, WHT, WHT, GRN])}; TPU = (BLK,); BW = f.P / 2 - (0.25 if f.MELKO else 0.5); SK = f.HR / 8
TEMP = [240, 225, 240, 240]; IDLE = [200, 0, 200, 200]; F = [2100, 1800, 2100, 2100]
def K(w, h): return w * h / (0.75 * 0.3)
v_of = lambda s, y: f.surf(s, y) @ f.AX                      # координата вдоль ребра
MITRE = math.tan(math.radians(29))                          # у перелома ребро наклонено вперёд: стыкуется с зубцом основы
def frame(sc):
    a = np.array([sc]); p = f.surf(a, f.yfold(a))[0]; n = f.normal(a)[0]; t = np.cross(n, f.AX); t = t if t @ (f.surf(a + .1, f.yfold(a))[0] - p) > 0 else -t; return p - f.AX * (p @ f.AX), n, t
RIB = {}
for k in range(-9 * (1 + f.MELKO), 9 * (1 + f.MELKO) + 1):
    sc = k * f.P; a = np.array([sc]); RIB[k] = (sc, *frame(sc), float(v_of(a, f.yopen(a))[0]) + 0.5, float(v_of(a, f.yfold(a))[0]))
def colors(k, side, x, v, h):
    sc, p, n, t, *_ = RIB[k]; Q = p + np.outer(v, f.AX) + n * h + np.outer(np.broadcast_to(x, v.shape) - sc, t)
    nf = t * side * f.HR + n * f.P / 2; sd = -1 if nf[0] < 0 else 1; return CODE[sd][f.art(sd, Q)]
def solid(A):                                             # силуэт шлема/капюшона целиком: от левого края до правого в каждой строке
    m = A != 4; c = np.cumsum(m, 1) > 0; d = np.cumsum(m[:, ::-1], 1)[:, ::-1] > 0; return c & d
SIL = {-1: solid(f.IR), 1: solid(f.DM)}
def inside(k, side, x, v, h):
    sc, p, n, t, *_ = RIB[k]; Q = p + np.outer(v, f.AX) + n * h + np.outer(np.broadcast_to(x, v.shape) - sc, t); nf = t * side * f.HR + n * f.P / 2; sd = -1 if nf[0] < 0 else 1
    a, b = f.IR, f.DM; f.IR = f.DM = SIL[sd]; r = f.art(sd, Q); f.IR, f.DM = a, b; return r
LIM = {}
for k in RIB:                                             # ребро есть только там, где есть рисунок хоть с одной стороны
    sc, *_, v0, v1 = RIB[k]; v = np.arange(v0, v1, .15); m = np.zeros(len(v), bool)
    for side in (-1, 1):
        for h in (SK, 3 * SK, 5 * SK, 7 * SK): m |= inside(k, side, sc + side * BW * (1 - h / f.HR), v, h)
    if m.sum() > 60: q = np.nonzero(m)[0]; LIM[k] = (max(v0, v[q[0]] - 2.5), min(v1 + 1, v[q[-1]] + 2.5))
def wall(k, side, h, off):
    """линия стенки на высоте h: v и x (оба конца ребра сходят остриём)"""
    v0, v1 = LIM[k]; sc = RIB[k][0]; v = np.arange(v0, v1, 0.15); top = f.HR * np.minimum(1, np.minimum(v - v0, v1 - v) / (7.0 * SK))
    d = BW * (top - h) / f.HR - off; m = d > 0.02; return v[m], sc + side * d[m]
A_ = f.IR.copy(); A_[~SIL[-1] & (A_ == 4)] = 1; f.IR = A_   # вокруг шлема — красный фон, а не цвет линий
use = sorted(LIM); print('рёбра с рисунком', use[0], use[-1], {k: round(b - a) for k, (a, b) in LIM.items()})
sg = np.linspace(use[0] * f.P - f.P / 2 + .1, use[-1] * f.P + f.P / 2 - .1, 200); a0, a1 = v_of(sg, f.yopen(sg)), v_of(sg, f.yfold(sg)); VC = (a0.min() + a1.max()) / 2; XC = (sg[0] + sg[-1]) / 2
# носок к двери (меньший Y): Y = 128 - (v - VC); X — как видно сверху: слева на столе = слева для смотрящего на подъём
PX = lambda s: 128 - (s - XC); PY = lambda v: 128 - (v - VC)
CUT = None
from shapely.ops import unary_union
BASE = unary_union([box(PX(RIB[k][0] + f.P / 2), PY(LIM[k][1]), PX(RIB[k][0] - f.P / 2), PY(LIM[k][0])) for k in use]).buffer(12, 24).buffer(-9, 24)
if PROBA:
    CUT = (float(VC) - 28, float(VC) + 10); use = [k for k in use if 0 <= k <= (6 if f.MELKO else 3)]; BASE = BASE.intersection(box(PX(35.6), PY(CUT[1] + .7), PX(-5.6), PY(CUT[0] - .7)))
o = Out(); o.tool = BLK; o.ch = 0; o.et = [0.0] * 4; o.e0 = 0.0
def tool(t, z):
    if t == o.tool: return
    o.et[o.tool] += o.e - o.e0; o.e0 = o.e; n = o.ch; px = 205 + (n % 9) * 5.5; py = 245 - (n // 9) * 5.5
    o.b.append('G1 E-2 F1800\nG1 Z%.3f F1500\nM104 S%d T%d\nT%d\nM109 S%d T%d' % (z + 3, IDLE[o.tool], o.tool, t, TEMP[t], t))
    o.b.append('G0 X%.3f Y%.3f F12000\nG1 E2.0 F%d\nG1 E2.5 F300\nG1 E-0.8 F2400\nG0 X%.3f Y%.3f F12000\nG0 X%.3f Y%.3f F12000' % (px, py, 400 if t in TPU else 1200, px - 4, py, px + 2, py))
    if True: o.b.append('G1 E0.8 F1800\nM106 S%d' % (150 if t in TPU else 70)); o.t += 28; o.x, o.y, o.z = px + 2, py, z + 3; o.tool = t; o.ch += 1; o.b.append('G1 E-1.2 F2400'); o.e -= 0; bash(t, z); return
    o.b.append('G1 E0.8 F1800\nM106 S%d' % (150 if t in TPU else 70)); o.t += 28; o.x, o.y, o.z = px + 2, py, z + 3; o.tool = t; o.ch += 1
# башенка рядом с деталью: 3 столбика, по одному на цвет; сопло обтирается о свой столбик и уже чистым идёт на деталь
BX = lambda t: (BASE.bounds[2] + 9, 128 + (t - 1.5) * 13); DONE = set()
def bash(t, z, own=None):
    x, y = BX(own if own is not None else t); DONE.add(own if own is not None else t); fd = 1500; w = 0.45; first = True
    for d in (5.0, 4.55, 4.1, 2.6, 2.15):
        q = [(x - d, y - d), (x + d, y - d), (x + d, y + d), (x - d, y + d), (x - d, y - d)]
        o.b.append('G0 X%.3f Y%.3f F12000' % q[0] + ('\nG0 Z%.3f F1500\nG1 E1.2 F1800' % z if first else '')); first = False; o.x, o.y, o.z = q[0][0], q[0][1], z
        for a, b in q[1:]: o.ex(a, b, z, fd, K(w, H))
def path(c, z, fd, k):
    d = math.hypot(c[0][0] - o.x, c[0][1] - o.y); r = 1.0 if o.tool in TPU else 1.2
    if d > 4: o.b.append("G1 E-%.1f F1800\nG0 Z%.3f F1500\nG0 X%.3f Y%.3f F12000\nG0 Z%.3f F1500\nG1 E%.1f F1500" % (r, z + 0.4, c[0][0], c[0][1], z, r)); o.t += d / 180 + 0.6
    elif d > 0.8: o.b.append("G1 E-%.1f F2400\nG0 X%.3f Y%.3f F12000\nG1 E%.1f F2400" % (r * .7, c[0][0], c[0][1], r * .7)); o.t += d / 180 + 0.1
    else: o.b.append("G0 X%.3f Y%.3f Z%.3f F9000" % (c[0][0], c[0][1], z)); o.t += 0.02
    o.x, o.y, o.z = c[0][0], c[0][1], z
    for x, y in c[1:]: o.ex(x, y, z, fd, k)
geoms = lambda g: [] if g.is_empty else [q for q in (g.geoms if hasattr(g, 'geoms') else [g]) if not q.is_empty]
def lines(reg, z, fd, k, a):
    ca, sa = math.cos(a), math.sin(a); t = -110.0; m = 0
    while t < 110:
        fr = [list(q.coords) for q in geoms(reg.intersection(LineString([(128 - 130 * ca - t * sa, 128 - 130 * sa + t * ca), (128 + 130 * ca - t * sa, 128 + 130 * sa + t * ca)]))) if q.length > 0.6]
        if fr:
            fr.sort(key=lambda q: (q[0][0] - 128) * ca + (q[0][1] - 128) * sa); fr = [q[::-1] for q in fr[::-1]] if m % 2 else fr
            for q in fr: path(q, z, fd, k)
            m += 1
        t += W
def solid_fill(R_, z, fd, k, a):
    for q in geoms(R_.buffer(-W / 2, join_style=1)):
        for r in [q.exterior] + list(q.interiors): path(list(r.coords), z, fd, k)
    lines(R_.buffer(-W * 1.33, join_style=1), z, fd, k, a)
# ЗАКЛЁПКИ: снизу полоса PETG 0,4 мм, над ней TPU 0,4 мм с окнами, в окнах столбики PETG, сверху пол ребра из PETG — TPU зажат с двух сторон
PW, PIN, PSTEP = 6.0, 3.6, 7.5; PLATE, PINS = [], []
for k_ in use:
    a, b = LIM[k_]; a, b = (max(a, CUT[0]), min(b, CUT[1])) if CUT else (a, b); a += 3; b -= 3; sc = RIB[k_][0]; PLATE.append(box(PX(sc + PW / 2), PY(b), PX(sc - PW / 2), PY(a))); n = int((b - a - PIN - 1.6) // PSTEP) + 1
    for q in range(n): v = (a + b) / 2 + (q - (n - 1) / 2) * PSTEP; PINS.append(box(PX(sc + PIN / 2), PY(v + PIN / 2), PX(sc - PIN / 2), PY(v - PIN / 2)))
PLATE, PINS = unary_union(PLATE), unary_union(PINS); z = 0.0
for i in range(round(HB / H)):
    z = round(z + H, 3); o.layer(z); k = K(W, H) * (1.08 if i == 0 else 1.0); petg = PLATE if i < 2 else PINS; a = math.pi / 4 * (1 if i % 2 else -1); jb = {BLK: BASE.difference(petg), RED: petg}
    if i == 1: o.b.append("M106 S150")
    for c in [o.tool, RED if o.tool == BLK else BLK]:
        tool(c, z); solid_fill(jb[c], z, 1200 if i == 0 else 1800, k, a)
        if c == RED: [o.b.append('G1 E-1.2 F2400') or bash(RED, z, q) for q in (GRN, WHT)]
def runs(c, step, mn=1.3):
    e = [0] + list(np.nonzero(np.diff(c))[0] + 1) + [len(c)]; r = [[a, b, int(c[a])] for a, b in zip(e, e[1:])]
    while len(r) > 1:
        j = min(range(len(r)), key=lambda j: r[j][1] - r[j][0])
        if (r[j][1] - r[j][0]) * step >= mn: break
        nb = max([q for q in (j - 1, j + 1) if 0 <= q < len(r)], key=lambda q: r[q][1] - r[q][0]); r[nb][0], r[nb][1] = min(r[nb][0], r[j][0]), max(r[nb][1], r[j][1]); r.pop(j); q = [r[0]]
        for u in r[1:]:
            if u[2] == q[-1][2]: q[-1][1] = u[1]
            else: q.append(u)
        r = q
    return r
NL = int((f.HR - 0.75) / H)
for j in range(NL):
    z = round(z + H, 3); o.layer(z); h = (j + 0.5) * H; jobs = {c: [] for c in range(4)}
    for k in use:
        for side in (-1, 1):
            ref = None
            for off in (W / 2, W * 1.5):
                v, x = wall(k, side, h, off)
                if len(v) < 12: continue
                if CUT: m = (v > CUT[0]) & (v < CUT[1]); v, x = v[m], x[m]
                if len(v) < 12: continue
                c = colors(k, side, x, v, h)
                for a, b, col in runs(c, 0.15):
                    q = np.arange(a, b); keep = [0] + [i for i in range(1, len(q) - 1) if abs(x[q[i - 1]] + x[q[i + 1]] - 2 * x[q[i]]) > 1e-4] + [len(q) - 1]; jobs[col].append([(PX(x[q[i]]), PY(v[q[i]])) for i in keep])
        if not CUT:                                          # торец у перелома закрыт
            vl, xl = wall(k, -1, h, W / 2); vr, xr = wall(k, 1, h, W / 2)
            if len(vl) > 12 and xr[-1] - xl[-1] > 0.8: pass  # торцы сходят остриём, закрывать нечего
            if 0: jobs[BLK].append([(PX(xl[-1]), PY(vl[-1])), (PX(xr[-1]), PY(vr[-1]))])
    DONE.clear()
    for c in [o.tool] + [c for c in range(4) if c != o.tool]:
        L = [q for q in jobs[c] if len(q) > 1]
        if not L and not (c == RED and j < 2): continue
        tool(c, z)
        if c == RED and j < 2:                               # пол ребра: сплошной, приварен к столбикам
            for k in use:
                vl, xl = wall(k, -1, h, W * 2); vr, xr = wall(k, 1, h, W * 2); q = Polygon([(PX(x), PY(v)) for x, v in zip(xl, vl)] + [(PX(x), PY(v)) for x, v in zip(xr[::-1], vr[::-1])]).buffer(0)
                if CUT: q = q.intersection(box(0, PY(CUT[1]), 256, PY(CUT[0])))
                solid_fill(q, z, 1500, K(W, H) * (1.1 if j == 0 else 1.0), math.pi / 4 * (1 if j else -1))
        while L:                                             # ближайшая следующая нить
            b = min(range(len(L)), key=lambda i: min(math.hypot(L[i][0][0] - o.x, L[i][0][1] - o.y), math.hypot(L[i][-1][0] - o.x, L[i][-1][1] - o.y))); q = L.pop(b)
            if math.hypot(q[-1][0] - o.x, q[-1][1] - o.y) < math.hypot(q[0][0] - o.x, q[0][1] - o.y): q = q[::-1]
            path(q, z, F[c] if j else 1200, K(W, H) * (1.12 if j == 0 else 1.0))
    if True:
        for q in (RED, GRN, WHT):
            if q not in DONE: o.b.append('G1 E-1.2 F2400'); bash(o.tool, z, q)
o.et[o.tool] += o.e - o.e0; t = int(o.t + 300); kk = math.pi * (FIL / 2) ** 2 / 1000 * 1.23; g = [e * kk + 4.5 * kk * o.ch / 4 for e in o.et]; name = ('Shitok_melkii' if f.MELKO else 'Shitok_zaklepki') + ('_proba' if PROBA else '')
head = HEAD.replace(";C5MODE:slow", ";C5MODE:normal").replace("S236", "S225").replace("M140 S85", "M140 S65").replace("M190 S85", "M190 S65").replace("star weave (vaza kally)", "lenticular masks")
with open(D + '/' + name + '.gcode', 'w') as fh:
    fh.write(head.format(hms="%dh %dm %ds" % (t // 3600, t % 3600 // 60, t % 60), slot="1,2,3,4", t=BLK)); fh.write("\n".join(o.b) + "\n")
    fh.write(TAIL.format(t=o.tool, g=",".join("%.2f" % q for q in g), gt=sum(g)).replace("PETG;PETG;PETG;PETG", "PETG;TPU;PETG;PETG").replace("M140 S0", "M104 S0 T0\nM104 S0 T1\nM104 S0 T2\nM104 S0 T3\nM140 S0"))
print("%s: %d ч %d мин, %.1f г (%s), слоёв %d, смен %d, на столе %s" % (name, t // 3600, t % 3600 // 60, sum(g), [round(q, 1) for q in g], o.L, o.ch, [round(q, 1) for q in BASE.bounds]))
np.savez('/tmp/claude-0/s/129253375569/scratchpad/mul/map_%s.npz' % name, XC=XC, VC=VC, HB=HB, XT=BASE.bounds[2] + 2)
