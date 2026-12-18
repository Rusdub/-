"""Чехол Tecno Pova 6 под размер 163 × 72 (полость), снаружи 165,8 × 74,8 × 11,6. Наш способ, без опор:
губка к экрану на столе, спинка сверху. Борта — основа зелёный PETG (слот 3, 0,9 мм), снаружи кожа TPU (слот 2, чёрный) 0,5 мм.
Спинка: паутинка, 2 слоя креста, PETG. Сверху 0,6 мм ровно (без рельефа) — картинка korona_shahmaty.jpg без надписи
в 4 цвета: жёлтый (1), чёрный TPU (2), красный (3), зелёный (4); вокруг картинки — зелёный фон. Основа борта и спинки — зелёный PETG (слот 4)."""
import math, pickle, sys, numpy as np, trimesh
from shapely.geometry import Polygon, LineString, MultiLineString, Point
from shapely.ops import unary_union
D = __file__.rsplit('/', 1)[0]
sys.path.insert(0, D + '/../../3_vazy/vaza_kally')
from gen3 import Out, HEAD, TAIL, FIL
from PIL import Image, ImageFilter
PETG, TPU, GREEN, RED, YEL = 1, 1, 1, 0, 0          # v2: всё TPU зелёный (слот 2), светлое — белый светящийся PETG (слот 1)
SK = lambda z: 0 if 4.0 <= z <= 7.6 else 1         # полоса по бортам — PETG          # основа — зелёный PETG (слот 4), красный — слот 3
TEMP = {0: 250, 1: 230, 2: 245, 3: 240}             # 1 свет PETG, 2 белый TPU, 3 прозрачный PETG
W = 0.45
def K(w, h): return w * h / (0.75 * 0.3)

objs = pickle.load(open(D + '/pova_objs.pkl', 'rb'))
TOPZ = 11.6
SC = np.array([75.8 / 74.6, 166.8 / 164.8, 11.6 / 10.9])
CW, CL, CR = 73.0, 164.0, 8.0          # полость под телефон
M = np.array([[-1, 0, 0, 128.0], [0, 1, 0, 128], [0, 0, -1, TOPZ], [0, 0, 0, 1]], float)   # сечения берём как раньше, а печатаем в обратном порядке и зеркалим X
def mesh(V, T):
    m = trimesh.Trimesh(np.asarray(V) * SC, T, process=True); m.apply_transform(M); return m
shell = [mesh(*objs['case_shell']), mesh(*pickle.load(open(D + '/pova_fill.pkl', 'rb'))), mesh(*objs['side_engraving'])]

def sec(m, z):
    s = m.section(plane_origin=[0, 0, z], plane_normal=[0, 0, 1])
    if s is None: return Polygon()
    g = Polygon()
    for d in s.discrete:
        if len(d) > 3: g = g.symmetric_difference(Polygon(d[:, :2]).buffer(0))
    return g.buffer(0)
def geoms(g):
    if g.is_empty: return []
    return [x for x in (g.geoms if hasattr(g, 'geoms') else [g]) if not x.is_empty]

o = Out(); o.tool = 1; o.tool0 = 1; o.ch = 0; o.et = [0.0] * 4; o.e0 = 0.0
def tool(t, z):
    if t == o.tool: return
    o.et[o.tool] += o.e - o.e0; o.e0 = o.e
    n = o.ch; px = 182 + (n % 6) * 5.5; py = 70 + (n // 6 % 20) * 5.5          # мусор справа от чехла, внутри стола (не у края)
    o.b.append('G1 E-2 F1800\nG1 Z%.3f F1500\nM104 S%d T%d\nT%d\nM109 S%d T%d' % (z + 3, 180 if o.tool == TPU else 190, o.tool, t, TEMP[t], t))
    o.b.append('G0 X%.3f Y%.3f F9000\nG1 E3.5 F%d\nG1 E2.5 F300\nG4 P500\nG1 E-1.2 F2400\nG0 X%.3f Y%.3f F12000\nG0 X%.3f Y%.3f F12000' %
               (px, py, 400 if t == TPU else 1200, px + 4, py, px - 2, py))
    o.b.append('G1 E1.1 F1800'); o.t += 40; o.x, o.y, o.z = px - 2, py, z + 3; o.tool = t; o.ch += 1

CURS = None
def path(coords, z, f, k):
    c = list(coords)
    if len(c) < 2: return
    d = math.hypot(c[0][0] - o.x, c[0][1] - o.y)
    cross = CURS is not None and d > 0.8 and not LineString([(o.x, o.y), c[0]]).within(CURS.buffer(0.4))
    if d > 15 or cross: o.mv(c[0][0], c[0][1], z)                     # через вырез — с отводом, без нитей
    else:                                                    # короткий переезд по слою — без подъёма
        o.b.append("G0 X%.3f Y%.3f F12000" % (c[0][0], c[0][1])); o.t += d / 200 + 0.05; o.x, o.y = c[0][0], c[0][1]
    for x, y in c[1:]: o.ex(x, y, z, f, k)
SEAM = [0]
def _rot(c, scatter=False):                    # наружное кольцо: старт сдвигается (шов не в одну полосу); остальные — от сопла
    c = list(c)[:-1]
    if len(c) < 3: return c + c[:1]
    if scatter:
        SEAM[0] = (SEAM[0] + 0.381966) % 1.0; i = int(SEAM[0] * len(c))
    else:
        i = min(range(len(c)), key=lambda j: (c[j][0] - o.x) ** 2 + (c[j][1] - o.y) ** 2)
    c = c[i:] + c[:i]
    return c + c[:1]
def rings(g, z, f, k, outer=True):
    for p in geoms(g):
        if p.geom_type != 'Polygon': continue
        path(_rot(p.exterior.coords, outer), z, f, k)
        for h in p.interiors: path(_rot(h.coords), z, f, k)
def concentric(reg, z, f, k):
    d = W / 2
    while True:
        g = reg.buffer(-d, join_style=1)
        if g.is_empty or g.area < 0.3: break
        rings(g, z, f, k, d == W / 2); d += W * 0.95
def lines(reg, z, ang, f, k, colour=None, step=W):
    """нити под углом ang; colour(x,y) -> bool режет нить на куски своего цвета"""
    if reg.is_empty: return
    ca, sa = math.cos(ang), math.sin(ang); c = reg.centroid; R = 110; t = -R; n = 0
    while t <= R:
        a = (c.x - R * ca - t * sa, c.y - R * sa + t * ca); b = (c.x + R * ca - t * sa, c.y + R * sa + t * ca)
        fr = [list(g.coords) for g in geoms(reg.intersection(LineString([a, b]))) if g.geom_type == 'LineString' and g.length >= 0.5]
        if fr:
            proj = lambda p: (p[0] - a[0]) * ca + (p[1] - a[1]) * sa
            fr = [f if proj(f[0]) <= proj(f[-1]) else f[::-1] for f in fr]; fr.sort(key=lambda f: proj(f[0]))
            if n % 2: fr = [f[::-1] for f in fr[::-1]]         # змейкой: соседние нити без длинных переездов
            for p in fr:
                if colour is None: path(p, z, f, k); continue
                (x0, y0), (x1, y1) = p[0], p[-1]; Lg = math.hypot(x1 - x0, y1 - y0); m = max(2, int(Lg / 0.25)); run = []
                for i in range(m + 1):
                    x = x0 + (x1 - x0) * i / m; y = y0 + (y1 - y0) * i / m
                    if colour(x, y): run.append((x, y))
                    else:
                        if len(run) > 1: path(run, z, f, k)
                        run = []
                if len(run) > 1: path(run, z, f, k)
            n += 1
        t += step
def web(N, P, z, k, clip=None):
    """паутинка: фронт от опоры P внутрь области N, шаг 0,4 — каждая нить наполовину на предыдущей"""
    d = 0.25
    while d < 60:
        G = P.buffer(d, join_style=1)
        if N.difference(G.buffer(0.2)).area < 0.3: break
        f = 360 if d < 4 else (480 if d < 10 else 720)
        cut = G.boundary.intersection(N if clip is None else N.intersection(clip))
        for g in geoms(cut):
            for q in (g.geoms if hasattr(g, 'geoms') else [g]):
                if q.geom_type == 'LineString' and q.length > 0.4: path(q.coords, z, f, k)
        d += 0.4

def twill(x, y):                                   # карбон-саржа 2×2, клетка 2 мм под 45°
    u = (x + y) / 1.4142; v = (x - y) / 1.4142
    return (math.floor(u / 3.0) + math.floor(v / 6.0)) % 2 == 0

P0 = max(geoms(sec(shell[0], TOPZ - 5.0)), key=lambda p: p.area)
_b = sec(shell[0], TOPZ - 5.0).bounds; c0 = Point((_b[0] + _b[2]) / 2, (_b[1] + _b[3]) / 2)   # центр по наружному контуру
from shapely.geometry import box
PI = box(c0.x - CW / 2 + CR, c0.y - CL / 2 + CR, c0.x + CW / 2 - CR, c0.y + CL / 2 - CR).buffer(CR, resolution=16)
PL = unary_union([sec(m, TOPZ - 0.7) for m in shell])                 # спинка: дырка камеры
cam = max([Polygon(h) for p in geoms(PL) for h in p.interiors] or [Point(0, 0).buffer(0.1)], key=lambda p: p.area)
up = 1 if cam.centroid.y > c0.y else -1                               # верх картинки — к камере
PLo = Polygon(max(geoms(PL), key=lambda p: p.area).exterior).buffer(-2.0)
cb = cam.buffer(2.5).bounds
yb, yt = (PLo.bounds[1], cb[1]) if up == 1 else (cb[3], PLo.bounds[3])
xl, xr = PLo.bounds[0] + 0.5, PLo.bounds[2] - 0.5

# ===== v4: шахматка — белые клетки светящийся PETG (слот 1), чёрные — TPU с полыми куполами-пупырками (слот 2),
# паутинка под спинкой — обычный белый PETG (слот 4). Печать губкой на стол, спинка сверху. =====
def tool(t, z):                                                       # сопло без дела держим на 15° ниже — нагрев при смене секунды
    if t == o.tool: return
    o.et[o.tool] += o.e - o.e0; o.e0 = o.e
    o.b.append('G1 E-2 F1800\nG1 Z%.3f F1500\nM104 S%d T%d\nT%d\nM109 S%d T%d' % (z + 3, TEMP[o.tool] - 40, o.tool, t, TEMP[t], t))
    o.tool = t; o.ch += 1; o.t += 25
    tower(z, 2, 2.4)
def tower(z, n, prime=1.0):                                            # башня очистки: кольца внутрь, потом вытереть
    t = o.tool; c = TW.get(o.L, 0); TW[o.L] = c + n
    if prime < 2: o.b.append('G1 E-1.0 F2400\nG0 Z%.3f F1200' % (z + 0.4))
    o.b.append('G0 X%.3f Y%.3f F9000\nG0 Z%.3f F1200\nG1 E%.1f F%d' % (TX0 + 0.3, TY0 + 0.3, z, prime, 300 if t == 1 else 900))
    o.x, o.y, o.z = TX0 + 0.3, TY0 + 0.3, z
    for j in range(c, c + n):
        d = 0.3 + (j % 8) * 0.45; q = [(TX0 + d, TY0 + d), (TX1 - d, TY0 + d), (TX1 - d, TY1 - d), (TX0 + d, TY1 - d), (TX0 + d, TY0 + d)]
        for x, y in q[1:]: o.ex(x, y, z, 900 if t == 1 else 1500, K(W, 0.2) * 1.15)
    o.b.append('G1 E-1.0 F2400')                                       # втянуть и вытереть сопло о край башни
    o.b.append('G0 X%.3f Y%.3f F6000\nG0 X%.3f Y%.3f F6000' % (TX1 - 0.3, TY0 + 0.3, TX1 - 0.3, TY1 - 0.3)); o.x, o.y = TX1 - 0.3, TY1 - 0.3
    o.b.append('G1 E1.0 F1800')
TW = {}; TX0, TY0 = 192.0, 123.0; TX1, TY1 = TX0 + 10, TY0 + 10
GL, TP, WB = 0, 1, 2                                  # паутинка и опора — прозрачный PETG, слот 3
BACK = 1.7
zs = [0.25]
while zs[-1] + 0.2 <= TOPZ + 0.06: zs.append(round(zs[-1] + 0.2, 3))
SL = []
for z in zs:
    zm = z - 0.1; zo = TOPZ - zm
    S = unary_union([sec(m, zm) for m in shell]).buffer(0)
    if 1.7 <= zo <= 9.5: S = S.difference(PI).buffer(0)
    SL.append(S)
for i in range(len(SL) - 2, -1, -1):                                  # навесы в борту (верх вырезов) — скос 45°, полость не трогаем
    if SL[i].is_empty: continue
    Oi = Polygon(max(geoms(SL[i].buffer(30, join_style=1).buffer(-30, join_style=1)), key=lambda p: p.area).exterior)
    add = SL[i + 1].buffer(-0.2, join_style=2).intersection(Oi)
    add = add.intersection(cam.buffer(4)) if TOPZ - (zs[i] - 0.1) < BACK else add.difference(PI.buffer(0.05))   # в спинке — только у окна камеры (её бортик)
    SL[i] = SL[i].union(add).buffer(0)
# доска: 6 клеток в ширину, от низа до камеры
bx0, bx1 = PLo.bounds[0] + 0.3, PLo.bounds[2] - 0.3
CELL = (bx1 - bx0) / 6
by0, by1 = (PLo.bounds[1] + 0.3, cb[1]) if up == 1 else (cb[3], PLo.bounds[3] - 0.3)
NR = int((by1 - by0) / CELL); by0 = (by0 + by1) / 2 - NR * CELL / 2
WHITE = []; DOMES = []
for r in range(NR):
    for c in range(6):
        x0 = bx0 + c * CELL; y0 = by0 + r * CELL
        cell = box(x0 + 0.5, y0 + 0.5, x0 + CELL - 0.5, y0 + CELL - 0.5)
        if (r + c) % 2 == 0: WHITE.append(cell)
        else: DOMES.append((x0 + CELL / 2, y0 + CELL / 2))
WHITE = unary_union(WHITE)
BOARD = box(bx0, by0, bx0 + 6 * CELL, by0 + NR * CELL)
GRID = [box(bx0 + c * CELL, by0 + r * CELL, bx0 + (c + 1) * CELL, by0 + (r + 1) * CELL) for r in range(NR) for c in range(6)]
def cellwise(reg):                     # заливка по клеткам: нить не прыгает через чужой цвет -> почти без подъёмов
    rest = reg.difference(BOARD); out = [reg.intersection(g) for g in GRID]
    if not rest.is_empty:
        x0, y0, x1, y1 = rest.bounds; n = 0
        for yy in [y0 + j * CELL for j in range(int((y1 - y0) / CELL) + 1)]:
            xs = [x0 + i * CELL for i in range(int((x1 - x0) / CELL) + 1)]
            for xx in (xs if n % 2 == 0 else xs[::-1]): out.append(rest.intersection(box(xx, yy, xx + CELL, yy + CELL)))
            n += 1
    return [q for g in out for q in geoms(g) if q.geom_type == 'Polygon' and q.area > 0.05]
RD = CELL / 2 - 0.9; HD = 2.6; RS = (RD * RD + HD * HD) / (2 * HD)        # купол: основание Ø, высота 2,6 мм, стенка 2 нити TPU
print('клетка %.1f мм, рядов %d, куполов %d (Ø%.1f×%.1f)' % (CELL, NR, len(DOMES), 2 * RD, HD))
DOT = unary_union([Point(x, y).buffer(0.7, 12) for x, y in DOMES])   # «гвоздики» TPU сквозь паутинку
c0x, c0y = PI.centroid.x, PI.centroid.y
STRAIGHT = unary_union([box(c0x - 60, c0y - (CL / 2 - CR - 3), c0x + 60, c0y + (CL / 2 - CR - 3)),
                        box(c0x - (CW / 2 - CR - 3), c0y - 100, c0x + (CW / 2 - CR - 3), c0y + 100)])   # полосы по прямым бортам и торцам, углы TPU
_cb = cam.bounds
CAMC = box(_cb[0] - 14, _cb[1] - 14, _cb[2] + 14, _cb[3] + 14)       # у угла камеры полосы нет
IW = None; _p = Polygon()
for j, Sj in enumerate(SL):
    Nj = Sj.difference(_p.buffer(0.35)).buffer(-0.3).buffer(0.3) if not _p.is_empty else Polygon()
    if Nj.area > 500: IW = j; break
    _p = Sj
SUPF = Nj
for j in range(IW): SUPF = SUPF.difference(SL[j].buffer(1.0))        # колонна не касается борта ни на какой высоте
SUPF = max(geoms(SUPF.buffer(-0.5).buffer(0.5)), key=lambda p: p.area)
print('опора: слои 0..%d, площадь %.0f мм², паутинка на слое %d' % (IW - 2, SUPF.area, IW))
RIBS = []                                                            # опора — тонкие волнистые рёбра через 12 мм, паутинка от них в обе стороны
_x0, _y0, _x1, _y1 = SUPF.bounds; _n = int((_x1 - _x0 - 4) / 12) + 2; _st = (_x1 - _x0 - 4) / max(1, _n - 1)
for _j in range(_n):
    _x = _x0 + 2 + _j * _st
    _zz = LineString([(_x + (0.9 if (q % 2) else -0.9), _y0 + q * 4.0) for q in range(int((_y1 - _y0) / 4) + 2)])
    for g in geoms(_zz.intersection(SUPF.buffer(-0.6))):
        if g.geom_type == 'LineString' and g.length > 3: RIBS.append(list(g.coords) if _j % 2 == 0 else list(g.coords)[::-1])
RIBTOP = unary_union([LineString(r).buffer(0.25) for r in RIBS])
def support(i, z, k):
    tool(WB, z)
    for r in RIBS: path(r, z, 1200 if i == 0 else 3600, k)
CURS = None
prev = Polygon(); webreg = Polygon(); wl = 0; L = 0
for i, z in enumerate(zs):
    h = 0.25 if i == 0 else 0.2; zo = TOPZ - (z - h / 2)
    if i > 0 and TW.get(o.L, 0) < 5: tower(zs[i - 1], 5 - TW.get(o.L, 0))   # башня каждый слой сплошная (5 колец)
    o.layer(z); k = K(W, h) * (1.1 if i == 0 else 1.0)
    fT = 900 if i == 0 else 2100; fTi = 900 if i == 0 else 2400; fP = 900 if i == 0 else 3600
    if i == 1: o.b.append("M106 S110")
    S = SL[i]; CURS = S
    N = S.difference(prev.buffer(0.35)).buffer(-0.3).buffer(0.3) if not prev.is_empty else Polygon()
    if N.area > 500 and wl == 0: webreg = N; wl = 1
    if wl == 1:                                                       # 1-й слой спинки: края TPU, над полостью — паутинка PETG
        tool(TP, z); concentric(S.difference(webreg), z, fT, k)
        o.b.append("M106 S255")
        tool(WB, z); CURS = None
        web(webreg, prev.union(RIBTOP), z, k)                               # от борта и от рёбер опоры — одной нитью (как на тесте)
        o.b.append("M106 S110"); CURS = S
        wl = 2; prev = S; L += 1; continue
    if wl in (2, 3):                                                  # 2-3-й слои: крест PETG, в нём дырочки — их заполняет TPU
        tool(TP, z); concentric(S.difference(webreg), z, fT, k)
        for d in geoms(DOT): rings(d.buffer(-0.2), z, 900, k)
        ang2 = math.pi / 2 if wl == 2 else 0.0                       # 2 слоя креста, плотно (шаг 0,45)
        tool(GL, z); lines(webreg.intersection(WHITE), z, ang2, 2700, k, step=0.45)
        tool(WB, z); lines(webreg.difference(WHITE).difference(DOT.buffer(0.25)), z, ang2, 2700, k, step=0.45)
        wl = wl + 1 if wl == 2 else 4; prev = S; L += 1; continue
    if wl == 4:                                                       # шахматка насквозь до верха спинки
        Wt = S.intersection(WHITE).buffer(0); Tg = S.difference(WHITE.buffer(0.02)).buffer(0)
        ang = math.pi / 4 * (1 if L % 2 else -1)
        for t in ([o.tool, GL if o.tool == TP else TP] if o.tool in (GL, TP) else [TP, GL]):
            if t == GL and Wt.area > 0.2:
                tool(GL, z); CURS = Wt.buffer(0.2); rings(Wt.buffer(-0.22, join_style=2), z, fP, K(0.45, h)); [lines(q, z, ang, 3600, k) for q in cellwise(Wt.buffer(-0.5, join_style=2))]
            if t == TP and Tg.area > 0.2:
                top = i >= len(zs) - 2                                # верх чёрного — мелко и медленно, гладко
                tool(TP, z); CURS = Tg.buffer(0.2); rings(Tg.buffer(-0.25, join_style=1), z, fT, k)
                [lines(q, z, -ang, 1500 if top else fTi, k * (0.95 if top else 1), step=0.4 if top else W) for q in cellwise(Tg.buffer(-0.6, join_style=1))]
        CURS = S
        prev = S; L += 1; continue
    ST = Polygon()
    if 4.0 <= zo <= 7.6:                                              # полоса светом по середине борта (и на торцах), замком в TPU
        O = Polygon(max(geoms(S.buffer(30, join_style=1).buffer(-30, join_style=1)), key=lambda p: p.area).exterior)
        dep = 1.0 if L % 2 else 0.5
        ST = S.difference(O.buffer(-dep, join_style=1)).intersection(STRAIGHT).difference(CAMC).buffer(0)
    core = S.difference(ST).buffer(0)
    seq = [TP, GL] if o.tool != GL else [GL, TP]
    if i <= IW - 2: seq = ([WB] + seq) if o.tool == WB else (seq + [WB])   # опора — с тем же соплом, что было, или в конце слоя
    for t in seq:
        if t == WB: CURS = SUPF.buffer(0.3); support(i, z, k); CURS = S; continue
        if t == GL and ST.area > 0.3:
            tool(GL, z)
            for p in geoms(ST):
                if p.geom_type != 'Polygon' or p.area < 0.3: continue
                q = p.buffer(-0.22, join_style=1)
                path((q.exterior.coords if (not q.is_empty and q.geom_type == 'Polygon') else p.exterior.coords), z, fP, K(0.45, h))
        if t == TP: tool(TP, z); concentric(core, z, fT, k)
    prev = S; L += 1                                                  # губка и борта — TPU
ztop = zs[-1]; z = ztop                                               # купола над спинкой
while True:
    z = round(z + 0.2, 3); t_ = z - ztop
    if t_ > HD - 0.05: break
    r = math.sqrt(max(0, RS * RS - (t_ + RS - HD) ** 2))
    o.layer(z); tool(TP, z); CURS = Polygon()                    # между куполами — всегда с отводом
    for x, y in DOMES:
        P = Point(x, y).buffer(r, 48)
        if r > 1.6: rings(P.buffer(-0.25), z, 900, K(W, 0.2)); rings(P.buffer(-0.68), z, 900, K(W, 0.2))
        else: concentric(P, z, 600, K(W, 0.2))                       # макушка закрывается
o.et[o.tool] += o.e - o.e0
t = int(o.t + 240); kk = math.pi * (FIL / 2) ** 2 / 1000 * 1.24; g = (o.e + 6 * o.ch) * kk
gs = ",".join("%.2f" % (e * kk) for e in o.et)
head_ = HEAD.replace(";C5MODE:slow", ";C5MODE:normal").replace("M140 S85", "M140 S55").replace("M190 S85", "M190 S55").replace("star weave (vaza kally)", "Pova 6 case 73x164: checkers glow + TPU pop domes")
out = D + "/Pova6_v5_TPU_prozr_svet.gcode"
with open(out, "w") as fh:
    fh.write(head_.format(hms="%dh %dm %ds" % (t // 3600, t % 3600 // 60, t % 60), slot="1,2,3", t=1).replace("M109 S236 T1", "M109 S230 T1").replace("M104 S236 T1", "M104 S230 T1"))
    fh.write("M104 S225 T0\nM104 S225 T3\n")
    fh.write("\n".join(o.b) + "\n"); fh.write(TAIL.format(t=o.tool, g=gs, gt=g).replace("PETG;PETG;PETG;PETG", "PETG;TPU;PETG;PETG"))
print("%s: %d ч %d мин, %.1f г (%s), слоёв %d, смен %d" % (out, t // 3600, t % 3600 // 60, g, gs, o.L, o.ch))
