"""Съёмный щиток «Железный человек / Доктор Дум» на детскую шлёпку 20x8 см, пара, весь PETG, печать плоско рёбрами вверх, без поддержек.
Рёбра — отдельные жёсткие ЗВЕНЬЯ, соседние сцеплены печатными петлями (ось 2,4 мм в кольце, зазор 0,45) у носка и у подъёма: щиток гнётся в петлях, а не в пластике; по бокам планки 1,2 мм с защёлками-стрелками.
Слоты: 1 жёлтый, 2 красный, 3 зелёный, 4 белый — всё PETG. Щиток, фон и гребни красные; лица жёлтое и белое; капюшон и тени Дума зелёные."""
import math, os, sys, numpy as np
from shapely.geometry import Polygon, LineString, box
from shapely.ops import unary_union
D = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, D); sys.path.insert(0, D + '/../../3_vazy/vaza_kally')
from gen3 import Out, HEAD, TAIL, FIL
import forma as f
KD = f.KD; W, H = 0.45, 0.2; YEL, RED, GRN, WHT = 0, 1, 2, 3; BLK = RED; CODE = np.arange(4)          # BLK — основной цвет щитка (красный)
import maski3; f.IR, f.DM, f.PADD = maski3.iron(), maski3.doom(), 0
TEMP = 240; IDLE = 200
PP, HR = f.P * KD, f.HR * KD; BW = PP / 2 - 0.75; NR = 5; FILM = 2; BAR = 6            # слоёв плёнки, слоёв планки
def K(w, h): return w * h / (0.75 * 0.3)
v_of = lambda s, y: (f.surf(s, y) @ f.AX) * KD
RIB = {}
for k in range(-NR, NR + 1):
    a = np.array([k * f.P]); p = f.surf(a, f.yfold(a))[0]; n = f.normal(a)[0]; t = np.cross(n, f.AX); t = t if t @ (f.surf(a + .1, f.yfold(a))[0] - p) > 0 else -t
    RIB[k] = (p - f.AX * (p @ f.AX), n, t, float(v_of(a, f.yopen(a))[0]) + 1.0, float(v_of(a, f.yfold(a))[0]) - 1.0)
def code(k, side, x, v, h):                               # x — от оси ребра, всё в мм детали
    p, n, t, *_ = RIB[k]; Q = p + (np.outer(v, f.AX) + n * h + np.outer(np.broadcast_to(x, v.shape), t)) / KD
    nf = t * side * f.HR + n * f.P / 2; return f.art(-1 if nf[0] < 0 else 1, Q)
ext = []
for k in RIB:                                             # докуда доходит рисунок
    v = np.arange(RIB[k][3], RIB[k][4], .2)
    for side in (-1, 1):
        for h in (1., 3., 5.): m = code(k, side, side * BW * (1 - h / HR), v, h) != BLK; ext += [v[m].min(), v[m].max()] if m.any() else []
print('рисунок вдоль стопы: %.0f..%.0f мм; рёбра %s' % (min(ext), max(ext), {k: (round(RIB[k][3]), round(RIB[k][4])) for k in RIB}))
fold = lambda x: v_of(np.atleast_1d(x) / KD, f.yfold(np.atleast_1d(x) / KD)); opn = lambda x: v_of(np.atleast_1d(x) / KD, f.yopen(np.atleast_1d(x) / KD))
EDGE = 2.2                                                # край щитка не доходит до перелома верха на 2,2 мм — нигде не свисает
LIM = {k: (RIB[k][3] + .5, float(min(fold(k * PP)[0] - EDGE - .8, fold(abs(k * PP) + BW)[0] - EDGE + 4.2))) for k in RIB}
def wall(k, side, h, off):
    v0, v1 = LIM[k]; v = np.arange(v0, v1, 0.12); top = HR * np.minimum(1, np.minimum(v - v0, v1 - v) / 5.0); d = BW * (top - h) / HR - off; m = d > 0.02; return v[m], side * d[m]
# ---- плоская заготовка: X поперёк (дуга подъёма), V вдоль стопы
XB = (NR + .5) * PP; XE = XB + 4.6; TABS = (-12.0, 17.0)
xs = np.linspace(-XE, XE, 241); AREA = Polygon([(a, b) for a, b in zip(xs, opn(xs) + 1.0)] + [(a, b) for a, b in zip(xs[::-1], fold(xs[::-1]) - EDGE)])      # всё, что внутри линии подъёма
film = AREA.intersection(box(-XB, -60, XB, 120))
bar = lambda s: Polygon([(s * XB + s * .75, -23), (s * XE, -20.5), (s * XE, 24), (s * XE - s * 1.2, 32), (s * XB + s * .75, 44)]).buffer(-.6).buffer(.6, 12).intersection(AREA)
def tab(s, v):                                            # стрелка: шейка 5,6, ножки по 1,8, зацеп по 1 мм, прорезь — две пружинящие ножки
    x = XE; a = [(-1, 2.8), (10.0, 2.8), (10.2, 3.8), (16.5, 2.8), (16.5, -2.8), (10.2, -3.8), (10.0, -2.8), (-1, -2.8)]; q = Polygon([(s * (x + u), v + w) for u, w in a]); return q.difference(Polygon([(s * (x + .3), v - 1), (s * (x + 18), v - 1), (s * (x + 18), v + 1), (s * (x + .3), v + 1)]))
BARS = unary_union([bar(s) for s in (-1, 1)] + [tab(s, v) for s in (-1, 1) for v in TABS]); link = unary_union([box(min(s * (XB - 2), s * (XB + 2)), -19, max(s * (XB - 2), s * (XB + 2)), 40) for s in (-1, 1)])
FLM = unary_union([film, BARS, link.intersection(AREA)]); FLM = unary_union([FLM, FLM.intersection(box(-XE, -30, XE, 60)).buffer(1.2).buffer(-1.2)]).buffer(-.02).buffer(.02); VC = (FLM.bounds[1] + FLM.bounds[3]) / 2; LV = FLM.bounds[3] - FLM.bounds[1]
CY = (128 - LV / 2 - 3, 128 + LV / 2 + 3); XS = 122.0      # центры двух щитков
from shapely import affinity
TR = lambda g, cy: affinity.affine_transform(g, [-1, 0, 0, -1, XS, cy + VC])      # как в пробнике: носок к двери
o = Out(); o.tool = BLK; o.ch = 0; o.et = [0.0] * 4; o.e0 = 0.0; TX = 209.0; DONE = set(); RET = 1.2
def bash(z, own):                                         # башенка-обтирка: столбик на каждый цвет
    x, y = TX, 40 + own * 13.0; DONE.add(own); first = True
    for d in (5.0, 4.55, 4.1, 2.6, 2.15):
        o.b.append('G0 X%.3f Y%.3f F12000' % (x - d, y - d) + ('\nG0 Z%.3f F1500\nG1 E%.1f F1800' % (z, RET) if first else '')); first = False; o.x, o.y, o.z = x - d, y - d, z
        for a, b in ((x + d, y - d), (x + d, y + d), (x - d, y + d), (x - d, y - d)): o.ex(a, b, z, 1200 if z < .3 else 1800, K(W, H))
def tool(t, z):
    if t == o.tool: return
    o.et[o.tool] += o.e - o.e0; o.e0 = o.e; n = o.ch; px = 206 + (n % 9) * 5.4; py = 248 - (n // 9) * 5.4
    o.b.append('G1 E-2 F1800\nG1 Z%.3f F1500\nM104 S%d T%d\nT%d\nM109 S%d T%d\nG0 X%.3f Y%.3f F12000\nG1 E2.0 F1200\nG1 E2.5 F300\nG1 E-0.8 F2400\nG0 X%.3f Y%.3f F12000\nG0 X%.3f Y%.3f F12000\nG1 E-0.4 F2400\nM106 S70' % (z + 3, IDLE, o.tool, t, TEMP, t, px, py, px - 4, py, px + 2, py))
    o.t += 28; o.tool = t; o.ch += 1; bash(z, t)
def path(c, z, fd, k):
    d = math.hypot(c[0][0] - o.x, c[0][1] - o.y)
    if d > 4: o.b.append("G1 E-%.1f F1800\nG0 Z%.3f F1500\nG0 X%.3f Y%.3f F12000\nG0 Z%.3f F1500\nG1 E%.1f F1500" % (RET, z + 0.4, c[0][0], c[0][1], z, RET)); o.t += d / 180 + 0.6
    elif d > 0.8: o.b.append("G1 E-0.8 F2400\nG0 X%.3f Y%.3f F12000\nG1 E0.8 F2400" % (c[0][0], c[0][1])); o.t += d / 180 + 0.1
    else: o.b.append("G0 X%.3f Y%.3f Z%.3f F9000" % (c[0][0], c[0][1], z)); o.t += 0.02
    o.x, o.y, o.z = c[0][0], c[0][1], z
    for x, y in c[1:]: o.ex(x, y, z, fd, k)
geoms = lambda g: [] if g.is_empty else [q for q in (g.geoms if hasattr(g, 'geoms') else [g]) if q.geom_type in ('Polygon', 'LineString') and not q.is_empty]
def solid(R_, z, fd, k, a, loops=1):
    for n in range(loops):
        for q in geoms(R_.buffer(-W * (n + .5), join_style=1)):
            for r in [q.exterior] + list(q.interiors): path(list(r.coords), z, fd, k)
    reg = R_.buffer(-W * (loops + .18), join_style=1); ca, sa = math.cos(a), math.sin(a)
    for g in geoms(reg):
        mx, my = g.centroid.x, g.centroid.y; L = 130; t = -L; m = 0
        while t < L:
            fr = [list(q.coords) for q in geoms(g.intersection(LineString([(mx - L * ca - t * sa, my - L * sa + t * ca), (mx + L * ca - t * sa, my + L * sa + t * ca)]))) if q.length > 0.15]
            if fr:
                fr.sort(key=lambda q: (q[0][0] - mx) * ca + (q[0][1] - my) * sa); fr = [q[::-1] for q in fr[::-1]] if m % 2 else fr
                for q in fr: path(q, z, fd, k)
                m += 1
            t += W
def runs(c, step, mn=1.0):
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
# ---------- звенья: сечения деталей на высоте z — прямоугольники вдоль ребра ----------
ZA, RP, RH, RO, RC = 2.6, 1.2, 1.65, 2.6, 1.75; CL = .45      # высота оси; ось, отверстие, кольцо, щека; зазор
okt = lambda r, dz: 0 if abs(dz) >= r else min(r, r * 1.4142 - abs(dz))
half = lambda z: BW * min(1, 1 - (z - FILM * H) / HR)
gaps = RIB if 0 else list(RIB)[:-1]
def hinge_v(k):
    g = (k + .5) * PP; a = max(opn(g - 3.2)[0], opn(g + 3.2)[0]) + 1.5; b = min(fold(g - 3.2)[0], fold(g + 3.2)[0]) - EDGE - .4; return (a + 4.4, b - 4.4)
HV = {k: hinge_v(k) for k in gaps}
ODIN = os.environ.get('ODIN') == '1'                        # один щиток
if ODIN: CY = (128,)
PROBA = os.environ.get('PROBA') == '1'                      # проба: 4 звена длиной 14 мм, один красный
if PROBA:
    gaps = [-2, -1, 0]; HV = {k: (HV[k][0],) for k in gaps}; RIB = {k: RIB[k] for k in (-2, -1, 0, 1)}; CY = (128,); CODE = np.full(4, RED); BARS = Polygon(); link = Polygon()
    v0 = min(q[0] for q in HV.values()) - 6; LIM = {k: (LIM[k][0], v0 + 11) for k in RIB}; AREA = AREA.intersection(box(-90, -60, 90, v0 + 11)); VC = v0 + 7
WL = 3.95                # половина длины петли вдоль ребра
def side_of(k): return (k, k + 1)                          # кольцо на звене k, щёки и ось на звене k+1
def link_poly(k, z, dv=.0):
    """(сплошные куски звена k у петель, промежутки v под ними)"""
    A, C, win = [], [], []; w = half(z); dz = z - ZA; x0 = k * PP
    for g in gaps:
        if k not in (g, g + 1): continue
        gx = (g + .5) * PP
        for vc in HV[g]:
            win.append((vc - WL - .9, vc + WL + .9)); e = 1.5; a, b = vc - e, vc + e            # кольцо e; щёки снаружи
            chk = [(vc - WL, vc - e - CL), (vc + e + CL, vc + WL)]
            if k == g:
                r = okt(RO, dz); h = okt(RH, dz)
                if r: A.append(box(x0, a, gx + r, b))
                if h: C.append(box(gx - h, a - .1, gx + h, b + .1))
                q = max(okt(RC + CL + .1, dz), 1.35 if dz < 0 else 0)
                if q: C += [box(gx - q, p - CL, gx + 5, t + CL) for p, t in chk]
            else:
                r = max(okt(RC, dz), .5 if dz < 0 else 0); p_ = okt(RP, dz)
                if r: A += [box(gx - r, p, x0, t) for p, t in chk]
                q = okt(RO + CL + .1, dz)
                if q: C.append(box(gx - 5, a - CL, gx + q, b + CL))
                if p_: A.append(('pin', box(gx - p_, vc - WL, gx + p_, vc + WL)))
    body = [box(x0 - w, p, x0 + w, t) for p, t in win]; pins = [q[1] for q in A if isinstance(q, tuple)]; A = [q for q in A if not isinstance(q, tuple)]
    P = unary_union(body + A); P = P.difference(unary_union(C)) if C else P; P = unary_union([P] + pins) if pins else P
    return P.intersection(AREA.buffer(.3)), win
def bottom(k, z):                                         # дно звена
    P, win = link_poly(k, z); w = half(z); x0 = k * PP; b = box(x0 - w, -60, x0 + w, 120).intersection(AREA)
    for p, t in win: b = b.difference(box(x0 - 9, p + .5, x0 + 9, t - .5))
    P = unary_union([P, b])
    if not PROBA and abs(k) == max(RIB):                                  # крайнее звено — одно целое с планкой защёлок
        sg = 1 if k > 0 else -1; P = unary_union([P, unary_union([BARS, link.intersection(AREA)]).intersection(box(*((x0, -60, 90, 120) if sg > 0 else (-90, -60, x0, 120))))]) if z < BAR * H else P
    return P.buffer(-.02).buffer(.02)
def cut_win(k, v, x, c):                                   # стенку с рисунком прерываем там, где стоит петля
    if PROBA: return []
    _, win = link_poly(k, 1.); m = np.ones(len(v), bool)
    for p, t in win: m &= ~((v > p + .2) & (v < t - .2))
    e = np.nonzero(np.diff(m.astype(int)))[0] + 1; r = np.split(np.arange(len(v)), e); return [q for q in r if m[q[0]] and len(q) > 14]
z = 0.0
for i in range(FILM):
    z = round(z + H, 3); o.layer(z); o.b.append('M106 S%d' % (0 if i == 0 else 60))
    for cy in CY:
        for k in RIB: solid(TR(bottom(k, z - H / 2), cy), z, 1500 if i == 0 else 3600, K(W, H) * (1.06 if i == 0 else 1.0), math.pi / 4 * (1 if i % 2 else -1), 1)
    for q in ([RED] if PROBA else range(4)): o.b.append('G1 E-%.1f F2400' % RET); bash(z, q)
NL = int((HR - 0.7) / H) + 1                            # последний слой — гребень одной ниткой
for j in range(NL):
    z = round(z + H, 3); o.layer(z); h = (j + 0.5) * H; jobs = {c: [] for c in range(4)}
    for cy in CY:
        px = lambda x: XS - x; py = lambda v: cy + VC - v
        for k in RIB:
            for side in (-1, 1):
                for off in (W / 2, W * 1.5):
                    v, x = wall(k, side, h, off)
                    m = np.abs(x) > W * .5; v, x = v[m], x[m]              # ближе — обе стенки слились бы: там одна общая нитка гребня
                    if len(v) < 14: continue
                    for sg_ in cut_win(k, v, x, 0):
                      vv_, xx_ = v[sg_], x[sg_]; cc = CODE[code(k, side, xx_, vv_, h)]
                      for a, b, col in runs(cc, 0.12):
                        q = np.arange(sg_[0] + a, sg_[0] + b); keep = [0] + [i for i in range(1, len(q) - 1) if abs(x[q[i - 1]] + x[q[i + 1]] - 2 * x[q[i]]) > 1e-4] + [len(q) - 1]; jobs[col].append([(px(k * PP + x[q[i]]), py(v[q[i]])) for i in keep])
        for k in RIB:                                       # гребень: одна нитка, чёрная
            v, x = wall(k, 1, h, W / 2); vv, xx = wall(k, 1, h, 0); m = xx > .12
            if not PROBA and h > HR * (1 - (W + .02) / BW) and m.sum() > 30: jobs[RED].append([(px(k * PP), py(vv[m][0])), (px(k * PP), py(vv[m][-1]))]); continue
    DONE.clear()
    for c in [o.tool] + [c for c in range(4) if c != o.tool]:
        L = [q for q in jobs[c] if len(q) > 1]
        if not L and not (PROBA and c == RED): continue
        tool(c, z)
        if c == BLK:
            for cy in CY:
                for k in RIB:
                    if j < 1 or (FILM + j < BAR and not PROBA and abs(k) == max(RIB)): solid(TR(bottom(k, z - H / 2), cy), z, 3600, K(W, H), math.pi / 4 * (1 if j % 2 else -1))
                    else: solid(TR(link_poly(k, z - H / 2)[0], cy), z, 3600, K(W, H), math.pi / 4 * (1 if j % 2 else -1))
        while L:
            b = min(range(len(L)), key=lambda i: min(math.hypot(L[i][0][0] - o.x, L[i][0][1] - o.y), math.hypot(L[i][-1][0] - o.x, L[i][-1][1] - o.y))); q = L.pop(b)
            if math.hypot(q[-1][0] - o.x, q[-1][1] - o.y) < math.hypot(q[0][0] - o.x, q[0][1] - o.y): q = q[::-1]
            path(q, z, 2700 if j else 1500, K(W, H))
    for q in ([RED] if PROBA else range(4)):
        if q not in DONE: o.b.append('G1 E-%.1f F2400' % RET); bash(z, q)
o.et[o.tool] += o.e - o.e0; t = int(o.t + 300); kk = math.pi * (FIL / 2) ** 2 / 1000 * 1.27; g = [e * kk + 4.5 * kk * o.ch / 4 for e in o.et]; name = 'Proba_petli_krasnyi_slot2' if PROBA else 'Lico_zvenya_ODIN_1zh_2kr_3zel_4bel' if ODIN else 'Lico_zvenya_1zh_2kr_3zel_4bel'
head = HEAD.replace(";C5MODE:slow", ";C5MODE:normal").replace("S236", "S240").replace("M140 S85", "M140 S75").replace("M190 S85", "M190 S75").replace("star weave (vaza kally)", "lenticular shield kids")
with open(D + '/' + name + '.gcode', 'w') as fh:
    fh.write(head.format(hms="%dh %dm %ds" % (t // 3600, t % 3600 // 60, t % 60), slot="1,2,3,4", t=BLK)); fh.write("\n".join(o.b) + "\n")
    fh.write(TAIL.format(t=o.tool, g=",".join("%.2f" % q for q in g), gt=sum(g)).replace("M140 S0", "M104 S0 T0\nM104 S0 T1\nM104 S0 T2\nM104 S0 T3\nM140 S0"))
B = [round(v, 1) for v in unary_union([TR(FLM, c) for c in CY]).bounds]
print("%s: %d ч %d мин, %.1f г %s, слоёв %d, смен %d, на столе %s, один щиток %.0f x %.0f мм, толщина %.1f" % (name, t // 3600, t % 3600 // 60, sum(g), [round(q, 1) for q in g], o.L, o.ch, B, FLM.bounds[2] - FLM.bounds[0], LV, z))
if not PROBA and not ODIN: np.savez('/tmp/claude-0/s/129253375569/scratchpad/mul/map_deti.npz', XS=XS, C1=CY[1], VC=VC, PP=PP, XT=202.0)
