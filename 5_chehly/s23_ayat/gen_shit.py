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
import art
GLOW, TPU, CLEAR = 0, 1, 2                      # слот 1 — светящийся PETG, 2 — белый TPU, 3 — прозрачный PETG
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

# рисунок «щит» с фото владельца: белое = TPU, серое = светящийся PETG, чёрное = прозрачный PETG
from PIL import Image
from scipy import ndimage
IM = np.asarray(Image.open(D + '/src_shit.jpg').convert('L')).astype(float)
U0, U1, V0, V1 = 179, 679, 76, 1077                    # чехол на фото, пиксели
_o = unary_union([sec(m, 6.0) for m in shell]).buffer(0)   # контур чехла в середине высоты
BX0, BY0, BX1, BY1 = _o.bounds
UP = 4                                                   # рисуем в 4 раза мельче пикселя фото
def topoly(mask):
    g = Polygon()
    for c in skm.find_contours(np.pad(mask, 1).astype(float), 0.5):
        if len(c) < 4: continue
        pts = []
        for v, u in c:
            u = (u - 1) / UP; v = (v - 1) / UP
            pts.append((BX1 - u / (U1 - U0) * (BX1 - BX0), BY1 - v / (V1 - V0) * (BY1 - BY0)))   # стол: зеркально по x
        g = g.symmetric_difference(Polygon(pts).buffer(0))
    return g.buffer(0)
from PIL import ImageDraw, ImageFont
A = ndimage.gaussian_filter(IM[V0:V1, U0:U1], 0.7)
A = ndimage.zoom(A, UP, order=1)
blk = A < 110
gry = (A >= 135) & (A < 212)
# соты щита: надписи с фото размыты — вычищаем и пишем шрифтом
PXMM = (U1 - U0) * UP / (BX1 - BX0)                     # пикселей на мм
HC = (430 - U0, 670 - V0); HD = 118.0                    # соты правильные: шаг 118, ряды через 102                    # центр щита и шаг сот, пиксели фото
CELLS = [((0, 0), ["الله", "لا إله إلا هو"]),
         ((-0.5, -0.866), ["الحي", "القيوم"]), ((0.5, -0.866), ["لا تأخذه", "سنة ولا نوم"]),
         ((-1, 0), ["له ما في", "السماوات"]), ((1, 0), ["وما في", "الأرض"]),
         ((-0.5, 0.866), ["ولا يؤوده", "حفظهما"]), ((0.5, 0.866), ["وهو العلي", "العظيم"])]
FNT = D + '/Amiri-Bold.ttf'
yy, xx = np.mgrid[0:A.shape[0], 0:A.shape[1]]
def hexmask(cx, cy, ap):                                 # шестиугольник «остриём вверх», ap — до боковой грани
    dx = np.abs(xx - cx); dy = np.abs(yy - cy)
    return (dx <= ap) & (dx * 0.5 + dy * 0.866 <= ap)
TXT = np.zeros_like(blk); FR = np.zeros_like(blk); CLN = np.zeros_like(blk)
for (i, j), lines in CELLS:                              # старые рамки и надписи стираем (с запасом по высоте)
    cx = (HC[0] + i * HD) * UP; cy = (HC[1] + j * HD) * UP
    CLN |= hexmask(cx, cy, 64 * UP) | hexmask(cx, cy - 12 * UP * np.sign(j), 58 * UP)
for (i, j), lines in CELLS:                              # новые рамки сот — ровные, 1,2 мм
    cx = (HC[0] + i * HD) * UP; cy = (HC[1] + j * HD) * UP
    FR |= hexmask(cx, cy, (HD / 2 + 3.8) * UP) & ~hexmask(cx, cy, (HD / 2 - 3.8) * UP)
gry &= ~CLN; blk |= CLN
for (i, j), lines in CELLS:
    cx = (HC[0] + i * HD) * UP; cy = (HC[1] + j * HD) * UP
    TW = 14.6 * PXMM; TH = 12.0 * PXMM                       # поле текста — во всю соту, с зазором до рамки
    wt = [2.2, 1.0] if i == 0 and j == 0 else [1.0] * len(lines)    # в центре «الله» крупно
    lh = TH / len(lines) * 0.92
    ims = []
    for t, w8 in zip(lines, wt):
        f = ImageFont.truetype(FNT, int(lh * 0.95 * w8 * len(lines) / sum(wt)), layout_engine=ImageFont.Layout.RAQM)
        bb = f.getbbox(t, direction='rtl'); im = Image.new('L', (bb[2] - bb[0] + 4, bb[3] - bb[1] + 4), 0)
        ImageDraw.Draw(im).text((2 - bb[0], 2 - bb[1]), t, font=f, fill=255, direction='rtl')
        ims.append(im)
    scs = [min(1.0, TW * 0.92 / im.size[0]) for im in ims]
    hh = sum(im.size[1] * c for im, c in zip(ims, scs)) + (len(ims) - 1) * lh * 0.12
    y = cy - hh / 2
    for im, sc in zip(ims, scs):
        w_ = max(1, int(im.size[0] * sc)); h_ = max(1, int(im.size[1] * sc)); im = im.resize((w_, h_))
        x0 = int(cx - w_ / 2); y0 = int(y)
        TXT[y0:y0 + h_, x0:x0 + w_] |= np.asarray(im) > 110
        y += h_ + lh * 0.12
TXT = ndimage.binary_dilation(TXT, iterations=int(0.18 * PXMM))      # штрих не тоньше ~0,8 мм
print("надпись касается рамки, пикс:", int((ndimage.binary_dilation(TXT, iterations=int(0.4 * PXMM)) & FR).sum()))
gry |= TXT | FR; blk &= ~(TXT | FR)
gry = ndimage.binary_opening(gry, iterations=2)
lab, n = ndimage.label(gry); ar = ndimage.sum(gry, lab, range(1, n + 1))
small = np.isin(lab, 1 + np.where(ar < 2.5 * PXMM ** 2)[0]) & ~TXT & ~FR   # обрывки старых надписей
gry &= ~small; blk |= small & (A < 160)
G = topoly(gry).simplify(0.03)
C = topoly(blk).difference(G).buffer(-0.1).buffer(0.1).simplify(0.03)
G = unary_union([p for p in geoms(G) if p.area > 0.4]); C = unary_union([p for p in geoms(C) if p.area > 0.6])
# щит целиком перерисовываем ровно: с фото берём только силуэт и окошки
A0 = ndimage.gaussian_filter(IM[V0:V1, U0:U1], 0.7)
yy0, xx0 = np.mgrid[0:A0.shape[0], 0:A0.shape[1]]
disk = (np.hypot(*np.mgrid[-7:8, -7:8]) <= 7)
nw = ndimage.binary_opening(A0 < 222, structure=disk)                  # без тонких линий сот фона
lab, n = ndimage.label(nw); big = np.argmax(ndimage.sum(nw, lab, range(1, n + 1))) + 1
sil = ndimage.binary_fill_holes(ndimage.binary_closing(lab == big, structure=disk))
win = ndimage.binary_opening((A0 >= 222) & sil, structure=disk[3:12, 3:12])
UPs = UP; UP = 1
Ps = topoly(sil).buffer(0.6, join_style=1).buffer(-0.6, join_style=1).simplify(0.05)
Ps = max(geoms(Ps), key=lambda p: p.area)
Ws = unary_union([p.convex_hull for p in geoms(topoly(win)) if p.area > 4.0])
UP = UPs
band = lambda a, b: Ps.buffer(-a, join_style=2).difference(Ps.buffer(-b, join_style=2))
SG = unary_union([band(0, 1.3), band(3.0, 4.1), Ws.buffer(1.0, join_style=2).difference(Ws)])   # свет: кант щита, вторая полоса, рамки окошек
SC = Ps.buffer(-4.1, join_style=2)
HONEY = topoly(FR | TXT).simplify(0.03)                                 # соты и надписи
G = unary_union([G.difference(Ps.buffer(0.4, join_style=2)), SG, HONEY.intersection(SC)]).difference(Ws).buffer(0)
C = Ps.difference(G).difference(Ws).buffer(-0.05).buffer(0.05)
G = unary_union([p for p in geoms(G) if p.area > 0.4]); C = unary_union([p for p in geoms(C) if p.area > 0.6])
print('щит %.0f мм², окошек %d' % (Ps.area, len(geoms(Ws))))
from PIL import ImageDraw as _D
def _ras(g):
    out = np.zeros((1650, 800), bool)
    for p in geoms(g):
        im = Image.new('1', (800, 1650), 0); d = _D.Draw(im)
        d.polygon([((BX1 - x) * 10, (BY1 - y) * 10) for x, y in p.exterior.coords], fill=1)
        for r in p.interiors: d.polygon([((BX1 - x) * 10, (BY1 - y) * 10) for x, y in r.coords], fill=0)
        out |= np.asarray(im)
    return out
_v = np.full((1650, 800), 235, np.uint8); _v[_ras(C)] = 30; _v[_ras(G)] = 150
Image.fromarray(_v).save(D + '/mask_shit.png')
print('свет %.0f мм² (%d), прозрачный %.0f мм² (%d)' % (G.area, len(geoms(G)), C.area, len(geoms(C))))

o = Out(); o.tool = GLOW; o.ch = 0; o.et = [0.0] * 4; o.e0 = 0.0
def tool(t, z):
    if t == o.tool: return
    o.et[o.tool] += o.e - o.e0; o.e0 = o.e
    n = o.ch; px = 22 + (n % 7) * 5.5; py = 10 + (n // 7 % 5) * 5.5        # сброс спереди, X≥20: головка 3 левее не достаёт
    o.b.append('G1 E-2 F1800\nG1 Z%.3f F1500\nM104 S%d T%d\nT%d\nM109 S%d T%d' % (z + 3, 180 if o.tool == TPU else 190, o.tool, t, TEMP[t], t))
    o.b.append('G0 X%.3f Y%.3f F9000\nG1 E3.5 F%d\nG1 E2.5 F300\nG4 P500\nG1 E-1.2 F2400\nG0 X%.3f Y%.3f F12000\nG0 X%.3f Y%.3f F12000' %
               (px, py, 400 if t == TPU else 1200, px + 4, py, px - 2, py))
    o.b.append('G1 E1.1 F1800'); o.t += 40; o.x, o.y, o.z = px - 2, py, z + 3; o.tool = t; o.ch += 1
    if TOWER_ON[0]: tower(z, 4)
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
        TOW[0] = 0; TOWER_ON[0] = True; TOWER_ON[1] = h
        tool(TPU, z); fill(S, z, 900, k, ang); tower(z, 13); TOWER_ON[0] = False
    elif S.area > 3000:                                                 # спинка
        inner = S.buffer(-2.0, join_style=1)                            # край чехла — всегда TPU
        gl = G.intersection(S.buffer(-3.0, join_style=1)).buffer(0)
        cl = C.intersection(inner).difference(gl.buffer(0.05)).buffer(0)
        tp = S.difference(unary_union([gl, cl]).buffer(0.05)).buffer(0)
        jobs = {TPU: lambda: fill(tp, z, 900 if slow else 1500, k, ang),
                CLEAR: (lambda: fill(cl, z, 900 if slow else 3000, k, ang)) if not cl.is_empty else None,
                GLOW: (lambda: glow_fill(gl, z, slow, k, ang)) if not gl.is_empty else None}
        order = [GLOW, CLEAR, TPU]   # буквы всегда раньше прозрачного — края чёткие
        order = [t for t in order if jobs[t]]
        TOW[0] = 0; TOWER_ON[0] = True; TOWER_ON[1] = h
        for t in order: tool(t, z); jobs[t]()
        tower(z, 13); TOWER_ON[0] = False                               # башня — сплошной квадрат каждый слой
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
        tool(TPU, z); concentric(S, z, 1500, k)
    PREV = S
    L += 1
o.et[o.tool] += o.e - o.e0
t = int(o.t + 240); kk = math.pi * (FIL / 2) ** 2 / 1000 * 1.24; g = (o.e + 6 * o.ch) * kk
gs = ",".join("%.2f" % (e * kk) for e in o.et)
head = HEAD.replace(";C5MODE:slow", ";C5MODE:normal").replace("S236", "S250").replace("M140 S85", "M140 S65").replace("M190 S85", "M190 S65").replace("star weave (vaza kally)", "S23 Ultra case: glow shield")
out = D + "/S23_Ultra_shit_svet.gcode"
with open(out, "w") as fh:
    fh.write(head.format(hms="%dh %dm %ds" % (t // 3600, t % 3600 // 60, t % 60), slot="1,2,3", t=GLOW))
    fh.write("\n".join(o.b) + "\n"); fh.write(TAIL.format(t=o.tool, g=gs, gt=g).replace("PETG;PETG;PETG;PETG", "PETG;TPU;PETG;PETG").replace("M140 S0", "M104 S0 T0\nM104 S0 T1\nM104 S0 T2\nM140 S0"))
print("%s: %d ч %d мин, %.1f г (%s), слоёв %d, смен %d" % (out, t // 3600, t % 3600 // 60, g, gs, o.L, o.ch))
