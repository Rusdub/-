"""Разрез пробника с заклёпками по нитям из G-code: вдоль ребра (по центру) и поперёк (через столбик)."""
import re, math
from PIL import Image, ImageDraw, ImageFont
COL = [(196, 24, 32), (70, 72, 80), (20, 140, 66), (236, 236, 232)]; S = 38; o = Image.new('RGB', (1640, 1010), (250, 250, 248)); d = ImageDraw.Draw(o); f = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 24); f2 = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 20)
seg = []; t = 1; x = y = z = 0.; L = -1
for l in open('Shitok_zaklepki_proba.gcode'):
    if l.startswith(';LAYER:'): L += 1
    if re.match(r'T\d$', l): t = int(l[1])
    if l[:2] not in ('G0', 'G1'): continue
    v = {a: float(b) for a, b in re.findall(r'([XYZE])(-?[\d.]+)', l)}; nx, ny = v.get('X', x), v.get('Y', y); z = v.get('Z', z)
    if L >= 0 and v.get('E', 0) > 0 and 'X' in v and nx < 137 and x < 137: seg.append((x, y, nx, ny, z, t, math.hypot(nx - x, ny - y)))
    x, y = nx, ny
def cut(ax, c, lo, hi, X0, Y0):
    for x0, y0, x1, y1, z, t, L_ in seg:
        a0, a1, b0, b1 = (x0, x1, y0, y1) if ax == 0 else (y0, y1, x0, x1)
        if L_ < 1e-6: continue
        near = min(a0, a1) - .2 <= c <= max(a0, a1) + .2
        if not near: continue
        if abs(a1 - a0) > .45 * 1.0: q = (c - a0) / (a1 - a0); p0 = p1 = b0 + (b1 - b0) * min(1, max(0, q)); w = min(3, .225 * L_ / abs(a1 - a0))
        else: p0, p1 = min(b0, b1), max(b0, b1); w = .225
        if p1 + w < lo or p0 - w > hi: continue
        d.rectangle([X0 + (max(lo, p0 - w) - lo) * S, Y0 - z * S, X0 + (min(hi, p1 + w) - lo) * S, Y0 - (z - .2) * S], fill=COL[t])
import sys
XR, YP = float(sys.argv[1]), float(sys.argv[2])
d.text((20, 14), 'Поперёк рёбер, через заклёпку', font=f, fill=(20, 20, 20)); cut(1, YP, XR - 16, XR + 24, 40, 430)
d.text((20, 520), 'Вдоль одного ребра, по его середине', font=f, fill=(20, 20, 20)); cut(0, XR, 117.2, 156.8, 40, 900)
d.text((40, 940), 'Серое — чёрный TPU. Красное — PETG: полоса снизу, столбики сквозь TPU, пол ребра сверху', font=f2, fill=(20, 20, 20)); o.save('razrez_zaklepki.png')
