"""Срезы по слоям из файла: python3 srez.py файл выход.png x0,x1,y0,y1 слой,слой,… (серым — прошлый слой)"""
import sys, re
from PIL import Image, ImageDraw
F, OUT = sys.argv[1:3]; x0, x1, y0, y1 = map(float, sys.argv[3].split(',')); LL = [int(q) for q in sys.argv[4].split(',')]; nado = set(LL) | {q - 1 for q in LL}; r = re.compile(r'([XYE])(-?[\d.]+)'); x = y = 0.; k = -1; D = {q: [] for q in nado}
for l in open(F):
    if l.startswith(';LAYER:'):
        k = int(l[7:])
        if k > max(LL): break
    elif l[:3] in ('G0 ', 'G1 '):
        v = dict(r.findall(l)); nx, ny = float(v.get('X', x)), float(v.get('Y', y))
        if k in nado and float(v.get('E', 0)) > 0 and (nx, ny) != (x, y): D[k].append((x, y, nx, ny))
        x, y = nx, ny
s = 620 / (x1 - x0); h = int((y1 - y0) * s); n = len(LL); o = Image.new('RGB', (630 * min(n, 3), (h + 10) * ((n + 2) // 3)), 'white')
for i, q in enumerate(LL):
    im = Image.new('RGB', (620, h), (250, 250, 245)); d = ImageDraw.Draw(im)
    for a, c in ((q - 1, (200, 200, 200)), (q, (120, 0, 160))):
        for g in D[a]: d.line([(g[0] - x0) * s, (y1 - g[1]) * s, (g[2] - x0) * s, (y1 - g[3]) * s], fill=c, width=max(1, int(.4 * s)))
    d.text((5, 5), str(q), fill=(255, 0, 0)); o.paste(im, (630 * (i % 3), (h + 10) * (i // 3)))
o.save(OUT)
