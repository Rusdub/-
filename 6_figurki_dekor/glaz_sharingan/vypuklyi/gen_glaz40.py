"""Глаз по картинке владельца: ямка-пирамида 3,5 мм, размер 80 %, слой 0,25 (быстрый вариант) (зрачок на дне — «поворачивается» за зрителем), БЕЛАЯ основа под цветом,
вся ямка залита прозрачным PETG вровень с краем. Заливка слоями 0,5 спиралью; последний проход тонкий, кончается над зрачком.
Сопло стоит, пока всё не остынет (нагрев снят, 6 мин), потом на месте греет кончик до 170 и отлипает.
Слоты: 1 чёрный, 2 красный, 3 белый, 4 прозрачный — все PETG."""
import math, sys, numpy as np
from scipy import ndimage
from shapely import affinity
from shapely.geometry import Point, Polygon, LineString
from shapely.ops import unary_union
sys.path.insert(0, '/home/user/-/3_vazy/vaza_kally')
from gen3 import Out, HEAD, TAIL, FIL
OUT = 'Glaz40_yamka_1chern_2kr_3bel_4prozr.gcode'
BLK, RED, WHT, CLR = 0, 1, 2, 3; NAMES = 'чёрный красный белый прозрачный'.split()
TEMP = {BLK: 240, RED: 240, WHT: 240, CLR: 255}; IDLE = {BLK: 220, RED: 220, WHT: 220, CLR: 200}; FLOW = 1.05
SC = .8; W = .45; H = .25; ZF, ZR, ZL = .75, 4.25, 4.5                               # дно ямки, край, верх века
CX = CY = 128.0; AF = math.pi * (FIL / 2) ** 2
disc = lambda x, y, r: Point(x, y).buffer(r, 64)
geoms = lambda g: [q for q in getattr(g, 'geoms', [g]) if q.geom_type == 'Polygon' and q.area > .02]
xs = np.linspace(-14, 14, 241); t = np.abs(xs) / 14
top = 7 * (1 - t ** 1.9) ** .95 + .1 * xs; bot = -5.6 * (1 - t ** 2.1) ** .95 + .1 * xs
OP = affinity.scale(Polygon(list(zip(xs, top)) + list(zip(xs, bot))[::-1]).buffer(0), SC, SC, origin=(0, 0)).buffer(-.6).buffer(.6); sc = lambda g: affinity.scale(g, SC, SC, origin=(0, 0))
def drop(i):
    P = []; a = math.radians(120 * i + 90)
    P.append(disc(5.85 * math.cos(a), 5.85 * math.sin(a), 1.5))
    for q in np.linspace(0, 1, 40):
        b = a + math.radians(6 + 46 * q); R = 5.85 + (.7 + 1.3 * math.sin(q * 1.5)) * q ** .5; P.append(disc(R * math.cos(b), R * math.sin(b), 1.45 * (1 - q) ** .8 + .22))
    return unary_union(P)
LIGHT = sc(unary_union([affinity.scale(disc(-2.5, 2.35, 1), 1.35, .85), disc(1.75, -1.75, .7)]))
DARK = unary_union([sc(unary_union([disc(0, 0, 2.6), disc(0, 0, 6.25).difference(disc(0, 0, 5.45))] + [drop(i) for i in range(3)])), OP.difference(disc(0, 0, 10.6 * SC))]).buffer(.1).buffer(-.1).intersection(OP).difference(LIGHT)
def regions(z):
    out = OP.buffer(1.2 + (max(ZL - z, 0) / .27) ** .6); G = {BLK: out.difference(OP)}
    pit = PIT(z); solid = OP.difference(pit); col = unary_union([pit.buffer(.95), PIT(z + H + 1e-6).buffer(.6), PIT(z + 2 * H + 1e-6)]).intersection(solid)
    if col.area < .1: G[WHT] = solid; return G
    li = clean(LIGHT.intersection(col)); dk = clean(DARK.intersection(col)).difference(li); rd = clean(col.difference(dk).difference(li)); wh = clean(solid.difference(col))
    G[WHT] = unary_union([wh, li]); G[RED] = rd; G[BLK] = unary_union([G[BLK], solid.difference(rd).difference(G[WHT])]).buffer(.01)
    return G
# ---------- ямка: высота дна Zpit, контуры звёздные относительно зрачка ----------
import shapely
g = .05; gx = np.arange(-15, 15 + g / 2, g); gy = np.arange(-9, 9 + g / 2, g); X, Y = np.meshgrid(gx, gy); IN = shapely.contains_xy(OP, X, Y); rr = np.hypot(X, Y)
di = ndimage.distance_transform_edt(IN) * g; w = di / (di + np.maximum(rr - 2.6 * SC, 0) + 1e-6); ZP = ndimage.gaussian_filter(np.where(IN, ZF + (ZR - ZF) * (1 - w) ** 1.15, ZR), 3); ZP[rr < 2.5 * SC] = ZF
TH = np.linspace(0, 2 * np.pi, 361); RS = np.arange(0, 15, .02); PR = np.array([np.maximum.accumulate(ndimage.map_coordinates(ZP, [(RS * math.sin(a) + 9) / g, (RS * math.cos(a) + 15) / g], order=1, cval=ZR + 1)) for a in TH])
OR = np.array([max(RS[shapely.contains_xy(OP, RS * math.cos(a), RS * math.sin(a))], default=0) for a in TH])
def radius(L): return np.minimum(np.array([RS[min(np.searchsorted(p, L - 1e-6), len(RS) - 1)] for p in PR]), OR)
def PIT(z):
    """что открыто на слое с верхом z: слой есть там, где дно ямки не ниже z"""
    if z <= ZF + 1e-6: return Polygon()
    if z >= ZR + .01: return OP
    a = radius(z); return Polygon([(q * math.cos(t), q * math.sin(t)) for q, t in zip(a[:-1], TH[:-1])]).buffer(0).simplify(.01)
def clean(q): q = q.buffer(-.19).buffer(.19); return unary_union([k for k in getattr(q, 'geoms', [q]) if k.area > .25]) if not q.is_empty else Polygon()
# ---------- печать ----------
o = Out(); o.tool = BLK; o.ch = 0; o.et = [0.] * 4; o.e0 = 0.; o.pe = [0.] * 4
def tool(t, z):
    if t == o.tool: return
    o.et[o.tool] += o.e - o.e0; o.e0 = o.e; y = 45 + 1.3 * (o.ch // 3); xa = 20. + 62 * (o.ch % 3); e = 55 * .6 * .3 / AF
    o.b.append('G1 E-2 F1800\nG1 Z%.3f F1500\nM104 S%d T%d\nT%d\nM106 S%d\nM109 S%d T%d' % (z + 3, IDLE[o.tool], o.tool, t, 0 if t == CLR else 130, TEMP[t], t))
    # прочистка ровной дорожкой на столе и обтирка о неё — чтобы капля не уехала на деталь
    o.pe[t] += e + 0.; o.b.append('G0 X%.3f Y%.3f F12000\nG0 Z0.300 F1500\nG1 E3.0 F300\nG1 X%.3f Y%.3f E%.5f F900\nG1 E-1.0 F2400\nG0 X%.3f Y%.3f F6000\nG0 Z%.3f F1500' % (xa, y, xa + 55, y, e, xa + 40, y, z + 3)); o.e += e
    o.t += 30; o.x, o.y, o.z = xa + 40, y, z + 3; o.tool = t; o.ch += 1; o.pulled = 1
o.pulled = 0
def go(x, y, z):
    d = math.hypot(x - o.x, y - o.y)
    if d > 1.2 or o.pulled: o.b.append(('' if o.pulled else 'G1 E-1.0 F2400\n') + 'G0 Z%.3f F1500\nG0 X%.3f Y%.3f F12000\nG0 Z%.3f F1500\nG1 E1.0 F1800' % (max(z + .6, o.z if o.pulled else 0), x, y, z)); o.t += d / 200 + .6; o.pulled = 0
    else: o.b.append('G0 X%.3f Y%.3f Z%.3f F6000' % (x, y, z))
    o.x, o.y, o.z = x, y, z
SPD = 1800
def path(c, z, f):
    go(CX + c[0][0], CY + c[0][1], z); k = W * H / (.75 * .3) * FLOW * f       # Out.ex считает от нити 0,75×0,3
    for x, y in c[1:]: o.ex(CX + x, CY + y, z, 1000 if z < .26 else SPD, k)
FL = []
def fill(reg, z, i):
    for q in geoms(reg):
        P = []; rest = q
        for m in range(2):
            for s in geoms(q.buffer(-W * (.5 + m) + .02)): P += [list(r.simplify(.01).coords) for r in [s.exterior] + list(s.interiors) if r.length > .4]
        if not P: P = [list(q.buffer(-.1).exterior.simplify(.02).coords)] if q.buffer(-.1).geom_type == 'Polygon' and not q.buffer(-.1).is_empty else []
        ang = 45 if i % 2 else -45; r = affinity.rotate(q.buffer(-W * 2.25), ang, origin=(0, 0))
        for s in geoms(r):
            a, b, c_, d = s.bounds
            for j in range(math.ceil(b / W), math.floor(d / W) + 1):
                l = s.intersection(LineString([(a - 1, j * W), (c_ + 1, j * W)]))
                P += [list(affinity.rotate(v, -ang, origin=(0, 0)).coords) for v in getattr(l, 'geoms', [l]) if v.geom_type == 'LineString' and v.length > .2]
        if not P: continue
        f = q.area / (sum(LineString(p).length for p in P) * W); FL.append(f); f = min(1.15, max(.45, f)); loops = [p for p in P if p[0] == p[-1]]; L = [p for p in P if p[0] != p[-1]]
        global SPD; SPD = 1800
        for p in loops: path(p, z, f)
        SPD = 3300
        while L:
            D = [min(math.hypot(CX + p[0] - o.x, CY + p[1] - o.y) for p in (l[0], l[-1])) for l in L]; l = L.pop(int(np.argmin(D)))
            if math.hypot(CX + l[-1][0] - o.x, CY + l[-1][1] - o.y) < math.hypot(CX + l[0][0] - o.x, CY + l[0][1] - o.y): l = l[::-1]
            path(l, z, f)
VOL = [0.] * 4
for i in range(round(ZL / H)):
    z = round((i + 1) * H, 3); o.layer(z); G = {t: r for t, r in regions(z).items() if r.area > .1}
    for t in sorted(G, key=lambda t: (t != o.tool, t)): VOL[t] += G[t].area * H; tool(t, z); fill(G[t], z, i)
# ---------- заливка ----------
tool(CLR, ZL + 1); o.b.append('M104 S0 T0\nM104 S0 T1\nM104 S0 T2\nM106 S0\nM106 P2 S0\nM106 P3 S0')
o.b.append('G0 Z6.000 F1500\nG0 X100.000 Y30.000 F12000\nG0 Z0.300 F900\nG1 E1.0 F1800'); x, y = 100., 30.
for k in range(12): x2 = 200. if x < 150 else 100.; e = 100 * .7 * .3 / AF; o.b.append('G1 X%.3f Y%.3f E%.5f F1000' % (x2, y, e)); o.e += e; o.t += 6; y += .7; x = x2; o.b.append('G0 X%.3f Y%.3f F3000' % (x, y))
o.b.append('G1 E-1.0 F2400\nG0 X150.000 Y%.3f F6000\nG0 Z8.000 F1500' % (y - 3)); o.layer(round(ZR + .3, 3))
Q = 2.6; VC = 0.
def run(L, zf, hf, first=False):
    """идём по точкам; объём участка = площадь полоски × толщина; скорость по расходу, но не быстрее 25 мм/с"""
    global VC, px, py
    for x, y, a in L:
        v = a * hf(x, y); d = math.hypot(CX + x - px, CY + y - py); s = max(d / 25, v / Q, 1e-3)
        o.b.append('G1 X%.3f Y%.3f Z%.3f E%.5f F%.0f' % (CX + x, CY + y, zf(x, y), v / AF, max(30, d / s * 60))); o.e += v / AF; o.t += s; VC += v; px, py = CX + x, CY + y
px, py = CX, CY; o.b.append('G0 X%.3f Y%.3f F12000\nG0 Z%.3f F600\nG1 E1.0 F600' % (px, py, ZF + .5)); LEV = []; BAD = 0.
lv = [(ZF + .5 * k, .5, 1.0) for k in range(1, round((ZR - ZF) / .5))] + [(ZR - .2, .3, .8), (ZR, .2, .5)]
for k, (z, h, pitch) in enumerate(lv):
    rm = radius(z - h / 2); room = (ZR - z) * .7 + .45            # .7 — запас на конус сопла до верхнего края ямки
    lim = np.maximum(.3, np.minimum(rm - .35, np.maximum(OR - room, .3))); turns = max(1, math.ceil(lim.max() / pitch)); N = turns * 72; q = np.linspace(0, 1, N + 1); L = []
    for j in range(N + 1): a = j % 72 * 5; L.append((q[j] * lim[a] * math.cos(TH[a]), q[j] * lim[a] * math.sin(TH[a]), q[j] * lim[a] ** 2 + 1e-4))
    A_ = .5 * np.sum(rm[:-1] ** 2) * math.radians(1); S_ = sum(p[2] for p in L); L = [(x, y, a * A_ / S_) for x, y, a in L]; LEV.append((round(z, 1), round(A_), round(float(lim.max()), 1)))
    if (len(lv) - k) % 2: L = L[::-1]
    run(L, lambda x, y: z, lambda x, y: h)
MIX = sum(a * h for (_, a, _), (_, h, _) in zip(LEV, lv))
zt = ZR; o.b.append('G1 E-0.8 F600\nM104 S0 T3\nM140 S55'); o.b += ['G4 P1000'] * 60; o.b.append('M106 S90'); o.b += ['G4 P1000'] * 300
o.b.append('M106 S0\nM109 S170 T3\nM104 S0 T3\nG1 Z%.3f F20\nG0 Z%.3f F120\nG0 Z20.000 F600' % (zt + 1, zt + 4)); o.t += 360 + 60; o.x, o.y, o.z = px, py, 20.
o.et[o.tool] += o.e - o.e0; T = int(o.t + 300); gr = [e * AF / 1000 * 1.27 for e in o.et]
head = HEAD.replace(";C5MODE:slow", ";C5MODE:normal").replace("S236", "S240").replace("M140 S85", "M140 S80").replace("M190 S85", "M190 S80").replace("star weave (vaza kally)", "eye, clear dome")
with open(OUT, 'w') as f:
    f.write(head.format(hms="%dh %dm %ds" % (T // 3600, T % 3600 // 60, T % 60), slot="1,2,3,4", t=BLK) + "\n".join(o.b) + "\n" + TAIL.format(t=o.tool, g=",".join("%.2f" % q for q in gr), gt=sum(gr)).replace("M140 S0", "M104 S0 T0\nM104 S0 T1\nM104 S0 T2\nM104 S0 T3\nM140 S0").replace("G1 E-1.2 F1800\n", ""))
b = regions(.2)[BLK].bounds; print('%d ч %d мин, г %s, смен %d; размер %.0f×%.0f, разрез %.0f×%.0f' % (T // 3600, T % 3600 // 60, [round(q, 2) for q in gr], o.ch, b[2] - b[0], b[3] - b[1], *(np.array(OP.bounds)[2:] - np.array(OP.bounds)[:2])))
print('заливка: %.0f мм3; по уровням (z, площадь, радиус хода):' % VC, LEV); print('расход областей мин/макс %.2f %.2f, вне 0,45–1,15: %d из %d' % (min(FL), max(FL), sum(f > 1.15 or f < .45 for f in FL), len(FL)))
print('напечатано/объём:', [round((o.et[t] - o.pe[t]) * AF / VOL[t], 2) for t in range(3)])
