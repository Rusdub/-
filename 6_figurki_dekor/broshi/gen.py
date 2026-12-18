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
HOT = {t: (215, 175) for t in range(4)}
H = 0.25; FA = 1 / (math.pi * 0.875 ** 2); PITCH = 2.4; HMM = 52.0
PAL = {0: (200, 20, 25), 1: (200, 160, 70), 2: (235, 235, 230), 3: (20, 15, 15)}   # красный, золото, белый, чёрный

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
    inner = P.buffer(-1.25 - 2.3, join_style=1)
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
        for rr, col in ((rs + 1.6, 1), (rs + 3.9, 2)):
            n = int(2 * math.pi * rr / 2.35)
            for i in range(n):
                a = 2 * math.pi * i / n; p = (c[0] + rr * math.cos(a), c[1] + rr * math.sin(a))
                if P.buffer(-1.2).contains(Point(*p)) and not Point(*tobed(*eye)).buffer(1.8).contains(Point(*p)): beads[col].append(p)
    return P, beads, PE

A = build('src_baran_rog.png', 'black', [], (232, 152), (118, 150, 38), CX - 34, CY)
B = build('src_baran_jemchug.png', 'white',
          [(233, 85, 26, 26), (295, 80, 33, 33), (353, 122, 33, 33), (195, 125, 27, 27), (173, 177, 26, 26), (212, 218, 28, 21)],
          (380, 248), None, CX + 34, CY)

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
z = 0.2
for L in range(3):                                                      # пластинка 0,7 мм
    o.layer(z)
    for P, _, _ in (A, B): concentric(P, z, 900 if L == 0 else 1800, 1.12 if L == 0 else 1.0)
    if L == 0: o.b.append("M106 S255")
    z = round(z + H, 3)
zt = z - H
o.b.append("M106 S170")
for t in (0, 1, 2, 3):
    pts = A[1][t] + B[1][t]
    if not pts and not any(c == t for X in (A, B) for _, _, c in X[2]): continue
    change(t, zt); o.layer(zt + 0.01 * t)
    drop(pts, zt, 2.3 if t != 3 else 2.6)
    for X in (A, B):
        for p, d, c in X[2]:
            if c == t: drop([p], zt, d, 0.8)
from PIL import ImageDraw
im = Image.new('RGB', (700, 420), (40, 40, 40)); d = ImageDraw.Draw(im); S = 5; X0, Y0 = CX - 70, CY + 42
for X in (A, B):
    for t in range(4):
        for x, y in X[1][t]: d.ellipse([(x - X0) * S - 5, (Y0 - y) * S - 5, (x - X0) * S + 5, (Y0 - y) * S + 5], fill=PAL[t])
    for p, dd, c in X[2]: r = dd / 2 * S; d.ellipse([(p[0] - X0) * S - r, (Y0 - p[1]) * S - r, (p[0] - X0) * S + r, (Y0 - p[1]) * S + r], fill=(250, 250, 245) if c == 2 else (230, 20, 30), outline=(120, 90, 40))
im.save(D + '/vid_broshi.png')
print({k: len(A[1][k]) + len(B[1][k]) for k in range(4)}, 'жемчуг', len(A[2]) + len(B[2]))
F = D + '/PROBA_broshi_barany.gcode'
print(write(o, F, '1,2,3,4', [0, 1, 2, 3]))
s = open(F).read().replace('PETG', 'PLA').replace('M140 S85', 'M140 S60').replace('M190 S85', 'M190 S60').replace('S236 T0', 'S215 T0').replace(';LAYER:0\n', 'M104 S175 T1\nM104 S175 T2\nM104 S175 T3\n;LAYER:0\n', 1); open(F, 'w').write(s)
