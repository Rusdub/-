"""По G-code: сколько отдельных звеньев и нет ли слипания; картинки слоёв и разрез петли."""
import re, sys, numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage
S = 10; X0, Y0, X1, Y1 = 55, 20, 190, 128; L = -1; x = y = 0; LL = []; F = r'(-?[\d.]+)'
for l in open(sys.argv[1]):
    if l.startswith(';LAYER'): LL.append(Image.new('L', ((X1 - X0) * S, (Y1 - Y0) * S))); d = ImageDraw.Draw(LL[-1])
    if l[:2] not in ('G0', 'G1'): continue
    a = re.search(' X' + F, l); b = re.search(' Y' + F, l); e = re.search(' E' + F, l); nx = float(a[1]) if a else x; ny = float(b[1]) if b else y
    if LL and e and float(e[1]) > 0 and (a or b) and nx < 200 and ny < 128.0:
        p = [((x - X0) * S, (y - Y0) * S), ((nx - X0) * S, (ny - Y0) * S)]; d.line(p, fill=255, width=4)
        for u, v in p: d.ellipse((u - 2, v - 2, u + 2, v + 2), fill=255)
    x, y = nx, ny
V = np.stack([np.asarray(i) > 0 for i in LL]); q, n = ndimage.label(V); sz = ndimage.sum(V, q, range(1, n + 1)) / S / S * .2
print('отдельных деталей:', int((sz > 30).sum()), 'объёмы мм3', [round(float(v)) for v in sz if v > 30], 'мелочь:', [round(float(v), 2) for v in sz if v <= 30][:12])
o = '/tmp/claude-0/s/129253375569/scratchpad/mul/'
for i in (0, 9, 13): LL[i].save(o + 'z%d.png' % i)
np.save(o + 'V.npy', V)
