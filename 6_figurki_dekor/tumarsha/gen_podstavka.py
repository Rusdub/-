"""Тумарша — подставка (чёрная, верх пазов золотой). Было: лицо (передняя половинка) лицом вниз. Слоты: 1 свет (T0), 2 зелёный (T1), 3 золото (T2), 4 чёрный (T3).
Лицо: чёрный фон — «чешуя» (ряды дуг), золото/зелень/свет — плотной заливкой; внутри — рёбра-соты, борт и гребень замка."""
import math, sys, numpy as np, trimesh
from shapely.geometry import Polygon, LineString, box
from shapely.ops import unary_union
D = '/home/user/-/3_vazy/vaza_kally'; sys.path.insert(0, D)
from gen3 import Out, HEAD, TAIL, FIL
GLOW, GREEN, GOLD, BLACK = 0, 1, 2, 3
TEMP = {GLOW: 245, GREEN: 240, GOLD: 240, BLACK: 240}; IDLE = 200   # свет: верх нормы катушки — лучше спекается, прозрачнее
W = 0.45; TPU = -1
def K(w, h): return w * h / (0.75 * 0.3)
T = 8.0; DX, DY = 19.0, 11.2           # на столе боком: X = y + DX, Y = x + DY (вершина справа)
_src = open('model_v2.py').read().split("def half(")[0]
MV = {}; exec(_src, MV)
from shapely import affinity as _af
CX = MV['CX']; TT = MV['T'] + 9.0;   # с LED-спинкой толщина 17 мм
DX, DY = 128.0 - CX, 128.0
FOOTS, BLKS = [], []
for dx in (-42, 42):
    f_ = box(CX + dx - 11, -30, CX + dx + 11, 30).buffer(3, join_style=1)
    FOOTS.append(f_.difference(f_.buffer(-2.2)).union(MV['grid'](f_.buffer(-1.5))))
    blk = box(CX + dx - 14, -TT / 2 - 2.4, CX + dx + 14, TT / 2 + 2.4)
    BLKS.append(blk.difference(box(CX + dx - 15, -TT / 2 + 0.1, CX + dx + 15, TT / 2 - 0.1)))
BASE = _af.translate(unary_union(FOOTS + [b_.envelope for b_ in BLKS] + [box(CX - 42, -3, CX + 42, 3)]), DX, DY).buffer(0)
WALL = _af.translate(unary_union(BLKS), DX, DY).buffer(0)
E = Polygon()
def regions(zc):
    if zc < 2.4: return {BLACK: BASE, GOLD: E, GREEN: E, GLOW: E}
    if zc < 11.4: return {BLACK: WALL, GOLD: E, GREEN: E, GLOW: E}
    return {GOLD: WALL, BLACK: E, GREEN: E, GLOW: E}
def geoms(g):
    if g.is_empty: return []
    return [x for x in (g.geoms if hasattr(g, 'geoms') else [g]) if not x.is_empty]
FOOT = BASE
print('габарит на столе', [round(v, 1) for v in FOOT.bounds])
TX, TY, TS = 228.0, 226.0, 12.0   # не используется                  # правый задний угол
PURGE = box(200, 28, 248, 52)                      # выше линии прочистки (она X216-256, Y0)
assert FOOT.distance(PURGE) > 4, 'башня/сброс задевают деталь'
assert box(TX, TY, TX + TS, TY + TS).distance(box(210, 0, 256, 15)) > 10 and PURGE.distance(box(210, 0, 256, 15)) > 10, 'у линии прочистки'
assert TY + TS <= 254 and FOOT.bounds[3] <= 254.5, 'за край стола'
assert FOOT.bounds[0] >= 20 and PURGE.bounds[0] >= 20 and TX >= 20, 'головка 3 левее X20 не достаёт'
o = Out(); o.tool = BLACK; o.ch = 0; o.et = [0.0] * 4; o.e0 = 0.0
TOW = [0]; TOWER_ON = [False, 0.2]
exec('\n'.join(open('/home/user/-/5_chehly/s23_ayat/gen_shit.py').read().split('\n')[163:219]).replace('c = reg.centroid; R = 100;', 'c = reg.centroid; R = math.hypot(reg.bounds[2] - reg.bounds[0], reg.bounds[3] - reg.bounds[1]) / 2 + 2;'))

from scipy.spatial import cKDTree
COLLECT = [None]
_path0 = path
def path(coords, z, f, k):
    if COLLECT[0] is not None and len(coords) >= 2 and not (len(coords) > 3 and math.hypot(coords[0][0] - coords[-1][0], coords[0][1] - coords[-1][1]) < 0.05):
        COLLECT[0].append((list(coords), z, f, k)); return
    _path0(coords, z, f, k)
def flush():
    fr = COLLECT[0]; COLLECT[0] = None
    if not fr: return
    S_ = np.array([q[0][0] for q in fr]); E_ = np.array([q[0][-1] for q in fr])
    tree = cKDTree(np.vstack([S_, E_])); n = len(fr); used = np.zeros(n, bool); cur = np.array([o.x, o.y])
    for _ in range(n):
        kq = 8; j = None
        while j is None:
            d, ix = tree.query(cur, k=min(kq, 2 * n))
            for ii in np.atleast_1d(ix):
                if not used[ii % n]: j = ii; break
            if j is None:
                if kq >= 2 * n:
                    j = int(np.flatnonzero(~used)[0]); break
                kq *= 4
        jj = j % n; used[jj] = True; c, z, f, k = fr[jj]
        if j >= n: c = c[::-1]
        _path0(c, z, f, k); cur = np.array([o.x, o.y])
def tower(z, n):
    kk = K(W, TOWER_ON[1])
    for _ in range(n):
        j = TOW[0]
        if j >= 13: break
        d = 0.25 + j * 0.45; TOW[0] += 1
        q = [(TX + d, TY + d), (TX + TS - d, TY + d), (TX + TS - d, TY + TS - d), (TX + d, TY + TS - d), (TX + d, TY + d)]
        path(q, z, 1500, kk * 1.1)
    o.b.append("G1 E-0.8 F2400\nG0 Z%.3f F1500\nG0 X%.3f Y%.3f F9000\nG1 E0.8 F1800" % (z + 0.4, TX + TS + 3, TY + TS / 2)); o.x, o.y = TX + TS + 3, TY + TS / 2
def tool(t, z):
    if t == o.tool: return
    o.et[o.tool] += o.e - o.e0; o.e0 = o.e
    n = o.ch; px = 203 + (n % 8) * 5.5; py = 31 + (n // 8 % 4) * 5.5
    o.b.append('G1 E-2 F1800\nG1 Z%.3f F1500\nM104 S%d T%d\nT%d\nM109 S%d T%d' % (z + 3, IDLE, o.tool, t, TEMP[t], t))
    e1, e2 = (6.0, 4.3) if t == GLOW else (3.5, 2.5)          # на свет — промывка x1,7: чистый люминофор
    o.b.append('G0 X%.3f Y%.3f F9000\nG1 E%.1f F1200\nG1 E%.1f F300\nG4 P500\nG1 E-1.2 F2400\nG0 X%.3f Y%.3f F12000\nG0 X%.3f Y%.3f F12000' % (px, py, e1, e2, px + 4, py, px - 2, py))
    o.b.append('G1 E1.1 F1800'); o.t += 45; o.x, o.y, o.z = px - 2, py, z + 3; o.tool = t; o.ch += 1
    if TOWER_ON[0]: tower(z, 4)
def scales(reg, z, f, k, P=5.0, A=1.3):
    """чешуя: ряды дуг (|sin|), через каждые ~A мм ряд сдвигается на полшага — видны чешуйки"""
    if reg.is_empty: return
    rest = concentric(reg, z, f, k, n=1).buffer(-W * 0.3)
    if rest.is_empty: return
    x0, y0, x1, y1 = rest.bounds; yy = y0 - A; n = 0
    while yy <= y1 + A:
        ph = (P / 2) * (o.L % 2)
        xs = np.arange(x0 - P, x1 + P, 0.4)
        line = LineString([(x, yy + A * abs(math.sin(math.pi * (x + ph) / P))) for x in xs])
        fr = [list(g.coords) for g in geoms(rest.intersection(line)) if g.geom_type == 'LineString' and g.length >= 0.5]
        fr.sort(key=lambda q: q[0][0])
        if n % 2: fr = [q[::-1] for q in fr[::-1]]
        for p in fr: path(p, z, f, k)
        yy += W; n += 1
def glow_fill(reg, z, k, ang):
    o.b.append("M106 S64"); kg = k * 1.05                 # обдув 25 %
    fg = 1500 if z < 0.3 else 2400                         # 40 мм/с
    rest = concentric(reg, z, fg, kg, n=2); lines(rest.buffer(-W * 0.45), z, ang, fg, kg); o.b.append("M106 S90")
def gaps(reg, z, f, k): pass
def fill(reg, z, f, k, ang):                   # кольцо + нити с нахлёстом на кольцо (без щели между ними)
    rest = concentric(reg, z, f, k, n=1); lines(rest.buffer(-W * 0.3), z, ang, f, k); gaps(reg, z, f, k)
zs = [round(0.2 * (i + 1), 3) for i in range(60)]
for i, z in enumerate(zs):
    zc = z - 0.1; k = K(W, 0.2); ang = math.radians(45 + 90 * i)
    o.layer(z); o.L = i + 1
    if i == 1: o.b.append("M106 S90")
    reg = regions(zc)
    for t in (BLACK, GOLD):
        R = reg[t]
        if R.is_empty: continue
        tool(t, z)
        f1 = 1800 if i == 0 else None
        COLLECT[0] = []
        if t == BLACK and i < 3: scales(R, z, f1 or 4200, k)
        else: fill(R, z, f1 or (4800 if t == BLACK else 3000), k, ang)
        flush()
o.et[o.tool] += o.e - o.e0
tt = int(o.t + 300); kk = math.pi * (FIL / 2) ** 2 / 1000 * 1.27; g = (o.e + 6 * o.ch + 4.3 * sum(1 for l in o.b if l.endswith('T0') or '\nT0\n' in l)) * kk
gs = ",".join("%.2f" % (e * kk) for e in o.et)
head = HEAD.replace(";C5MODE:slow", ";C5MODE:normal").replace("S236", "S240").replace("M140 S85", "M140 S80").replace("M190 S85", "M190 S80").replace("star weave (vaza kally)", "Tumarsha front, face down")
head = head.replace("M104 S240 T{t}", "M104 S240 T{t}\nM104 S%d T0\nM104 S%d T1\nM104 S%d T2" % (IDLE, IDLE, IDLE))
out = "Tumarsha_podstavka.gcode"
with open(out, "w") as fh:
    fh.write(head.format(hms="%dh %dm %ds" % (tt // 3600, tt % 3600 // 60, tt % 60), slot="1,2,3,4", t=BLACK))
    fh.write("\n".join(o.b) + "\n"); fh.write(TAIL.format(t=o.tool, g=gs, gt=g).replace("M140 S0", "M104 S0 T0\nM104 S0 T1\nM104 S0 T2\nM104 S0 T3\nM140 S0"))
print("%s: %d ч %d мин, %.1f г (свет/зел/зол/чёрн %s), слоёв %d, смен %d" % (out, tt // 3600, tt % 3600 // 60, g, gs, o.L, o.ch))
