"""Лист из десяти ламп в сборе: python3 list_moi.py папка_с_видами выход.jpg"""
import sys, figury
from PIL import Image, ImageDraw, ImageFont
F = lambda s: ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', s); o = Image.new('RGB', (5 * 520, 2 * 830), (236, 235, 231)); d = ImageDraw.Draw(o)
for i in range(10):
    x, y = i % 5 * 520, i // 5 * 830; o.paste(Image.open('%s/v%d.png' % (sys.argv[1], i + 1)).convert('RGB').resize((520, 760), 1), (x, y)); d.text((x + 260, y + 795), figury.FIG[i + 1]()['imya'], font=F(27), fill=(30, 30, 34), anchor='mm')
o.save(sys.argv[2], quality=93)
