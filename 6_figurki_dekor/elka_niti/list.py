"""Лист: кадр из видео рядом с моей ёлкой: python3 list.py кадр.png день.png вечер.png выход.jpg"""
import sys
from PIL import Image, ImageDraw, ImageFont
v = Image.open(sys.argv[1]).convert('RGB').crop((0, 165, 720, 1160)); H = 1240; v = v.resize((int(720 * H / 995), H), Image.LANCZOS); I = [v] + [Image.open(q).convert('RGB') for q in sys.argv[2:4]]
o = Image.new('RGB', (sum(i.width for i in I) + 24, H + 64), 'white'); x = 0; d = ImageDraw.Draw(o); f = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 34)
for i, t in zip(I, ('кадр из видео', 'моя, 50 см, из двух частей', 'вечером, гирлянда внутри')): o.paste(i, (x, 64)); d.text((x + 14, 12), t, font=f, fill=(30, 30, 30)); x += i.width + 12
o.save(sys.argv[4], quality=93); print(o.size)
