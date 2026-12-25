"""Лист «какая будет»: обе части отдельно и вместе, двумя цветами: python3 list2.py верх.png низ.png вместе.png вместе_зел.png выход.jpg"""
import sys
from PIL import Image, ImageDraw, ImageFont
B = [(180, 620), (150, 650), (150, 650), (150, 650)]; T = [('верх с принтера', '25 см, шириной 14 см'), ('низ с принтера', '25 см, шириной 25 см'), ('вместе, красный PETG', '50 см'), ('вместе, зелёный PETG', '50 см')]
I = [Image.open(p).convert('RGB').crop((x0, 0, x1, 1240)) for p, (x0, x1) in zip(sys.argv[1:5], B)]; o = Image.new('RGB', (sum(i.width for i in I) + 36, 1240 + 104), 'white'); d = ImageDraw.Draw(o); x = 0
f = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 32); g = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 30)
for i, (a, b) in zip(I, T): o.paste(i, (x, 104)); d.text((x + 8, 12), a, font=f, fill=(25, 25, 25)); d.text((x + 8, 56), b, font=g, fill=(70, 70, 70)); x += i.width + 12
o.save(sys.argv[5], quality=93); print(o.size)
