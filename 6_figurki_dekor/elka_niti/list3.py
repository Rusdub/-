"""Лист: полная ёлка рядом с облегчённой: python3 list3.py полная.png лёгкая.png лёгкая_вечер.png выход.jpg "подпись1" "подпись2" "подпись3" """
import sys
from PIL import Image, ImageDraw, ImageFont
I = [Image.open(p).convert('RGB').crop((115, 0, 685, 1240)) for p in sys.argv[1:4]]; o = Image.new('RGB', (sum(i.width for i in I) + 24, 1240 + 104), 'white'); d = ImageDraw.Draw(o); x = 0
f = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 34); g = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 32)
for i, t in zip(I, sys.argv[5:8]): a, b = t.split('|'); o.paste(i, (x, 104)); d.text((x + 10, 10), a, font=f, fill=(25, 25, 25)); d.text((x + 10, 56), b, font=g, fill=(70, 70, 70)); x += i.width + 12
o.save(sys.argv[4], quality=93); print(o.size)
