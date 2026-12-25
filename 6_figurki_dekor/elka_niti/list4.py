"""Лист «первая и лёгкая»: целиком, вблизи, изнутри, вечером: python3 list4.py папка_с_видами выход.jpg (файлы w_p_*.png — первая, w_l_*.png — лёгкая)"""
import sys
from PIL import Image, ImageDraw, ImageFont
D = sys.argv[1]; F = lambda n, z: ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans%s.ttf' % n, z); T = (('p', 'ПЕРВАЯ', '215 г, 10 ч 15 мин'), ('l', 'ЛЁГКАЯ', '121 г, 7 ч'))
K = [('d', 'днём', (110, 0, 650, 1180)), ('v', 'вечером, гирлянда внутри', (110, 0, 650, 1180))]; M = [('k', 'вблизи, у низа', (0, 0, 640, 520)), ('i', 'если заглянуть внутрь снизу', (0, 0, 640, 520))]
W = 540 * 4 + 10 * 3 + 20; o = Image.new('RGB', (W, 110 + 1180 + 70 + 562 + 20), 'white'); d = ImageDraw.Draw(o); x = 0
for k, t, g in T:
    d.text((x + 8, 6), t, font=F('-Bold', 44), fill=(20, 20, 20)); d.text((x + 260, 18), g, font=F('', 32), fill=(70, 70, 70)); y0 = x
    for q, n, b in K: d.text((x + 8, 64), n, font=F('', 30), fill=(70, 70, 70)); o.paste(Image.open('%s/w_%s_%s.png' % (D, k, q)).convert('RGB').crop(b), (x, 108)); x += 550
    x += 10
x = 0
for k, t, g in T:
    for q, n, b in M:
        i = Image.open('%s/w_%s_%s.png' % (D, k, q)).convert('RGB').resize((540, 439), Image.LANCZOS); d.text((x + 8, 1302), n, font=F('', 30), fill=(70, 70, 70)); o.paste(i, (x, 1346)); x += 550
    x += 10
o = o.crop((0, 0, W - 10, 1346 + 439)); o.save(sys.argv[2], quality=92); print(o.size)
