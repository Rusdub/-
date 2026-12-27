"""Схема по нитям из файла: слои по группам, цвета по пластикам: python3 -I vid.py файл.gcode выход.png"""
import sys, re, numpy as np
from PIL import Image, ImageDraw, ImageFont
r = re.compile(r'([XYE])(-?\d*\.?\d+)'); K = 11; X0, Y0, X1, Y1 = 85, 97, 171, 173; C = {0: (45, 45, 50), 1: (140, 70, 190), 2: (60, 165, 85)}
t = 0; k = -1; x = y = 0.; L = {}
for l in open(sys.argv[1]):
    if l[0] == 'T' and l[1:2].isdigit(): t = int(l[1])
    elif l.startswith(';LAYER:'): k += 1
    elif l[:3] in ('G0 ', 'G1 '):
        v = {a: float(b) for a, b in r.findall(l.split(';')[0])}; nx, ny = v.get('X', x), v.get('Y', y)
        if v.get('E', 0) > 0 and (nx, ny) != (x, y) and X0 < nx < X1 and Y0 < ny < Y1: L.setdefault(k, []).append((t, x, y, nx, ny))
        x, y = nx, ny
f = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 34); w, h = (X1 - X0) * K, (Y1 - Y0) * K; o = Image.new('RGB', (190 + 3 * w, h + 130), 'white'); d = ImageDraw.Draw(o)
for j, (n, q) in enumerate((('низ (слои 1–2)', 1), ('середина (3–4)', 3), ('верх (5–6)', 5))):
    ox = 190 + j * w; d.text((ox + 60, 12), n, fill='black', font=f); P = lambda a, b: (ox + (a - X0) * K, 60 + (Y1 - b) * K)
    for t, a, b, c, e in L[q]:
        m = tuple(min(255, s + 14) for s in C[t]); d.line([P(a, b), P(c, e)], fill=C[t], width=6); d.line([P(a, b), P(c, e)], fill=m, width=3)
for i, n in enumerate(('1 балочки', '2 пазл', '3 заклёпки', '4 стежок')):
    d.multiline_text((8, 60 + (Y1 - (100 + (3 - i) * 18.5 + 9.5)) * K), n.replace(' ', '\n'), fill='black', font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 28))
for i, (t, n) in enumerate(((1, 'PLA, слот 2'), (0, 'TPU, слот 1'), (2, 'PETG, слот 3'))): d.rectangle([200 + i * 420, h + 78, 240 + i * 420, h + 112], fill=C[t]); d.text((252 + i * 420, h + 74), n, fill='black', font=f)
o.resize((o.width * 2 // 3, o.height * 2 // 3), 1).save(sys.argv[2])
