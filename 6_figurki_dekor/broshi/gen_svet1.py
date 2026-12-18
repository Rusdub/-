"""Пробa: две брошки-барана по фото, бисер и жемчуг каплями на тонкой пластинке.
Слоты: 1 красный Silk (пластинка + красный бисер), 2 золото Silk, 3 жемчужно-белый Silk, 4 чёрный (глаз). PLA 215°."""
import sys, math, numpy as np
from PIL import Image
from scipy import ndimage
sys.path.insert(0, '/home/user/-/6_figurki_dekor/dala')
from common import *
from shapely.geometry import Polygon, Point
from shapely.ops import unary_union
from shapely import affinity
D = __file__.rsplit('/', 1)[0]
HOT = {t: (215, 175) for t in range(4)}; HOT[0] = (250, 190)    # слот 1 — светящийся PETG, только он
H = 0.25; FA = 1 / (math.pi * 0.875 ** 2); PITCH = 2.4; HMM = 52.0
PAL = {0: (170, 255, 170), 1: (200, 160, 70), 2: (235, 235, 230), 3: (20, 15, 15)}   # красный, золото, белый, чёрный

def load(fn, kind):
    im = np.asarray(Image.open(D + '/' + fn).convert('RGB')).astype(float)
    r, g, b = im[..., 0], im[..., 1], im[..., 2]; mx = im.max(2); mn = im.min(2); sat = (mx - mn) / (mx + 1)
    if kind == 'black': m = mx > 70
    else: m = sat > 0.28
    m[im.shape[0] - 40:, :] = False if kind == 'black' else m[im.shape[0] - 40:, :]
    m = ndimage.binary_closing(m, iterations=4); m = ndimage.binary_fill_holes(m)
    lab, n = ndimage.label(m); m = lab == (np.bincount(lab.ravel())[1:].argmax() + 1)
    return im, m

def build(fn, kind, pearls, eye, stone, ox, oy):
    im, m = load(fn, kind)
    for (cx, cy, rx, ry) in pearls:                                     # жемчуг входит в силуэт
        yy, xx = np.ogrid[:m.shape[0], :m.shape[1]]; m |= ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2 <= 1
    m = ndimage.binary_fill_holes(m)
    if kind == 'white':                                                 # светлый фон внутри завитка — дырка
        mx = im.max(2); sat = (mx - im.min(2)) / (mx + 1); hole = (sat < 0.15) & m
        for (cx, cy, rx, ry) in pearls:
            yy, xx = np.ogrid[:m.shape[0], :m.shape[1]]; hole &= ((xx - cx) / (rx + 4)) ** 2 + ((yy - cy) / (ry + 4)) ** 2 > 1
        hole = ndimage.binary_opening(hole, iterations=3); m &= ~hole
    ys, xs = np.nonzero(m); s = HMM / (ys.max() - ys.min())             # мм на пиксель
    import skimage.measure as skm
    cs = skm.find_contours(m.astype(float), 0.5)
    polys = [Polygon([(x * s, -y * s) for y, x in c]).buffer(0) for c in cs if len(c) > 30]
    big = max(polys, key=lambda p: p.area); holes = [p for p in polys if p is not big and big.contains(p.representative_point())]
    P = big.difference(unary_union(holes)) if holes else big
    P = P.simplify(0.15).buffer(0)
    b = P.bounds; P = affinity.translate(P, ox - (b[0] + b[2]) / 2, oy - (b[1] + b[3]) / 2); dx, dy = ox - (b[0] + b[2]) / 2, oy - (b[1] + b[3]) / 2
    tobed = lambda px, py: (px * s + dx, -py * s + dy)
    def color_at(x, y):
        px, py = (x - dx) / s, -(y - dy) / s; rr = PITCH / 2 / s * 0.7
        q = im[max(0, int(py - rr)):int(py + rr) + 1, max(0, int(px - rr)):int(px + rr) + 1].reshape(-1, 3)
        c = np.median(q, 0); mx, mn = c.max(), c.min(); sat = (mx - mn) / (mx + 1)
        if sat < 0.3 and mx > 150: return 2                              # белый
        h = Image.new('RGB', (1, 1), tuple(int(v) for v in c)).convert('HSV').getpixel((0, 0))[0] * 360 / 255
        return 1 if 22 <= h <= 65 and mx > 110 else 0                    # золото / красный
    PE = [(tobed(cx, cy), 2 * max(rx, ry) * s, 2) for cx, cy, rx, ry in pearls]
    if stone: PE.append((tobed(*stone[:2]), 2 * stone[2] * s, 0))
    busy = unary_union([Point(*p).buffer(d / 2 + 0.3) for p, d, _ in PE] + [Point(*tobed(*eye)).buffer(1.5)])
    beads = {0: [], 1: [], 2: [], 3: [tobed(*eye)]}
    ring = P.buffer(-1.25, join_style=1)                                # кайма: золото по контуру
    for g in geoms(ring):
        for rg in [g.exterior] + list(g.interiors):
            n = max(3, int(rg.length / 2.3))
            for i in range(n):
                x, y = rg.interpolate(i * rg.length / n).coords[0]
                if not busy.contains(Point(x, y)): beads[1].append((x, y))
    tiles = {0: [], 2: []}                                              # квадратики (как стразовая цепочка): ряд у каймы
    for g in geoms(P.buffer(-1.25 - 2.35, join_style=2)):
        for rg in [g.exterior] + list(g.interiors):
            n = max(3, int(rg.length / 2.55))
            for i in range(n):
                s0 = i * rg.length / n; x, y = rg.interpolate(s0).coords[0]; x2, y2 = rg.interpolate(s0 + 0.5).coords[0]
                if not busy.buffer(0.8).contains(Point(x, y)): tiles[0].append((x, y, math.atan2(y2 - y, x2 - x)))
    inner = P.buffer(-1.25 - 2.35 - 2.45, join_style=1)
    b = inner.bounds; j = 0; y = b[1]
    while y <= b[3]:
        x = b[0] + (PITCH / 2 if j % 2 else 0)
        while x <= b[2]:
            if inner.contains(Point(x, y)) and not busy.contains(Point(x, y)): beads[color_at(x, y)].append((x, y))
            x += PITCH
        y += PITCH * 0.866; j += 1
    if stone:                                                           # рог: два ряда белого бисера вокруг камня, как на фото
        c = np.array(tobed(*stone[:2])); rs = stone[2] * s
        zone = Point(*c).buffer(rs + 5.2)
        for k in (0, 1, 2): beads[k] = [p for p in beads[k] if not zone.contains(Point(*p))]
        tiles[0] = [p for p in tiles[0] if not zone.buffer(0.5).contains(Point(*p[:2]))]
        n = int(2 * math.pi * (rs + 4.0) / 2.55)                       # белые квадратики по рогу
        for i in range(n):
            a = 2 * math.pi * i / n; p = (c[0] + (rs + 4.0) * math.cos(a), c[1] + (rs + 4.0) * math.sin(a))
            if P.buffer(-1.0).contains(Point(*p)) and not Point(*tobed(*eye)).buffer(2.0).contains(Point(*p)): tiles[2].append((p[0], p[1], a + math.pi / 2))
        for rr, col in ((rs + 1.6, 1),):
            n = int(2 * math.pi * rr / 2.35)
            for i in range(n):
                a = 2 * math.pi * i / n; p = (c[0] + rr * math.cos(a), c[1] + rr * math.sin(a))
                if P.buffer(-1.2).contains(Point(*p)) and not Point(*tobed(*eye)).buffer(1.8).contains(Point(*p)): beads[col].append(p)
    return P, beads, PE, tiles

A = build('src_baran_rog.png', 'black', [], (232, 152), (118, 150, 38), CX - 34, CY)
B = build('src_baran_jemchug.png', 'white',
          [(233, 85, 26, 26), (295, 80, 33, 33), (353, 122, 33, 33), (195, 125, 27, 27), (173, 177, 26, 26), (212, 218, 28, 21)],
          (380, 248), None, CX + 34, CY)
# только левая брошка (A), целиком светящийся PETG (слот 1): пластинка, бусины, глаз, квадратики; правой нет
A[1][0] = A[1][0] + A[1][1] + A[1][2] + A[1][3]; A[1][1] = []; A[1][2] = []; A[1][3] = []
A[3][0] = A[3][0] + A[3][2]; A[3][2] = []
A[2][:] = [(p, d, 0) for p, d, c in A[2]]                           # и камень в завитке
_occ = [Point(x, y).buffer(1.15) for x, y in A[1][0]] + [Point(x, y).buffer(1.2) for x, y, _ in A[3][0]] + [Point(*p).buffer(d / 2 + 0.1) for p, d, _ in A[2]]
_occ = unary_union(_occ); _ins = A[0].buffer(-1.15); _add = []
_b = _ins.bounds; _yy = _b[1]; _r = 0
while _yy <= _b[3]:                                                     # пустоты — сотами бусин 2,3 мм
    _xx = _b[0] + (1.2 if _r % 2 else 0)
    while _xx <= _b[2]:
        q = Point(_xx, _yy)
        if _ins.contains(q) and not _occ.intersects(q.buffer(1.05)): _add.append((_xx, _yy)); _occ = _occ.union(q.buffer(1.15))
        _xx += 2.4
    _yy += 2.08; _r += 1
BD, SD = 2.6, 1.9                                                       # бусины крупнее шага — соседи сплавляются
A[1][0] += _add; print('добавлено бусин в пустоты', len(_add))
_small = []; _ins2 = A[0].buffer(-0.8)
for _yy in np.arange(_b[1] - 1, _b[3] + 1, 0.6):                       # узкие щели — мелкими бусинами 1,6 мм
    for _xx in np.arange(_b[0] - 1, _b[2] + 1, 0.6):
        q = Point(_xx, _yy)
        if _ins2.contains(q) and not _occ.intersects(q.buffer(0.7)): _small.append((_xx, _yy)); _occ = _occ.union(q.buffer(0.8))
print('мелких бусин в щели', len(_small))
_parts = [Point(x, y).buffer(BD / 2 - 0.1) for x, y in A[1][0]] + [Point(x, y).buffer(SD / 2 - 0.1) for x, y in _small] + [Point(*p).buffer(d / 2) for p, d, _ in A[2]]
for x, y, a in A[3][0]:
    ca, sa = math.cos(a), math.sin(a); hw = 1.05
    _parts.append(Polygon([(x + ca * u - sa * v, y + sa * u + ca * v) for u, v in ((-hw, -hw), (hw, -hw), (hw, hw), (-hw, hw))]))
_U = unary_union(_parts); _pc = len(_U.geoms) if hasattr(_U, 'geoms') else 1
print('брошь из кусков:', _pc, [round(g.area, 1) for g in sorted(_U.geoms, key=lambda g: g.area)[:8]] if _pc > 1 else '')

o = newout(0)
def change(to, z):
    if to == o.tool: return
    o.et[o.tool] += o.e - o.e0; o.e0 = o.e
    tool_change(o, o.tool, to, z, CX, CY + 60, HOT); o.tool = to; o.ch += 1
def drop(pts, z, d, vol=0.85):                                          # капля: сопло стоит в растущей капле, отрыв вбок
    e = math.pi / 6 * d ** 3 * vol * FA; up = z + d + 1.0
    pts = sorted(pts, key=lambda p: (round(p[1] / 2.0), p[0] * (1 if round(p[1] / 2.0) % 2 else -1)))
    for x, y in pts:
        o.b.append("G0 Z%.3f F1500\nG0 X%.3f Y%.3f F6000\nG0 Z%.3f F1500" % (up, x, y, z + 0.3))
        o.b.append("G1 E1.2 F1800")
        o.b.append("G1 E%.4f F%.0f" % (e * 0.45, 7.0 / 2.405 * 60 * 0.8))
        o.b.append("G1 Z%.3f E%.4f F%.0f" % (z + 0.42 * d, e * 0.55, max(30, (0.42 * d - 0.3) / (e * 0.55 / (7.0 / 2.405)) * 60)))
        o.b.append("G4 P150\nG1 E-1.2 F3000")
        o.b.append("G1 X%.3f Y%.3f Z%.3f F3000" % (x + 1.0, y, z + 0.42 * d + 1.0))
        o.e += e; o.t += e / 2.405 / 7.0 * 1.2 + 1.2; o.x, o.y = x + 1.0, y
_parts0 = [Point(x, y).buffer(BD / 2) for x, y in A[1][0]] + [Point(x, y).buffer(SD / 2) for x, y in _small] + [Point(*p).buffer(d / 2) for p, d, _ in A[2]]
for x, y, a in A[3][0]:
    ca, sa = math.cos(a), math.sin(a); hw = 1.05
    _parts0.append(Polygon([(x + ca * u - sa * v, y + sa * u + ca * v) for u, v in ((-hw, -hw), (hw, -hw), (hw, hw), (-hw, hw))]))
from shapely.ops import nearest_points
from shapely.geometry import LineString
_U0 = unary_union(_parts0); _pcs = list(_U0.geoms) if hasattr(_U0, 'geoms') else [_U0]
_conn = [_pcs[0]]; _rest = _pcs[1:]; _br = []                          # перемычки по кратчайшему пути (дерево), пока всё не связано
while _rest:
    _cu = unary_union(_conn); best = min(_rest, key=lambda g: g.distance(_cu))
    p1, p2 = nearest_points(_cu, best); _br.append(LineString([p1, p2]).buffer(0.45)); _conn.append(best); _rest.remove(best)
LACE = unary_union([_U0] + _br)                                         # следы бусин + перемычки 0,9 мм, между ними дырки
print('кружево: кусков', len(LACE.geoms) if hasattr(LACE, 'geoms') else 1, 'площадь %.0f мм², контур брошки %.0f мм²' % (LACE.area, A[0].area))
o.layer(0.25); concentric(LACE, 0.25, 900, 1.12); o.b.append("M106 S120")
zt = 0.25                                                               # бусины и квадратики — на кружеве
def tile_layer(ts, z):                                                  # квадратик 2,1 мм: рамка + середина
    for x, y, a in ts:
        ca, sa = math.cos(a), math.sin(a)
        for hw in (0.83, 0.38):
            c = [(x + ca * u - sa * v, y + sa * u + ca * v) for u, v in ((-hw, -hw), (hw, -hw), (hw, hw), (-hw, hw), (-hw, -hw))]
            o.mv(c[0][0], c[0][1], z, 6000, lift=math.hypot(c[0][0] - o.x, c[0][1] - o.y) > 2.5)
            for q in c[1:]: o.ex(q[0], q[1], z, 900, 1.0)
for t in (0, 2):                                                        # квадратики: 4 слоя по 0,25 (высота ~1 мм)
    ts = A[3][t]
    if not ts: continue
    change(t, zt)
    for k in range(4): o.layer(zt + H * (k + 1)); tile_layer(ts, zt + H * (k + 1))
o.b.append("M106 S170")
for t in (0, 1, 2, 3):
    pts = A[1][t]
    if not pts and not any(c == t for X in (A,) for _, _, c in X[2]): continue
    change(t, zt); o.layer(zt + 0.01 * t)
    drop(pts, zt, BD)
    if t == 0: drop(_small, zt, SD)
    for X in (A,):
        for p, d, c in X[2]:
            if c == t: drop([p], zt, d, 0.8)
from PIL import ImageDraw
im = Image.new('RGB', (700, 420), (40, 40, 40)); d = ImageDraw.Draw(im); S = 5; X0, Y0 = CX - 70, CY + 42
for X in (A,):
    for _g in (LACE.geoms if hasattr(LACE, 'geoms') else [LACE]):
        d.polygon([((x - X0) * S, (Y0 - y) * S) for x, y in _g.exterior.coords], fill=(60, 90, 60))
        for _h in _g.interiors: d.polygon([((x - X0) * S, (Y0 - y) * S) for x, y in _h.coords], fill=(40, 40, 40))
    for t in range(4):
        if t == 0:
            for x, y in _small: d.ellipse([(x - X0) * S - 3.5, (Y0 - y) * S - 3.5, (x - X0) * S + 3.5, (Y0 - y) * S + 3.5], fill=PAL[0])
        for x, y in X[1][t]: d.ellipse([(x - X0) * S - 5, (Y0 - y) * S - 5, (x - X0) * S + 5, (Y0 - y) * S + 5], fill=PAL[t])
    for t in (0, 2):
        for x, y, a in X[3][t]:
            ca, sa = math.cos(a), math.sin(a); hw = 1.05 * S
            d.polygon([((x - X0) * S + ca * u - sa * v, (Y0 - y) * S - (sa * u + ca * v)) for u, v in ((-hw, -hw), (hw, -hw), (hw, hw), (-hw, hw))], fill=PAL[t])
    for p, dd, c in X[2]: r = dd / 2 * S; d.ellipse([(p[0] - X0) * S - r, (Y0 - p[1]) * S - r, (p[0] - X0) * S + r, (Y0 - p[1]) * S + r], fill=(170, 255, 170), outline=(120, 90, 40))
im.save(D + '/vid_brosh_svet1.png')
print('квадратиков', sum(len(X[3][t]) for X in (A,) for t in (0, 2)), {k: len(A[1][k]) for k in range(4)}, 'жемчуг', len(A[2]))
F = D + '/PROBA_brosh_SVET_odin_plastik.gcode'
print(write(o, F, '1', [0]))
s = open(F).read().replace('M140 S85', 'M140 S70').replace('M190 S85', 'M190 S70').replace('S236 T0', 'S250 T0'); open(F, 'w').write(s)
