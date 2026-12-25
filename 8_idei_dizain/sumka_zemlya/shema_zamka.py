"""Как застегнуть ремешок: python3 shema_zamka.py выход.png — сечение карабина из тех же контуров, что печатаются."""
import sys, math, numpy as np
from PIL import Image, ImageDraw, ImageFont
import remni_zemlya as rz
from shapely.geometry import box, Polygon
from puti import parts
F = lambda n: ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', n)
M = 17; W, H = 1010, 1000; im = Image.new('RGB', (W * 2, H * 2), 'white'); d = ImageDraw.Draw(im)
def ris(ox, oy, g, c):
    for p in parts(g): d.polygon([(2 * (ox + v * M), 2 * (oy + u * M)) for u, v in p.exterior.coords], fill=c, outline='#1b2a4a', width=3)
def tx(x, y, s, n=25, c='#222'): d.text((2 * x, 2 * y), s, font=F(2 * n), fill=c, spacing=10)
for i, (ot, t) in enumerate(((math.radians(50), '1. Продень язычок\nв петлю сумки'), (0., '2. Вдави стрелку в паз\nпо всей длине'))):
    ox, oy = 170 + 480 * i, 340; G, Z, _ = rz.karabin(26, 2.7, ot)
    ris(ox, oy, Polygon([(-11, -3.7), (-6, -3.4), (0, -2.7), (0, 2.7), (-6, 3.4), (-11, 3.7)]), '#5aa02c'); ris(ox, oy, box(rz.UR + rz.RV - 10.6, -2.6, rz.UR + rz.RV - .1, 2.6), '#8fc3ee'); ris(ox, oy, G, '#2a5bd7'); ris(ox, oy, Z, '#5aa02c'); tx(ox - 150, 30, t)
tx(270, 765, 'голубое — петля сумки'); d.line([2 * 385, 2 * 760, 2 * 180, 2 * 640], fill='#222', width=5); d.line([2 * 480, 2 * 760, 2 * 640, 2 * 640], fill='#222', width=5); tx(20, 830, 'Снять: отогни щёку паза с открытого края', 25); im.resize((W, H), Image.LANCZOS).save(sys.argv[1])
