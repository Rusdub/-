"""Тумарша — СПИНКА-КОРОБКА ПОД ПОДСВЕТКУ: борт выше на EXTRA, по периметру паз под LED-ленту 8 мм, гнездо батареи, вырез под провод.
Было: СПИНКА (тот же рисунок, надпись зеркально — читается сзади), лицом вниз; паз замка сверху.
(основа — gen_lico) — лицо (передняя половинка) лицом вниз. Слоты: 1 свет (T0), 2 зелёный (T1), 3 золото (T2), 4 чёрный (T3).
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
T = 8.0; DX, DY = 242.0, 11.2          # спинка: z=0 уже лицо; X = DX - y, Y = x + DY — поворот 90°, без зеркала (вершина слева)
def load(n):
    m = trimesh.load('lico_%s.stl' % n); v = m.vertices.copy()
    m.vertices = np.c_[v[:, 0] + DX, DY - v[:, 1], T - v[:, 2]]
    return m
_src = open('model_v2.py').read().split("def half(")[0]
MV = {}; exec(_src, MV)
from shapely import affinity as _af
def _tb(g): return _af.affine_transform(g, [0, -1, 1, 0, DX, DY]).buffer(0)
_glow, _pad, _gold, _green, _glow_h = MV['decor'](True)
G = {k: _tb(v) for k, v in dict(OUT=MV['OUT'], POCKET=MV['POCKET'], HOLE=MV['H']['hole'], glow=_glow, gold=_gold, green=_green, glow_h=_glow_h,
                                  GRID=MV['grid'](MV['POCKET']), GR=MV['GR'], SNAPH=unary_union(MV['SNAPH']), OUTI=MV['OUT'].buffer(-0.65)).items()}
SKIN, PL, ZF, TGH = MV['SKIN'], MV['PL'], MV['T'] - MV['ZC'], MV['TGH']
EXTRA = 9.0; ZCB = MV['ZC'] + EXTRA                 # высота спинки 13 мм: внутри 11,6 мм
P0 = MV['POCKET']; OUTm = MV['OUT']; CXm = MV['CX']; yb = P0.bounds[1]
LIPB = P0.difference(P0.buffer(-2.3, join_style=1))                     # под лентой — сплошное дно
LIP = P0.buffer(-1.2, join_style=1).difference(P0.buffer(-2.1, join_style=1))   # бортик: щель 1,2 мм под ленту, высота 2,5
BATI = box(CXm - 26.5, yb + 2.6, CXm + 26.5, yb + 2.6 + 36.5)          # гнездо батареи 53×36,5 (Li-Po 50×34×10)
BATW = BATI.buffer(0.9, join_style=2).difference(BATI).intersection(P0.buffer(-2.1))
BATF = BATI.buffer(0.9, join_style=2).intersection(P0)
_gm = _glow.buffer(0.6)
BATF = BATF.difference(_gm)
NOTCH = box(CXm + 30, yb - 6, CXm + 35.5, yb + 3)                      # вырез под провод 5,5 мм в нижнем борту
print('буквы в гнезде батареи, мм2:', round(BATI.intersection(_glow).area, 1))
G.update({k: _tb(v) for k, v in dict(LIPB=LIPB, LIP=LIP, BATW=BATW, BATF=BATF, NOTCH=NOTCH).items()})
SOLID = G['OUT'].difference(G['HOLE'])
def regions(zc):
    if zc < SKIN:
        gl = G['glow'].union(G['glow_h']); go = G['gold']; gr = G['green']
        return {GLOW: gl, GOLD: go, GREEN: gr, BLACK: SOLID.difference(gl).difference(go).difference(gr)}
    if zc < PL:
        gl = G['glow'].union(G['glow_h'])
        holes = G['POCKET'].buffer(-0.01).difference(G['GRID']).difference(G['glow'].buffer(0.6)).difference(G['LIPB']).difference(G['BATF'])
        return {GLOW: gl, BLACK: SOLID.difference(holes).difference(gl), GOLD: Polygon(), GREEN: Polygon()}
    ins = Polygon()
    if zc < PL + 2.5: ins = ins.union(G['LIP'])
    if zc < PL + 5.0: ins = ins.union(G['BATW'])
    if zc < 2.4:
        return {GLOW: G['glow'], BLACK: SOLID.difference(G['POCKET']).union(ins.difference(G['glow'].buffer(0.3))).buffer(0), GOLD: Polygon(), GREEN: Polygon()}
    rim = SOLID.difference(G['POCKET'])
    if zc > ZCB - 6.0: rim = rim.difference(G['NOTCH'])
    rim = rim.union(ins)
    if zc > ZCB - TGH - 0.5: rim = rim.difference(G["GR"])                       # паз замка
    z0 = ZCB - TGH
    if z0 + 0.25 <= zc <= z0 + 0.75: rim = rim.difference(G['SNAPH'])                    # ямки защёлок
    elif z0 + 0.75 < zc <= z0 + 0.95: rim = rim.difference(G['SNAPH'].intersection(G['OUTI']))   # верх ямки ступенькой — без нависания
    return {BLACK: rim.buffer(0), GLOW: Polygon(), GOLD: Polygon(), GREEN: Polygon()}
HZt = _tb(MV['HZ'])
_regions0 = regions
def regions(zc):
    r = _regions0(zc); mat = unary_union([v for v in r.values() if not v.is_empty])
    add = mat.intersection(HZt)
    r = {t: (v.difference(HZt) if not v.is_empty else v) for t, v in r.items()}
    r[GLOW] = unary_union([r[GLOW], add]).buffer(0)
    return r
def geoms(g):
    if g.is_empty: return []
    return [x for x in (g.geoms if hasattr(g, 'geoms') else [g]) if not x.is_empty]
FOOT = SOLID
print('габарит на столе', [round(v, 1) for v in FOOT.bounds])
TX, TY, TS = 26.0, 228.0, 12.0                   # левый задний угол (вершина слева)
PURGE = box(24, 22, 70, 46)                        # левый передний угол
assert FOOT.distance(box(TX, TY, TX + TS, TY + TS)) > 5 and FOOT.distance(PURGE) > 4, 'башня/сброс задевают деталь'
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
    n = o.ch; px = 27 + (n % 8) * 5.5; py = 25 + (n // 8 % 4) * 5.5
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
        ph = (P / 2) * (o.L % 2)                     # ряды-волны без сдвига внутри слоя — без дыр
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
    rest = concentric(reg, z, fg, kg, n=2); lines(rest.buffer(-W * 0.3), z, ang, fg, kg); o.b.append("M106 S90")

def gaps(reg, z, f, k):
    """узкие места тоньше линии: обводка по центру с объёмом по площади — без обрывов"""
    core = reg.buffer(-W / 2, join_style=1).buffer(W / 2 + 0.02, join_style=1)
    for p in geoms(reg.difference(core)):
        if p.geom_type != 'Polygon' or p.area < 0.12: continue
        q = p.buffer(-0.18, join_style=1)
        q = max(geoms(q), key=lambda g: g.area) if not q.is_empty else p
        if q.geom_type != 'Polygon': continue
        Lr = q.exterior.length
        if Lr < 0.6: continue
        path(list(q.exterior.coords), z, min(f, 1800), k * min(1.0, p.area / (Lr * W)) * 1.6)

_glow0 = glow_fill
def glow_fill(reg, z, k, ang):
    _glow0(reg, z, k, ang); gaps(reg, z, 1500, k * 1.05)
RIMB = SOLID.difference(G['OUT'].buffer(-3.2, join_style=1))
_scales0 = scales
def scales(reg, z, f, k):
    fill(reg.intersection(RIMB), z, f, k, math.radians(45 + 60 * o.L)); _scales0(reg.difference(RIMB), z, f, k)

import re as _re
def patch_left(R, z, f, k, b0, x0, y0):
    """лицевые слои: что осталось незалитым в своём цвете (щели между цветами) — дозалить тем же цветом"""
    segs = []; x_, y_ = x0, y0
    for l in '\n'.join(o.b[b0:]).split('\n'):
        m = _re.match(r'G([01]) X([\d.]+) Y([\d.]+)(.*)', l)
        if m:
            nx, ny = float(m[2]), float(m[3])
            if m[1] == '1' and ' E' in m[4] and (nx, ny) != (x_, y_): segs.append(LineString([(x_, y_), (nx, ny)]).buffer(0.23, cap_style=2))
            x_, y_ = nx, ny
    cov = unary_union(segs) if segs else Polygon()
    for p in geoms(R.difference(cov)):
        if p.geom_type != 'Polygon' or p.area < 0.25 or p.buffer(-0.16).is_empty: continue
        q = p.buffer(-0.12, join_style=1)
        for g_ in geoms(q):
            if g_.geom_type != 'Polygon': continue
            Lr = g_.exterior.length
            if Lr < 0.5: continue
            _path0(list(g_.exterior.coords), z, min(f, 1500), k * min(1.2, max(0.5, p.area / (Lr * W / 2))))
def fill(reg, z, f, k, ang):                   # кольцо + нити с нахлёстом на кольцо (без щели между ними)
    rest = concentric(reg, z, f, k, n=1); lines(rest.buffer(-W * 0.3), z, ang, f, k); gaps(reg, z, f, k)
zs = [round(0.2 * (i + 1), 3) for i in range(int(round(ZCB / 0.2)))]   # спинка 13 мм
LAST_CH = max(i for i, z in enumerate(zs) if not regions(z - 0.1)[GLOW].is_empty)
print('слоёв', len(zs), 'последний слой со светом', LAST_CH)
TOWER_ON[0] = True
for i, z in enumerate(zs):
    zc = z - 0.1; h = 0.2; k = K(W, h); ang = math.radians(45 + 60 * i)
    o.layer(z); o.L = i + 1
    if i == 1: o.b.append("M106 S90")
    reg = regions(zc)
    order = [BLACK, GOLD, GREEN, GLOW] if i % 2 == 0 else [GLOW, GREEN, GOLD, BLACK]
    TOW[0] = 0; done_tower = False
    for t in order:
        R = reg[t]
        if R.is_empty or R.area < 0.3: continue
        tool(t, z)
        if i <= LAST_CH and not done_tower: tower(z, 13); done_tower = True
        f1 = (2100 if t == BLACK else 1500) if i == 0 else None
        COLLECT[0] = []; _b0, _x0, _y0 = len(o.b), o.x, o.y
        if t == GLOW: glow_fill(R, z, k, ang)
        elif t == BLACK and i < 3: scales(R, z, f1 or 4200, k)
        elif t == BLACK: fill(R, z, f1 or 4800, k, ang)
        else: fill(R, z, f1 or 3000, k, ang)
        if t == GLOW: o.b.append("M106 S64")
        flush()
        if i < 2: patch_left(R, z, f1 or 1800, k, _b0, _x0, _y0)
        if t == GLOW: o.b.append("M106 S90")
    if i <= LAST_CH and not done_tower: tower(z, 13)
o.et[o.tool] += o.e - o.e0
tt = int(o.t + 300); kk = math.pi * (FIL / 2) ** 2 / 1000 * 1.27; g = (o.e + 6 * o.ch + 4.3 * sum(1 for l in o.b if l.endswith('T0') or '\nT0\n' in l)) * kk
gs = ",".join("%.2f" % (e * kk) for e in o.et)
head = HEAD.replace(";C5MODE:slow", ";C5MODE:normal").replace("S236", "S240").replace("M140 S85", "M140 S80").replace("M190 S85", "M190 S80").replace("star weave (vaza kally)", "Tumarsha back, face down")
head = head.replace("M104 S240 T{t}", "M104 S240 T{t}\nM104 S%d T0\nM104 S%d T1\nM104 S%d T2" % (IDLE, IDLE, IDLE))
out = "Tumarsha_spinka_led.gcode"
with open(out, "w") as fh:
    fh.write(head.format(hms="%dh %dm %ds" % (tt // 3600, tt % 3600 // 60, tt % 60), slot="1,2,3,4", t=BLACK))
    fh.write("\n".join(o.b) + "\n"); fh.write(TAIL.format(t=o.tool, g=gs, gt=g).replace("M140 S0", "M104 S0 T0\nM104 S0 T1\nM104 S0 T2\nM104 S0 T3\nM140 S0"))
print("%s: %d ч %d мин, %.1f г (свет/зел/зол/чёрн %s), слоёв %d, смен %d" % (out, tt // 3600, tt % 3600 // 60, g, gs, o.L, o.ch))
