"""Как застегнуть ремешок: python3 shema_zamka.py выход.png — сечение карабина из тех же контуров, что печатаются."""
import sys, math, numpy as np
from PIL import Image, ImageDraw, ImageFont
import remni_zemlya as rz
from shapely.geometry import box, Polygon
from puti import parts
F = lambda n: ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', n)
M = 12.5; W, H = 1010, 960; im = Image.new('RGB', (W * 2, H * 2), 'white'); d = ImageDraw.Draw(im)
def ris(ox, oy, g, c):
    for p in parts(g):
        d.polygon([(2 * (ox + v * M), 2 * (oy + u * M)) for u, v in p.exterior.coords], fill=c, outline='#1b2a4a', width=3)
        for h in p.interiors: d.polygon([(2 * (ox + v * M), 2 * (oy + u * M)) for u, v in h.coords], fill='white', outline='#1b2a4a', width=3)
def tx(x, y, s, n=25, c='#222'): d.text((2 * x, 2 * y), s, font=F(2 * n), fill=c, spacing=10)
for i, (ot, t) in enumerate(((math.radians(50), '1. Продень язычок\nв кольцо сумки'), (0., '2. Вдави стрелку в паз\nпо всей длине, до упора'))):
    ox, oy = 190 + 490 * i, 265; G, Z, _ = rz.karabin(12, 2.7, ot); u1 = rz.UR + rz.RV
    ris(ox, oy, Polygon([(-11, -3.7), (-6, -3.4), (0, -2.7), (0, 2.7), (-6, 3.4), (-11, 3.7)]), '#5aa02c'); ris(ox, oy, G, '#2a5bd7'); ris(ox, oy, Z, '#5aa02c'); ris(ox, oy, box(u1 - 10.6, -2.6, u1 - .1, 2.6), '#8fc3ee'); tx(ox - 150, 30, t)
    d.line([2 * 505, 2 * 858, 2 * ox, 2 * (oy + (u1 - 5) * M)], fill='#222', width=5)
tx(355, 862, 'голубое — кольцо сумки'); tx(20, 912, 'Снять: отогни щёку паза с открытого края', 25); im.resize((W, H), Image.LANCZOS).save(sys.argv[1])
