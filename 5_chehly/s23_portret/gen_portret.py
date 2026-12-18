"""Чехол Galaxy S23 Ultra: спинка вниз на столе.
Борта, губки и кромка спинки — белый TPU (слот 2), гнутся. Спинка — прозрачный PETG (слот 3).
В спинке заподлицо светящийся PETG (слот 1): Аят аль-Курси по кругу с каймой-фестонами и «Аллах» справа от камеры.
Светятся только буквы и Аллах — на всю толщину спинки, 250°, 17 мм/с, поток 105 %, обдув 27 %."""
import math, pickle, sys, os, numpy as np, trimesh
from shapely.geometry import Polygon, LineString
from shapely.ops import unary_union
from shapely import affinity
D = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, D + '/../../3_vazy/vaza_kally')
from gen3 import Out, HEAD, TAIL, FIL
import skimage.measure as skm
GLOW, TPU, CLEAR = 0, 1, 2                      # слот 1 — светящийся PETG, 2 — белый TPU (слот 3 не используется)
TEMP = {GLOW: 250, TPU: 225, CLEAR: 245}
W = 0.45
def K(w, h): return w * h / (0.75 * 0.3)
SRC = D + '/../chehol_pautinka'
objs = pickle.load(open(SRC + '/objs.pkl', 'rb'))
M = np.array([[1, 0, 0, 128], [0, 1, 0, 128], [0, 0, 1, 0], [0, 0, 0, 1]], float)
def mesh(V, T):
    m = trimesh.Trimesh(V, T, process=True); m.apply_transform(M); return m
shell = [mesh(*objs['case_shell'][:2]), mesh(*pickle.load(open(SRC + '/fill.pkl', 'rb'))[:2])]
ZT = 11.9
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

# портрет владельца как рисунок: свет = волосы, черты лица, контур кожи, костюм, снежинки; кожа и фон = белый TPU
from PIL import Image
from scipy import ndimage
_o = unary_union([sec(m, 6.0) for m in shell]).buffer(0)
BX0, BY0, BX1, BY1 = _o.bounds
PX = 10.0                                                     # пикселей на мм
CW, CH = int((BX1 - BX0) * PX), int((BY1 - BY0) * PX)
CAN = np.zeros((CH, CW), float)                               # яркость холста (0 — фон)
import portret_mask
src = Image.fromarray(np.where(portret_mask.build(D + '/src_portret.png'), 255, 0).astype(np.uint8))
iw = CW - int(4 * PX); ih = int(src.size[1] * iw / src.size[0])
CAN[CH - int(2 * PX) - ih:CH - int(2 * PX), int(2 * PX):int(2 * PX) + iw] = np.asarray(src.resize((iw, ih), Image.LANCZOS)).astype(float)
flake = src.crop((30, 55, 200, 240))                         # маленькая снежинка с картинки
for xm, ym, sz in ((63, 13, 17), (44, 24, 12), (58, 35, 14), (73, 28, 11), (43, 44, 11), (71, 45, 11)):   # снежинки сверху справа (мм от левого/верхнего края, вид снаружи)
    w = int(sz * PX); fl = np.asarray(flake.resize((w, w), Image.LANCZOS)).astype(float)
    x0 = int(xm * PX - w / 2); y0 = int(ym * PX - w / 2)
    sub = CAN[y0:y0 + w, x0:x0 + w]; CAN[y0:y0 + w, x0:x0 + w] = np.maximum(sub, fl[:sub.shape[0], :sub.shape[1]])
gm = ndimage.binary_opening(CAN > 127, iterations=1)         # свет: волосы, брови, глаза, рот, контур лица, костюм, снежинки
def topoly(mask):
    g = Polygon()
    for c in skm.find_contours(np.pad(mask, 1).astype(float), 0.5):
        if len(c) < 4: continue
        g = g.symmetric_difference(Polygon([(BX1 - (u - 1) / PX, BY1 - (v - 1) / PX) for v, u in c]).buffer(0))
    return g.buffer(0)
G = topoly(gm).simplify(0.03)
G = unary_union([p for p in geoms(G) if p.area > 0.4]); C = Polygon()
_v = np.full((CH, CW), 235, np.uint8); _v[gm] = 120; Image.fromarray(_v).save(D + '/mask_portret.png')
print('свет %.0f мм² (%d частей)' % (G.area, len(geoms(G))))

o = Out(); o.tool = GLOW; o.ch = 0; o.et = [0.0] * 4; o.e0 = 0.0
def tool(t, z):
    if t == o.tool: return
    o.et[o.tool] += o.e - o.e0; o.e0 = o.e
    n = o.ch; px = 238 + (n % 3) * 5; py = 200 - (n // 3 % 8) * 5                 # сброс справа сзади, далеко от чехла
    o.b.append('G1 E-2 F1800\nG1 Z%.3f F1500\nM104 S%d T%d\nT%d\nM109 S%d T%d' % (z + 2, 180 if o.tool == TPU else 190, o.tool, t, TEMP[t], t))
    o.b.append('G0 X%.3f Y%.3f F12000\nG1 E2.0 F%d\nG1 E1.5 F300\nG1 E-0.8 F2400\nG0 X%.3f Y%.3f F12000\nG0 X%.3f Y%.3f F12000' %
               (px, py, 400 if t == TPU else 1200, px - 4, py, px + 2, py))
    o.b.append('G1 E0.8 F1800'); o.t += 25; o.x, o.y, o.z = px + 2, py, z + 2; o.tool = t; o.ch += 1
def tower(z, n):                                  # башня очистки 12×12 мм справа от чехла: квадратные кольца снаружи внутрь
    kk = K(W, TOWER_ON[1])
    for _ in range(n):
        j = TOW[0]
        if j >= 13: break
        d = 0.25 + j * 0.45; TOW[0] += 1
        q = [(TX + d, TY + d), (TX + TS - d, TY + d), (TX + TS - d, TY + TS - d), (TX + d, TY + TS - d), (TX + d, TY + d)]
        path(q, z, 1500, kk * 1.1)
    o.b.append("G1 E-0.8 F2400\nG0 Z%.3f F1500\nG0 X%.3f Y%.3f F9000" % (z + 0.4, TX - 3, TY + TS / 2))   # протирка: съезд с башни наружу
    o.b.append("G1 E0.8 F1800"); o.x, o.y = TX - 3, TY + TS / 2
TX, TY, TS = 62.0, 122.0, 12.0
TOW = [0]; TOWER_ON = [False, 0.2]
def path(coords, z, f, k):
    c = list(coords)
    if len(c) < 2: return
    closed = len(c) > 3 and math.hypot(c[0][0] - c[-1][0], c[0][1] - c[-1][1]) < 0.05
    if closed:                                     # шов не в одном углу: начало кольца сдвигается от слоя к слою
        c = c[:-1]; s0 = int(len(c) * ((o.L * 0.618 + len(c) * 0.13) % 1.0)); c = c[s0:] + c[:s0] + [c[s0]]
    d = math.hypot(c[0][0] - o.x, c[0][1] - o.y)
    if d > 8.0 or (o.tool == TPU and d > 2.0):     # длинный переезд (и любой у TPU): отвод + подъём 0,3 — сопло не задевает капли
        r = 1.0 if o.tool == TPU else 0.8
        o.b.append("G1 E-%.1f F1800\nG0 Z%.3f F1500\nG0 X%.3f Y%.3f F9000\nG0 Z%.3f F1500\nG1 E%.1f F1200" % (r, z + 0.3, c[0][0], c[0][1], z, r))
        o.t += d / 150 + 0.6
    elif d > 2.0:                                  # короткий переезд через буквы: только отвод
        o.b.append("G1 E-0.8 F2400\nG0 X%.3f Y%.3f F9000\nG1 E0.8 F2400" % (c[0][0], c[0][1])); o.t += d / 150 + 0.15
    else:
        o.b.append("G0 X%.3f Y%.3f F9000" % (c[0][0], c[0][1])); o.t += d / 150 + 0.05
    o.x, o.y = c[0][0], c[0][1]
    if closed:                                     # недовод 0,4 мм до начала — без капли на стыке
        tot = sum(math.hypot(c[i + 1][0] - c[i][0], c[i + 1][1] - c[i][1]) for i in range(len(c) - 1)); acc = 0.0
        for i in range(1, len(c)):
            sl = math.hypot(c[i][0] - c[i - 1][0], c[i][1] - c[i - 1][1])
            if acc + sl > tot - 0.4:
                t_ = max(0.0, (tot - 0.4 - acc) / (sl + 1e-9)); x, y = c[i - 1][0] + (c[i][0] - c[i - 1][0]) * t_, c[i - 1][1] + (c[i][1] - c[i - 1][1]) * t_
                o.ex(x, y, z, f, k); break
            o.ex(c[i][0], c[i][1], z, f, k); acc += sl
        (x0, y0), (x1, y1) = c[0], c[1]; Lw = math.hypot(x1 - x0, y1 - y0) + 1e-9; t_ = min(1.0, 1.5 / Lw)
        o.b.append("G1 E-0.6 F1800\nG0 X%.3f Y%.3f F3000\nG1 E0.6 F1200" % (x0 + (x1 - x0) * t_, y0 + (y1 - y0) * t_))   # протирка по уже напечатанному
        o.x, o.y = x0 + (x1 - x0) * t_, y0 + (y1 - y0) * t_
    else:
        for x, y in c[1:]: o.ex(x, y, z, f, k)
def rings(g, z, f, k):
    for p in geoms(g):
        if p.geom_type != 'Polygon': continue
        path(p.exterior.coords, z, f, k)
        for h in p.interiors: path(h.coords, z, f, k)
def concentric(reg, z, f, k, n=99):
    d = W / 2; i = 0
    while i < n:
        g = reg.buffer(-d, join_style=1)
        if g.is_empty or g.area < 0.2: break
        rings(g, z, f, k); d += W * 0.95; i += 1
    return reg.buffer(-d + W / 2, join_style=1)
def lines(reg, z, ang, f, k, step=W):
    if reg.is_empty: return
    ca, sa = math.cos(ang), math.sin(ang); c = reg.centroid; R = 100; t = -R; n = 0
    while t <= R:
        a = (c.x - R * ca - t * sa, c.y - R * sa + t * ca); b = (c.x + R * ca - t * sa, c.y + R * sa + t * ca)
        fr = [list(g.coords) for g in geoms(reg.intersection(LineString([a, b]))) if g.geom_type == 'LineString' and g.length >= 0.4]
        if fr:
            proj = lambda p: (p[0] - a[0]) * ca + (p[1] - a[1]) * sa
            fr = [q if proj(q[0]) <= proj(q[-1]) else q[::-1] for q in fr]; fr.sort(key=lambda q: proj(q[0]))
            if n % 2: fr = [q[::-1] for q in fr[::-1]]
            for p in fr: path(p, z, f, k)
            n += 1
        t += step
def fill(reg, z, f, k, ang):                     # 1 кольцо по краю + нити внутри
    rest = concentric(reg, z, f, k, n=1); lines(rest.buffer(-W * 0.45), z, ang, f, k)

def glow_fill(reg, z, slow, k, ang):            # светящийся PETG: медленно, плотнее (105 %), слабый обдув — без щелей, ярче
    o.b.append("M106 S70")
    kg = K(W, 0.2 if slow else 0.25); rest = concentric(reg, z, 600 if slow else 1000, kg, n=2); lines(rest.buffer(-W * 0.45), z, ang, 600 if slow else 1000, kg)
    o.b.append("M106 S120")
zs = [0.2]                                       # спинка (скруглённый край) — слоями 0,2; борта — 0,25
while zs[-1] + 0.25 <= ZT + 0.05: zs.append(round(zs[-1] + (0.2 if zs[-1] < 1.99 else 0.25), 3))
GLOW_TOP = 99.0                                  # буквы на всю толщину спинки (~1,8 мм) — ярче
from shapely.geometry import box as _bx
W0 = unary_union([sec(m, 10.5) for m in shell]).buffer(0).intersection(_bx(80, 40, 180, 53))   # нижний борт целиком (на 10,5 мм он цельный)
_zc = lambda i: zs[i] - (zs[i] - (zs[i - 1] if i else 0.0)) / 2
BACKI = [i for i in range(len(zs)) if unary_union([sec(m, _zc(i)) for m in shell]).buffer(0).area > 3000]
TPU_BACK = set(BACKI[-1:]); print('слои спинки', BACKI, 'белый TPU сзади:', sorted(TPU_BACK))
L = 0; PREV = Polygon()
for i, z in enumerate(zs):
    h = round(z - (zs[i - 1] if i else 0.0), 3); zc = z - h / 2
    S = unary_union([sec(m, zc) for m in shell]).buffer(0)
    if S.is_empty: continue
    o.layer(z); k = K(W, h) * (1.1 if i == 0 else 1.0); slow = i == 0
    if i == 1: o.b.append("M106 S120")
    ang = math.pi / 4 * (1 if L % 2 else -1)
    if i in TPU_BACK:                                                   # последний слой спинки (со стороны телефона) — сплошной белый TPU за обоими PETG
        tool(TPU, z); fill(S, z, 1800, k, ang)
    elif S.area > 3000:                                                 # спинка
        inner = S.buffer(-2.0, join_style=1)                            # край чехла — всегда TPU
        gl = G.intersection(S.buffer(-3.0, join_style=1)).buffer(0)
        tp = S.difference(gl.buffer(0.05)).buffer(0)
        jobs = {TPU: lambda: fill(tp, z, 900 if slow else 1800, k, ang),
                GLOW: (lambda: glow_fill(gl, z, slow, k, ang)) if not gl.is_empty else None}
        order = [o.tool, TPU if o.tool == GLOW else GLOW]              # чередуем: слой начинается тем, чем кончился прошлый — 1 смена на слой
        order = [t for t in order if jobs[t]]
        for t in order: tool(t, z); jobs[t]()
    else:                                                               # борта и губки — TPU целиком
        if not o.__dict__.get('bed_low'): o.b.append("M140 S50 ; спинка готова: дальше только TPU — стол 50, TPU не плывёт"); o.bed_low = True
        if 4.0 < zc < 10.2:                                             # вырезы под кнопки в правом борту — закрыть TPU (кнопки жмутся через TPU)
            from shapely.geometry import box
            for y0, y1, ya in ((9.0, 24.5, 6.5), (29.5, 54.5, 57.0)):
                ref = S.intersection(box(128 + 36, 128 + ya - 0.5, 128 + 42, 128 + ya + 0.5))
                if not ref.is_empty:
                    xa, _, xb, _ = ref.bounds; S = S.union(box(xa, 128 + y0, xb, 128 + y1)).buffer(0)
        if zc > 7.4:                                                    # низ: отверстия (зарядка, динамик) закрываем аркой — губка сверху цельная
            from shapely.geometry import box
            d = 0.5 * (zc - 7.4) / 0.25
            holes = [hb for hb in geoms(W0.difference(S)) if hb.area > 0.3]
            keep = [box(hb.bounds[0] + d, 0, hb.bounds[2] - d, 400) for hb in holes if hb.bounds[2] - hb.bounds[0] > 2 * d + 0.8]
            S = S.union(W0.difference(unary_union(keep)) if keep else W0).buffer(0)
        if not PREV.is_empty: S = S.intersection(unary_union([PREV.buffer(0.35, join_style=1), W0.intersection(PREV.buffer(0.55, join_style=1))])).buffer(0)   # губка растёт внутрь не больше 0,35 мм за слой — без провисания
        tool(TPU, z); concentric(S, z, 1800, k)
    PREV = S
    L += 1
o.et[o.tool] += o.e - o.e0
t = int(o.t + 240); kk = math.pi * (FIL / 2) ** 2 / 1000 * 1.24; g = (o.e + 6 * o.ch) * kk
gs = ",".join("%.2f" % (e * kk) for e in o.et)
head = HEAD.replace(";C5MODE:slow", ";C5MODE:normal").replace("S236", "S250").replace("M140 S85", "M140 S65").replace("M190 S85", "M190 S65").replace("star weave (vaza kally)", "S23 Ultra case: glow portrait")
out = D + "/S23_Ultra_portret_svet.gcode"
with open(out, "w") as fh:
    fh.write(head.format(hms="%dh %dm %ds" % (t // 3600, t % 3600 // 60, t % 60), slot="1,2", t=GLOW))
    fh.write("\n".join(o.b) + "\n"); fh.write(TAIL.format(t=o.tool, g=gs, gt=g).replace("PETG;PETG;PETG;PETG", "PETG;TPU;PETG;PETG").replace("M140 S0", "M104 S0 T0\nM104 S0 T1\nM140 S0"))
print("%s: %d ч %d мин, %.1f г (%s), слоёв %d, смен %d" % (out, t // 3600, t % 3600 // 60, g, gs, o.L, o.ch))
