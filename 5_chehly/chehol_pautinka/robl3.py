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
TEMP = {0: 240, 1: 230, 2: 240, 3: 240}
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

o = Out(); o.tool = 0; o.tool0 = 0; o.ch = 0; o.et = [0.0] * 4; o.e0 = 0.0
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
def rings(g, z, f, k):
    for p in geoms(g):
        if p.geom_type != 'Polygon': continue
        path(p.exterior.coords, z, f, k)
        for h in p.interiors: path(h.coords, z, f, k)
def concentric(reg, z, f, k):
    d = W / 2
    while True:
        g = reg.buffer(-d, join_style=1)
        if g.is_empty or g.area < 0.3: break
        rings(g, z, f, k); d += W * 0.95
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
def web(N, P, z, k):
    """паутинка: фронт от опоры P внутрь области N, шаг 0,4 — каждая нить наполовину на предыдущей"""
    d = 0.25
    while d < 60:
        G = P.buffer(d, join_style=1)
        if N.difference(G.buffer(0.2)).area < 0.3: break
        f = 360 if d < 4 else (480 if d < 10 else 720)
        cut = G.boundary.intersection(N)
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
img = Image.open(D + '/korona_shahmaty.jpg').convert('RGB')
asp = img.size[0] / img.size[1]
ih = yt - yb; iw = ih * asp
if iw > xr - xl: iw = xr - xl; ih = iw / asp
IX0 = (xl + xr) / 2 - iw / 2; IY0 = (yb + yt) / 2 - ih / 2
PX = 0.2
H = np.array(img.convert('HSV')).astype(float); hue = H[..., 0] * 360 / 255; sat = H[..., 1] / 255; val = H[..., 2] / 255
cls = np.full(hue.shape, TPU)                                         # тёмное — чёрный TPU
lit = (val > 0.62) & (sat < 0.45)                                   # светящийся белый на фото — светлое и бледное; тёмный чехол — TPU
cls[lit] = YEL          # жёлтое, золото и блики
pass                               # крест над короной убран (там жёлтый конь)
QW, QH = max(1, int(iw / PX)), max(1, int(ih / PX))
ys = np.linspace(0, cls.shape[0], QH + 1).astype(int); xs = np.linspace(0, cls.shape[1], QW + 1).astype(int)
QA = np.zeros((QH, QW), int)
for j in range(QH):                                                   # клетка 0,35 мм — по большинству пикселей
    blk = cls[ys[j]:ys[j + 1]]
    for i in range(QW):
        QA[j, i] = np.bincount(blk[:, xs[i]:xs[i + 1]].ravel(), minlength=4).argmax()
QA = np.array(Image.fromarray(QA.astype(np.uint8)).filter(ImageFilter.ModeFilter(5)))
def regions():                                                        # растр -> гладкие контуры каждого цвета
    out = {}
    for t in (YEL, TPU, GREEN, RED):
        bx = []
        for j in range(QH):
            row = QA[j] == t; i = 0
            y1 = IY0 + (QH - j) * PX if up == 1 else IY0 + (j + 1) * PX
            while i < QW:
                if row[i]:
                    i0 = i
                    while i < QW and row[i]: i += 1
                    xa, xb = (IX0 + i0 * PX, IX0 + i * PX) if up == 1 else (IX0 + iw - i * PX, IX0 + iw - i0 * PX)
                    bx.append(box(xa, y1 - PX, xb, y1))
                else: i += 1
        out[t] = unary_union(bx).buffer(0.1, join_style=1).buffer(-0.1, join_style=1).simplify(0.06) if bx else Polygon()
    return out
REG = None
IMG = box(IX0, IY0, IX0 + iw, IY0 + ih)
def pix(x, y):
    u = int((x - IX0) / PX); v = int((y - IY0) / PX)
    v = QH - 1 - v if up == 1 else v
    if up == -1: u = QW - 1 - u
    if 0 <= u < QW and 0 <= v < QH: return int(QA[v, u])
    return GREEN
print('картинка %.1f × %.1f мм, полость %.1f × %.1f' % (iw, ih, PI.bounds[2] - PI.bounds[0], PI.bounds[3] - PI.bounds[1]))
from shapely import affinity
MX = lambda g: affinity.scale(g, -1, 1, origin=(128, 128))           # спиной вниз: зеркало по X (иначе вышел бы зеркальный чехол)
BACK = 1.7                                                            # толщина спинки (до полости)
zs = [0.25]
while zs[-1] + 0.2 <= TOPZ + 0.06: zs.append(round(zs[-1] + 0.2, 3))
REG = regions(); print('контуры готовы')
WHITE = MX(unary_union([REG[YEL], REG[RED]]).intersection(IMG)).buffer(0)
WHITE = WHITE.buffer(-0.45, join_style=1).buffer(0.45, join_style=1)          # без мелкой крошки: её не напечатать, а в TPU оставались бы дырки    # светлое картинки — белый PETG на всю толщину спинки
# v3: вместо картинки — чешуя из модели Tecno_Pova_6_02_scales_fixed.3mf (3-я часть, 64×101×1,4), белым PETG на всю толщину спинки
_sm = trimesh.load(D + '/Tecno_Pova_6_02_scales_fixed.3mf').dump()[2]
_sc = sec(_sm, 0.7)
WHITE = affinity.affine_transform(_sc, [SC[0], 0, 0, SC[1], 128 - 128 * SC[0], 128 - 128 * SC[1]]).buffer(0)
print('чешуя %.1f × %.1f мм, белого %.0f мм²' % (WHITE.bounds[2] - WHITE.bounds[0], WHITE.bounds[3] - WHITE.bounds[1], WHITE.area))
SL = []
for i, z in enumerate(zs):
    h = 0.25 if i == 0 else 0.2; zo = z - h / 2
    S = unary_union([sec(m, TOPZ - zo) for m in shell]).buffer(0)
    if 1.7 <= zo <= 9.5: S = S.difference(PI).buffer(0)
    SL.append(MX(S))
PIm = MX(PI)
for i in range(len(SL) - 2, -1, -1):                                  # верх вырезов в борту — скосом 45° (сверху вниз), только в теле борта
    zo = zs[i] - 0.1
    if zo < BACK or SL[i].is_empty: continue
    Oi = Polygon(max(geoms(SL[i].buffer(30, join_style=1).buffer(-30, join_style=1)), key=lambda p: p.area).exterior)
    add = SL[i + 1].buffer(-0.2, join_style=2).intersection(Oi)
    if zo < 8.3: add = add.difference(PIm.buffer(0.05))             # губка к экрану: снизу скос 45° (полость сужается только у самого края)
    SL[i] = SL[i].union(add).buffer(0)
c0x, c0y = PIm.centroid.x, PIm.centroid.y
STRAIGHT = unary_union([box(c0x - 60, c0y - (CL / 2 - CR - 3), c0x + 60, c0y + (CL / 2 - CR - 3)),
                        box(c0x - (CW / 2 - CR - 3), c0y - 100, c0x + (CW / 2 - CR - 3), c0y + 100)])   # полосы — по прямым бортам, углы TPU (гнутся)
L = 0
for i, z in enumerate(zs):
    h = 0.25 if i == 0 else 0.2; zo = z - h / 2                       # 0 — наружная сторона спинки (на столе)
    o.layer(z); k = K(W, h) * (1.1 if i == 0 else 1.0)
    fT = 900 if i == 0 else 1300; fP = 900 if i == 0 else 1500
    if i == 1: o.b.append("M106 S110")
    S = SL[i]; CURS = S
    if S.is_empty: continue
    if zo < BACK:                                                     # спинка: чешуя белым насквозь, остальное TPU
        Wt = S.intersection(WHITE.buffer(-0.05)).buffer(0); Tg = S.difference(WHITE).buffer(0)
        ang = math.pi / 4 * (1 if L % 2 else -1)
        order = [o.tool, 1 - o.tool] if o.tool in (0, 1) else [0, 1]
        for t in order:
            if t == 0 and Wt.area > 0.2:
                tool(0, z); rings(Wt.buffer(-0.2, join_style=1), z, fP, K(0.4, h)); lines(Wt.buffer(-0.45, join_style=1), z, ang, fP, k)
            if t == 1 and Tg.area > 0.2:
                tool(1, z); rings(Tg.buffer(-0.25, join_style=1), z, fT, k); lines(Tg.buffer(-0.6, join_style=1), z, -ang, fT, k)
        L += 1; continue
    O = Polygon(max(geoms(S.buffer(30, join_style=1).buffer(-30, join_style=1)), key=lambda p: p.area).exterior)
    ST = Polygon()
    if 4.0 <= zo <= 7.6:                                              # полоса белым: снаружи 0,5 мм, через слой зубец 1,0 мм вглубь (замок с TPU)
        dep = 1.0 if L % 2 else 0.5
        ST = S.difference(O.buffer(-dep, join_style=1)).intersection(STRAIGHT).buffer(0)
    core = S.difference(ST).buffer(0)
    order = [o.tool, 1 - o.tool]
    for t in order:
        if t == 0 and ST.area > 0.3:
            tool(0, z)
            for p in geoms(ST):
                if p.geom_type == 'Polygon' and p.area > 0.3: path(p.buffer(-0.22, join_style=1).exterior.coords if not p.buffer(-0.22, join_style=1).is_empty and p.buffer(-0.22, join_style=1).geom_type == 'Polygon' else p.exterior.coords, z, fP, K(0.45, h))
        if t == 1: tool(1, z); concentric(core, z, fT, k)
    L += 1
o.et[o.tool] += o.e - o.e0
t = int(o.t + 240); kk = math.pi * (FIL / 2) ** 2 / 1000 * 1.24; g = (o.e + 6 * o.ch) * kk
gs = ",".join("%.2f" % (e * kk) for e in o.et)
head = HEAD.replace("M140 S85", "M140 S55").replace("M190 S85", "M190 S55").replace("star weave (vaza kally)", "Pova 6 case 73x164 back-down: TPU + glow PETG")
out = D + "/Pova6_v3_cheshuya_spinoi_vniz_TPU_PETGsvet.gcode"
with open(out, "w") as fh:
    fh.write(head.format(hms="%dh %dm %ds" % (t // 3600, t % 3600 // 60, t % 60), slot="1,2", t=o.tool0))
    fh.write("M104 S200 T%d\n" % (1 - o.tool0))
    fh.write("\n".join(o.b) + "\n"); fh.write(TAIL.format(t=o.tool, g=gs, gt=g).replace("PETG;PETG;PETG;PETG", "PETG;TPU;PETG;PETG"))
print("%s: %d ч %d мин, %.1f г (%s), слоёв %d, смен %d" % (out, t // 3600, t % 3600 // 60, g, gs, o.L, o.ch))
